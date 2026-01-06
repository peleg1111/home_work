__author__ = 'peleg etzioni'

import socket
import sys
import threading
import time

import cv2
import numpy as np
import sounddevice as sd
from PIL import Image

from TCP import send_with_size, recv_by_size
from constants import *


class StopFlag:
    def __init__(self):
        self.stop = False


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
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            continue

        cv2.imshow("server Video", frame)

        # יציאה בלחיצה על Q
        if cv2.waitKey(1) & 0xFF == ord('q'):
            stop_flag.stop = True
            try:
                send_with_size(sock, b'END')
            except:
                pass
            break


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

    cap.release()


def start_video_chat(sock):
    stop_flag = StopFlag()

    t_send = threading.Thread(target=send_video_loop, args=(sock, stop_flag))
    t_send.start()

    recv_video_loop(sock, stop_flag)

    t_send.join()
    cv2.destroyAllWindows()


def get_dir(sock):
    s = ''
    while True:
        chunk = recv_by_size(sock)
        if chunk == b'END' or chunk[:4] == b'ERRR':
            break
        s += chunk.decode()
    s = s.split("|")
    for i in s:
        if i.strip():
            print(i)


def get_file(sock):
    first_reply = recv_by_size(sock)
    if first_reply[:4] == b'FILD':
        print("Download started")
    else:
        print("Unexpected server reply:", first_reply)
        return

    while True:
        save_path = input("Enter path to save file > ").strip()
        if save_path:
            break

    try:
        with open(save_path, 'wb') as f:
            while True:
                chunk = recv_by_size(sock)
                if chunk == b'END':
                    break
                f.write(chunk)
        print("Download complete:", save_path)
    except Exception as e:
        print("Error getting file:", e)


def download_and_show_screenshot(sock, remote_path):
    while True:
        local_save_path = input("Enter local path to save screenshot > ").strip()
        if local_save_path:
            break

    download_request = f"DFIL|{remote_path}"
    send_with_size(sock, download_request.encode())

    first_reply = recv_by_size(sock)
    if first_reply[:4] == REPLY_FILE_START.encode():  # FILD
        print("Screenshot download started...")
    else:
        print("Server failed to start download:", first_reply.decode())
        return

    try:
        with open(local_save_path, 'wb') as f:
            while True:
                chunk = recv_by_size(sock)
                if chunk == b'END':
                    break
                f.write(chunk)
        print("Screenshot download complete:", local_save_path)

        try:
            img = Image.open(local_save_path)
            img.show()
            print("Image opened in system's default viewer (Pillow).")

        except Exception as e:
            print(e)

    except Exception as e:
        print(f"Error during screenshot download/save: {e}")


def menu():
    time.sleep(0.3)
    print("""
1. ask for time
2. ask for random
3. ask for name
4. notify exit
5. take a picture
6. download file
7. remove file
8. subprocess
9. dir
10. video(see server)
11. copy file
""")
    return input("Input 1-11 > ").strip()


def protocol_build_request(choice):
    if choice not in MENU_OPTIONS:
        return ''
    code = MENU_OPTIONS[choice]
    if code == "COPY":
        path = input("enter path to copy > ")
        new_path = input("enter path to put the copy in > ")
        return f'{code}|{path}|{new_path}'
    elif code in ['TPIC', 'DFIL', 'RFIL', 'EXE_', 'DIRR']:
        path = input('Enter path > ').strip()
        if code == 'TPIC':
            name = input('Enter filename > ').strip()
            return f'{code}|{path}|{name}'
        elif code == 'DIRR':
            pattern = input('Enter pattern (default *.*) > ').strip() or "*.*"
            return f'{code}|{path}|{pattern}'
        else:
            return f'{code}|{path}'
    else:
        return code


def protocol_parse_reply(reply):
    try:
        reply = reply.decode()
        code = reply[:4]
        fields = reply.split('|')
        if code == REPLY_TIME:
            return f'Server time: {fields[1]}'
        elif code == REPLY_RANDOM:
            return f'Server random: {fields[1]}'
        elif code == REPLY_NAME:
            return f'Server name: {fields[1]}'
        elif code == 'ERRR':
            return f'Server error: {fields[1]} {fields[2]}'
        elif code == REPLY_EXIT:
            return 'Server acknowledged exit'
        elif code == REPLY_FILE_START:
            return 'Download started'
        elif code == REPLY_FILE_REMOVED:
            return 'File removed'
        elif code == REPLY_PICTURE_SAVED:
            if len(fields) > 1:
                return f'Picture saved successfully on server at: {fields[1]}'
            return 'Picture saved'
        elif code == REPLY_SUBPROCESS_STARTED:
            return 'Subprocess started'
        elif code == REPLY_DIR_END:
            return 'DIR ended'
        elif code == 'VIDR':
            return 'Starting video chat...'
        elif code == FILE_COPIED:
            return "file copied"
    except:
        return 'Bad server reply'
    return 'Unknown reply'


def handle_reply(reply):
    print("\n=== SERVER REPLY ===")
    print(protocol_parse_reply(reply))
    print("===================")


def clear_socket_buffer(sock, timeout=0.3):  # ניקוי של הודעות ישנות
    sock.settimeout(timeout)
    try:
        while True:
            data = sock.recv(1024)
            if not data:
                break
    except socket.timeout:
        pass
    finally:
        sock.settimeout(None)


def main(ip):
    sock = socket.socket()
    try:
        sock.connect((ip, DEFAULT_PORT))
        print(f'Connected to {ip}:{DEFAULT_PORT}')
    except:
        print(f'Cannot connect to {ip}:{DEFAULT_PORT}')
        return

    connected = True
    while connected:
        choice = menu()
        to_send = protocol_build_request(choice)
        if to_send == '':
            print("Invalid selection")
            continue
        try:
            send_with_size(sock, to_send.encode())

            if choice == '6':  # download
                get_file(sock)

            elif choice == '5':  # picture
                reply = recv_by_size(sock)
                handle_reply(reply)

                if reply.startswith(REPLY_PICTURE_SAVED.encode()):
                    try:
                        _, remote_path = reply.decode().split('|', 1)
                        download_and_show_screenshot(sock, remote_path)

                    except Exception as e:
                        print(f"Error processing screenshot reply or path: {e}")

            elif choice == '9':  # dir
                reply = recv_by_size(sock)
                handle_reply(reply)
                get_dir(sock)
            elif choice == '10':  # video
                reply = recv_by_size(sock)
                handle_reply(reply)
                # ניקוי באפר לפני תחילת וידאו
                clear_socket_buffer(sock)
                start_video_chat(sock)
                # ניקוי באפר אחרי סיום וידאו
                clear_socket_buffer(sock)
            else:
                reply = recv_by_size(sock)
                handle_reply(reply)

            if choice == '4':  # exit
                connected = False

        except Exception as e:
            print(f"Error: {e}")
            break

    sock.close()
    print("Disconnected")


if __name__ == '__main__':
    ip_arg = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IP
    main(ip_arg)