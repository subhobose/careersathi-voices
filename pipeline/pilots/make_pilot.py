"""CareerSaathi pilot series: spec.json -> voiced, captioned 1080x1920 Short that opens on a moving picture.

usage: python3 -I make_pilot.py spec.json out.mp4 [workdir]

Built on ../tips/make_tips.py (same fonts, voice, music bed, background and mix); the daily
pipeline is untouched. What this adds, from the faceless-channel study (2026-12-05):
  - frame 1 is a picture that moves (a phone sliding up, an offer letter tilting in), not text
  - the answer lands within ~3 s (a verdict stamp, a number that counts down)
  - one text layer: captions 2-3 words at a time, timed to the voice
  - circles and tags land on each red flag; amounts peel off and the salary counts down
  - the series name stays on screen as a badge

Spec:
  {"series": "REAL OR SCAM?", "series_color": "red"|"yellow",
   "slides": [{"kind": "phone"|"offer"|"breakdown"|"cta", "min": s,
               "lines": [[length_scale, "voice line", pause_before_s, "caption text"], ...], ...}]}
  pause_before_s and caption text are optional; give the caption when the voice needs spelling
  out ("Twelve L P A") and the screen should read "12 LPA".

Kinds
  phone    : chat on a phone that slides up from frame 0. messages [str] pop in one by one,
             a 3-2-1 countdown runs over line 0, the verdict stamp slams in as line
             verdict.line starts, then flag i is circled and tagged as line flag.line starts.
             fields: contact, status, messages, verdict {text, line}, flags [{msg, label, line}],
             outro {text, line}: a green tip banner over the dimmed chat
  offer    : offer letter that tilts in from frame 0, CTC with a marker, then "a month?" guess
             that counts down to the real figure as line `answer_line` starts.
             fields: company, title, rows [[k, v]], ctc, guess, real, answer_line
  breakdown: running monthly counter; row i flies in as line i starts and its amount comes off
             fields: label, start, rows [{label, note, amount}], end_label
  cta      : comment question, then the "Follow for more" pill as line 1 starts
             fields: question, sub, follow, follow_sub
Use *stars* for the 1-3 words that matter, as in make_tips.py.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tips"))
import make_tips as mt  # noqa: E402
from make_tips import (W, H, FPS, font, HEAVY, REG, ACCENT, WHITE, MUTED, RED, GREEN, INK, X0, X1,  # noqa: E402
                       ease, ease_back, plain, draw_rich, rich_h, background, flash, wav_dur, run, wrap, paste_scaled)

VP = mt.VP
CAP_Y = 1345
DARK = (24, 24, 32)
PAPER = (247, 245, 239)


def inr(n):
    """1234567 -> '12,34,567' (Indian grouping)."""
    s = str(int(round(abs(n))))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if n < 0 else "") + s


def beat_at(s, i):
    caps = s.get("_caps") or []
    if not caps:
        return 0.0
    i = max(0, min(i, len(caps) - 1))
    return max(0.0, caps[i][0] - 0.05)


def zoom_at(img, z, cy):
    """Zoom z around x = centre, y = cy (clamped inside the frame)."""
    if z <= 1.001:
        return img
    cw, ch = W / z, H / z
    x0 = (W - cw) / 2
    y0 = max(0, min(H - ch, cy - ch / 2))
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def stamp(text, color, size=190, angle=-10):
    """Rubber-stamp text in a box, rotated; RGBA."""
    f = font(HEAVY, size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = tmp.textlength(text, font=f)
    pad = 40
    im = Image.new("RGBA", (int(tw + 2 * pad), int(size * 1.25 + 2 * pad // 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, im.width - 6, im.height - 6], radius=26, outline=color + (255,), width=14,
                        fill=(16, 8, 10, 215))
    d.text((im.width / 2, im.height / 2 + size * 0.05), text, font=f, fill=color + (255,), anchor="mm")
    return im.rotate(angle, resample=Image.BICUBIC, expand=True)


def tag(d, x, cy, text, color=RED, size=40, a=1.0):
    """Label pill with a small pointer on its left; returns its right edge."""
    f = font(HEAVY, size)
    tw = d.textlength(text, font=f)
    h = int(size * 1.6)
    x1 = x + tw + 48
    d.rounded_rectangle([x, cy - h / 2, x1, cy + h / 2], radius=h / 2, fill=color)
    d.polygon([(x - 22, cy), (x + 8, cy - 16), (x + 8, cy + 16)], fill=color)
    d.text((x + 24, cy), text, font=f, fill=WHITE, anchor="lm")
    return x1


# ---------------- phone ----------------
PX0, PX1, PY0 = 120, 960, 250           # phone body
SX0, SX1 = PX0 + 22, PX1 - 22           # screen
HDR = 150                               # status bar + chat header height
BUB_X, BUB_W = SX0 + 26, 580
MSG_SIZE, MSG_LH = 42, 54
HDR_CX = SX1 - 100                      # countdown and the small stamp sit here, in the chat header


def phone_layout(s):
    if "_bub" in s:
        return s["_bub"]
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    y = PY0 + 22 + HDR + 34
    out = []
    for m in s["messages"]:
        th = rich_h(d, m, MSG_SIZE, BUB_W - 52, lh=MSG_LH)
        lines = mt.rich_lines(d, m, MSG_SIZE, BUB_W - 52)
        w = max(lw for _, lw in lines) + 52
        w = max(w, 200)
        h = th + 26 + 40
        out.append((BUB_X, y, BUB_X + w, y + h))
        y += h + 32
    s["_bub"] = out
    return out


def msg_time(s, i):
    return 0.12 + 0.28 * i


def draw_phone(layer, s, lt):
    d = ImageDraw.Draw(layer)
    # body and screen
    d.rounded_rectangle([PX0, PY0, PX1, H + 200], radius=80, fill=(10, 10, 14), outline=(70, 74, 92), width=5)
    d.rounded_rectangle([SX0, PY0 + 22, SX1, H + 200], radius=62, fill=(11, 20, 26))
    # wallpaper dots
    for yy in range(PY0 + 22 + HDR + 20, H, 70):
        for xx in range(SX0 + 30, SX1, 70):
            d.ellipse([xx, yy, xx + 4, yy + 4], fill=(19, 31, 38))
    # status bar + island
    top = PY0 + 22
    d.rounded_rectangle([(PX0 + PX1) / 2 - 70, top + 14, (PX0 + PX1) / 2 + 70, top + 50], radius=18, fill=(0, 0, 0))
    d.text((SX0 + 52, top + 32), "9:41", font=font(HEAVY, 30), fill=WHITE, anchor="lm")
    d.rounded_rectangle([SX1 - 92, top + 22, SX1 - 48, top + 42], radius=5, outline=WHITE, width=3)
    d.rectangle([SX1 - 88, top + 26, SX1 - 64, top + 38], fill=WHITE)
    # chat header
    hy = top + 62
    d.rectangle([SX0, hy, SX1, top + HDR], fill=(26, 36, 42))
    d.text((SX0 + 30, hy + 44), "<", font=font(HEAVY, 46), fill=WHITE, anchor="lm")
    ax = SX0 + 110
    d.ellipse([ax - 34, hy + 10, ax + 34, hy + 78], fill=(96, 110, 120))
    d.ellipse([ax - 13, hy + 20, ax + 13, hy + 46], fill=(200, 208, 214))
    d.chord([ax - 26, hy + 48, ax + 26, hy + 96], 180, 360, fill=(200, 208, 214))
    d.text((ax + 56, hy + 28), s.get("contact", ""), font=font(HEAVY, 34), fill=WHITE, anchor="lm")
    d.text((ax + 56, hy + 64), s.get("status", "online"), font=font(REG, 26), fill=(140, 200, 170), anchor="lm")
    # messages
    for i, (m, (bx0, by0, bx1, by1)) in enumerate(zip(s["messages"], phone_layout(s))):
        a = (lt - msg_time(s, i)) / 0.22
        if a <= 0:
            continue
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        bd.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=(33, 46, 54))
        bd.polygon([(bx0 - 12, by0), (bx0 + 26, by0), (bx0 + 26, by0 + 26)], fill=(33, 46, 54))
        draw_rich(bd, m, MSG_SIZE, bx0 + 26, by0 + 16, BUB_W - 52, lh=MSG_LH)
        bd.text((bx1 - 20, by1 - 14), f"10:{14 + i:02d} am", font=font(REG, 22), fill=(130, 146, 156), anchor="rs")
        sc = 0.7 + 0.3 * ease_back(a)
        piece = bl.crop((bx0 - 14, by0 - 2, bx1 + 2, by1 + 2))
        piece = piece.resize((max(1, int(piece.width * sc)), max(1, int(piece.height * sc))), Image.BILINEAR)
        layer.alpha_composite(piece, (int(bx0 - 14), int(by0 - 2 + (1 - ease(a)) * 40)))


def trace(d, box, q, col=RED, width=10):
    """Draw the first fraction q of a rounded rectangle's outline, like a marker going round it."""
    x0, y0, x1, y1 = box
    r = 30
    pts = []
    for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for k in range(10):
            a = math.radians(a0 + 9 * k)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    start = len(pts) // 8 * 7          # start near the top-left, like a hand would
    pts = pts[start:-1] + pts[:start + 1]
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal, acc, out = sum(seg) * q, 0.0, [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if acc + L >= goal:
            f = (goal - acc) / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            break
        out.append(b); acc += L
    if len(out) > 1:
        d.line(out, fill=col + (255,), width=width, joint="curve")


def verdict_time(s):
    v = s.get("verdict") or {}
    return beat_at(s, v.get("line", 1)) + 0.05


def render_phone(s, lt, dur):
    tv = verdict_time(s)
    img = background(s["_t0"] + lt, zoom=1.0 + 0.01 * lt)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_phone(layer, s, lt)
    d = ImageDraw.Draw(layer)
    bubs = phone_layout(s)
    # countdown over line 0
    if lt < tv + 0.1 and s.get("verdict"):
        t0, step = 0.3, max(0.5, (tv - 0.3) / 3)
        if lt >= t0:
            n = 3 - int((lt - t0) / step)
            if n >= 1:
                cx, cy, r = HDR_CX, PY0 + 22 + 106, 62
                q = ((lt - t0) % step) / step
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 8, 14, 230))
                d.arc([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], -90, -90 + 360 * (1 - q), fill=RED + (255,), width=12)
                sz = 80 * (1 + 0.25 * (1 - ease(q / 0.25)))
                d.text((cx, cy + 4), str(n), font=font(HEAVY, sz), fill=WHITE, anchor="mm")
    # flags: circle around the bubble, then a tag
    for fl in s.get("flags") or []:
        tf = beat_at(s, fl["line"])
        p = (lt - tf) / 0.35
        if p <= 0:
            continue
        bx0, by0, bx1, by1 = bubs[fl["msg"]]
        trace(d, (bx0 - 16, by0 - 12, bx1 + 16, by1 + 12), ease(p))
        pa = (lt - tf - 0.25) / 0.25
        if pa > 0:
            tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            cy = by0 + 4                      # tag sits on the bubble's top-right corner
            tx = min(bx1 - 40, X1 + 30 - 48 - ImageDraw.Draw(tl).textlength(plain(fl["label"]), font=font(HEAVY, 40)))
            x1 = tag(ImageDraw.Draw(tl), tx, cy, plain(fl["label"]), size=40)
            paste_scaled(layer, tl, (tx - 26, cy - 40, x1 + 4, cy + 40), 1.25 - 0.25 * ease_back(pa))
    # verdict stamp: slams in the middle, then shrinks into the corner
    if s.get("verdict") and lt >= tv:
        v = s["verdict"]
        if "_stamp" not in s:
            s["_stamp"] = stamp(v["text"], RED if v.get("style", "bad") == "bad" else GREEN)
        st = s["_stamp"]
        p = (lt - tv) / 0.25
        m = ease((lt - tv - 1.0) / 0.45)
        sc = (1.7 - 0.7 * ease_back(p)) * (1 - 0.66 * m)
        cx = W / 2 + (HDR_CX - 20 - W / 2) * m
        cy = 760 + (PY0 + 22 + 106 - 760) * m
        piece = st.resize((max(1, int(st.width * sc)), max(1, int(st.height * sc))), Image.BILINEAR)
        layer.alpha_composite(piece, (int(cx - piece.width / 2), int(cy - piece.height / 2)))
    # closing tip banner across the chat
    ou = s.get("outro")
    if ou and lt >= beat_at(s, ou["line"]):
        a = (lt - beat_at(s, ou["line"])) / 0.3
        tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tl)
        f = font(HEAVY, 52)
        txt = plain(ou["text"])
        tw = td.textlength(txt, font=f)
        dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(dim).rectangle([SX0, PY0 + 22 + HDR, SX1, H], fill=(0, 0, 0, int(150 * ease(a))))
        layer.alpha_composite(dim)
        b0 = phone_layout(s)[0]           # over the greeting, which has no flag, so no red flag is hidden
        by = (b0[1] + b0[3]) / 2 - 52
        td.rounded_rectangle([W / 2 - tw / 2 - 44, by, W / 2 + tw / 2 + 44, by + 104], radius=52, fill=GREEN)
        td.text((W / 2, by + 54), txt, font=f, fill=(8, 30, 18), anchor="mm")
        paste_scaled(layer, tl, (W / 2 - tw / 2 - 50, by - 6, W / 2 + tw / 2 + 50, by + 110), 1.3 - 0.3 * ease_back(a))
    # phone slides up from frame 0
    off = int((1 - ease_back(lt / 0.5, 1.2)) * 700) if lt < 0.5 else 0
    img.paste(layer, (0, off), layer)
    # camera: push towards each flag in turn
    z, cy = 1.0, H / 2
    keys = [(0.0, 1.0, H / 2)]
    if s.get("verdict"):
        keys.append((tv, 1.04, 760))
    for fl in s.get("flags") or []:
        bx0, by0, bx1, by1 = bubs[fl["msg"]]
        keys.append((beat_at(s, fl["line"]), 1.05, (by0 + by1) / 2))
    for (ta, za, ca), (tb, zb, cb) in zip(keys, keys[1:] + [keys[-1]]):
        if lt >= ta:
            q = ease((lt - tb) / 0.5) if lt >= tb else 0
            z, cy = za + (zb - za) * q, ca + (cb - ca) * q
    img = zoom_at(img, z, cy)
    # shake + flash when the stamp lands
    if s.get("verdict") and 0 <= lt - tv < 0.3:
        k = 1 - (lt - tv) / 0.3
        img = img.transform(img.size, Image.AFFINE, (1, 0, 10 * k * math.sin(lt * 90), 0, 1, 7 * k * math.cos(lt * 70)))
        img = flash(img, 0.35 * (1 - (lt - tv) / 0.12))
    return img


# ---------------- offer letter ----------------
PW, PH = 860, 700


def draw_paper(s, lt):
    p = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=18, fill=PAPER)
    d.rectangle([0, 0, PW, 14], fill=(46, 80, 160))
    d.rounded_rectangle([50, 50, 120, 120], radius=14, fill=(46, 80, 160))
    d.text((85, 86), plain(s.get("company", "Y"))[:1], font=font(HEAVY, 48), fill=WHITE, anchor="mm")
    d.text((140, 85), plain(s.get("company", "")), font=font(REG, 34), fill=(70, 70, 84), anchor="lm")
    d.text((50, 170), plain(s.get("title", "OFFER LETTER")), font=font(HEAVY, 60), fill=DARK, anchor="ls")
    y = 230
    for k, v in s.get("rows") or []:
        d.text((50, y), k, font=font(REG, 32), fill=(120, 120, 134), anchor="ls")
        d.text((300, y), v, font=font(REG, 32), fill=DARK, anchor="ls")
        y += 50
    d.line([50, y, PW - 50, y], fill=(214, 210, 200), width=3)
    y += 70
    d.text((50, y), "Annual CTC", font=font(REG, 36), fill=(120, 120, 134), anchor="ls")
    # CTC with a marker that sweeps behind it
    f = font(HEAVY, 118)
    ctc = plain(s["ctc"])
    tw = d.textlength(ctc, font=f)
    base = y + 150
    q = ease((lt - 0.45) / 0.3)
    if q > 0:
        d.rounded_rectangle([40, base - 104, 40 + (tw + 30) * q, base + 20], radius=14, fill=ACCENT)
    d.text((55, base), ctc, font=f, fill=DARK, anchor="ls")
    return p


def render_offer(s, lt, dur):
    img = background(s["_t0"] + lt, zoom=1.0 + 0.012 * lt)
    paper = draw_paper(s, lt)
    a = lt / 0.55
    ang = -7 * (1 - ease_back(a, 1.4)) - 1.5 if a < 1 else -1.5
    sh = Image.new("RGBA", (PW + 80, PH + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 50, PW + 40, PH + 50], radius=18, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas = Image.new("RGBA", (PW + 80, PH + 80), (0, 0, 0, 0))
    canvas.alpha_composite(sh)
    canvas.alpha_composite(paper, (40, 40))
    rot = canvas.rotate(ang, resample=Image.BICUBIC, expand=True)
    off = (1 - ease(a)) * 900 if a < 1 else 0
    cx, cy = W / 2, 220 + PH / 2 + off
    img.paste(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)), rot)
    d = ImageDraw.Draw(img)
    # the guess, then the real figure counting down
    tg = s.get("guess_at", 1.0)
    ta = beat_at(s, s.get("answer_line", 1))
    y = 1010
    if lt >= tg:
        g = ease((lt - tg) / 0.25)
        f = font(HEAVY, 64)
        txt = plain(s["guess"])
        col = WHITE if lt < ta else MUTED
        d.text((W / 2, y + (1 - g) * 30), txt, font=f, fill=col, anchor="mm", stroke_width=4, stroke_fill=(8, 8, 16))
        if lt >= ta:
            tw = d.textlength(txt, font=f)
            k = ease((lt - ta) / 0.3)
            d.line([W / 2 - tw / 2 - 10, y, W / 2 - tw / 2 - 10 + (tw + 20) * k, y], fill=RED, width=10)
    if lt >= ta:
        k = ease((lt - ta - 0.15) / 1.1)
        val = s["start"] + (s["real"] - s["start"]) * k
        f = font(HEAVY, 120)
        txt = "₹" + inr(val)
        pop = 1 + 0.1 * (1 - ease((lt - ta - 1.25) / 0.2)) if lt > ta + 1.25 else 1
        f = font(HEAVY, 120 * pop)
        d.text((W / 2, 1140), txt, font=f, fill=ACCENT, anchor="mm", stroke_width=6, stroke_fill=(8, 8, 16))
    return img


# ---------------- breakdown ----------------
def render_breakdown(s, lt, dur):
    img = background(s["_t0"] + lt, zoom=1.0 + 0.01 * lt)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rows = s["rows"]
    # running counter
    val = s["start"]
    for i, r in enumerate(rows):
        t = beat_at(s, i) + 0.35
        val += r["amount"] * ease((lt - t) / 0.45)
    d.text((W / 2, 230), plain(s.get("label", "")), font=font(REG, 42), fill=MUTED, anchor="mm")
    done = lt >= beat_at(s, len(rows) - 1) + 0.9
    d.text((W / 2, 345), "₹" + inr(val), font=font(HEAVY, 150), fill=ACCENT if done else WHITE, anchor="mm",
           stroke_width=6, stroke_fill=(8, 8, 16))
    if done and s.get("end_label"):
        q = ease((lt - beat_at(s, len(rows) - 1) - 0.9) / 0.3)
        tl = s["end_label"]
        f = font(HEAVY, 40)
        tw = d.textlength(tl, font=f)
        d.rounded_rectangle([W / 2 - tw / 2 - 24, 430, W / 2 - tw / 2 + 24 + tw * q + 1, 486], radius=28, fill=ACCENT)
        if q > 0.9:
            d.text((W / 2, 458), tl, font=f, fill=INK, anchor="mm")
    y, RH, RS = 520, 128, 146
    for i, r in enumerate(rows):
        t = beat_at(s, i)
        a = (lt - t) / 0.3
        if a <= 0:
            y += RS
            continue
        x = X0 + (1 - ease_back(a, 1.3)) * 700
        good = r["amount"] >= 0
        col = GREEN if good else RED
        d.rounded_rectangle([x, y, x + X1 - X0, y + RH], radius=26, fill=(22, 26, 50, 235), outline=col + (255,), width=4)
        d.text((x + 34, y + 46), plain(r["label"]), font=font(HEAVY, 50), fill=WHITE, anchor="lm")
        if r.get("note"):
            d.text((x + 34, y + 96), plain(r["note"]), font=font(REG, 34), fill=MUTED, anchor="lm")
        amt = ("₹0" if r["amount"] == 0 else "−₹" + inr(-r["amount"]) if r["amount"] < 0 else "+₹" + inr(r["amount"]))
        d.text((x + X1 - X0 - 34, y + RH / 2), amt, font=font(HEAVY, 64), fill=col, anchor="rm")
        # the amount floats up into the counter
        fq = (lt - t - 0.2) / 0.55
        if 0 < fq < 1 and r["amount"] != 0:
            fy = y + RH / 2 + (345 - y - RH / 2) * ease(fq)
            alpha = int(255 * (1 - fq))
            d.text((X1 - 34, fy), amt, font=font(HEAVY, 64), fill=col + (alpha,), anchor="rm")
        y += RS
    img.paste(layer, (0, 0), layer)
    return mt.zoom_frame(img, 1 + 0.05 * (1 - ease(lt / 0.22)))


# ---------------- cta ----------------
def render_cta(s, lt, dur):
    img = background(s["_t0"] + lt)
    d = ImageDraw.Draw(img)
    y = draw_rich(d, s["question"], 104, X0, 330, X1 - X0, color=WHITE, base=HEAVY, align="center", lh=118, stroke=4)
    if s.get("sub"):
        y = draw_rich(d, s["sub"], 58, X0, y + 20, X1 - X0, color=MUTED, align="center", lh=72)
    tf = beat_at(s, 1)
    if lt >= tf:
        a = (lt - tf) / 0.3
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        f = font(HEAVY, 72)
        txt = plain(s.get("follow", "Follow for more"))
        tw = ld.textlength(txt, font=f)
        top = y + 110
        ld.rounded_rectangle([W / 2 - tw / 2 - 50, top, W / 2 + tw / 2 + 50, top + 130], radius=65, fill=ACCENT)
        ld.text((W / 2, top + 66), txt, font=f, fill=INK, anchor="mm")
        b = top + 130
        if s.get("follow_sub"):
            b = draw_rich(ld, s["follow_sub"], 50, X0, top + 160, X1 - X0, align="center", lh=64)
        paste_scaled(img, layer, (X0 - 20, top - 10, X1 + 20, b + 10), 1.3 - 0.3 * ease_back(a))
    return mt.zoom_frame(img, 1 + 0.06 * (1 - ease(lt / 0.22)))


RENDER = {"phone": render_phone, "offer": render_offer, "breakdown": render_breakdown, "cta": render_cta}


# ---------------- overlays ----------------
def badge(img, spec, gt):
    """Series name, always on screen; drops in at frame 0."""
    d = ImageDraw.Draw(img)
    txt = spec.get("series", "")
    if not txt:
        return
    col = RED if spec.get("series_color", "red") == "red" else ACCENT
    f = font(HEAVY, 42)
    tw = d.textlength(txt, font=f)
    a = ease_back(gt / 0.35)
    y = 110 - (1 - a) * 60
    d.rounded_rectangle([W / 2 - tw / 2 - 32, y, W / 2 + tw / 2 + 32, y + 70], radius=35, fill=col)
    d.text((W / 2, y + 36), txt, font=f, fill=WHITE if col == RED else INK, anchor="mm")


_SMALL = mt._SMALL | {"a", "be", "but", "not", "if", "only", "so"}


def chunks3(words):
    """2-3 word caption chunks, split after punctuation, no lone last word."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        left = len(words) - i - 1
        end = w[-1:] in ",.?!:;"
        full = len(cur) >= 3 or (len(cur) == 2 and left == 2)
        if end or (full and not (w.lower().strip(",.?!") in _SMALL and left > 0 and len(cur) < 3)):
            out.append(cur); cur = []
    if cur:
        if len(cur) == 1 and out and len(out[-1]) < 3 and words[out[-1][-1]][-1:] not in ".?!":
            out[-1] += cur
        else:
            out.append(cur)
    return out


def caption(img, words, frac, line_dur):
    if not words:
        return
    d = ImageDraw.Draw(img)
    lens = [len(w) + 1 for w in words]
    tot = float(sum(lens))
    starts, acc = [], 0.0
    for L in lens:
        starts.append(acc / tot); acc += L
    wi = max(i for i in range(len(words)) if starts[i] <= frac) if frac > 0 else 0
    ch = next(c for c in chunks3(words) if wi in c)
    since = (frac - starts[ch[0]]) * line_dur
    size = 88 * (1 + 0.16 * (1 - ease(since / 0.12)))
    f = font(HEAVY, size)
    text = " ".join(words[i] for i in ch)
    rows = wrap(d, text, f, X1 - X0 - 40)
    y = CAP_Y - (len(rows) - 1) * 50 - (size - 88) / 2
    k = ch[0]
    for row in rows:
        x = (W - d.textlength(row, font=f)) / 2
        for w in row.split():
            d.text((x, y), w, font=f, fill=ACCENT if k == wi else WHITE, stroke_width=10, stroke_fill=(6, 6, 14))
            x += d.textlength(w + " ", font=f)
            k += 1
        y += int(size * 1.12)


# ---------------- sound ----------------
def make_sfx(path, total, slides, sr=48000):
    n = int(total * sr)
    out = np.zeros(n)
    rng = np.random.default_rng(7)

    def add(t0, sig, g=1.0):
        i = int(max(0, t0) * sr)
        m = min(len(sig), n - i)
        if m > 0:
            out[i:i + m] += g * sig[:m]

    def tone(f, d, dec):
        t = np.arange(int(d * sr)) / sr
        return np.sin(2 * np.pi * f * t) * np.exp(-t * dec)

    t = np.arange(int(0.7 * sr)) / sr
    boom = np.sin(2 * np.pi * np.cumsum(40 + 90 * np.exp(-t * 9)) / sr) * np.exp(-t * 5.5)
    tw = np.arange(int(0.32 * sr)) / sr
    env = np.minimum(1, tw / 0.24) ** 2 * np.minimum(1, (0.32 - tw) / 0.08)
    whoosh = np.convolve(rng.standard_normal(len(tw)), np.ones(24) / 24, "same") * env * 1.6
    pop, tick = tone(900, 0.12, 40), tone(1500, 0.05, 80)
    add(0, whoosh * 0.8)
    add(0.05, boom, 0.8)
    for s in slides:
        t0 = s["_t0"]
        if s is not slides[0]:
            add(t0 - 0.24, whoosh)
        k = s["kind"]
        if k == "phone":
            for i in range(len(s["messages"])):
                add(t0 + msg_time(s, i), pop, 0.35)
            if s.get("verdict"):
                tv = verdict_time(s)
                step = max(0.5, (tv - 0.3) / 3)
                for j in range(3):
                    add(t0 + 0.3 + j * step, tick, 0.5)
                add(t0 + tv, boom, 1.0)
                add(t0 + tv, tone(220, 0.5, 6) + tone(330, 0.5, 6), 0.4)
            for fl in s.get("flags") or []:
                add(t0 + beat_at(s, fl["line"]), tone(700, 0.15, 25), 0.45)
        elif k == "offer":
            add(t0 + 0.45, pop, 0.4)
            add(t0 + beat_at(s, s.get("answer_line", 1)), boom, 0.8)
        elif k == "breakdown":
            for i, _ in enumerate(s["rows"]):
                add(t0 + beat_at(s, i) + 0.35, tick, 0.6)
        elif k == "cta":
            add(t0 + beat_at(s, 1), pop, 0.4)
    st = np.stack([out, out], 1)
    st = st / max(1e-6, np.abs(st).max()) * 0.5
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def lint(slides, total):
    warn = []
    first = slides[0]["lines"][0][-1] if len(slides[0]["lines"][0]) > 3 else slides[0]["lines"][0][1]
    if len(first.split()) > 9:
        warn.append("first spoken line over 9 words")
    s = slides[0]
    if s["kind"] == "phone" and s.get("verdict") and verdict_time(s) > 3.5:
        warn.append(f"verdict lands at {verdict_time(s):.1f}s; aim for about 3s")
    if s["kind"] == "offer" and beat_at(s, s.get("answer_line", 1)) > 3.5:
        warn.append(f"answer lands at {beat_at(s, s.get('answer_line', 1)):.1f}s; aim for about 3s")
    if not 20 <= total <= 25.5:
        warn.append(f"runs {total:.1f}s; aim for 20-25s")
    for w_ in warn:
        print("PILOT WARNING:", w_, file=sys.stderr)


def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    wd = sys.argv[3] if len(sys.argv) > 3 else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    slides = spec["slides"]
    LEAD, GAP, TAIL = 0.08, 0.16, 0.15
    n = 0
    for s in slides:
        s["_lines"] = []
        for ln in s["lines"]:
            ls, txt = ln[0], ln[1]
            raw, t = f"{wd}/raw{n}.wav", f"{wd}/t{n}.wav"
            run("python3", "-I", f"{VP}/kok.py", txt, str(ls), raw)
            run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", raw, "-af",
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000",
                "-ac", "1", t)
            s["_lines"].append((t, ln[3] if len(ln) > 3 else txt, wav_dur(t), ln[2] if len(ln) > 2 else 0.0))
            n += 1
    t0, parts = 0.0, []
    for s in slides:
        s["_t0"], cur, s["_caps"] = t0, LEAD, []
        for j, (p, txt, dl, pause) in enumerate(s["_lines"]):
            if j:
                cur += GAP + pause
            s["_caps"].append((cur, cur + dl, txt.split()))
            parts.append((t0 + cur, p))
            cur += dl
        s["_dur"] = round(max(cur + TAIL, s.get("min", 0)) * FPS) / FPS
        t0 += s["_dur"]
    total = t0
    lint(slides, total)
    inputs, flt = [], []
    for k, (st, p) in enumerate(parts):
        inputs += ["-i", p]
        flt.append(f"[{k}:a]adelay={int(st * 1000)}|{int(st * 1000)}[d{k}]")
    flt.append("".join(f"[d{k}]" for k in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0,apad=whole_dur={total}[o]")
    run("ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(flt), "-map", "[o]",
        "-t", f"{total:.3f}", "-ar", "48000", "-ac", "1", f"{wd}/vo.wav")
    silent = f"{wd}/silent.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for s in slides:
        for f in range(int(round(s["_dur"] * FPS))):
            lt = f / FPS
            img = RENDER[s["kind"]](s, lt, s["_dur"]).convert("RGB")
            badge(img, spec, s["_t0"] + lt)
            d = ImageDraw.Draw(img)
            gx, sx = 6, 24
            segw = (W - 2 * sx - gx * (len(slides) - 1)) / len(slides)
            for j, s2 in enumerate(slides):
                x0 = sx + j * (segw + gx)
                d.rounded_rectangle([x0, 28, x0 + segw, 36], radius=4, fill=(60, 64, 96))
                fr = max(0.0, min(1.0, (s["_t0"] + lt - s2["_t0"]) / s2["_dur"]))
                if fr > 0:
                    d.rounded_rectangle([x0, 28, x0 + segw * fr, 36], radius=4, fill=ACCENT)
            for a, b, ws in s["_caps"]:
                if a - 0.1 <= lt < b + GAP:
                    caption(img, ws, min(0.999, max(0, (lt - a) / max(0.1, b - a))), max(0.1, b - a))
                    break
            p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    run("python3", "-I", f"{VP}/bed.py", f"{total:.3f}", f"{wd}/bedraw.wav")
    run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", f"{wd}/bedraw.wav", "-af",
        "lowpass=f=1800,aecho=0.8:0.6:90|180:0.25|0.15", f"{wd}/bed.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/vo.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
        "-ac", "2", f"{wd}/von.wav")
    make_sfx(f"{wd}/sfx.wav", total, slides)
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/von.wav", "-i", f"{wd}/bed.wav", "-i", f"{wd}/sfx.wav", "-filter_complex",
        "[1:a]aformat=channel_layouts=stereo,volume=-14dB[b];[b][0:a]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[bd];"
        "[2:a]aformat=channel_layouts=stereo,volume=-6dB[fx];"
        f"[0:a][bd][fx]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.89,apad=whole_dur={total}[a]",
        "-map", "[a]", "-t", f"{total:.3f}", "-ar", "48000", f"{wd}/mix.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", silent, "-i", f"{wd}/mix.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    print("slides", [s["_dur"] for s in slides], "total", round(total, 2),
          "answer at", round(verdict_time(slides[0]) if slides[0]["kind"] == "phone"
                             else beat_at(slides[0], slides[0].get("answer_line", 1)), 2))


if __name__ == "__main__":
    main()
