"""gallery of finished clips: gal.py <out> Name ...   (first angle, small)"""
import os as _os
SUNSET_ROOT = (_os.environ.get("SUNSET_ROOT") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))).replace("\\", "/")
import sys, cv2, numpy as np
D = SUNSET_ROOT + "/SourceArt/Animations/kimodo/_raw/cmp/"; R = []
for n in sys.argv[2:]:
    i = cv2.imread(D + n + ".png"); k = i[-430:-215] if len(i) > 215 else i; R.append(cv2.resize(k, None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA))
cv2.imwrite(D + sys.argv[1] + ".png", np.vstack(R))
