import ctypes as c
from ctypes import wintypes as w
import struct

def copy_file(path, hwnd):
    u=c.WinDLL('user32',use_last_error=True); k=c.WinDLL('kernel32',use_last_error=True)
    k.GlobalAlloc.argtypes=[w.UINT,c.c_size_t]; k.GlobalAlloc.restype=w.HGLOBAL
    k.GlobalLock.argtypes=[w.HGLOBAL]; k.GlobalLock.restype=c.c_void_p
    k.GlobalUnlock.argtypes=[w.HGLOBAL]; k.GlobalFree.argtypes=[w.HGLOBAL]; k.GlobalFree.restype=w.HGLOBAL
    u.OpenClipboard.argtypes=[w.HWND]; u.SetClipboardData.argtypes=[w.UINT,w.HANDLE]; u.SetClipboardData.restype=w.HANDLE
    data=struct.pack('<IiiII',20,0,0,0,1)+(str(path.resolve())+'\0\0').encode('utf-16-le')
    h=k.GlobalAlloc(0x42,len(data))
    if not h: raise OSError('Не удалось выделить память')
    try:
        ptr=k.GlobalLock(h)
        if not ptr: raise OSError('Не удалось открыть память')
        c.memmove(ptr,data,len(data)); k.GlobalUnlock(h)
        if not u.OpenClipboard(hwnd): raise OSError('Буфер обмена занят. Повторите попытку.')
        try:
            if not u.EmptyClipboard() or not u.SetClipboardData(15,h): raise OSError('Не удалось скопировать файл')
            h=None
        finally: u.CloseClipboard()
    finally:
        if h: k.GlobalFree(h)
