"""Generic credentials native to the current Windows user. No disk fallback."""
import ctypes as c
from ctypes import wintypes as w

class Credential(c.Structure):
    _fields_ = [
        ('flags',w.DWORD),('kind',w.DWORD),('target',w.LPWSTR),('comment',w.LPWSTR),
        ('written',w.FILETIME),('size',w.DWORD),('blob',c.c_void_p),('persist',w.DWORD),
        ('count',w.DWORD),('attributes',c.c_void_p),('alias',w.LPWSTR),('username',w.LPWSTR)]

api=c.WinDLL('advapi32',use_last_error=True)
pointer=c.POINTER(Credential)
api.CredWriteW.argtypes=[pointer,w.DWORD]
api.CredReadW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.POINTER(pointer)]
api.CredDeleteW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD]
api.CredFree.argtypes=[c.c_void_p]
api.CredFree.restype=None

def key(login):
    return 'RepoSync/GitHub/'+login.lower()

def save(login,token,*,target=None):
    buf=c.create_string_buffer(token.encode('ascii'))
    try:
        cred=Credential(kind=1,target=target or key(login),username=login,size=len(buf)-1,
                        blob=c.addressof(buf),persist=2)
        if not api.CredWriteW(c.byref(cred),0):
            raise RuntimeError('Windows Credential Manager could not save access. Retry in your Windows session.')
    finally:
        c.memset(buf,0,len(buf))

def read(login,*,target=None):
    item=pointer()
    if not api.CredReadW(target or key(login),1,0,c.byref(item)):
        if target and c.get_last_error()==1168:
            return None
        raise RuntimeError('Credential unavailable. Select Connect GitHub again.')
    try:
        return c.string_at(item.contents.blob,item.contents.size).decode('ascii')
    finally:
        api.CredFree(item)

def delete(login):
    if not api.CredDeleteW(key(login),1,0) and c.get_last_error()!=1168:
        raise RuntimeError('Windows could not remove the credential. Please retry.')
