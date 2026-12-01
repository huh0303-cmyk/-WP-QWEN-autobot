"""Windows current-user DPAPI vault. No plaintext credential fallback."""
from __future__ import annotations
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import threading


class Blob(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]


def transform(data: bytes, decrypt=False) -> bytes:
    if os.name != 'nt':
        raise RuntimeError('이 발행기의 접속정보 저장은 Windows에서만 지원합니다.')
    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    source_buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_ubyte)))
    output = Blob()
    if decrypt:
        method = crypt.CryptUnprotectData
        method.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                           ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        args = (ctypes.byref(source), None, None, None, None, 1, ctypes.byref(output))
    else:
        method = crypt.CryptProtectData
        method.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p,
                           ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        args = (ctypes.byref(source), 'London Web Publisher', None, None, None, 1, ctypes.byref(output))
    method.restype = wintypes.BOOL
    if not method(*args):
        raise OSError('Windows 암호화 저장소를 열 수 없습니다. 설치한 Windows 계정으로 실행하세요.')
    try:
        return ctypes.string_at(output.data, output.size)
    finally:
        kernel.LocalFree(ctypes.cast(output.data, ctypes.c_void_p))


class Vault:
    def __init__(self, folder: Path):
        self.path = folder / 'connections.dpapi'
        self.lock = threading.RLock()

    def read(self):
        with self.lock:
            if not self.path.exists():
                return {'sites': [], 'defaults': {}}
            return json.loads(transform(self.path.read_bytes(), decrypt=True))

    def write(self, data):
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix('.tmp')
            temp.write_bytes(transform(json.dumps(data, ensure_ascii=False).encode('utf-8')))
            temp.replace(self.path)

    def update(self, fn):
        with self.lock:
            data = self.read()
            result = fn(data)
            self.write(data)
            return result
