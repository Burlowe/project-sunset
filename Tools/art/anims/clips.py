"""All A_<Name> clips of Santa Vela. usage: $PY Tools/art/anims/clips.py <Name>... | all      writes SourceArt/Animations/clips/A_<Name>.anim.gz and a contact sheet in SourceArt/Animations/_preview."""
import time
from gait import *
REG = {}


def clip(**sheet):
    def deco(f): REG[f.__name__] = (f, sheet); return f
    return deco


from clips_loco import *
from clips_stand import *
from clips_sit import *
from clips_act import *

if __name__ == "__main__":
    names = sys.argv[1:]; names = list(REG) if names == ["all"] else names
    for n in names:
        f, sh = REG[n]; t = time.time(); c = f(); c.solve() if not getattr(c, "done", False) else None; c.check(); c.save(); c.sheet(**sh); print(f"   ({time.time() - t:.1f} s)")
