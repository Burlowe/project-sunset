"""The shape of the beach and the sea floor of Santa Vela, metres (x north, y east). Same functions as water.hlsl and SunsetOcean.cpp.
The world builder may use it: ground(x, y) is the sand height that the breakers and the water that runs up the beach are made for."""
import math
SEA = -0.6                                                       # sea level

def smooth(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def distance(x, y):
    """Distance to the waterline: positive over water, negative on land."""
    u = x + 4.1; c = math.cos(math.pi * max(-400, min(400, u)) / 540)
    a = max(-268 + 5 * math.sin(u / 47) + 3 * math.sin(u / 19) - 17 * c - y, y - (279 - 6.2 * c)); n = abs(x) - 352 - 6 * math.sin(y / 41)
    return math.hypot(a, n) if a > 0 and n > 0 else max(a, n)

def ground(x, y):
    """Height of sand and sea floor. Land is 0 from about 17 m behind the waterline; the slope at the waterline is 4 %."""
    s = distance(x, y)
    if y > 262 and abs(x) < 345: return SEA - 3.2 - 2.5 * smooth(20, 200, s)          # the bay behind the marina wall is dredged
    if s <= 0: q = min(1, -s / 24); return SEA - SEA * (1 - (1 - q) ** 1.6) + .03 * math.sin(x / 9 + .6 * math.sin(y / 5)) * smooth(0, 5, -s) * smooth(44, 26, -s)
    return SEA - (.04 * s + .00011 * s * s if s < 380 else 31.1) - .16 * smooth(8, 20, s) + .16 * smooth(24, 40, s) - .05 * math.sin(s / 2.6) * smooth(3, 10, s) * smooth(60, 30, s)
