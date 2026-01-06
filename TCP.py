__author__ = 'peleg etzioni'

from constants import *

def recv_by_size(sock):
    size_header = b''
    data_len = 0
    while len(size_header) < SIZE_HEADER_SIZE:
        _s = sock.recv(SIZE_HEADER_SIZE - len(size_header))
        if _s == b'':
            size_header = b''
            break
        size_header += _s

    data  = b''
    if size_header != b'':
        data_len = int(size_header[:SIZE_HEADER_SIZE - 1])
        while len(data) < data_len:
            _d = sock.recv(data_len - len(data))
            if _d == b'':
                data = b''
                break
            data += _d

    if TCP_DEBUG and size_header != b'':
        print ("\nRecv(%s)>>>" % (size_header,), end='')
        print ("%s" % (data[:min(len(data),LEN_TO_PRINT)],))

    if data_len != len(data):
        data = b''

    return data

def send_with_size(sock, bdata):
    if type(bdata) == str:
        bdata = bdata.encode()

    len_data = len(bdata)
    header_data = str(len_data).zfill(SIZE_HEADER_SIZE - 1) + "|"
    bytea = bytearray(header_data, encoding='utf8') + bdata
    sock.send(bytea)

    if TCP_DEBUG and len_data > 0:
        print ("\nSent(%s)>>>" % (len_data,), end='')
        print ("%s" % (bytea[:min(len(bytea),LEN_TO_PRINT)],))
