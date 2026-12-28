"""Windows user-scoped DPAPI protection with account-specific entropy."""
import ctypes as ct
import os


class Blob(ct.Structure):
    _fields_ = [('size',ct.c_uint32),('data',ct.c_void_p)]


def _transform(email, value, decrypt):
    if os.name != 'nt':
        raise RuntimeError('Encrypted key storage requires Windows.')
    source = ct.create_string_buffer(value)
    binding = ct.create_string_buffer(('Chhal/Groq/v1/'+email).encode())
    data = Blob(len(value),ct.addressof(source))
    entropy = Blob(len(binding)-1,ct.addressof(binding))
    result = Blob()
    crypt = ct.WinDLL('crypt32')
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    try:
        # CRYPTPROTECT_UI_FORBIDDEN, current Windows user only.
        if not operation(ct.byref(data),None,ct.byref(entropy),None,None,1,ct.byref(result)):
            raise RuntimeError('Windows key storage unavailable. Re-enter your key in Account settings.')
        return ct.string_at(result.data,result.size)
    finally:
        ct.memset(source,0,len(source))
        if result.data:
            ct.memset(result.data,0,result.size)
            ct.WinDLL('kernel32').LocalFree(ct.c_void_p(result.data))


def protect(email, key):
    return _transform(email,key.encode('ascii'),False)


def unlock(email, ciphertext):
    return _transform(email,ciphertext,True).decode('ascii')
