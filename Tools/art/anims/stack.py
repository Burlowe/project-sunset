"""stacks contact sheets: stack.py out A B C ..."""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import sys, cv2, numpy as np
D = SUNSET_ROOT + "/SourceArt/Animations/_preview/"
I = [cv2.imread(D + f"A_{n}.png") for n in sys.argv[2:]]; w = max(i.shape[1] for i in I); cv2.imwrite(D + sys.argv[1] + ".png", np.vstack([cv2.copyMakeBorder(i, 0, 4, 0, w - i.shape[1], cv2.BORDER_CONSTANT) for i in I]))
