__author__ = 'peleg etzioni'

import datetime
import glob
import os
import pyautogui
import random
import shutil
import socket
import subprocess
import threading
import time

import cv2
import numpy as np
import sounddevice as sd

from TCP import send_with_size, recv_by_size
from constants import *


class StopFlag:
    def __init__(self):
        self.stop = False


def copy_file(path, target):
    try:
        shutil.copy(path, target)
        print(f"הקובץ הועתק בהצלחה מ-'{path}' ל-'{target}'")
        return FILE_COPIED
    except Exception as e:
        print(e)
        return ERR_COPY


def send_video_loop(sock, stop_flag):
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    while not stop_flag.stop:
        ret, frame = cap.read()
        if not ret:
            continue
        ok, buffer = cv2.imencode(".jpg", frame)
        if not ok:
            continue
        try:
            send_with_size(sock, b"FRAME")
            send_with_size(sock, buffer.tobytes())
        except:
            stop_flag.stop = True
            break
        time.sleep(0.03)
    try:
        send_with_size(sock, b"END")
    except:
        pass
    cap.release()


def recv_video_loop(sock, stop_flag):
    while not stop_flag.stop:
        try:
            msg = recv_by_size(sock)
        except:
            stop_flag.stop = True
            break
        if msg == b"END":
            stop_flag.stop = True
            break
        if msg != b"FRAME":
            continue
        data = recv_by_size(sock)
        if data is None:
            continue
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            continue
        cv2.imshow("Client Video", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            stop_flag.stop = True
            break


def start_video_chat(sock):
    stop_flag = StopFlag()
    t_send = threading.Thread(target=send_video_loop, args=(sock, stop_flag))
    t_send.start()
    recv_video_loop(sock, stop_flag)
    t_send.join()
    cv2.destroyAllWindows()


all_to_die = False


def dir_list(path, pattern):
    try:
        search_path = os.path.join(path, pattern)
        files = [f for f in glob.glob(search_path)]
        return files
    except:
        return ERR_DIR


def send_dir(sock, files):
    if files[0] == ERR_DIR:
        return ERR_DIR
    try:
        send_index = 0
        while send_index < len(files):
            str_list = [f.decode() if isinstance(f, bytes) else f for f in files[send_index:send_index + DIR_BATCH_SIZE]]
            chunk = "|".join(str_list).encode()
            send_with_size(sock, chunk)
            send_index += DIR_BATCH_SIZE
        if len(files) == 0:
            send_with_size(sock, b'no files')
        send_with_size(sock, b'END')
    except Exception as e:
        print("send_dir error:", e)


def exe(path):
    try:
        subprocess.call(path)
        return REPLY_SUBPROCESS_STARTED
    except:
        return ERR_SUBPROCESS


def del_file(path):
    try:
        if not os.path.isfile(path):
            return ERR_DELETE
        os.remove(path)
        return REPLY_FILE_REMOVED
    except:
        return ERR_DELETE


def picture(path, name):
    try:
        # בונה את הנתיב המלא לקובץ
        if os.path.isdir(path):
            full_path = os.path.join(path, f'{name}.png')
        else:
            full_path = path

        image = pyautogui.screenshot()
        image.save(full_path)

        return f"{REPLY_PICTURE_SAVED}|{full_path}"
    except Exception as e:
        print(f"Picture error: {e}")
        return ERR_PICTURE


def send_file(path, sock):
    try:
        if not os.path.isfile(path):
            send_with_size(sock, ERR_DOWNLOAD.encode())
            return ERR_DOWNLOAD
        send_with_size(sock, REPLY_FILE_START.encode())
        with open(path, 'rb') as f:
            while True:
                data = f.read(FILE_CHUNK_SIZE)
                if not data:
                    send_with_size(sock, b'END')
                    break
                send_with_size(sock, data)
        return REPLY_FILE_START
    except Exception:
        send_with_size(sock, ERR_DOWNLOAD.encode())
        return ERR_DOWNLOAD


def get_time():
    return datetime.datetime.now().strftime('%H:%M:%S:%f')


def get_random():
    return str(random.randint(1, 10))


def get_server_name():
    return os.environ.get('COMPUTERNAME', 'Server')


def protocol_build_reply(request, sock):
    request_code = request[:4].decode()
    request_str = request.decode()
    if request_code == 'TIME':
        return f'{REPLY_TIME}|{get_time()}'.encode()
    elif request_code == 'RAND':
        return f'{REPLY_RANDOM}|{get_random()}'.encode()
    elif request_code == 'WHOU':
        return f'{REPLY_NAME}|{get_server_name()}'.encode()
    elif request_code == 'EXIT':
        return REPLY_EXIT.encode()
    elif request_code == 'TPIC':
        _, path, name = request_str.split('|')
        result = picture(path, name)

        if result.startswith(REPLY_PICTURE_SAVED):
            return result.encode()
        else:
            return result.encode()

    elif request_code == 'DFIL':
        _, path = request_str.split('|')
        send_file(path, sock)
        return b''
    elif request_code == 'RFIL':
        _, path = request_str.split('|')
        result = del_file(path)
        return result.encode()
    elif request_code == 'EXE_':
        _, path = request_str.split('|')
        return exe(path).encode()

    elif request_code == 'DIRR':
        parts = request_str.split('|')
        path = parts[1]
        pattern = parts[2] if len(parts) > 2 else "*.*"
        files = dir_list(path, pattern)
        if not isinstance(files, list):
            return ERR_DIR.encode()
        send_with_size(sock, REPLY_DIR_END.encode())
        send_dir(sock, [f.encode() for f in files])
        return b''
    elif request_code == 'VIDR':
        send_with_size(sock, b'VIDR')  # אישור לשיחה
        start_video_chat(sock)
        return b''
    elif request_code == 'FRAME':
        return b''
    elif request_code == "COPY":
        request_str = request_str.split("|")
        return copy_file(request_str[1], request_str[2])
    else:
        return ERR_CODE_NOT_SUPPORTED.encode()


def handle_request(request, sock):
    try:
        to_send = protocol_build_reply(request, sock)
        finish = request[:4] == b'EXIT'
        return to_send, finish
    except Exception as e:
        print(f"Error handling request: {e}")
        return ERR_GENERAL.encode(), False


def handle_client(sock, tid, addr):
    global all_to_die
    print(f'new client {tid} from {addr}')
    finish = False
    while not finish:
        if all_to_die:
            break
        try:
            byte_data = recv_by_size(sock)
            if byte_data == b'':
                break
            to_send, finish = handle_request(byte_data, sock)
            if to_send != b'':
                send_with_size(sock, to_send)
        except Exception as e:
            print(f"Client {tid} error: {e}")
            break
    sock.close()
    print(f'Client {tid} Exit')


def main():
    global all_to_die
    threads = []
    srv_sock = socket.socket()
    srv_sock.bind(('0.0.0.0', DEFAULT_PORT))
    srv_sock.listen(MAX_CLIENTS)
    srv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    print(f'Server started on port {DEFAULT_PORT}')
    i = 1
    while True:
        try:
            cli_sock, addr = srv_sock.accept()
            t = threading.Thread(target=handle_client, args=(cli_sock, str(i), addr))
            t.start()
            threads.append(t)
            i += 1
            if i > 100000:
                print('\nMain thread: going down for maintenance')
                break
        except KeyboardInterrupt:
            print('\nServer shutting down...')
            break
        except Exception as e:
            print(f"Accept error: {e}")

    all_to_die = True
    for t in threads:
        t.join()
    srv_sock.close()
    print('Server closed')


if __name__ == '__main__':
    main()