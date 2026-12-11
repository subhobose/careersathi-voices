"""Cartoon drawing kit for the pilot Shorts: anti-aliased shapes with thick outlines, two
rigged characters (a job seeker and a shady "HR" scammer) with poses and expressions,
cartoon rooms and props. Used by make_cartoon.py.

Everything is drawn at 2x and scaled down, so edges are smooth.
"""
import math
from PIL import Image, ImageDraw

import make_tips as mt
from make_tips import W, H, font, HEAVY, REG, ease, ease_back

SS = 2
OUT = (34, 24, 52)          # outline ink
OW = 8                      # outline width at 1x
WHITE = (255, 255, 255)
PAPER = (255, 252, 244)
YEL = (255, 206, 46)
RED = (234, 56, 70)
GRN = (46, 190, 110)
CUR = "₹"                    # money sign on eyes and bag; make_cartoon sets it from the spec
MOUTH = (120, 30, 46)
TONGUE = (246, 112, 128)


def clamp01(x):
    return max(0.0, min(1.0, x))


def lerp(a, b, q):
    return a + (b - a) * q


def mix(c1, c2, q):
    return tuple(int(round(a + (b - a) * q)) for a, b in zip(c1, c2))


class Pen:
    """Draws in local coordinates (origin shifted by ox, oy) on a 2x canvas."""

    def __init__(self, w, h, ox=0, oy=0, ss=SS):
        self.w, self.h, self.ox, self.oy, self.s = int(w), int(h), ox, oy, ss
        self.im = Image.new("RGBA", (int(w * ss), int(h * ss)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def P(self, x, y):
        return ((x + self.ox) * self.s, (y + self.oy) * self.s)

    def B(self, x0, y0, x1, y1):
        a, b = self.P(x0, y0), self.P(x1, y1)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]

    def ell(self, cx, cy, rx, ry, fill, ow=OW, out=OUT):
        if ow:
            self.d.ellipse(self.B(cx - rx - ow / 2, cy - ry - ow / 2, cx + rx + ow / 2, cy + ry + ow / 2), fill=out)
        self.d.ellipse(self.B(cx - rx + ow / 2, cy - ry + ow / 2, cx + rx - ow / 2, cy + ry - ow / 2), fill=fill)

    def rr(self, x0, y0, x1, y1, r, fill, ow=OW, out=OUT):
        if ow:
            self.d.rounded_rectangle(self.B(x0 - ow / 2, y0 - ow / 2, x1 + ow / 2, y1 + ow / 2),
                                     radius=(r + ow / 2) * self.s, fill=out)
        self.d.rounded_rectangle(self.B(x0 + ow / 2, y0 + ow / 2, x1 - ow / 2, y1 - ow / 2),
                                 radius=max(1, r - ow / 2) * self.s, fill=fill)

    def poly(self, pts, fill, ow=OW, out=OUT):
        P = [self.P(x, y) for x, y in pts]
        if ow:
            self.d.polygon(P, fill=out)
            self.line(pts + [pts[0]], out, ow)
        self.d.polygon(P, fill=fill)
        if ow:
            self.line(pts + [pts[0]], out, ow * 0.55)

    def line(self, pts, col, w, cap=True):
        P = [self.P(x, y) for x, y in pts]
        self.d.line(P, fill=col, width=max(1, int(w * self.s)), joint="curve")
        if cap:
            r = w * self.s / 2
            for x, y in (P[0], P[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def limb(self, pts, fill, w, ow=OW, out=OUT):
        if ow:
            self.line(pts, out, w + ow)
        self.line(pts, fill, w)

    def arc(self, cx, cy, rx, ry, a0, a1, col, w):
        self.d.arc(self.B(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=col, width=max(1, int(w * self.s)))

    def text(self, x, y, s, size, fill, face=HEAVY, anchor="mm", stroke=0, sfill=OUT):
        self.d.text(self.P(x, y), s, font=font(face, size * self.s), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * self.s), stroke_fill=sfill)

    def tlen(self, s, size, face=HEAVY):
        return self.d.textlength(s, font=font(face, size * self.s)) / self.s

    def get(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def star_pts(cx, cy, r, n=5, inner=0.48, rot=-90, sx=1.0, sy=1.0, jitter=None):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        rr = r * (1 if i % 2 == 0 else inner)
        if jitter:
            rr *= jitter[i % len(jitter)]
        pts.append((cx + rr * math.cos(a) * sx, cy + rr * math.sin(a) * sy))
    return pts


# ------------------------------------------------------------------ characters
POSES = {  # hand targets relative to the head centre: (screen-left hand, screen-right hand)
    "down": ((-175, 470), (175, 470)),
    "hold": ((-48, 300), (48, 300)),
    "cheeks": ((-112, 62), (112, 62)),
    "think": ((-175, 470), (36, 150)),
    "point": ((-175, 470), (300, -90)),     # right hand points up-right
    "pointl": ((-300, -90), (175, 470)),    # left hand points up-left
    "thumbs": ((-175, 470), (215, 215)),
    "wave": ((-175, 470), (255, -50)),
    "cheer": ((-245, -150), (245, -150)),
    "shrug": ((-255, 245), (255, 245)),
    "hold_up": ((-175, 470), (215, -120)),
    "facepalm": ((-175, 470), (20, -20)),
}
GESTURE = {"thumbs": ("fist", "thumb"), "point": ("fist", "point"), "pointl": ("point", "fist"),
           "wave": ("fist", "open"), "cheer": ("open", "open"), "shrug": ("open", "open"),
           "cheeks": ("open", "open"), "facepalm": ("fist", "open")}
NUM = ("x", "y", "sweat", "blush", "bag", "slip", "brow", "browy", "lookx", "looky", "tilt", "lean")
DISC = ("eyes", "mouth")


def ik(sx, sy, tx, ty, a, b, outward):
    dx, dy = tx - sx, ty - sy
    d0 = math.hypot(dx, dy) or 1e-3
    d = max(30.0, min(d0, a + b - 2))
    base = math.atan2(dy, dx)
    k = math.acos(max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d))))
    best = None
    for sgn in (1, -1):
        ang = base + sgn * k
        ex, ey = sx + a * math.cos(ang), sy + a * math.sin(ang)
        score = ex * outward + 0.25 * ey
        if best is None or score > best[0]:
            best = (score, ex, ey)
    hx, hy = sx + dx / d0 * d, sy + dy / d0 * d
    return (best[1], best[2]), (hx, hy)


def pose_state(keys, t, init):
    """Interpolate a character's state at time t from timed keys."""
    cur = {"x": 540, "y": 1330, "sweat": 0, "blush": 0, "bag": 0, "slip": 0, "brow": 0, "browy": 0,
           "lookx": 0, "looky": 0, "tilt": 0, "lean": 0, "eyes": "normal", "mouth": "smile", "pose": "down"}
    cur.update(init)
    cur["lh"], cur["rh"] = POSES[cur["pose"]]
    hop, sq_t = None, None
    for k in keys:
        tk = k["t"]
        if t < tk:
            break
        q = (t - tk) / k.get("dur", 0.28)
        e = ease_back(q, 1.5) if k.get("ease") == "back" else ease(q)
        prev = dict(cur)
        for f in NUM:
            if f in k:
                cur[f] = lerp(prev[f], k[f], e)
        if "pose" in k:
            lh, rh = POSES[k["pose"]]
            eb = ease_back(q, 1.2)
            cur["lh"] = (lerp(prev["lh"][0], lh[0], eb), lerp(prev["lh"][1], lh[1], eb))
            cur["rh"] = (lerp(prev["rh"][0], rh[0], eb), lerp(prev["rh"][1], rh[1], eb))
            if q > 0.25:
                cur["pose"] = k["pose"]
        for f in DISC:
            if f in k and t >= tk + 0.03:
                cur[f] = k[f]
        if k.get("hop"):
            hop = tk
        sq_t = tk
    cur["hop"] = 0.0
    if hop is not None and t - hop < 0.42:
        q = (t - hop) / 0.42
        cur["hop"] = math.sin(math.pi * q)
    cur["sq"] = 1.0
    if sq_t is not None and t - sq_t < 0.45:
        q = (t - sq_t) / 0.45
        cur["sq"] = 1 + 0.07 * math.sin(q * math.pi * 3) * (1 - q)
    if cur["pose"] == "wave":
        cur["rh"] = (cur["rh"][0] + 34 * math.sin(t * 2 * math.pi * 2.6), cur["rh"][1])
    if cur["pose"] in ("point", "pointl"):
        j = 10 * abs(math.sin(t * 2 * math.pi * 1.8))
        if cur["pose"] == "point":
            cur["rh"] = (cur["rh"][0] + j, cur["rh"][1] - j * 0.4)
        else:
            cur["lh"] = (cur["lh"][0] - j, cur["lh"][1] - j * 0.4)
    return cur


class Character:
    """kind: 'seeker' (brown skin, spiky hair, blue hoodie), 'scammer' (purple hood, sunglasses) or
    'exec' (a generic executive: grey hair, glasses, dark suit and tie; no likeness of anyone)."""
    SW, SH, AX, AY = 640, 1000, 320, 210     # sprite size; head centre sits at (AX, AY)

    def __init__(self, kind, phase=0.0):
        self.kind, self.phase = kind, phase
        if kind == "seeker":
            self.skin, self.skin_d = (198, 134, 92), (168, 106, 72)
            self.cloth, self.cloth_d = (72, 142, 238), (50, 110, 204)
        elif kind == "exec":
            self.skin, self.skin_d = (230, 190, 152), (204, 160, 124)
            self.cloth, self.cloth_d = (52, 60, 84), (36, 42, 62)
        else:
            self.skin, self.skin_d = (214, 160, 118), (184, 128, 92)
            self.cloth, self.cloth_d = (128, 76, 186), (98, 54, 150)

    # --- parts
    def eye(self, p, x, y, kind, lx, ly, side, blink):
        if blink and kind in ("normal", "wide", "shocked", "rupee"):
            p.arc(x, y - 6, 24, 16, 20, 160, OUT, 8)
            return
        if kind in ("normal", "wide", "shocked", "flat"):
            rx, ry, pr = {"normal": (27, 34, 14), "wide": (33, 42, 13), "shocked": (36, 46, 7), "flat": (27, 32, 13)}[kind]
            p.ell(x, y, rx, ry, WHITE, ow=6)
            px, py = x + lx * (rx - pr - 6), y + ly * (ry - pr - 8)
            if kind == "flat":
                py = y + 8
            p.ell(px, py, pr, pr * 1.12, (22, 16, 30), ow=0)
            p.ell(px - pr * 0.35, py - pr * 0.45, pr * 0.34, pr * 0.34, WHITE, ow=0)
            if kind == "flat":
                p.d.chord(p.B(x - rx - 3, y - ry - 3, x + rx + 3, y + ry + 3), 180, 360, fill=self.skin)
                p.line([(x - rx - 2, y), (x + rx + 2, y)], OUT, 7)
        elif kind == "rupee":
            p.ell(x, y, 31, 38, WHITE, ow=6)
            p.text(x, y + 3, CUR, 58, (22, 150, 78))
        elif kind == "star":
            p.poly(star_pts(x, y, 40, inner=0.5), YEL, ow=6)
            p.ell(x - 9, y - 10, 6, 6, WHITE, ow=0)
        elif kind == "happy":
            p.arc(x, y + 10, 24, 22, 200, 340, OUT, 9)
        elif kind == "squint":
            s = -side
            p.line([(x - 20 * s, y - 16), (x + 16 * s, y), (x - 20 * s, y + 16)], OUT, 9)
        elif kind == "closed":
            p.arc(x, y - 6, 24, 16, 20, 160, OUT, 8)

    def mouth(self, p, kind, x, y, t):
        if kind == "smile":
            p.arc(x, y - 18, 44, 34, 25, 155, OUT, 9)
        elif kind == "grin":
            p.d.chord(p.B(x - 52, y - 30, x + 52, y + 42), 0, 180, fill=OUT)
            p.d.chord(p.B(x - 46, y - 24, x + 46, y + 36), 0, 180, fill=MOUTH)
            p.ell(x, y + 24, 22, 9, TONGUE, ow=0)
            p.d.rectangle(p.B(x - 40, y + 6, x + 40, y + 16), fill=WHITE)
            p.line([(x - 50, y + 6), (x + 50, y + 6)], OUT, 6)
        elif kind == "open_o":
            p.ell(x, y + 10, 25, 32, MOUTH, ow=7)
            p.ell(x, y + 26, 14, 8, TONGUE, ow=0)
        elif kind == "frown":
            p.arc(x, y + 26, 38, 24, 205, 335, OUT, 9)
        elif kind == "flat":
            p.line([(x - 30, y + 6), (x + 30, y + 6)], OUT, 9)
        elif kind == "wobble":
            pts = [(x - 36 + 12 * i, y + 6 + (7 if i % 2 else -7)) for i in range(7)]
            p.line(pts, OUT, 8)
        elif kind == "smirk":
            p.line([(x - 34, y + 10), (x + 4, y + 10), (x + 38, y - 6)], OUT, 9)
        elif kind == "sneer":
            p.d.chord(p.B(x - 40, y - 20, x + 46, y + 30), 0, 180, fill=OUT)
            p.d.chord(p.B(x - 35, y - 15, x + 41, y + 25), 0, 180, fill=WHITE)
            p.line([(x - 40, y + 5), (x + 46, y + 5)], OUT, 6)

    def hand(self, p, hx, hy, ex, ey, g):
        dx, dy = hx - ex, hy - ey
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        if g == "open":
            for a in (-50, -18, 14, 46):
                r = math.radians(a)
                fx = ux * math.cos(r) - uy * math.sin(r)
                fy = ux * math.sin(r) + uy * math.cos(r)
                p.limb([(hx, hy), (hx + fx * 46, hy + fy * 46)], self.skin, 20, ow=6)
        if g == "point":
            p.limb([(hx, hy), (hx + ux * 62, hy + uy * 62)], self.skin, 22, ow=6)
        p.ell(hx, hy, 33, 33, self.skin, ow=7)
        if g == "thumb":
            p.limb([(hx - 4, hy - 16), (hx - 4, hy - 64)], self.skin, 24, ow=6)
            p.ell(hx, hy, 30, 30, self.skin, ow=0)
            p.arc(hx + 6, hy + 2, 20, 16, 200, 340, self.skin_d, 5)

    def sweat(self, p, x, y, s, t):
        if s <= 0.05:
            return
        for k, (ox, oy, sc) in enumerate(((150, -60, 1.0), (-150, -20, 0.8))):
            if k == 1 and s < 0.55:
                continue
            fall = ((t * 0.9 + k * 0.5) % 1.0) * 40
            r = 16 * sc * min(1, s * 1.4)
            cx, cy = x + ox, y + oy + fall
            p.poly([(cx, cy - r * 2.3), (cx - r * 0.9, cy - r * 0.2), (cx + r * 0.9, cy - r * 0.2)], (130, 206, 255), ow=0)
            p.ell(cx, cy, r, r, (130, 206, 255), ow=5)
            p.ell(cx - r * 0.35, cy - r * 0.3, r * 0.25, r * 0.25, WHITE, ow=0)

    def bag(self, p, hx, hy, k):
        if k <= 0.02:
            return
        s = k
        cx, cy = hx, hy - 78 * s
        p.ell(cx, cy, 78 * s, 70 * s, (222, 176, 98))
        p.poly([(cx - 30 * s, cy - 62 * s), (cx + 30 * s, cy - 62 * s), (cx + 46 * s, cy - 100 * s),
                (cx - 46 * s, cy - 100 * s)], (222, 176, 98))
        p.line([(cx - 34 * s, cy - 62 * s), (cx + 34 * s, cy - 62 * s)], (150, 96, 40), 10 * s)
        p.text(cx, cy + 6 * s, CUR, 76 * s, (32, 140, 70), stroke=4 * s, sfill=(255, 246, 220))

    # --- whole body
    def render(self, st, t):
        p = Pen(self.SW, self.SH, self.AX, self.AY)
        lean = st["lean"]
        tx = lean * 0.35
        # torso
        p.rr(-150 + tx, 140, 150 + tx, 900, 120, self.cloth)
        if self.kind == "seeker":
            p.rr(-92 + tx, 470, 92 + tx, 590, 30, self.cloth_d, ow=6)
            if getattr(self, "lanyard", False):
                p.line([(-60 + tx, 160), (tx, 330), (60 + tx, 160)], (46, 170, 100), 12)
                p.rr(-46 + tx, 320, 46 + tx, 432, 10, WHITE, ow=6)
                p.rr(-34 + tx, 334, 34 + tx, 384, 6, (46, 170, 100), ow=0)
                p.line([(-28 + tx, 404), (28 + tx, 404)], (150, 150, 170), 6)
            p.ell(0 + tx, 150, 112, 44, self.cloth_d, ow=7)
            for sx in (-34, 34):
                p.limb([(sx + tx, 172), (sx * 1.1 + tx, 268)], (246, 246, 250), 9, ow=4)
                p.ell(sx * 1.1 + tx, 272, 9, 9, (246, 246, 250), ow=4)
        elif self.kind == "exec":
            # white shirt V, red tie, lapels
            p.poly([(-70 + tx, 150), (70 + tx, 150), (0 + tx, 420)], (246, 246, 250), ow=6)
            p.poly([(-18 + tx, 168), (18 + tx, 168), (26 + tx, 360), (0 + tx, 400), (-26 + tx, 360)], (196, 40, 56), ow=5)
            p.poly([(-24 + tx, 150), (24 + tx, 150), (14 + tx, 184), (-14 + tx, 184)], (170, 30, 46), ow=5)
            for sg in (-1, 1):
                p.poly([(sg * 72 + tx, 146), (sg * 108 + tx, 150), (sg * 40 + tx, 440), (sg * 8 + tx, 430)], self.cloth_d, ow=6)
        else:
            p.line([(0 + tx, 160), (0 + tx, 900)], self.cloth_d, 8)
            p.rr(-96 + tx, 500, 96 + tx, 610, 30, self.cloth_d, ow=6)
        # head
        hx, hy = lean, 0
        if self.kind in ("seeker", "exec"):
            for s in (-1, 1):
                p.ell(hx + s * 132, hy + 12, 26, 36, self.skin, ow=7)
                p.ell(hx + s * 134, hy + 12, 12, 18, self.skin_d, ow=0)
            p.ell(hx, hy, 136, 150, self.skin)
            if self.kind == "seeker":
                self.hair(p, hx, hy)
            else:
                self.exec_hair(p, hx, hy)
        else:
            p.ell(hx, hy - 8, 178, 182, self.cloth)
            p.ell(hx, hy + 16, 140, 146, self.cloth_d, ow=0)
            p.ell(hx, hy + 18, 120, 132, self.skin)
        self.face(p, st, hx, hy + (18 if self.kind == "scammer" else 0), t)
        # arms and hands, over the body
        g = GESTURE.get(st["pose"], ("fist", "fist"))
        for side, tgt, gest in ((-1, st["lh"], g[0]), (1, st["rh"], g[1])):
            sx, sy = side * 116 + tx, 214
            (ex, ey), (hx2, hy2) = ik(sx, sy, tgt[0] + lean * 0.5, tgt[1], 138, 128, side)
            p.limb([(sx, sy), (ex, ey), (hx2, hy2)], self.cloth, 60)
            ux, uy = hx2 - ex, hy2 - ey
            L = math.hypot(ux, uy) or 1
            cx, cy = hx2 - ux / L * 30, hy2 - uy / L * 30
            p.limb([(cx - uy / L * 26, cy + ux / L * 26), (cx + uy / L * 26, cy - ux / L * 26)], self.cloth_d, 14, ow=0)
            if self.kind == "scammer" and side == 1:
                self.bag(p, hx2, hy2, st["bag"])
            self.hand(p, hx2, hy2, ex, ey, gest)
        im = p.get()
        if abs(st["tilt"]) > 0.2:
            im = im.rotate(st["tilt"], resample=Image.BICUBIC, center=(self.AX, self.SH))
        return im

    def hair(self, p, hx, hy):
        pts = []
        for i in range(0, 13):
            a = math.radians(196 + i * (148 / 12))
            r = 160 if i % 2 == 0 else 196
            if i in (0, 12):
                r = 150
            pts.append((hx + r * math.cos(a), hy - 18 + r * math.sin(a) * 0.98))
        # fringe along the forehead
        fr = [(hx + 132, hy - 34), (hx + 96, hy - 70), (hx + 70, hy - 52), (hx + 30, hy - 84), (hx - 6, hy - 58),
              (hx - 46, hy - 90), (hx - 78, hy - 58), (hx - 112, hy - 74), (hx - 136, hy - 30)]
        p.poly(pts + fr, (34, 28, 42))
        p.arc(hx - 40, hy - 120, 46, 26, 200, 300, (78, 70, 96), 7)

    def exec_hair(self, p, hx, hy):
        """Short grey hair with a side part and grey temples."""
        grey, grey_d = (176, 178, 190), (140, 142, 158)
        pts = []
        for i in range(0, 25):
            a = math.radians(184 + i * (172 / 24))
            pts.append((hx + 150 * math.cos(a), hy - 6 + 164 * math.sin(a)))
        fr = [(hx + 146, hy - 30), (hx + 122, hy - 62), (hx + 60, hy - 92), (hx - 10, hy - 102),
              (hx - 40, hy - 86), (hx - 96, hy - 70), (hx - 132, hy - 40), (hx - 148, hy - 10)]
        p.poly(pts + fr, grey)
        p.line([(hx - 40, hy - 150), (hx - 34, hy - 96)], grey_d, 7)
        p.arc(hx + 40, hy - 120, 60, 30, 200, 320, (214, 216, 226), 7)
        for sg in (-1, 1):
            p.poly([(hx + sg * 128, hy - 50), (hx + sg * 142, hy - 40), (hx + sg * 136, hy + 4), (hx + sg * 124, hy - 6)],
                   grey, ow=5)

    def face(self, p, st, hx, hy, t):
        blink = 1.5 <= ((t + self.phase) % 3.4) < 1.61
        lx, ly = st["lookx"], st["looky"]
        b, by = st["brow"], st["browy"]
        if st["blush"] > 0.05:
            c = mix(self.skin, (246, 118, 136), 0.6 * st["blush"])
            for s in (-1, 1):
                p.ell(hx + s * 84, hy + 50, 30, 18, c, ow=0)
        p.ell(hx, hy + 38, 17, 12, self.skin_d, ow=0)
        if self.kind in ("seeker", "exec"):
            browc = (34, 28, 42) if self.kind == "seeker" else (110, 112, 128)
            for s in (-1, 1):
                self.eye(p, hx + s * 52, hy - 2, st["eyes"], lx, ly, s, blink)
                ix = hx + s * 26
                p.line([(hx + s * 84, hy - 56 + by), (ix, hy - 56 + by - b * 16)], browc, 13)
            if self.kind == "exec":
                for s in (-1, 1):   # glasses: thin round frames
                    p.d.rounded_rectangle(p.B(hx + s * 52 - 44, hy - 40, hx + s * 52 + 44, hy + 38), radius=30 * p.s,
                                          outline=OUT, width=int(7 * p.s))
                p.arc(hx, hy - 4, 12, 10, 200, 340, OUT, 7)
                for s in (-1, 1):
                    p.line([(hx + s * 96, hy - 10), (hx + s * 132, hy - 2)], OUT, 7)
            self.mouth(p, st["mouth"], hx, hy + 84, t)
        else:
            sl = st["slip"]
            if sl > 0.05:
                for s in (-1, 1):
                    self.eye(p, hx + s * 48, hy - 14, "shocked", 0, 0, s, False)
            gy = hy - 2 + 38 * sl
            for s in (-1, 1):
                p.rr(hx + s * 54 - 46, gy - 28, hx + s * 54 + 46, gy + 26, 22, (24, 22, 36), ow=7)
                p.line([(hx + s * 54 - 26, gy - 14), (hx + s * 54 - 8, gy - 14)], (150, 150, 190), 6)
            p.line([(hx - 10, gy - 8), (hx + 10, gy - 8)], (24, 22, 36), 9)
            for s in (-1, 1):
                p.line([(hx + s * 98, hy - 52 + by - (b * 14 if s < 0 else -b * 8)), (hx + s * 26, hy - 44 + by - b * 14)],
                       (40, 26, 30), 12)
            self.mouth(p, st["mouth"], hx + 6, hy + 92, t)
            for s in (-1, 1):
                p.poly([(hx, hy + 56), (hx + s * 30, hy + 50), (hx + s * 62, hy + 60), (hx + s * 74, hy + 46),
                        (hx + s * 70, hy + 72), (hx + s * 34, hy + 74), (hx, hy + 68)], (52, 34, 34), ow=5)
        self.sweat(p, hx, hy, st["sweat"], t)


def place(frame, ch, st, t):
    """Composite a character on the frame: head centre at (st.x, st.y), with idle bob, hop and squash."""
    im = ch.render(st, t)
    bob = 6 * math.sin(2 * math.pi * (t + ch.phase) / 1.7)
    y = st["y"] + bob - 80 * st["hop"]
    sq = st["sq"] + 0.03 * st["hop"]
    if abs(sq - 1) > 0.004:
        nw, nh = int(im.width / sq), int(im.height * sq)
        im = im.resize((nw, nh), Image.BILINEAR)
        frame.alpha_composite(im, (int(st["x"] - nw / 2), int(y - ch.AY * sq)) if y - ch.AY * sq > -nh else (0, 0))
    else:
        frame.alpha_composite(im, (int(st["x"] - ch.AX), int(y - ch.AY)))


# ------------------------------------------------------------------ rooms
_rooms = {}

WIN = (900, 250, 1110, 760)


def window_front(p, kind):
    wx0, wy0, wx1, wy1 = WIN
    p.d.rectangle(p.B(wx0, wy0, wx1, wy1), outline=OUT, width=10 * SS)
    p.rr(wx0 - 14, wy0 - 14, wx1 + 14, wy0 + 14, 6, (250, 246, 236), ow=6)
    p.rr(wx0 - 24, wy1 - 6, wx1 + 24, wy1 + 26, 6, (250, 246, 236), ow=6)
    p.line([(wx0 + 5, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], (250, 246, 236), 12, cap=False)
    curtain = {"evening": (236, 96, 120), "office": (64, 168, 120), "cafe": (240, 140, 60),
               "store": (128, 104, 206), "porch": (60, 120, 170), "lobby": (54, 90, 150),
               "home": (226, 110, 80), "kitchen": (176, 40, 70), "hostel": (0, 170, 210),
               "library": (120, 60, 60), "metro": (40, 150, 90), "pfoffice": (30, 110, 170),
               "terrace": (226, 60, 60)}.get(kind, (255, 170, 90))
    p.poly([(wx0 - 40, wy0 - 30), (wx0 + 30, wy0 - 30), (wx0 + 4, wy1 + 60), (wx0 - 50, wy1 + 60)], curtain, ow=7)



def room(kind):
    """Static cartoon room, cached. kind: 'evening' (scam) or 'day' (money)."""
    if kind in _rooms:
        return _rooms[kind]
    p = Pen(W, H)
    d = p.d
    if kind == "evening":
        top, bot, stripe = (82, 60, 140), (54, 40, 100), (92, 70, 152)
    elif kind == "office":
        top, bot, stripe = (255, 236, 212), (250, 214, 182), None
    elif kind == "cafe":
        top, bot, stripe = (255, 238, 214), (246, 214, 180), None
    elif kind == "store":
        top, bot, stripe = (70, 72, 120), (52, 52, 96), None
    elif kind == "bus":
        top, bot, stripe = (236, 240, 246), (214, 222, 234), None
    elif kind == "porch":
        top, bot, stripe = (168, 208, 228), (140, 186, 212), None
    elif kind == "lobby":
        top, bot, stripe = (232, 240, 248), (210, 224, 238), None
    elif kind == "home":
        top, bot, stripe = (255, 226, 212), (248, 204, 188), None
    elif kind == "kitchen":
        top, bot, stripe = (64, 84, 96), (44, 60, 72), None
    elif kind == "hostel":
        top, bot, stripe = (226, 236, 210), (204, 222, 188), None
    elif kind == "library":
        top, bot, stripe = (236, 214, 170), (220, 190, 140), None
    elif kind == "metro":
        top, bot, stripe = (206, 220, 228), (182, 200, 212), None
    elif kind == "pfoffice":
        top, bot, stripe = (246, 240, 222), (232, 222, 196), None
    elif kind == "terrace":
        top, bot, stripe = (255, 214, 170), (250, 170, 150), None
    else:
        top, bot, stripe = (204, 240, 226), (172, 224, 206), (190, 234, 218)
    for y in range(0, H, 8):
        d.rectangle(p.B(0, y, W, y + 8), fill=mix(top, bot, y / H))
    if stripe:
        for x in range(-40, W + 80, 120):
            d.rectangle(p.B(x, 0, x + 50, 1480), fill=mix(stripe, mix(top, bot, 0.5), 0.55))
    elif kind == "cafe":
        # brick upper wall, teal tiles below a wooden rail
        for row, y in enumerate(range(40, 1130, 64)):
            off = 0 if row % 2 else 70
            for x in range(-140 + off, W + 140, 140):
                p.rr(x + 6, y + 6, x + 134, y + 58, 8, mix((214, 120, 88), (236, 150, 112), ((x * 7 + y) % 5) / 5), ow=0)
        p.rr(-20, 1150, W + 20, 1470, 0, (40, 150, 150), ow=6)
        for x in range(0, W, 60):
            p.line([(x, 1160), (x, 1460)], (30, 124, 124), 4, cap=False)
        for y in range(1200, 1460, 60):
            p.line([(0, y), (W, y)], (30, 124, 124), 4, cap=False)
        p.rr(-20, 1130, W + 20, 1160, 0, (176, 120, 84), ow=6)
    elif kind == "bus":
        # city bus: grab rail with hanging straps, mustard lower panel
        p.rr(-20, 1150, W + 20, 1470, 0, (232, 186, 84), ow=6)
        for x in range(40, W, 200):
            p.rr(x, 1190, x + 150, 1440, 14, (242, 204, 112), ow=5)
        p.rr(-20, 1130, W + 20, 1160, 0, (150, 156, 176), ow=6)
    elif kind == "store":
        # back room after hours: corrugated wall
        for x in range(0, W, 46):
            p.line([(x, 0), (x, 1460)], (62, 62, 108), 6, cap=False)
    elif kind == "porch":
        # house front: wooden siding boards
        for y in range(60, 1460, 70):
            p.line([(0, y), (W, y)], (118, 164, 192), 6, cap=False)
    elif kind == "lobby":
        # reception lobby: navy lower panel, slim light strip
        p.rr(-20, 1150, W + 20, 1470, 0, (40, 62, 120), ow=6)
        for x in range(0, W, 120):
            p.line([(x, 1160), (x, 1460)], (54, 80, 146), 5, cap=False)
        p.rr(-20, 1130, W + 20, 1160, 0, (200, 210, 226), ow=6)
    elif kind == "home":
        # living room: dotted wallpaper above a wooden rail
        for j, y in enumerate(range(70, 1120, 110)):
            for x in range(40 + (55 if j % 2 else 0), W, 110):
                p.ell(x, y, 9, 9, (240, 180, 160), ow=0)
        p.rr(-20, 1130, W + 20, 1160, 0, (176, 120, 84), ow=6)
        p.rr(-20, 1160, W + 20, 1470, 0, (250, 236, 222), ow=6)
    elif kind == "kitchen":
        # night kitchen: white square tiles below a counter-height rail
        p.rr(-20, 1150, W + 20, 1470, 0, (236, 240, 244), ow=6)
        for x in range(0, W, 70):
            p.line([(x, 1150), (x, 1460)], (190, 200, 212), 4, cap=False)
        for y in range(1220, 1460, 70):
            p.line([(0, y), (W, y)], (190, 200, 212), 4, cap=False)
        p.rr(-20, 1130, W + 20, 1160, 0, (176, 40, 70), ow=6)
    elif kind == "hostel":
        # hostel room: plain wall with taped posters and a timetable
        for x0_, y0_, c in ((330, 330, (255, 196, 61)), (560, 260, (0, 170, 210)), (420, 560, (240, 120, 120))):
            p.rr(x0_, y0_, x0_ + 150, y0_ + 190, 6, c, ow=6)
            p.rr(x0_ + 20, y0_ + 24, x0_ + 130, y0_ + 110, 4, WHITE, ow=0)
            for k in range(2):
                p.line([(x0_ + 22, y0_ + 134 + k * 24), (x0_ + 128 - k * 30, y0_ + 134 + k * 24)], WHITE, 6)
            for tx in (x0_ + 10, x0_ + 140):
                p.rr(tx - 14, y0_ - 8, tx + 14, y0_ + 8, 2, (250, 246, 200), ow=0)
    elif kind == "library":
        # study room: wood panelling under a dado rail
        p.rr(-20, 1150, W + 20, 1470, 0, (150, 96, 58), ow=6)
        for x in range(20, W, 150):
            p.rr(x, 1186, x + 120, 1436, 10, (170, 112, 70), ow=5)
        p.rr(-20, 1130, W + 20, 1160, 0, (110, 66, 40), ow=6)
    elif kind == "metro":
        # metro carriage: green seat row under a grey rail, route map strip
        p.rr(-20, 1150, W + 20, 1470, 0, (150, 160, 172), ow=6)
        for x in range(10, W, 170):
            p.rr(x, 1180, x + 150, 1300, 20, (40, 150, 90), ow=6)
            p.rr(x + 6, 1300, x + 144, 1350, 10, (30, 120, 70), ow=5)
        p.rr(-20, 1130, W + 20, 1160, 0, (120, 130, 146), ow=6)
        p.rr(60, 130, 800, 200, 10, WHITE, ow=6)
        p.line([(100, 165), (760, 165)], (40, 150, 90), 12)
        for k, x in enumerate(range(110, 770, 110)):
            p.ell(x, 165, 16, 16, WHITE if k != 3 else (255, 196, 61), ow=5)
    elif kind == "pfoffice":
        # government office: blue counter with a glass screen and a token display
        p.rr(-20, 1150, W + 20, 1470, 0, (30, 110, 170), ow=6)
        for x in range(30, W, 180):
            p.rr(x, 1196, x + 140, 1430, 12, (50, 130, 190), ow=5)
        p.rr(-20, 1130, W + 20, 1160, 0, (240, 236, 226), ow=6)
        p.rr(60, 260, 400, 400, 14, (30, 40, 60), ow=8)
        p.text(230, 300, "TOKEN", 34, (255, 196, 61))
        p.text(230, 358, "No. 42", 46, (90, 230, 140))
    elif kind == "terrace":
        # rooftop terrace at sunset: low brick parapet, string lights
        for row, y in enumerate(range(1150, 1460, 52)):
            off = 0 if row % 2 else 60
            for x in range(-120 + off, W + 120, 120):
                p.rr(x + 5, y + 5, x + 115, y + 47, 6, mix((200, 90, 70), (226, 120, 90), ((x * 3 + y) % 5) / 5), ow=0)
        p.rr(-20, 1130, W + 20, 1160, 0, (176, 120, 84), ow=6)
        for k in range(10):
            x = 30 + k * 86
            y = 150 + 40 * math.sin(math.pi * (k % 5) / 4)
            p.ell(x, y, 16, 20, ((255, 214, 70), (255, 120, 120), (120, 220, 255))[k % 3], ow=5)
        p.line([(0, 140)] + [(30 + k * 86, 150 + 40 * math.sin(math.pi * (k % 5) / 4) - 18) for k in range(10)], OUT, 5)
    else:
        # office: panelled lower wall with a rail
        p.rr(-20, 1150, W + 20, 1470, 0, (64, 168, 120), ow=6)
        for x in range(30, W, 180):
            p.rr(x, 1196, x + 140, 1430, 12, (84, 186, 138), ow=5)
        p.rr(-20, 1130, W + 20, 1160, 0, (255, 250, 240), ow=6)
    # skirting and floor
    p.rr(-20, 1460, W + 20, 1500, 0, (238, 232, 246) if kind == "evening" else (255, 255, 255), ow=6)
    floor = {"evening": (128, 86, 66), "office": (104, 116, 140), "store": (128, 132, 150), "bus": (78, 84, 100),
             "porch": (176, 128, 84), "lobby": (150, 156, 176), "home": (196, 140, 96),
             "kitchen": (90, 70, 80), "hostel": (180, 176, 168), "library": (128, 40, 48),
             "metro": (96, 104, 116), "pfoffice": (176, 168, 150), "terrace": (190, 150, 120)}.get(kind, (226, 180, 128))
    p.rr(-20, 1500, W + 20, H + 20, 0, floor, ow=6)
    if kind == "cafe":
        for j, y in enumerate(range(1500, H, 90)):
            for i, x in enumerate(range(0, W, 90)):
                d.rectangle(p.B(x, y, x + 90, y + 90), fill=(52, 52, 66) if (i + j) % 2 else (240, 236, 228))
    else:
        for y in range(1560, H, 90):
            p.line([(0, y), (W, y)], mix(floor, OUT, 0.25), 4, cap=False)
    # window on the right
    wx0, wy0, wx1, wy1 = 900, 250, 1110, 760
    if kind in ("store", "kitchen", "metro"):
        for y in range(wy0, wy1, 6):
            d.rectangle(p.B(wx0, y, wx1, y + 6), fill=mix((20, 24, 60), (60, 40, 110), (y - wy0) / (wy1 - wy0)))
        p.ell(1000, 340, 44, 44, (255, 244, 200), ow=0)
        p.ell(1020, 326, 40, 40, (22, 26, 62), ow=0)
        for bx0, bx1, by, c in ((896, 960, 560, (34, 36, 70)), (950, 1010, 470, (28, 30, 60)),
                                (1004, 1066, 600, (40, 42, 80)), (1056, 1116, 520, (30, 32, 66))):
            p.rr(bx0, by, bx1, wy1 + 10, 4, c, ow=5)
            for yy in range(by + 22, wy1 - 10, 40):
                for k, xx in enumerate(range(bx0 + 12, bx1 - 14, 22)):
                    if (xx + yy + k) % 3:
                        d.rectangle(p.B(xx, yy, xx + 10, yy + 16), fill=(255, 220, 120))
    elif kind in ("evening", "terrace"):
        for y in range(wy0, wy1, 6):
            d.rectangle(p.B(wx0, y, wx1, y + 6), fill=mix((255, 150, 120), (70, 50, 140), ((y - wy0) / (wy1 - wy0)) ** 0.7))
        p.ell(990, 360, 44, 44, (255, 244, 200), ow=0)
        p.ell(1008, 348, 40, 40, mix((255, 150, 120), (70, 50, 140), 0.2), ow=0)
    else:
        for y in range(wy0, wy1, 6):
            d.rectangle(p.B(wx0, y, wx1, y + 6), fill=mix((120, 196, 255), (190, 232, 255), (y - wy0) / (wy1 - wy0)))
        p.ell(1010, 350, 50, 50, (255, 214, 70), ow=6)
        if kind in ("office", "bus"):
            # city skyline with lit windows
            for bx0, bx1, by, c in ((896, 960, 560, (120, 136, 176)), (950, 1010, 470, (98, 112, 158)),
                                    (1004, 1066, 600, (132, 150, 190)), (1056, 1116, 520, (110, 124, 168))):
                p.rr(bx0, by, bx1, wy1 + 10, 4, c, ow=5)
                for yy in range(by + 22, wy1 - 10, 40):
                    for xx in range(bx0 + 12, bx1 - 14, 22):
                        d.rectangle(p.B(xx, yy, xx + 10, yy + 16), fill=(255, 232, 150))
    window_front(p, kind)
    if kind == "evening":
        # poster and lamp on the left
        p.rr(26, 300, 176, 520, 10, (255, 214, 92), ow=7)
        p.poly(star_pts(101, 380, 46, inner=0.45), (255, 120, 80), ow=6)
        p.rr(56, 446, 146, 466, 8, (255, 120, 80), ow=0)
        p.rr(56, 480, 126, 496, 8, (255, 120, 80), ow=0)
        p.line([(98, 820), (98, 1480)], (60, 46, 80), 12)
        p.ell(98, 1484, 60, 16, (60, 46, 80), ow=6)
        p.poly([(30, 820), (166, 820), (136, 700), (60, 700)], (255, 206, 110), ow=7)
        p.ell(98, 830, 92, 20, (255, 236, 170), ow=0)
        # shelf on the right
        p.rr(880, 1000, 1100, 1024, 6, (176, 120, 84), ow=6)
        for i, c in enumerate(((236, 96, 120), (90, 200, 170), (255, 200, 80))):
            p.rr(916 + i * 44, 890 + i * 12, 952 + i * 44, 1000, 6, c, ow=6)
    elif kind == "cafe":
        # striped awning over the window, chalk menu, pendant lamp, counter with coffee machine
        for i, x in enumerate(range(870, 1140, 54)):
            p.poly([(x, 196), (x + 54, 196), (x + 54, 250), (x + 27, 270), (x, 250)],
                   (240, 140, 60) if i % 2 else (255, 250, 240), ow=6)
        p.rr(22, 280, 300, 640, 14, (150, 100, 66), ow=8)
        p.rr(40, 298, 282, 622, 8, (40, 58, 54), ow=0)
        p.text(161, 340, "MENU", 46, (250, 246, 236), face=HEAVY)
        for i, (w_, pr) in enumerate(((120, "$3"), (150, "$4"), (100, "$5"), (136, "$4"))):
            y = 410 + i * 54
            p.line([(64, y), (64 + w_, y)], (220, 232, 226), 6)
            p.text(250, y, pr, 32, (255, 214, 110), face=HEAVY)
        p.line([(161, 0), (161, 690)], OUT, 6)
        p.poly([(101, 760), (221, 760), (191, 690), (131, 690)], (240, 140, 60), ow=7)
        p.ell(161, 768, 50, 14, (255, 240, 180), ow=0)
        p.rr(-20, 1250, 320, 1290, 8, (150, 100, 66), ow=7)
        p.rr(-20, 1290, 300, 1480, 0, (176, 120, 84), ow=6)
        p.rr(30, 1110, 190, 1250, 16, (150, 156, 176), ow=7)
        p.rr(54, 1134, 166, 1170, 8, (54, 60, 84), ow=0)
        p.rr(96, 1176, 124, 1214, 4, OUT, ow=0)
        p.rr(212, 1196, 262, 1250, 10, WHITE, ow=6)
        p.arc(262, 1222, 16, 16, 270, 450, OUT, 6)
        for k in range(3):
            p.arc(226 + k * 12, 1170 - k * 6, 8, 14, 200, 340, (200, 200, 210), 5)
        # plant by the window
        p.rr(930, 1330, 1060, 1480, 18, (40, 150, 150), ow=7)
        for a, c in ((-40, (60, 170, 90)), (0, (80, 196, 110)), (40, (60, 170, 90))):
            r = math.radians(a - 90)
            p.ell(995 + 70 * math.cos(r), 1290 + 90 * math.sin(r), 30, 62, c, ow=6)
    elif kind == "bus":
        # left window with a passing street, route sign, yellow poles, stop button, seats
        bx0, by0, bx1, by1 = 30, 300, 300, 760
        for y in range(by0, by1, 6):
            d.rectangle(p.B(bx0, y, bx1, y + 6), fill=mix((120, 196, 255), (190, 232, 255), (y - by0) / (by1 - by0)))
        for x0_, x1_, yy, c in ((30, 110, 520, (236, 150, 112)), (100, 190, 440, (120, 136, 176)),
                                (180, 250, 560, (98, 170, 150)), (240, 310, 480, (236, 96, 120))):
            p.rr(x0_, yy, x1_, by1 + 10, 4, c, ow=5)
            for wy in range(yy + 24, by1 - 20, 44):
                for wx in range(x0_ + 14, x1_ - 16, 24):
                    d.rectangle(p.B(wx, wy, wx + 10, wy + 16), fill=(255, 240, 190))
        p.d.rectangle(p.B(bx0, by0, bx1, by1), outline=OUT, width=10 * SS)
        p.line([(165, by0), (165, by1)], OUT, 8)
        p.rr(bx0 - 14, by1 - 10, bx1 + 14, by1 + 18, 6, (150, 156, 176), ow=6)
        p.rr(30, 120, 330, 200, 12, (34, 36, 48), ow=7)
        p.text(180, 160, "42 DOWNTOWN", 36, (255, 168, 60), face=HEAVY)
        p.line([(-20, 236), (W + 20, 236)], (186, 190, 204), 14)
        for x in (420, 660):
            p.line([(x, 236), (x, 330)], (90, 96, 116), 8)
            p.d.ellipse(p.B(x - 30, 322, x + 30, 382), outline=(90, 96, 116), width=10 * SS)
        for x in (350, 800):
            p.rr(x - 12, 236, x + 12, 1500, 10, (255, 200, 40), ow=6)
        p.rr(780, 1150, 820, 1210, 10, (234, 56, 70), ow=6)
        p.text(800, 1232, "STOP", 22, OUT, face=HEAVY)
        for x0_ in (-60, 870):
            p.rr(x0_, 1080, x0_ + 260, 1300, 30, (54, 110, 226), ow=8)
            p.rr(x0_ + 20, 1110, x0_ + 240, 1180, 14, (84, 140, 240), ow=0)
            p.rr(x0_ - 10, 1300, x0_ + 270, 1360, 14, (40, 86, 190), ow=8)
        p.rr(-20, 1500, W + 20, 1520, 0, (255, 200, 40), ow=0)
    elif kind == "store":
        # metal shelves with boxes, a punch clock and a STAFF ONLY sign
        for y in (420, 700, 980, 1260):
            p.rr(10, y, 300, y + 24, 4, (150, 156, 176), ow=6)
        for x in (18, 284):
            p.rr(x, 260, x + 18, 1470, 4, (130, 136, 156), ow=6)
        cols = ((240, 140, 60), (234, 56, 70), (54, 110, 226), (255, 196, 61), (46, 190, 110), (186, 120, 230))
        for j, y in enumerate((420, 700, 980, 1260)):
            x = 44
            for k in range(3):
                w_ = 62 + ((j * 3 + k) % 3) * 14
                h_ = 90 + ((j + k) % 3) * 30
                p.rr(x, y - h_, x + w_, y, 6, cols[(j * 2 + k) % len(cols)], ow=6)
                p.line([(x + 10, y - h_ + 24), (x + w_ - 10, y - h_ + 24)], mix(cols[(j * 2 + k) % len(cols)], OUT, 0.3), 5)
                x += w_ + 12
        p.rr(890, 860, 1090, 1130, 16, (196, 200, 214), ow=8)
        p.rr(914, 884, 1066, 950, 8, (24, 30, 40), ow=0)
        p.text(990, 918, "9:47 PM", 34, (110, 255, 160), face=HEAVY)
        p.rr(960, 990, 1020, 1100, 6, (150, 156, 176), ow=6)
        p.rr(972, 1000, 1008, 1090, 4, (255, 250, 236), ow=4)
        # cardboard boxes stacked by the wall
        p.rr(880, 1290, 1080, 1480, 8, (214, 164, 108), ow=7)
        p.line([(880, 1340), (1080, 1340)], (176, 128, 80), 6)
        p.rr(920, 1170, 1050, 1290, 8, (226, 178, 120), ow=7)
    elif kind == "office":
        # wall chart, clock, desk with monitor and mug
        p.rr(28, 290, 300, 520, 12, WHITE, ow=7)
        p.line([(56, 480), (110, 430), (160, 452), (220, 370), (272, 330)], (46, 170, 100), 12)
        p.poly([(272, 312), (288, 346), (252, 340)], (46, 170, 100), ow=0)
        for i, hh in enumerate((40, 70, 58, 100)):
            p.rr(60 + i * 52, 500 - hh, 92 + i * 52, 500, 4, (255, 196, 61), ow=4)
        p.ell(164, 680, 70, 70, WHITE, ow=8)
        p.ell(164, 680, 8, 8, OUT, ow=0)
        p.line([(164, 680), (164, 632)], OUT, 8)
        p.line([(164, 680), (198, 696)], OUT, 8)
        for a in range(0, 360, 30):
            r = math.radians(a)
            p.ell(164 + 56 * math.cos(r), 680 + 56 * math.sin(r), 4, 4, OUT, ow=0)
        p.rr(-20, 1240, 250, 1272, 8, (176, 120, 84), ow=7)
        p.rr(20, 1272, 44, 1470, 6, (140, 92, 62), ow=6)
        p.rr(40, 1040, 230, 1180, 14, (54, 60, 84), ow=7)
        p.rr(54, 1054, 216, 1166, 8, (40, 46, 70), ow=0)
        p.line([(66, 1150), (110, 1110), (150, 1126), (204, 1070)], (90, 220, 150), 8)
        p.rr(118, 1180, 150, 1240, 4, (54, 60, 84), ow=6)
        p.rr(84, 1228, 186, 1244, 6, (54, 60, 84), ow=5)
        p.rr(196, 1196, 236, 1240, 8, (236, 96, 120), ow=6)
        # potted plant by the window
        p.rr(930, 1330, 1060, 1480, 18, (226, 110, 80), ow=7)
        for a, c in ((-40, (60, 170, 90)), (0, (80, 196, 110)), (40, (60, 170, 90))):
            r = math.radians(a - 90)
            p.ell(995 + 70 * math.cos(r), 1290 + 90 * math.sin(r), 30, 62, c, ow=6)
    elif kind == "porch":
        # front door with a porch light, a doormat and a pile of parcels
        p.rr(40, 560, 330, 1480, 10, (40, 120, 140), ow=9)
        p.rr(70, 600, 300, 900, 8, (54, 140, 160), ow=6)
        p.rr(70, 940, 300, 1440, 8, (54, 140, 160), ow=6)
        p.ell(280, 1060, 16, 16, (255, 214, 70), ow=6)
        p.rr(130, 640, 240, 700, 6, (255, 250, 236), ow=5)
        p.text(185, 672, "12", 40, OUT, face=HEAVY)
        p.rr(360, 640, 420, 720, 12, (60, 60, 72), ow=6)
        p.ell(390, 700, 26, 30, (255, 236, 150), ow=5)
        p.rr(20, 1476, 350, 1520, 10, (196, 80, 70), ow=6)
        for bx0, by0, bx1, by1, c in ((860, 1300, 1090, 1490, (214, 164, 108)), (890, 1160, 1060, 1300, (226, 178, 120)),
                                      (930, 1060, 1030, 1160, (206, 156, 100))):
            p.rr(bx0, by0, bx1, by1, 8, c, ow=7)
            mx = (bx0 + bx1) / 2
            p.rr(mx - 14, by0, mx + 14, by1, 0, mix(c, (255, 255, 255), 0.35), ow=0)
            p.line([(bx0, by0), (bx1, by0)], OUT, 7)
        p.rr(890, 1360, 990, 1420, 6, WHITE, ow=5)
        for k in range(3):
            p.line([(904, 1376 + k * 14), (976 - k * 16, 1376 + k * 14)], (160, 160, 170), 4)
    elif kind == "lobby":
        # reception desk with a plain sign, waiting chairs and a water cooler
        p.rr(40, 300, 420, 400, 14, (40, 62, 120), ow=7)
        p.text(230, 352, "RECEPTION", 44, WHITE, face=HEAVY)
        p.rr(-20, 1180, 400, 1220, 10, (226, 232, 242), ow=7)
        p.rr(0, 1220, 380, 1480, 8, (54, 90, 150), ow=7)
        p.rr(60, 1270, 320, 1300, 6, (226, 232, 242), ow=0)
        p.rr(120, 1100, 230, 1180, 10, (54, 60, 84), ow=6)
        p.ell(300, 1160, 22, 14, (255, 196, 61), ow=5)
        for x0_ in (820, 960):
            p.rr(x0_, 1250, x0_ + 120, 1300, 14, (20, 150, 160), ow=7)
            p.rr(x0_ + 6, 1150, x0_ + 114, 1260, 18, (20, 150, 160), ow=7)
            p.line([(x0_ + 14, 1300), (x0_ + 14, 1480)], OUT, 8)
            p.line([(x0_ + 106, 1300), (x0_ + 106, 1480)], OUT, 8)
        p.rr(470, 1180, 560, 1480, 10, (226, 232, 242), ow=7)
        p.rr(480, 1040, 550, 1180, 30, (140, 200, 240), ow=7)
        p.rr(496, 1250, 534, 1280, 6, (54, 110, 226), ow=5)
    elif kind == "home":
        # sofa, floor lamp, a framed picture and a laptop on a low table
        p.rr(40, 300, 300, 520, 10, (176, 120, 84), ow=8)
        p.rr(64, 324, 276, 496, 4, (160, 214, 236), ow=4)
        p.poly([(80, 480), (150, 390), (200, 450), (240, 410), (264, 480)], (80, 170, 110), ow=5)
        p.ell(210, 370, 22, 22, (255, 214, 70), ow=4)
        p.rr(-40, 1200, 360, 1330, 40, (20, 150, 160), ow=8)
        p.rr(-60, 1300, 380, 1440, 30, (16, 128, 138), ow=8)
        p.rr(-20, 1440, 20, 1480, 6, OUT, ow=0)
        p.rr(320, 1440, 360, 1480, 6, OUT, ow=0)
        p.line([(700, 700), (700, 1470)], (60, 46, 80), 10)
        p.ell(700, 1476, 54, 14, (60, 46, 80), ow=6)
        p.poly([(640, 700), (760, 700), (730, 600), (670, 600)], (255, 214, 110), ow=7)
        p.ell(700, 710, 80, 18, (255, 240, 190), ow=0)
        p.rr(880, 1360, 1090, 1390, 8, (176, 120, 84), ow=6)
        p.rr(900, 1390, 920, 1480, 4, (140, 92, 62), ow=5)
        p.rr(1050, 1390, 1070, 1480, 4, (140, 92, 62), ow=5)
        p.rr(930, 1290, 1050, 1360, 6, (54, 60, 84), ow=6)
        p.rr(942, 1300, 1038, 1350, 4, (90, 200, 170), ow=0)
    elif kind == "kitchen":
        # fridge with magnets, wall cupboard, counter with a kettle and a mug
        p.rr(20, 640, 300, 1480, 22, (226, 232, 240), ow=8)
        p.line([(20, 980), (300, 980)], OUT, 7)
        p.rr(250, 720, 272, 900, 8, (150, 156, 176), ow=5)
        p.rr(250, 1020, 272, 1200, 8, (150, 156, 176), ow=5)
        for mx, my, c in ((80, 720, (255, 196, 61)), (150, 760, (0, 170, 210)), (100, 830, (226, 80, 140))):
            p.ell(mx, my, 20, 20, c, ow=5)
        p.rr(380, 250, 820, 480, 12, (176, 40, 70), ow=8)
        p.line([(600, 250), (600, 480)], OUT, 6)
        p.ell(570, 400, 10, 10, (255, 214, 110), ow=4)
        p.ell(630, 400, 10, 10, (255, 214, 110), ow=4)
        p.rr(820, 1250, W + 20, 1290, 8, (210, 214, 224), ow=7)
        p.rr(840, 1290, W + 20, 1480, 0, (176, 40, 70), ow=6)
        p.rr(900, 1150, 1010, 1250, 30, (54, 60, 84), ow=7)
        p.arc(955, 1150, 40, 26, 180, 360, OUT, 7)
        p.rr(1040, 1190, 1090, 1250, 10, WHITE, ow=6)
    elif kind == "hostel":
        # bunk bed on the left, study desk with books and a desk lamp on the right
        for x in (20, 330):
            p.rr(x, 700, x + 26, 1480, 6, (0, 140, 180), ow=6)
        for y in (900, 1300):
            p.rr(20, y, 356, y + 40, 8, (0, 140, 180), ow=6)
            p.rr(40, y - 60, 340, y, 14, (250, 250, 255), ow=6)
            p.rr(50, y - 90, 150, y - 50, 16, (255, 214, 110), ow=5)
        p.rr(800, 1240, W + 20, 1280, 8, (176, 120, 84), ow=7)
        p.rr(820, 1280, 860, 1480, 4, (140, 92, 62), ow=5)
        p.rr(1040, 1280, 1080, 1480, 4, (140, 92, 62), ow=5)
        for i, c in enumerate(((226, 80, 140), (54, 110, 226), (255, 196, 61), (30, 160, 96))):
            p.rr(840 + i * 36, 1110 + (i % 2) * 14, 870 + i * 36, 1240, 4, c, ow=5)
        p.line([(1030, 1240), (1010, 1130), (1050, 1080)], OUT, 8)
        p.poly([(1030, 1060), (1090, 1060), (1076, 1110), (1044, 1110)], (0, 170, 210), ow=6)
    elif kind == "library":
        # two tall bookshelves, a reading lamp and a desk with a globe
        for x0_ in (10,):
            p.rr(x0_, 280, x0_ + 330, 1480, 10, (110, 66, 40), ow=8)
            for k, y in enumerate(range(300, 1460, 190)):
                p.rr(x0_ + 18, y + 170, x0_ + 312, y + 186, 2, (90, 52, 30), ow=0)
                xx = x0_ + 24
                j = 0
                while xx < x0_ + 300:
                    w_ = 26 + ((k * 7 + j * 5) % 3) * 8
                    h_ = 120 + ((k + j * 3) % 4) * 12
                    c = ((176, 40, 70), (54, 110, 226), (30, 160, 96), (255, 196, 61), (236, 236, 226))[(k + j) % 5]
                    p.rr(xx, y + 170 - h_, min(xx + w_, x0_ + 306), y + 170, 3, c, ow=4)
                    xx += w_ + 4
                    j += 1
        p.rr(820, 1250, W + 20, 1290, 8, (110, 66, 40), ow=7)
        p.rr(840, 1290, 880, 1480, 4, (90, 52, 30), ow=5)
        p.rr(1040, 1290, 1080, 1480, 4, (90, 52, 30), ow=5)
        p.ell(950, 1170, 60, 60, (54, 110, 226), ow=7)
        p.poly([(920, 1140), (960, 1120), (980, 1170), (940, 1200)], (30, 160, 96), ow=4)
        p.rr(940, 1230, 960, 1250, 4, OUT, ow=0)
        p.line([(1060, 1250), (1060, 1100)], OUT, 8)
        p.poly([(1020, 1100), (1100, 1100), (1084, 1050), (1036, 1050)], (30, 120, 80), ow=6)
    elif kind == "metro":
        # standing pole and hanging handles, a ceiling grab bar
        p.rr(-20, 230, 860, 252, 10, (190, 196, 206), ow=6)
        for x in (120, 360, 600):
            p.line([(x, 252), (x, 330)], OUT, 6)
            p.ell(x, 352, 28, 28, (0, 0, 0, 0), ow=8)
        p.rr(760, 230, 790, 1480, 12, (200, 206, 216), ow=6)
    elif kind == "pfoffice":
        # filing cabinet and a stack of files on the right, wall clock
        p.rr(20, 900, 260, 1480, 10, (150, 156, 176), ow=8)
        for y in (1000, 1160, 1320):
            p.rr(40, y - 80, 240, y + 60, 8, (170, 176, 196), ow=5)
            p.rr(110, y - 20, 170, y, 6, OUT, ow=0)
        for k, c in enumerate(((255, 196, 61), (226, 110, 80), (54, 110, 226), (30, 160, 96))):
            p.rr(860 + (k % 2) * 10, 1250 - k * 40, 1080, 1290 - k * 40, 4, c, ow=5)
        p.ell(600, 300, 70, 70, WHITE, ow=8)
        p.line([(600, 300), (600, 252)], OUT, 7)
        p.line([(600, 300), (640, 312)], OUT, 7)
    elif kind == "terrace":
        # potted plants and a folding chair
        for x0_ in (40, 200):
            p.rr(x0_, 1330, x0_ + 120, 1480, 16, (226, 110, 80), ow=7)
            for a, c in ((-40, (60, 170, 90)), (0, (80, 196, 110)), (40, (60, 170, 90))):
                r = math.radians(a - 90)
                p.ell(x0_ + 60 + 60 * math.cos(r), 1290 + 80 * math.sin(r), 26, 56, c, ow=6)
        p.rr(880, 1290, 1080, 1320, 8, (54, 110, 226), ow=6)
        p.line([(890, 1320), (1060, 1480)], OUT, 9)
        p.line([(1070, 1320), (900, 1480)], OUT, 9)
        p.rr(900, 1150, 1070, 1290, 10, (54, 110, 226), ow=6)
    else:
        # certificate, plant and coin stack
        p.rr(28, 300, 172, 470, 8, (255, 250, 236), ow=7)
        p.rr(44, 316, 156, 454, 4, (255, 250, 236), ow=4)
        p.ell(100, 360, 26, 26, (255, 196, 61), ow=5)
        p.line([(64, 410), (136, 410)], (180, 170, 150), 6)
        p.line([(64, 430), (120, 430)], (180, 170, 150), 6)
        p.rr(30, 1330, 170, 1480, 18, (226, 110, 80), ow=7)
        for a, c in ((-40, (60, 170, 90)), (0, (80, 196, 110)), (40, (60, 170, 90))):
            r = math.radians(a - 90)
            p.ell(100 + 70 * math.cos(r), 1290 + 90 * math.sin(r), 30, 62, c, ow=6)
    im = p.get().convert("RGB")
    _rooms[kind] = im
    return im


_cloud = None


def cloud_sprite():
    global _cloud
    if _cloud is None:
        p = Pen(260, 130)
        for cx, cy, r in ((70, 80, 44), (130, 62, 58), (190, 82, 42)):
            p.ell(cx, cy, r, r, WHITE, ow=6)
        p.rr(36, 80, 224, 120, 20, WHITE, ow=6)
        for cx, cy, r in ((70, 80, 40), (130, 62, 54), (190, 82, 38)):
            p.ell(cx, cy, r, r, WHITE, ow=0)
        p.rr(40, 80, 220, 116, 18, WHITE, ow=0)
        _cloud = p.get()
    return _cloud


_fronts = {}


def room_frame(kind, t):
    """Room plus its moving bits (twinkling stars or drifting clouds) as an RGBA frame."""
    img = room(kind).convert("RGBA")
    if kind not in _fronts:
        p = Pen(260, 640, -840, -200)
        window_front(p, kind)
        _fronts[kind] = p.get()
    wx0, wy0, wx1, wy1 = WIN
    sky = Image.new("RGBA", (wx1 - wx0, wy1 - wy0), (0, 0, 0, 0))
    d = ImageDraw.Draw(sky)
    if kind in ("evening", "store", "kitchen", "metro", "terrace"):
        for i, (x, y) in enumerate(((930, 300), (1060, 430), (950, 520), (1040, 600), (1010, 470))):
            k = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
            r = 3 + 3 * k
            d.ellipse([x - wx0 - r, y - wy0 - r, x - wx0 + r, y - wy0 + r], fill=(255, 246, 210))
    else:
        cl = cloud_sprite()
        piece = cl.resize((cl.width * 2 // 3, cl.height * 2 // 3), Image.BILINEAR)
        for i, (y, sp) in enumerate(((170, 26), (310, 18))):
            x = -150 + ((t * sp + i * 160) % 340)
            sky.alpha_composite(piece, (int(x), int(y))) if x >= 0 else sky.paste(piece, (int(x), int(y)), piece)
    img.alpha_composite(sky, (wx0, wy0))
    img.alpha_composite(_fronts[kind], (840, 200))
    return img
