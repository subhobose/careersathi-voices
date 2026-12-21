"""Hearing-room scenes for news-story cartoon series (first used by "The Nvidia Hearings").

A look of its own, apart from the bedroom scam videos: a navy hearing room with a velvet curtain,
a plain gold seal (no real emblem), a wooden dais with five generic senators, a red carpet and a
witness table at the bottom where a generic executive (toon.Character("exec")) sits at a mic.

Scenes (registered in make_cartoon.RENDER):
  hearing    : the room plus a sequence of "cards" that pop in over the middle, one per beat:
                 dates    two calendar pages with stamps (e.g. QUIT / BACK) and an arrow label
                 gavel    a gavel slams on its block under a plaque (e.g. U.S. SENATE / DEC 3, 2026)
                 quote    a paper card with a header, an exact quote typed on word by word, and its source
                          ("type_line": the line the quote is spoken on, when the card shows up a line earlier)
                 file     a case-file folder with a blank silhouette (no face), a name and a role,
                          plus an optional sticker with an attributed claim
                 question a big question-mark board with one line
               Every card takes "line" (the voice line it lands on); timings inside a card can name a
               word of that line ("word": index into the line's caption words).
  series_end : "PART n" plate, a "Follow for Part n+1" button a cursor taps, and a "Next:" line.
The note "Based on public testimony and reporting" (spec "note") sits at the bottom of every frame.
"""
import math
from PIL import Image, ImageDraw

import make_tips as mt
from make_tips import W, H, font, HEAVY, REG, ease, ease_back, plain, wrap
from make_pilot import beat_at
from toon import Pen, OUT, WHITE, PAPER, YEL, RED, GRN, Character, pose_state, place, mix, star_pts, clamp01

INK = (28, 22, 44)
NAVY_T, NAVY_B = (40, 54, 104), (26, 34, 72)
VELVET = (54, 70, 150)
WOOD, WOOD_D, WOOD_L = (132, 78, 46), (100, 56, 32), (164, 104, 64)
GOLD = (236, 184, 64)
CARPET = (150, 38, 52)
CARD_Y = 790          # centre of the card area (cards span about 610 to 970)
EXEC = Character("exec", 0.4)


def lerp(a, b, q):
    return a + (b - a) * q


def popscale(q, s=1.8):
    return ease_back(q, s) if q < 1 else 1.0


def paste_c(frame, im, cx, cy, sc=1.0, rot=0.0, alpha=1.0):
    if sc <= 0.01 or alpha <= 0.01:
        return
    if abs(sc - 1) > 0.003:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if abs(rot) > 0.05:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(frame.width, x + im.width), min(frame.height, y + im.height)
    if x1 > x0 and y1 > y0:
        frame.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def word_time(s, line, word=0):
    """Time (slide-local) a word of a voice line is spoken; same char-proportional split as the captions."""
    caps = s.get("_caps") or []
    if not caps:
        return 0.0
    a, b, ws = caps[max(0, min(line, len(caps) - 1))]
    word = max(0, min(word, len(ws) - 1))
    lens = [len(w) + 1 for w in ws]
    return a + sum(lens[:word]) / float(sum(lens)) * (b - a)


# ------------------------------------------------------------------ room
_room = {}
SENATORS = [  # x, skin, hair colour, hair style
    (130, (224, 176, 140), (60, 46, 40), "short"),
    (330, (150, 100, 72), (30, 26, 30), "bun"),
    (540, (236, 200, 168), (200, 200, 210), "bald"),
    (750, (196, 140, 100), (90, 60, 40), "bob"),
    (950, (232, 190, 160), (150, 110, 60), "short"),
]
SEN_Y = 452


def senator(p, x, y, skin, hair, style, suit):
    p.rr(x - 74, y + 54, x + 74, y + 170, 40, suit, ow=6)
    p.poly([(x - 22, y + 56), (x + 22, y + 56), (x, y + 104)], (246, 246, 250), ow=4)
    if style == "bob":
        p.ell(x, y - 2, 64, 66, hair, ow=6)
    if style == "bun":
        p.ell(x, y - 66, 26, 22, hair, ow=6)
    p.ell(x, y, 52, 58, skin, ow=6)
    if style in ("short", "bun", "bob"):
        p.d.chord(p.B(x - 54, y - 62, x + 54, y + 20), 180, 360, fill=hair)
        p.arc(x, y - 21, 54, 41, 180, 360, OUT, 6)
    elif style == "bald":
        for sg in (-1, 1):
            p.ell(x + sg * 46, y - 6, 12, 18, hair, ow=0)
    for sg in (-1, 1):
        p.ell(x + sg * 20, y + 4, 6, 8, OUT, ow=0)
        p.line([(x + sg * 30, y - 18), (x + sg * 10, y - 14)], OUT, 6)
    p.line([(x - 14, y + 30), (x + 14, y + 30)], OUT, 6)


def room():
    if "hearing" in _room:
        return _room["hearing"]
    p = Pen(W, H)
    d = p.d
    for y in range(0, H, 8):
        d.rectangle(p.B(0, y, W, y + 8), fill=mix(NAVY_T, NAVY_B, y / H))
    # velvet curtain with folds behind the dais
    p.rr(-20, 150, W + 20, 520, 0, VELVET, ow=6)
    for x in range(0, W + 60, 90):
        p.line([(x, 160), (x, 512)], mix(VELVET, OUT, 0.3), 14, cap=False)
        p.line([(x + 30, 160), (x + 30, 512)], mix(VELVET, WHITE, 0.12), 10, cap=False)
    p.rr(-20, 140, W + 20, 196, 0, (176, 46, 60), ow=6)
    for x in range(20, W, 70):
        p.poly([(x, 196), (x + 50, 196), (x + 25, 232)], (176, 46, 60), ow=5)
    # plain gold seal: rings and a ring of stars, no words or emblem
    p.ell(540, 300, 104, 104, GOLD, ow=8)
    p.ell(540, 300, 84, 84, (52, 66, 130), ow=6)
    for i in range(13):
        a = math.radians(-90 + i * 360 / 13)
        p.poly(star_pts(540 + 62 * math.cos(a), 300 + 62 * math.sin(a), 11, inner=0.45), GOLD, ow=0)
    p.poly(star_pts(540, 300, 34, inner=0.45), GOLD, ow=5)
    # senators, then the dais in front of them
    for i, (x, skin, hair, style) in enumerate(SENATORS):
        senator(p, x, SEN_Y, skin, hair, style, ((60, 60, 80), (90, 50, 60), (50, 70, 90))[i % 3])
    p.poly([(-30, 560), (W + 30, 560), (W + 30, 760), (-30, 760)], WOOD, ow=8)
    p.rr(-30, 548, W + 30, 580, 6, WOOD_L, ow=7)
    for x in range(30, W, 180):
        p.rr(x, 600, x + 140, 740, 12, WOOD_D, ow=5)
        p.rr(x + 12, 612, x + 128, 728, 8, mix(WOOD, WOOD_L, 0.4), ow=0)
    for x, *_ in SENATORS:   # mics and nameplates
        p.line([(x + 50, 548), (x + 30, 490)], (60, 60, 70), 6)
        p.ell(x + 30, 488, 9, 12, (40, 40, 48), ow=4)
        p.rr(x - 46, 524, x + 46, 550, 6, (250, 244, 226), ow=4)
        p.line([(x - 28, 537), (x + 28, 537)], (150, 140, 120), 5, cap=False)
    p.line([(-10, 760), (W + 10, 760)], GOLD, 8, cap=False)
    # carpet floor
    p.rr(-20, 768, W + 20, H + 20, 0, CARPET, ow=6)
    for y in range(820, H, 70):
        p.line([(0, y), (W, y)], mix(CARPET, OUT, 0.18), 4, cap=False)
    im = p.get().convert("RGB")
    _room["hearing"] = im
    return im


def table_front(note):
    """Witness table and the note strip, drawn over the executive. Cached."""
    k = ("table", note)
    if k in _room:
        return _room[k]
    p = Pen(W, 420, 0, -1500)
    p.rr(-30, 1592, W + 30, 1640, 10, WOOD_L, ow=8)
    p.rr(-30, 1636, W + 30, H + 30, 0, WOOD, ow=8)
    for x in range(40, W, 260):
        p.rr(x, 1670, x + 220, 1830, 14, WOOD_D, ow=5)
    # microphone on a bent stalk towards the speaker
    p.ell(770, 1596, 70, 18, (50, 50, 60), ow=6)
    p.limb([(770, 1590), (760, 1480), (690, 1430)], (70, 70, 84), 12, ow=6)
    p.rr(650, 1400, 700, 1458, 22, (40, 40, 50), ow=6)
    p.ell(770, 1592, 14, 8, (220, 60, 60), ow=0)
    # tent card with a role, not a logo
    p.poly([(190, 1600), (420, 1600), (436, 1530), (174, 1530)], (250, 246, 236), ow=6)
    p.text(305, 1567, "WITNESS", 38, INK)
    # glass of water
    p.rr(890, 1500, 950, 1598, 10, (200, 230, 250), ow=6)
    p.rr(896, 1540, 944, 1592, 8, (150, 200, 240), ow=0)
    if note:
        p.rr(70, 1858, W - 70, 1904, 23, (20, 16, 30), ow=0)
        p.text(540, 1882, note, 28, (240, 232, 214), face=REG)
    im = p.get()
    _room[k] = im
    return im


# ------------------------------------------------------------------ cards
def stamp_sprite(text, col, size=78):
    tmp = Pen(10, 10)
    tw = tmp.tlen(text, size)
    w, h = tw + 60, size * 1.5
    p = Pen(w + 30, h + 30, 15, 15)
    p.d.rounded_rectangle(p.B(0, 0, w, h), radius=18 * p.s, outline=col, width=int(10 * p.s), fill=(255, 255, 255, 225))
    p.text(w / 2, h / 2 + 3, text, size, col)
    return p.get()


def calendar(month, day, year):
    p = Pen(330, 350, 15, 15)
    p.rr(6, 10, 306, 336, 26, mix(NAVY_B, OUT, 0.5), ow=0)
    p.rr(0, 0, 300, 326, 26, PAPER, ow=8)
    p.d.rounded_rectangle(p.B(4, 4, 296, 86), radius=22 * p.s, fill=(214, 52, 66))
    p.d.rectangle(p.B(4, 60, 296, 86), fill=(214, 52, 66))
    p.line([(4, 86), (296, 86)], OUT, 6, cap=False)
    for x in (80, 220):
        p.rr(x - 10, -18, x + 10, 22, 8, (200, 200, 214), ow=5)
    p.text(150, 48, month, 46, WHITE)
    p.text(150, 192, day, 150, INK)
    p.text(150, 292, year, 34, (120, 116, 136), face=REG)
    return p.get()


_gav = {}


def gavel_sprite():
    """Gavel lying flat: head (a barrel with gold bands) on the left, handle to the pivot on the right.
    Rotate it about GAV_PIVOT: 0 = head down on the block, negative = raised."""
    if "g" not in _gav:
        p = Pen(560, 260, 0, 0)
        p.limb([(120, 130), (500, 130)], (150, 96, 56), 30, ow=8)
        p.rr(50, 50, 190, 210, 26, (118, 70, 40), ow=8)
        for y in (78, 182):
            p.rr(50, y - 10, 190, y + 10, 6, GOLD, ow=5)
        p.ell(500, 130, 20, 20, (118, 70, 40), ow=6)
        _gav["g"] = p.get()
    return _gav["g"]


GAV_PIVOT = (500, 130)


def plaque(t1, t2):
    p = Pen(10, 10)
    w = max(p.tlen(t1, 58), p.tlen(t2, 40, REG)) + 110
    p = Pen(w + 30, 190, 15, 15)
    p.rr(0, 8, w, 168, 26, mix(WOOD_D, OUT, 0.4), ow=0)
    p.rr(0, 0, w, 160, 26, WOOD, ow=8)
    p.rr(14, 14, w - 14, 146, 18, WOOD, ow=4, out=GOLD)
    p.text(w / 2, 62, t1, 58, GOLD)
    p.text(w / 2, 116, t2, 40, (250, 240, 220), face=REG)
    return p.get()


def quote_card(c, shown):
    """Paper card: header pill, big quote marks, text typed to `shown` words, source line."""
    w = 900
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    words = plain(c["text"]).split()
    size = c.get("size", 54)
    f = font(HEAVY, size)
    rows = wrap(d, " ".join(words), f, w - 150)
    lh = int(size * 1.22)
    h = 120 + len(rows) * lh + 70
    p = Pen(w + 30, h + 50, 15, 30)
    p.rr(8, 12, w + 8, h + 12, 30, mix(NAVY_B, OUT, 0.5), ow=0)
    p.rr(0, 0, w, h, 30, PAPER, ow=9)
    hdr = plain(c.get("header", ""))
    if hdr:
        hw = p.tlen(hdr, 34) + 50
        p.rr(40, -24, 40 + hw, 30, 27, (54, 70, 150), ow=6)
        p.text(40 + hw / 2, 3, hdr, 34, WHITE)
    p.text(64, 120, "“", 150, (214, 52, 66))
    left = shown
    y = 96
    for r in rows:
        rw = r.split()
        k = min(len(rw), max(0, left))
        if k:
            p.text(104, y + size * 0.4, " ".join(rw[:k]), size, INK, anchor="lm")
        left -= len(rw)
        y += lh
    if shown >= len(words):
        p.text(w - 60, y + 40, "”", 150, (214, 52, 66))
    if c.get("source"):
        p.text(104, h - 36, plain(c["source"]), 28, (120, 116, 136), face=REG, anchor="lm")
    return p.get()


def file_card(c):
    w, h = 900, 380
    p = Pen(w + 30, h + 80, 15, 60)
    folder = (236, 196, 120)
    p.rr(30, -46, 330, 20, 18, folder, ow=8)
    p.rr(0, 0, w, h, 26, folder, ow=9)
    p.text(180, -12, plain(c.get("tab", "CASE FILE")), 32, INK)
    # photo frame with a blank silhouette and a question mark: no face, no likeness
    p.rr(40, 40, 300, 340, 14, (230, 234, 242), ow=7)
    if c.get("icon") == "building":
        # a plain office block (no real logo) for a company's file
        col = tuple(c.get("icon_color", (90, 120, 200)))
        p.rr(90, 100, 250, 330, 8, col, ow=7)
        p.rr(70, 316, 270, 340, 4, mix(col, INK, 0.3), ow=0)
        for yy in range(124, 290, 40):
            for xx in (112, 156, 200):
                p.rr(xx, yy, xx + 28, yy + 24, 4, (255, 236, 160), ow=0)
        p.rr(150, 284, 190, 330, 4, mix(col, INK, 0.4), ow=0)
    else:
        p.ell(170, 150, 62, 70, (150, 156, 176), ow=0)
        p.rr(80, 222, 260, 340, 60, (150, 156, 176), ow=0)
        p.text(170, 160, "?", 96, WHITE)
    yy = 110
    for k, ln in enumerate(wrap(p.d, plain(c["name"]), font(HEAVY, 62 * p.s), (w - 380) * p.s)):
        p.text(340, yy, ln, 62, INK, anchor="lm")
        yy += 70
    for ln in wrap(p.d, plain(c.get("role", "")), font(REG, 40 * p.s), (w - 380) * p.s):
        p.text(340, yy + 10, ln, 40, (90, 70, 50), face=REG, anchor="lm")
        yy += 50
    return p.get()


def claim_sticker(c):
    """Red sticker with an attributed claim, and its source on a small line under it."""
    txt, src = plain(c["claim"]), plain(c.get("claim_source", ""))
    tmp = Pen(10, 10)
    tw = max(tmp.tlen(txt, 48), tmp.tlen(src, 28, REG))
    w, h = tw + 80, 150 if src else 96
    p = Pen(w + 30, h + 30, 15, 15)
    p.rr(0, 0, w, h, 28, WHITE, ow=6)
    p.rr(8, 8, w - 8, h - 8, 22, (214, 44, 60), ow=0)
    p.text(w / 2, 52, txt, 48, WHITE)
    if src:
        p.text(w / 2, 112, src, 28, (255, 226, 226), face=REG)
    return p.get().rotate(-3, resample=Image.BICUBIC, expand=True)


def question_board(text):
    p = Pen(10, 10)
    w = max(p.tlen(plain(text), 60) + 120, 600)
    p = Pen(w + 30, 360, 15, 15)
    p.rr(0, 8, w, 328, 34, mix(NAVY_B, OUT, 0.5), ow=0)
    p.rr(0, 0, w, 320, 34, (34, 30, 60), ow=9)
    p.rr(14, 14, w - 14, 306, 24, (34, 30, 60), ow=4, out=GOLD)
    p.text(w / 2, 130, "?", 190, YEL, stroke=8)
    p.text(w / 2, 262, plain(text), 60, WHITE)
    return p.get()


# ------------------------------------------------------------------ hearing scene
DEFAULT_REACT = {
    "dates": dict(eyes="wide", mouth="open_o", pose="down", brow=1, sweat=0.2),
    "gavel": dict(eyes="shocked", mouth="wobble", pose="hold", sweat=1, brow=1, browy=-10),
    "quote": dict(eyes="closed", mouth="frown", pose="hold", sweat=0.4, brow=0.8, browy=0, lookx=0, looky=0),
    "file": dict(eyes="normal", mouth="flat", pose="hold", sweat=0.5, brow=0.6, lookx=0.7, looky=-0.7),
    "question": dict(eyes="wide", mouth="flat", pose="hold", sweat=0.3, brow=0.6, lookx=0, looky=-0.9),
}


def card_times(s):
    if "_ct" in s:
        return s["_ct"]
    out = []
    for c in s["cards"]:
        out.append(word_time(s, c["line"], c.get("word", 0)) - 0.05 if "_caps" in s else 0.0)
    out[0] = 0.0
    s["_ct"] = out
    return out


def exec_keys(s):
    if "_ekeys" in s:
        return s["_ekeys"]
    ct = card_times(s)
    keys = [dict(t=0.0, eyes="wide", mouth="open_o", pose="hold", looky=-1, hop=True)]
    for c, t in zip(s["cards"], ct):
        k = dict(DEFAULT_REACT.get(c["type"], {}))
        k.update(c.get("react", {}))
        k["t"] = t + 0.12
        keys.append(k)
        for st in c.get("stamps", []):
            if st.get("react"):
                kk = dict(st["react"]); kk["t"] = word_time(s, c["line"], st["word"]) + 0.1
                keys.append(kk)
    keys.sort(key=lambda k: k["t"])
    s["_ekeys"] = keys
    return keys


def render_card(img, s, i, c, lt, t0, t1):
    """Draw card i (shown from t0; leaves at t1)."""
    q = (lt - t0) / 0.35
    out = clamp01((lt - t1) / 0.22) if t1 is not None else 0.0
    if out >= 1:
        return
    lo = 0.8 if t0 <= 0 else 0.35          # the first card is big from frame 0 (the hook)
    sc = (lo + (1 - lo) * popscale(q, 1.8)) * (1 - 0.4 * out)
    al = 1 - out
    ty = c["type"]
    if ty == "dates":
        cache = s.setdefault("_cal", {})
        for j, dd in enumerate(c["dates"]):
            if j not in cache:
                cache[j] = calendar(*dd["date"])
            tj = t0 if j == 0 else word_time(s, c["line"], dd.get("word", 0)) - 0.05
            if lt < tj:
                continue
            qj = (lt - tj) / 0.35
            x = (290, 790)[j]
            lo = 0.8 if tj <= 0 else 0.35
            paste_c(img, cache[j], x, CARD_Y, (lo + (1 - lo) * popscale(qj, 1.8)) * (1 - 0.4 * out),
                    (-5, 5)[j] * (1 - ease(qj)), al)
        if c.get("arrow") and lt >= word_time(s, c["line"], c["arrow"]["word"]) - 0.05:
            ta = word_time(s, c["line"], c["arrow"]["word"]) - 0.05
            qa = ease((lt - ta) / 0.35)
            p = Pen(W, 300, 0, -(CARD_Y - 150))
            x0, x1 = 460, 460 + (620 - 460) * qa
            p.limb([(x0, CARD_Y + 120), (x1, CARD_Y + 120)], YEL, 16, ow=6)
            if qa > 0.6:
                p.poly([(x1 + 34, CARD_Y + 120), (x1 - 4, CARD_Y + 92), (x1 - 4, CARD_Y + 148)], YEL, ow=6)
            img.alpha_composite(p.get(), (0, CARD_Y - 150))
            if qa > 0.3:
                key = "_arrowlab"
                if key not in s:
                    tw = Pen(10, 10).tlen(plain(c["arrow"]["text"]), 44)
                    pp = Pen(tw + 90, 110, 15, 15)
                    pp.rr(0, 0, tw + 60, 76, 38, YEL, ow=7)
                    pp.text((tw + 60) / 2, 40, plain(c["arrow"]["text"]), 44, INK)
                    s[key] = pp.get()
                paste_c(img, s[key], 540, CARD_Y + 190, popscale((lt - ta - 0.1) / 0.3, 2.0), 0, al)
        for j, st in enumerate(c.get("stamps", [])):
            ts = word_time(s, c["line"], st["word"]) - 0.02
            if lt < ts:
                continue
            key = f"_stamp{j}"
            col = tuple(st.get("color", RED))
            if key not in s:
                s[key] = stamp_sprite(plain(st["text"]), col, 76)
            qs = (lt - ts) / 0.22
            x = (290, 790)[st.get("on", j)]
            paste_c(img, s[key], x, CARD_Y + 40, (2.2 - 1.2 * ease(min(1, qs))) * (1 - 0.4 * out), (-12, 10)[j % 2], al)
    elif ty == "gavel":
        key = "_plq"
        if key not in s:
            s[key] = plaque(plain(c["title"]), plain(c.get("sub", "")))
        th = word_time(s, c["line"], c.get("hit_word", 0))
        swing = clamp01((lt - (th - 0.22)) / 0.22)
        if lt < th:
            ang = lerp(-35, 0, ease(swing) ** 2)
        else:
            ang = -10 * math.exp(-(lt - th) * 7) * abs(math.sin((lt - th) * 14))
        if lt >= t0:
            bx, by = 440, CARD_Y + 150          # block centre
            p = Pen(320, 120, 160, 40)
            p.rr(-130, 0, 130, 60, 18, (118, 70, 40), ow=8)
            p.rr(-110, -14, 110, 14, 10, (150, 96, 56), ow=6)
            paste_c(img, p.get(), bx, by + 10, sc, 0, al)
            g = gavel_sprite().rotate(ang, resample=Image.BICUBIC, center=GAV_PIVOT)
            # pivot on screen so that at 0 degrees the head sits on the block
            pvx, pvy = bx + (GAV_PIVOT[0] - 120), by - 92
            gx, gy = pvx - GAV_PIVOT[0], pvy - GAV_PIVOT[1]
            paste_c(img, g, gx + g.width / 2, gy + g.height / 2, 1.0, 0, al * clamp01(q * 3))
        paste_c(img, s["_plq"], 540, CARD_Y - 110, sc, 0, al)      # over the raised gavel
        if th <= lt < th + 0.5:
            d = ImageDraw.Draw(img)
            rq = (lt - th) / 0.5
            for k in range(3):
                r = 40 + 260 * ease(rq) + 40 * k
                d.ellipse([440 - r, CARD_Y + 150 - r * 0.35, 440 + r, CARD_Y + 150 + r * 0.35], outline=WHITE,
                          width=max(1, int(10 * (1 - rq))))
        if c.get("sticker") and lt >= th + 0.25:
            key = "_gstk"
            if key not in s:
                p = Pen(10, 10); tw = p.tlen(plain(c["sticker"]), 44)
                p = Pen(tw + 100, 110, 15, 15)
                p.rr(0, 0, tw + 70, 80, 40, WHITE, ow=6)
                p.rr(8, 8, tw + 62, 72, 32, (214, 44, 60), ow=0)
                p.text((tw + 70) / 2, 42, plain(c["sticker"]), 44, WHITE)
                s[key] = p.get().rotate(6, resample=Image.BICUBIC, expand=True)
            paste_c(img, s[key], 800, CARD_Y + 120, 1.5 - 0.5 * popscale((lt - th - 0.25) / 0.3, 2.0), 0, al)
    elif ty == "quote":
        words = plain(c["text"]).split()
        tline = c.get("type_line", c["line"])   # the line the quote is spoken on, if later than the card
        a, b, ws = s["_caps"][tline]
        off = c.get("quote_from_word", 0)       # caption words before the quote ("His testimony:")
        n = 0
        for k in range(len(words)):
            if lt >= word_time(s, tline, off + k) - 0.03:
                n = k + 1
        key = f"_q{i}_{n}"
        if key not in s:
            s[key] = quote_card(c, n)
        paste_c(img, s[key], 540, CARD_Y, sc, (-1.5 if i % 2 else 1.5) * (1 - ease(q)), al)
    elif ty == "file":
        key = f"_file{i}"
        if key not in s:
            s[key] = file_card(c)
        paste_c(img, s[key], 540, CARD_Y - 30, sc, -2 * (1 - ease(q)), al)
        if c.get("claim"):
            tc = word_time(s, c["claim_line"], c.get("claim_word", 0)) - 0.05
            if lt >= tc:
                key = f"_claim{i}"
                if key not in s:
                    s[key] = claim_sticker(c)
                qc = (lt - tc) / 0.3
                paste_c(img, s[key], 600, CARD_Y + 150, (1.5 - 0.5 * popscale(qc, 2.0)) * (1 - 0.4 * out), 0, al)
    elif ty == "question":
        key = f"_qb{i}"
        if key not in s:
            s[key] = question_board(c["text"])
        wob = 2 * math.sin(lt * 5)
        paste_c(img, s[key], 540, CARD_Y, sc, wob, al)


def zoom_at(img, z, cx, cy):
    if z <= 1.001:
        return img
    cw, ch = W / z, H / z
    x0 = max(0, min(W - cw, cx - cw / 2))
    y0 = max(0, min(H - ch, cy - ch / 2))
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def shake(img, k, t):
    if k <= 0.01:
        return img
    return img.transform(img.size, Image.AFFINE, (1, 0, 14 * k * math.sin(t * 95), 0, 1, 10 * k * math.cos(t * 77)))


def render_hearing(s, lt, dur):
    img = room().convert("RGBA")
    ct = card_times(s)
    cards = s["cards"]
    for i, c in enumerate(cards):
        t0 = ct[i]
        t1 = ct[i + 1] if i + 1 < len(cards) else None
        if lt >= t0:
            render_card(img, s, i, c, lt, t0, t1)
    place(img, EXEC, pose_state(exec_keys(s), lt, {"x": 420, "y": 1360, "pose": "hold", "mouth": "flat"}), lt)
    img.alpha_composite(table_front(s.get("note", "")), (0, 1500))
    # camera: slow push on quote cards, a jolt at each gavel hit and stamp
    z = 1.0 + 0.025 * clamp01(lt / max(1.0, dur))
    img = zoom_at(img, z, W / 2, H / 2)
    for c in cards:
        if c["type"] == "gavel":
            th = word_time(s, c["line"], c.get("hit_word", 0))
            if 0 <= lt - th < 0.35:
                img = shake(img, 1 - (lt - th) / 0.35, lt)
        for st in c.get("stamps", []):
            ts = word_time(s, c["line"], st["word"])
            if 0 <= lt - ts < 0.22:
                img = shake(img, 0.5 * (1 - (lt - ts) / 0.22), lt)
    return img


def render_series_end(s, lt, dur):
    img = room().convert("RGBA")
    dim = Image.new("RGBA", (W, H), (14, 12, 30, 150))
    img.alpha_composite(dim)
    q = lt / 0.35
    if "_plate" not in s:
        s["_plate"] = plaque(plain(s.get("part", "PART 1")), plain(s.get("series_name", "")))
    paste_c(img, s["_plate"], 540, 560, 0.3 + 0.7 * popscale(q, 1.8) if q < 1 else 1.3)
    tf = word_time(s, 0, s.get("follow_word", 2)) - 0.05
    if lt >= tf:
        fq = (lt - tf) / 0.35
        if "_btn" not in s:
            txt = plain(s.get("follow", "Follow for Part 2"))
            p = Pen(10, 10); tw = p.tlen(txt, 66)
            p = Pen(tw + 160, 170, 15, 15)
            p.rr(0, 8, tw + 130, 148, 70, mix(YEL, OUT, 0.45), ow=0)
            p.rr(0, 0, tw + 130, 140, 70, YEL, ow=10)
            p.text((tw + 130) / 2, 72, txt, 66, INK)
            s["_btn"] = p.get()
        tap = tf + 0.7
        press = 1 - 0.08 * math.sin(math.pi * clamp01((lt - tap) / 0.2))
        paste_c(img, s["_btn"], 540, 820, (0.3 + 0.7 * popscale(fq, 2.0)) * press)
        if s.get("next"):
            d = ImageDraw.Draw(img)
            nq = ease((lt - tf - 0.2) / 0.3)
            d.text((540, 940 + (1 - nq) * 20), plain(s["next"]), font=font(HEAVY, 46), fill=WHITE, anchor="mm",
                   stroke_width=6, stroke_fill=OUT)
        cq = (lt - tf - 0.3) / 0.4
        if cq > 0:
            cx = lerp(1000, 760, ease(cq))
            cy = lerp(1250, 760, ease(cq)) + (10 if tap <= lt < tap + 0.15 else 0)
            p = Pen(140, 170, 40, 20)
            p.limb([(0, 0), (0, 60)], WHITE, 34, ow=8)
            p.rr(-22, 40, 70, 130, 30, WHITE, ow=8)
            for fx in (22, 44):
                p.line([(fx, 50), (fx, 80)], OUT, 5)
            paste_c(img, p.get(), cx + 30, cy + 55, 1.0, 12)
    keys = [dict(t=0.0, eyes="normal", mouth="flat", pose="hold", sweat=0.2, brow=0.4, looky=-0.6)]
    place(img, EXEC, pose_state(keys, lt, {"x": 420, "y": 1360, "pose": "hold", "mouth": "flat"}), lt)
    img.alpha_composite(table_front(s.get("note", "")), (0, 1500))
    return img


def sfx(add, s, t0, fx):
    """Sound cues for the hearing scenes; fx holds the generators from make_cartoon.make_sfx."""
    if s["kind"] == "hearing":
        ct = card_times(s)
        for c, tc in zip(s["cards"], ct):
            add(t0 + tc, fx["pop"](), 0.7)
            if c["type"] == "dates":
                for j, dd in enumerate(c["dates"][1:], 1):
                    add(t0 + word_time(s, c["line"], dd.get("word", 0)) - 0.05, fx["pop"](), 0.6)
                for st in c.get("stamps", []):
                    add(t0 + word_time(s, c["line"], st["word"]), fx["hit"](), 0.55)
                if c.get("arrow"):
                    add(t0 + word_time(s, c["line"], c["arrow"]["word"]), fx["swish"](), 0.4)
            elif c["type"] == "gavel":
                th = word_time(s, c["line"], c.get("hit_word", 0))
                add(t0 + th - 0.2, fx["swish"](), 0.5)
                add(t0 + th, fx["hit"](), 1.0)
                add(t0 + th + 0.02, fx["clank"](), 0.25)
            elif c["type"] == "file" and c.get("claim"):
                add(t0 + word_time(s, c["claim_line"], c.get("claim_word", 0)), fx["sweep"](900, 300, 0.4, 3), 0.35)
            elif c["type"] == "question":
                add(t0 + tc + 0.1, fx["boing"](), 0.4)
    elif s["kind"] == "series_end":
        add(t0 + 0.05, fx["hit"](), 0.5)
        tf = word_time(s, 0, s.get("follow_word", 2))
        add(t0 + tf, fx["pop"](), 0.6)
        add(t0 + tf + 0.7, fx["pop"](), 0.7); add(t0 + tf + 0.75, fx["ding"](), 0.3)
