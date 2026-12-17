"""Remembers the Canvas token, only if you tick the box. Windows locks it to
your Windows account, so the file is useless to anyone else or on another
computer."""

from __future__ import annotations

import ctypes
import json
from ctypes import wintypes
from pathlib import Path


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _windows(function: str, data: bytes) -> bytes:
    """CryptProtectData or CryptUnprotectData: Windows's own locking."""
    buffer, out = ctypes.create_string_buffer(data, len(data)), _Blob()
    source = _Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))
    if not getattr(ctypes.windll.crypt32, function)(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(out)):
        raise OSError("Windows couldn't lock or unlock the saved token.")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))


def save(path: Path, address: str, token: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_windows("CryptProtectData", json.dumps([address, token]).encode("utf-8")))


def load(path: Path) -> tuple[str, str] | None:
    try:
        address, token = json.loads(_windows("CryptUnprotectData", path.read_bytes()))
        return address, token
    except (OSError, ValueError):
        return None


def forget(path: Path) -> None:
    path.unlink(missing_ok=True)
