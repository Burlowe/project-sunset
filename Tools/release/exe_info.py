"""Windows file properties of an EXE: company, product, copyright.  python Tools/release/exe_info.py <exe> [...]            shows them
From other scripts: write(exe, dict(CompanyName=...)) puts a new version block in (no tools needed, UpdateResource of Windows)."""
import ctypes, struct, sys
from ctypes import wintypes as W
K = ctypes.WinDLL("kernel32", use_last_error=True); V = ctypes.WinDLL("version", use_last_error=True); RT_VERSION, LANG = 16, 0x409
K.BeginUpdateResourceW.restype = W.HANDLE; K.BeginUpdateResourceW.argtypes = [W.LPCWSTR, W.BOOL]; K.UpdateResourceW.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, W.WORD, ctypes.c_void_p, W.DWORD]; K.EndUpdateResourceW.argtypes = [W.HANDLE, W.BOOL]
K.LoadLibraryExW.restype = W.HMODULE; K.LoadLibraryExW.argtypes = [W.LPCWSTR, W.HANDLE, W.DWORD]; K.FreeLibrary.argtypes = [W.HMODULE]; ENUM = ctypes.WINFUNCTYPE(W.BOOL, W.HMODULE, ctypes.c_void_p, ctypes.c_void_p, W.WORD, ctypes.c_void_p)
K.EnumResourceLanguagesW.argtypes = [W.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ENUM, ctypes.c_void_p]; NAMES = ("CompanyName", "ProductName", "FileDescription", "LegalCopyright", "FileVersion", "ProductVersion", "OriginalFilename", "InternalName")


def read(exe):
    n = V.GetFileVersionInfoSizeW(exe, None); b = ctypes.create_string_buffer(n or 1)
    if not n or not V.GetFileVersionInfoW(exe, 0, n, b): return {}
    p, l = ctypes.c_void_p(), W.UINT(); out = {}
    if not V.VerQueryValueW(b, "\\VarFileInfo\\Translation", ctypes.byref(p), ctypes.byref(l)) or l.value < 4: return {}
    a, c = struct.unpack("<HH", ctypes.string_at(p, 4))
    for k in NAMES:
        if V.VerQueryValueW(b, f"\\StringFileInfo\\{a:04x}{c:04x}\\{k}", ctypes.byref(p), ctypes.byref(l)) and l.value: out[k] = ctypes.wstring_at(p, l.value).rstrip("\0")
    return out


def _node(key, value=b"", kids=(), text=False):
    pad = lambda b: b + b"\0" * (-len(b) % 4); b = pad(b"\0" * 6 + (key + "\0").encode("utf-16-le")) + value
    for k in kids: b = pad(b) + k
    return struct.pack("<HHH", len(b), len(value) // (2 if text else 1), int(text)) + b[6:]


def write(exe, info, version=(0, 1, 0, 0)):
    ms, ls = version[0] << 16 | version[1], version[2] << 16 | version[3]; fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, ms, ls, ms, ls, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    table = _node("040904b0", kids=[_node(k, (v + "\0").encode("utf-16-le"), text=True) for k, v in info.items()], text=True)
    data = _node("VS_VERSION_INFO", fixed, [_node("StringFileInfo", kids=[table], text=True), _node("VarFileInfo", kids=[_node("Translation", struct.pack("<HH", LANG, 0x4B0))], text=True)])
    langs = []; h = K.LoadLibraryExW(exe, None, 2)                                                # as data only, nothing of it runs
    if h: K.EnumResourceLanguagesW(h, RT_VERSION, 1, ENUM(lambda m, t, n, l, x: langs.append(l) or True), None); K.FreeLibrary(h)
    u = K.BeginUpdateResourceW(exe, False); ok = bool(u)
    for l in langs: ok = ok and K.UpdateResourceW(u, RT_VERSION, 1, l, None, 0)
    ok = ok and K.UpdateResourceW(u, RT_VERSION, 1, LANG, data, len(data)); ok = ok and K.EndUpdateResourceW(u, False)
    if not ok: raise OSError(ctypes.get_last_error(), "version block not written", exe)
    if any(read(exe).get(k) != v for k, v in info.items()): raise OSError("version block does not read back: " + exe)


if __name__ == "__main__":
    for e in sys.argv[1:]: print(e); [print(f"   {k}: {v}") for k, v in read(e).items()]
