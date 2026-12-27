"""Colours of the cars: first the default, then what traffic and the paint shop may use (sRGB hex; written as linear RGB into vehicle_parts/<id>.json)."""
DEFAULT = dict(meridian="7a1420", strix="e8641a", ridgeback="4d6b57", police="0d1424", taxi="f7ba14", pico="56b3ae", hauler="e9e7e0", drover="2c4a6e")
MORE = dict(meridian=["e4e2dc", "1a1c20", "8f959b", "24384f", "5a6b63", "b8a68a", "3b1f2b"], strix=["f2c21a", "c9121f", "0f1113", "eceae4", "1e6fd0", "3fae6a", "6a2fa0"], ridgeback=["c9b68c", "2a2c2f", "d8d6cf", "8a3b22", "3f5f80", "d99a2b"], police=[], taxi=[], pico=["f0d264", "ee8f9f", "e9e4d6", "d9503c", "8fb7dc", "a8cf9a"], hauler=["c9ccce", "2f5c8f", "1f2226", "b5472f", "e0b23a"], drover=["8c1f1f", "e6e4de", "26282b", "6b7075", "7a5a3a", "3f5a43"])
SECOND = dict(pico="f3efe4")


def lin(h): return [round(x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4, 4) for x in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]


def rows(id): r = dict(paint=lin(DEFAULT[id]), colors=[lin(c) for c in [DEFAULT[id]] + MORE[id]]); id in SECOND and r.update(paint2=lin(SECOND[id])); return r


if __name__ == "__main__":
    import json, os
    D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Content", "Data", "vehicle_parts")
    for i in DEFAULT: p = os.path.join(D, i + ".json"); j = json.load(open(p, encoding="utf-8")); j.update(rows(i)); json.dump(j, open(p, "w", encoding="utf-8"), indent=1)
