"""Which process holds a file (Windows Restart Manager, read only)."""
import ctypes, sys, glob, os
from ctypes import wintypes as W
R = ctypes.WinDLL("rstrtmgr")
class U(ctypes.Structure): _fields_ = [("pid", W.DWORD), ("t", W.FILETIME)]
class P(ctypes.Structure): _fields_ = [("p", U), ("app", W.WCHAR * 256), ("svc", W.WCHAR * 64), ("type", W.DWORD), ("st", W.DWORD), ("ts", W.DWORD), ("r", W.BOOL)]
def who(f):
    h = W.DWORD(); k = ctypes.create_unicode_buffer(33); R.RmStartSession(ctypes.byref(h), 0, k)
    try:
        a = (W.LPCWSTR * 1)(f); R.RmRegisterResources(h, 1, a, 0, None, 0, None); n, m, w = W.UINT(), W.UINT(16), W.DWORD(); b = (P * 16)(); R.RmGetList(h, ctypes.byref(n), ctypes.byref(m), b, ctypes.byref(w)); return [b[i].p.pid for i in range(m.value)]
    finally: R.RmEndSession(h)
for g in sys.argv[1:]:
    c = {}
    for f in sorted(glob.glob(g.replace("\\", "/"))): c.setdefault(tuple(who(f.replace("/", "\\"))), []).append(os.path.basename(f))
    for k, v in c.items(): print(g.split("/Content/")[-1], "held by", k or "nobody", len(v), v[:4])
