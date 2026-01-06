# TCP
SIZE_HEADER_FORMAT = "00000000|"  # n digits for data size + one delimiter
SIZE_HEADER_SIZE = len(SIZE_HEADER_FORMAT)
TCP_DEBUG = True
LEN_TO_PRINT = 100

# server defaults
DEFAULT_IP = '127.0.0.1'
DEFAULT_PORT = 1233
VIDEO_PORT = 1234
MAX_CLIENTS = 20
# file transfer size
FILE_CHUNK_SIZE = 16 * 1024  # 16KB

# error codes
ERR_GENERAL = 'ERRR|001|General error'
ERR_CODE_NOT_SUPPORTED = 'ERRR|002|code not supported'
ERR_PICTURE = 'ERRR|003|picture error'
ERR_DOWNLOAD = 'ERRR|004|download error'
ERR_DELETE = 'ERRR|005|del error'
ERR_SUBPROCESS = 'ERRR|006|subprocess error'
ERR_DIR = 'ERRR|007|dir error'
ERR_COPY = 'ERRR|008|copy error'
# reply codes
REPLY_TIME = 'TIMR'
REPLY_RANDOM = 'RNDR'
REPLY_NAME = 'WHOR'
REPLY_EXIT = 'EXTR'
REPLY_FILE_START = 'FILD'
REPLY_FILE_REMOVED = 'FILR'
REPLY_PICTURE_SAVED = 'PICS'
REPLY_SUBPROCESS_STARTED = 'AEXE'
REPLY_DIR_END = 'ADIR'
FILE_COPIED = 'FILS'
# client menu options
MENU_OPTIONS = {
    '1': 'TIME',
    '2': 'RAND',
    '3': 'WHOU',
    '4': 'EXIT',
    '5': 'TPIC',
    '6': 'DFIL',
    '7': 'RFIL',
    '8': 'EXE_',
    '9': 'DIRR',
    '10':'VIDR',
    '11': 'COPY'
}

# DIR - size of packet
DIR_BATCH_SIZE = 50