"""Moves the finished assets of the staging project (SourceArt/Characters/_mh_test) into the game, one character at a time, as soon as no running game has its files open.   swap.py [limit seconds]"""
import json, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).replace("\\", "/"); A, B = ROOT + "/SourceArt/Characters/_mh_test/Content/Sunset/Characters/", ROOT + "/Content/Sunset/Characters/"; T0 = time.time(); LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 540


def todo(g):
    f = [n for n in os.listdir(A + g) if n.endswith(".uasset")]; return [n for n in f if not os.path.exists(B + g + "/" + n) or os.path.getsize(B + g + "/" + n) != os.path.getsize(A + g + "/" + n) or os.path.getmtime(B + g + "/" + n) < os.path.getmtime(A + g + "/" + n) - 1]


def free(p):
    if not os.path.exists(p): return True
    try: open(p, "r+b").close(); return True
    except OSError: return False


def swap(g):
    L = todo(g); os.makedirs(B + g, exist_ok=True)
    if not all(free(B + g + "/" + n) for n in L): return False
    for n in L: shutil.copy2(A + g + "/" + n, B + g + "/" + n + ".new")
    ok = True
    for n in L:
        try: os.replace(B + g + "/" + n + ".new", B + g + "/" + n)
        except OSError: ok = False; os.remove(B + g + "/" + n + ".new")
    return ok


left = sorted((g for g in os.listdir(A) if os.path.isdir(A + g) and g != "Materials"), key=lambda g: g != "Shared"); n = len(left)          # Materials: first version, replaced by Shared
while left:
    left = [g for g in left if todo(g) and not swap(g)]
    if not left or time.time() - T0 > LIMIT: break
    time.sleep(3)
P = json.load(open(ROOT + "/SourceArt/Characters/_raw/people_staged.json", encoding="utf-8")); P = {i: v for i, v in P.items() if os.path.exists(B + f"{i}/SKM_{i}.uasset")}
json.dump(P, open(ROOT + "/Content/Data/people.json", "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
print(f"in place {n - len(left)} of {n}, people.json {len(P)}, still in use: {left}")
