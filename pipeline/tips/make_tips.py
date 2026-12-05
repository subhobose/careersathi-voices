"""CareerSaathi tips-style Short: spec.json -> voiced, captioned 1080x1920 mp4.

usage: python3 -I make_tips.py spec.json out.mp4 [workdir]

Spec (see example-resume-bullets.json):
  {"slides": [{"kind": "hook"|"chat"|"card"|"versus"|"steps"|"cta",
               "min": seconds (optional, minimum slide length),
               "lines": [[length_scale, "voice line"], ...],
               ...kind fields...}]}

Kinds
  hook  : 3-6 word hook that slams in word by word from frame 0, plus an optional example card
          fields: big, card {style: bad|good|plain, label, text}, card_at (default 0.9),
                  fx: list of extra hook effects, any of "rec" (camera REC + viewfinder,
                  good for drama), "glitch" (RGB split at the start and on the card), "scan"
                  (light bar running down, good for tips). Always on: crash zoom on the
                  background, flash, light sweep, spotlight and the marker on the key word.
  chat  : chat window; user prompt types on, optional AI reply bubble appears
          fields: step ("STEP 1"), title, prompt, reply
  card  : one result card (bad/good/plain) with a title
          fields: step, title, card {style, label, text}, note
  versus: drama/conspiracy format, two stacked boxes
          fields: step, title, known {label, items[]}, rumour {label, items[]}
  steps : short numbered checklist
          fields: step, title, items [..]
  cta   : 1-2 s close, fields: big, sub. sub is the follow line and must say what they get,
          tied to this Reel, 6 words max: "Follow for AI myths, busted", never a bare "Follow X"

Two fonts only (user rule, 2026-12-04): HEAVY (Inter Display Black) for headlines, the hook,
captions and highlighted words; REG (Inter Medium) for everything else. Mark the words
that matter with *stars* in any on-screen text: "Is your phone *listening*?". On a hook the
starred word gets a yellow marker that sweeps behind it; elsewhere starred words turn bold
and yellow. 1 to 3 starred words per screen; the renderer prints STYLE WARNING otherwise.

Voice: Kokoro (af_heart) via ../voice-pipeline/kok.py, model in /tmp/kokoro/.
Every spoken line is shown as a caption with the current word highlighted.
Reveal rule: one idea per screen, points appear one by one as the voice reaches them
(steps item i with spoken line i, versus boxes with lines 1 and 2, card notes with the last
line, the hook card at card_at seconds, default 0.9). Keep 20 words or fewer on screen,
3 points max, 6 words per point; the renderer prints TEXT WARNING lines otherwise.
Sound: a low hit on frame 0, a pop when the hook card lands and a whoosh on each slide change.
"""
import json, math, os, random, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
VP = os.path.join(HERE, "..", "voice-pipeline")
W, H, FPS = 1080, 1920, 30
_FD = "/usr/share/fonts/opentype/inter/"
# exactly two fonts
_BF = os.path.join(HERE, "fonts") + "/"   # bundled copies, so any machine renders the same
HEAVY = next(p for p in [_BF + "InterDisplay-Black.otf", _FD + "InterDisplay-Black.otf", _FD + "Inter-Black.otf", _FD + "Inter-ExtraBold.otf",
                         _FD + "Inter-Bold.otf"] if os.path.exists(p))
REG = next(p for p in [_BF + "Inter-Medium.otf", _FD + "Inter-Medium.otf", _FD + "Inter-Regular.otf"] if os.path.exists(p))
ACCENT = (255, 196, 61)
WHITE = (245, 245, 250)
MUTED = (170, 176, 196)
RED = (255, 92, 92)
GREEN = (72, 220, 140)
PANEL = (22, 26, 50)
INK = (16, 16, 26)
# safe area: keep text inside x 80..1000, y 120..1500 (Shorts/Reels UI covers the rest)
X0, X1 = 80, 1000
CAP_Y = 1235          # captions: one short chunk, above the app buttons
BAND = (190, 1140)    # content is centred in this band

_fc = {}
def font(path, size):
    k = (path, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, int(size))
    return _fc[k]

def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

def ease_back(x, s=1.9):
    """0 -> 1 with a small overshoot, for slams and punches."""
    x = max(0.0, min(1.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

# ---------- rich text: *starred* words are highlights ----------
def plain(t):
    return str(t or "").replace("*", "")

def rich(text):
    """'Is your *phone* listening?' -> [[('Is',F)], [('your',F)], [('phone',T)], [('listening?',F)]].
    A word is a list of pieces so '*fake*.' keeps its full stop."""
    words, glue = [], False
    for i, seg in enumerate(str(text or "").split("*")):
        if not seg:
            continue
        hi = i % 2 == 1
        for j, p in enumerate(seg.split(" ")):
            if not p:
                continue
            if j == 0 and glue and words:
                words[-1].append((p, hi))
            else:
                words.append([(p, hi)])
        glue = not seg.endswith(" ")
    return words

def _wlen(d, word, size, base, hib):
    return sum(d.textlength(p, font=font(hib if hi else base, size)) for p, hi in word)

def rich_lines(d, text, size, maxw, base=REG, hib=HEAVY):
    space = d.textlength(" ", font=font(base, size))
    out, cur, cw = [], [], 0.0
    for w in rich(text):
        ww = _wlen(d, w, size, base, hib)
        if cur and cw + space + ww > maxw:
            out.append((cur, cw)); cur, cw = [w], ww
        else:
            cw = ww if not cur else cw + space + ww
            cur.append(w)
    if cur:
        out.append((cur, cw))
    return out

def draw_rich(d, text, size, x, y, maxw, color=WHITE, hicolor=ACCENT, base=REG, hib=HEAVY,
              align="left", lh=None, stroke=0, limit=None):
    """Draw text with *highlights* in the bold font; returns the y below the last line.
    limit: only the first `limit` characters (for typing effects)."""
    lh = lh or int(size * 1.25)
    space = d.textlength(" ", font=font(base, size))
    left = 10 ** 9 if limit is None else limit
    for words_, lw in rich_lines(d, text, size, maxw, base, hib):
        xx = x if align == "left" else x + (maxw - lw) / 2
        for w in words_:
            for p, hi in w:
                f = font(hib if hi else base, size)
                if left <= 0:
                    break
                q = p[:left]; left -= len(p)
                d.text((xx, y + int(size * 0.93)), q, font=f, fill=hicolor if hi else color, anchor="ls",
                       stroke_width=stroke, stroke_fill=(8, 8, 16))
                xx += d.textlength(p, font=f)
            left -= 1
            xx += space
        y += lh
    return y

def rich_h(d, text, size, maxw, base=REG, hib=HEAVY, lh=None):
    return len(rich_lines(d, text, size, maxw, base, hib)) * (lh or int(size * 1.25))

# ---------- background and overlays ----------
_bg_base = None
_vig = None
def _base():
    global _bg_base, _vig
    if _bg_base is None:
        _bg_base = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(_bg_base)
        for y in range(0, H, 4):
            k = y / H
            d.rectangle([0, y, W, y + 4], fill=(int(12 + 14 * k), int(14 + 6 * k), int(28 + 30 * k)))
        # faint tech grid: makes zooms and pans visible
        for x in range(-30, W + 90, 90):
            d.line([x, 0, x, H], fill=(27, 30, 54), width=2)
        for y in range(0, H + 90, 90):
            d.line([0, y, W, y], fill=(27, 30, 54), width=2)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
        _vig = Image.fromarray(np.clip((r - 0.45) / 0.55, 0, 1) ** 1.6 * 190).convert("L")
    return _bg_base

def background(t, zoom=1.0, cx=0.5, cy=0.5):
    base = _base()
    glow = Image.new("RGB", (W // 8, H // 8))
    g = ImageDraw.Draw(glow)
    for i, col in enumerate([(70, 50, 170), (25, 110, 160), (170, 100, 35)]):
        gx = W / 16 + math.sin(t * 0.4 + i * 2.1) * W / 20 + i * W / 24
        gy = H / 16 + math.cos(t * 0.3 + i * 1.7) * H / 20 + i * H / 28
        r = 34 + 7 * math.sin(t * 0.7 + i)
        g.ellipse([gx - r, gy - r, gx + r, gy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(20)).resize((W, H))
    img = Image.blend(base, Image.composite(glow, base, glow.convert("L")), 0.32)
    if zoom > 1.001:
        cw, ch = W / zoom, H / zoom
        x0, y0 = (W - cw) * cx, (H - ch) * cy
        img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    img.paste((0, 0, 0), (0, 0, W, H), _vig)
    return img

_spot = None
def spotlight(img, cx, cy, k):
    """Warm glow behind the hook text; k 0..1."""
    global _spot
    if _spot is None:
        yy, xx = np.mgrid[0:760, 0:1100].astype(np.float32)
        r = np.sqrt(((xx - 550) / 550) ** 2 + ((yy - 380) / 380) ** 2)
        _spot = Image.fromarray(np.clip(1 - r, 0, 1) ** 2 * 255).convert("L")
    m = _spot.point(lambda v: int(v * 0.42 * k))
    img.paste((255, 170, 50), (int(cx - 550), int(cy - 380)), m)

_band = None
def sweep(img, p):
    """Diagonal light band crossing the frame, p 0..1."""
    global _band
    if p <= 0 or p >= 1:
        return
    if _band is None:
        yy, xx = np.mgrid[0:H, 0:4 * W].astype(np.float32)
        u = xx - yy * 0.35 - 2 * W
        _band = Image.fromarray(np.exp(-(u / 70) ** 2) * 80).convert("L")
    xc = -0.35 * H - 200 + p * (W + 0.35 * H + 400)
    o = int(2 * W - xc)
    img.paste((255, 255, 255), (0, 0, W, H), _band.crop((o, 0, o + W, H)))

_flash = None
def flash(img, a):
    global _flash
    if a <= 0:
        return img
    if _flash is None:
        _flash = Image.new("RGB", (W, H), (255, 244, 220))
    return Image.blend(img, _flash, min(0.6, a))

def glitch(img, seed, amt):
    """RGB split plus a few torn horizontal slices."""
    if amt <= 0:
        return img
    r, g, b = img.split()
    dx = int(18 * amt)
    img = Image.merge("RGB", (ImageChops.offset(r, dx, 0), g, ImageChops.offset(b, -dx, 0)))
    rnd = random.Random(seed)
    for _ in range(4):
        y = rnd.randrange(150, H - 500); h = rnd.randrange(12, 70); sh = rnd.randrange(-50, 50)
        strip = img.crop((0, y, W, y + h))
        img.paste(strip, (int(sh * amt), y))
    return img

_scanm = None
def scanline(img, d, p):
    global _scanm
    if p <= 0 or p >= 1:
        return
    if _scanm is None:
        _scanm = Image.fromarray(np.linspace(0, 110, 60)[:, None].repeat(W, 1).astype(np.uint8)).convert("L")
    y = int(120 + ease(p) * (H - 520))
    img.paste((255, 210, 90), (0, y - 60, W, y), _scanm)
    d.rectangle([0, y, W, y + 3], fill=(255, 236, 170))

def rec_overlay(d, lt):
    """Camera viewfinder: blinking REC, running timecode, corner brackets."""
    y = 150
    if int(lt * 2) % 2 == 0:
        d.ellipse([X0, y + 6, X0 + 30, y + 36], fill=(240, 40, 50))
    f = font(REG, 38)
    d.text((X0 + 46, y), "REC", font=f, fill=WHITE)
    fr = int(lt * FPS)
    tc = f"00:00:{fr // FPS:02d}:{fr % FPS:02d}"
    d.text((X1 - d.textlength(tc, font=f), y), tc, font=f, fill=WHITE)
    L, wdt = 70, 6
    for (x, yy, sx, sy) in [(56, 120, 1, 1), (W - 56, 120, -1, 1), (56, 1270, 1, -1), (W - 56, 1270, -1, -1)]:
        d.line([x, yy, x + sx * L, yy], fill=(235, 235, 240), width=wdt)
        d.line([x, yy, x, yy + sy * L], fill=(235, 235, 240), width=wdt)

def zoom_frame(img, z):
    if z <= 1.001:
        return img
    cw, ch = W / z, H / z
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

def paste_scaled(img, layer, box, sc):
    """Paste the RGBA layer's box onto img, scaled sc around the box centre."""
    x0, y0, x1, y1 = [int(v) for v in box]
    piece = layer.crop((x0, y0, x1, y1))
    if abs(sc - 1) > 0.005:
        piece = piece.resize((max(1, int((x1 - x0) * sc)), max(1, int((y1 - y0) * sc))), Image.BILINEAR)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    img.paste(piece, (int(cx - piece.width / 2), int(cy - piece.height / 2)), piece)

# ---------- building blocks ----------
def icon(d, kind, cx, cy, r):
    if kind == "bad":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
        k = r * 0.45
        d.line([cx - k, cy - k, cx + k, cy + k], fill=WHITE, width=max(4, r // 4))
        d.line([cx - k, cy + k, cx + k, cy - k], fill=WHITE, width=max(4, r // 4))
    elif kind == "good":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN)
        d.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.38)],
               fill=(10, 30, 20), width=max(4, r // 4), joint="curve")

def card(d, c, y, appear=1.0, strike=0.0, build=1.0):
    """Draw an example card; returns bottom y. build 0..1 types the text in word by word."""
    style = c.get("style", "plain")
    col = {"bad": RED, "good": GREEN}.get(style, (90, 100, 150))
    size, lh = 62, 80
    lines = rich_lines(d, c["text"], size, X1 - X0 - 120)
    h = 112 + len(lines) * lh + 34
    y += int((1 - ease(appear)) * 60)
    d.rounded_rectangle([X0, y, X1, y + h], radius=34, fill=PANEL, outline=col, width=5)
    if c.get("label"):
        d.text((X0 + 40, y + 32), plain(c["label"]).upper(), font=font(HEAVY, 36), fill=col)
    icon(d, style, X1 - 60, y + 54, 30)
    n = len(plain(c["text"]))
    draw_rich(d, c["text"], size, X0 + 40, y + 100, X1 - X0 - 120, lh=lh,
              limit=None if build >= 1 else _word_cut(plain(c["text"]), ease(build)))
    if strike > 0 and style == "bad":
        yy = y + 100
        for _, lw in lines:
            d.line([X0 + 36, yy + 46, X0 + 44 + lw * min(1, strike), yy + 46], fill=RED, width=7)
            yy += lh
    return y + h

def _word_cut(text, f):
    """Character count that shows whole words only, about fraction f of the text."""
    k = int(len(text) * f)
    if k >= len(text):
        return len(text)
    sp = text.rfind(" ", 0, k + 1)
    return max(0, sp)

def header(d, step, title, lt):
    y = 170
    if step:
        f = font(HEAVY, 36)
        w = d.textlength(plain(step), font=f)
        d.rounded_rectangle([X0, y, X0 + w + 48, y + 62], radius=31, fill=ACCENT)
        d.text((X0 + 24, y + 12), plain(step), font=f, fill=INK)
        y += 96
    if title:
        y = draw_rich(d, title, 90, X0, y, X1 - X0, base=HEAVY, lh=102, stroke=3)
    return y + 30

def beat(s, i, n, dur):
    """When reveal i of n starts: on the voice line that talks about it.
    If the slide has at least n spoken lines, item i appears as line i starts;
    otherwise reveals are spread evenly across the spoken part of the slide."""
    caps = s.get("_caps") or []
    if i == 0:
        return 0.0
    if len(caps) >= n:
        return max(0.0, caps[i][0] - 0.05)
    a = caps[0][0] if caps else 0.0
    b = caps[-1][1] if caps else dur
    return a + i * max(0.4, (b - a)) / n

# ---------- the hook ----------
HOOK_SIZE, HOOK_Y = 136, 300
STAGGER, SLAM = 0.05, 0.18

def hook_words(d, s):
    """Final layout of the hook: [(pieces, x, baseline, width)] in reading order."""
    if "_hw" in s:
        return s["_hw"]
    lh = int(HOOK_SIZE * 1.08)
    space = d.textlength(" ", font=font(HEAVY, HOOK_SIZE))
    out, y = [], s.get("_hy", HOOK_Y)
    for words_, lw in rich_lines(d, s["big"], HOOK_SIZE, X1 - X0, HEAVY, HEAVY):
        x = X0 + (X1 - X0 - lw) / 2
        for w in words_:
            ww = _wlen(d, w, HOOK_SIZE, HEAVY, HEAVY)
            out.append((w, x, y + int(HOOK_SIZE * 0.93), ww))
            x += ww + space
        y += lh
    s["_hw"], s["_hb"] = out, y
    return out

def draw_hook(img, d, s, lt):
    ws = hook_words(d, s)
    starred = "*" in s["big"]
    # consecutive starred words on one line share one marker, swept after the last one lands
    runs, cur = [], None
    for k, (pieces, x, base, ww) in enumerate(ws):
        if any(h for _, h in pieces):
            if cur and cur["base"] == base and cur["last"] == k - 1:
                cur["x1"], cur["last"] = x + ww, k
            else:
                cur = {"base": base, "x0": x, "x1": x + ww, "first": k, "last": k}
                runs.append(cur)
        else:
            cur = None
    run_of = {}
    for r in runs:
        land = r["last"] * STAGGER + SLAM
        r["q"] = ease((lt - land - 0.05) / 0.25)
        r["dx"] = 8 * math.sin(lt * 70) * max(0.0, 1 - (lt - land) / 0.35) if lt > land else 0
        if r["q"] > 0:
            mx1 = r["x0"] - 16 + (r["x1"] - r["x0"] + 32) * r["q"]
            d.rounded_rectangle([r["x0"] - 16 + r["dx"], r["base"] - HOOK_SIZE * 0.80, mx1 + r["dx"],
                                 r["base"] + HOOK_SIZE * 0.16], radius=14, fill=ACCENT)
            r["edge"] = mx1
        for k in range(r["first"], r["last"] + 1):
            run_of[k] = r
    for k, (pieces, x, base, ww) in enumerate(ws):
        tk = k * STAGGER
        p = (lt - tk) / SLAM
        if p < 0:
            continue
        sc = 1.5 - 0.5 * ease_back(p)            # slams in from 1.5x, overshoots, settles
        r = run_of.get(k)
        cy = base - HOOK_SIZE * 0.36
        size = HOOK_SIZE * sc
        dx = r["dx"] if r else 0
        xx = x + ww / 2 - ww * sc / 2 + dx
        if r:
            col = INK if r["q"] > 0 and r.get("edge", 0) > x + ww / 2 else ACCENT
        else:
            col = WHITE if starred else ACCENT
        for piece, h in pieces:
            f = font(HEAVY, size)
            d.text((xx, cy + HOOK_SIZE * 0.36 * sc), piece, font=f, fill=col, anchor="ls",
                   stroke_width=0 if col == INK else 5, stroke_fill=(8, 8, 16))
            xx += d.textlength(piece, font=f)
    return s["_hb"]

def _hook_top(s):
    """Top of the hook text so the hook plus its card sit centred in BAND."""
    if "_hy" not in s:
        tmp = ImageDraw.Draw(Image.new("RGBA", (W, 10)))
        th = len(rich_lines(tmp, s["big"], HOOK_SIZE, X1 - X0, HEAVY, HEAVY)) * int(HOOK_SIZE * 1.08)
        ch = 0
        if s.get("card"):
            ch = 60 + card(ImageDraw.Draw(Image.new("RGBA", (W, H))), s["card"], 0)
            if s.get("note"):
                ch += 24 + rich_h(tmp, s["note"], 38, X1 - X0)
        s["_hy"] = int(max(BAND[0] + 40, (BAND[0] + BAND[1]) / 2 - (th + ch) / 2))
    return s["_hy"]

def render_hook(s, lt, dur):
    fx = s.get("fx") or []
    _hook_top(s)
    z = 1.05 + 0.32 * (1 - ease(lt / 0.75)) + 0.012 * lt        # crash zoom, then a slow push
    img = background(s["_t0"] + lt, zoom=z, cy=0.35)
    hb = hook_words(ImageDraw.Draw(img), s)
    spotlight(img, W / 2, (s["_hy"] + s["_hb"]) / 2, 0.75 + 0.25 * math.sin(lt * 5))
    d = ImageDraw.Draw(img)
    if "scan" in fx:
        scanline(img, d, lt / 0.9)
    y = draw_hook(img, d, s, lt) + 60
    if s.get("card"):
        ca = s.get("card_at", 0.9)
        if lt >= ca:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            b = card(ld, s["card"], y, 1.0,
                     strike=(lt - ca - 0.5) / 0.6 if s.get("strike", True) else 0)
            if s.get("note"):
                b = draw_rich(ld, s["note"], 38, X0, b + 24, X1 - X0, color=MUTED)
            pp = (lt - ca) / 0.26
            paste_scaled(img, layer, (X0 - 12, y - 12, X1 + 12, b + 12), 1.22 - 0.22 * ease_back(pp))
    if "rec" in fx:
        rec_overlay(d, lt)
    sweep(img, (lt - 0.12) / 0.55)
    if "glitch" in fx:
        ca = s.get("card_at", 0.9)
        amt = max(1 - lt / 0.18, 1 - abs(lt - ca - 0.03) / 0.08 if s.get("card") else 0)
        img = glitch(img, int(lt * FPS), amt)
    img = flash(img, 0.32 * (1 - lt / 0.12))
    return img, ImageDraw.Draw(img)

# ---------- every slide ----------
def draw_content(d, s, lt, dur):
    """Everything on a non-hook slide except the background, drawn from y=170 down."""
    k = s["kind"]
    if k == "chat":
        y = header(d, s.get("step"), s.get("title"), lt)
        fp, plh = font(REG, 46), 62
        typed = ease((lt - 0.2) / max(0.6, min(2.2, dur * 0.45)))
        prompt = plain(s["prompt"])
        lines = wrap(d, prompt, fp, X1 - X0 - 150)
        bh = 40 + len(lines) * plh + 30
        rh_all = (40 + rich_h(d, s["reply"], 50, X1 - X0 - 170, lh=66) + 70) if s.get("reply") else 0
        d.rounded_rectangle([X0 - 10, y, X1 + 10, y + 90 + bh + rh_all + 50], radius=40,
                            fill=(16, 19, 38), outline=(70, 80, 130), width=3)
        d.text((X0 + 30, y + 26), "AI chat", font=font(REG, 36), fill=MUTED)
        by = y + 90
        d.rounded_rectangle([X0 + 90, by, X1 - 20, by + bh], radius=30, fill=(48, 58, 120))
        shown, used, yy = prompt[: int(len(prompt) * typed)], 0, by + 30
        for ln in lines:
            d.text((X0 + 120, yy), shown[used: used + len(ln)], font=fp, fill=WHITE)
            used += len(ln) + 1
            yy += plh
        if typed < 1 and int(lt * 3) % 2 == 0:        # blinking cursor while typing
            d.rectangle([X0 + 120, yy - plh + 6, X0 + 124, yy - 10], fill=ACCENT)
        if s.get("reply") and typed >= 1:
            r0 = max(0.2 + max(0.6, min(2.2, dur * 0.45)) + 0.3, beat(s, 1, 2, dur))
            ra = ease((lt - r0) / 0.4)
            if ra > 0:
                ry = by + bh + 40 + int((1 - ra) * 40)
                rh = 40 + rich_h(d, s["reply"], 50, X1 - X0 - 170, lh=66) + 30
                d.rounded_rectangle([X0 + 10, ry, X1 - 110, ry + rh], radius=30, fill=(40, 44, 66))
                draw_rich(d, s["reply"], 50, X0 + 40, ry + 30, X1 - X0 - 170, lh=66,
                          limit=_word_cut(plain(s["reply"]), ease((lt - r0) / 0.7)))
    elif k == "card":
        y = header(d, s.get("step"), s.get("title"), lt)
        b = card(d, s["card"], y, (lt - 0.05) / 0.35, build=(lt - 0.15) / 0.6)
        nl = len(s.get("_caps") or [])
        if s.get("note") and lt >= (beat(s, nl - 1, nl, dur) if nl > 1 else 0.8):
            draw_rich(d, s["note"], 46, X0, b + 34, X1 - X0, color=MUTED, lh=60)
    elif k == "versus":
        # drama format: "what we know" vs "what's rumoured", stacked boxes
        y = header(d, s.get("step"), s.get("title"), lt)
        fl, size, lh = font(HEAVY, 42), 58, 74
        for col_i, (blk, col) in enumerate([(s["known"], GREEN), (s["rumour"], ACCENT)]):
            a = ease((lt - beat(s, col_i, 2, dur)) / 0.35)
            if a <= 0:
                continue
            hs = [rich_h(d, it, size, X1 - X0 - 110, lh=lh) for it in blk["items"]]
            h = 104 + sum(x + 18 for x in hs) + 20
            yy0 = y + int((1 - a) * 50)
            d.rounded_rectangle([X0, yy0, X1, yy0 + h], radius=30, fill=PANEL, outline=col, width=5)
            d.text((X0 + 36, yy0 + 30), plain(blk["label"]).upper(), font=fl, fill=col)
            yy = yy0 + 100
            for it in blk["items"]:
                d.ellipse([X0 + 40, yy + 24, X0 + 58, yy + 42], fill=col)
                yy = draw_rich(d, it, size, X0 + 80, yy, X1 - X0 - 110, lh=lh) + 18
            y = yy0 + h + 36
    elif k == "steps":
        y = header(d, s.get("step"), s.get("title"), lt)
        size, lh = 64, 80
        n = len(s["items"])
        for i, it in enumerate(s["items"]):
            a = ease((lt - beat(s, i, n, dur)) / 0.3)
            if a <= 0:
                continue
            x = X0 + int((1 - a) * 60)
            d.ellipse([x, y + 6, x + 70, y + 76], fill=ACCENT)
            num, fn = str(i + 1), font(HEAVY, 46)
            d.text((x + 35 - d.textlength(num, font=fn) / 2, y + 13), num, font=fn, fill=INK)
            y = draw_rich(d, it, size, x + 100, y, X1 - X0 - 100, lh=lh) + 44
    elif k == "cta":
        big = s["big"]
        y = draw_rich(d, big, 116, X0, 170, X1 - X0, color=WHITE if "*" in big else ACCENT,
                      base=HEAVY, align="center", lh=128, stroke=3) + 50
        if s.get("sub"):
            draw_rich(d, s["sub"], 58, X0, y, X1 - X0, align="center", lh=74)

def _centre_dy(s, dur):
    """Shift that centres the slide's finished content in BAND (worked out once per slide)."""
    if "_dy" not in s:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_content(ImageDraw.Draw(layer), s, max(dur, 30.0), max(dur, 30.0))
        bb = layer.getbbox()
        if not bb:
            s["_dy"] = 0
        else:
            dy = (BAND[0] + BAND[1]) / 2 - (bb[1] + bb[3]) / 2
            dy = min(dy, BAND[1] - bb[3])
            s["_dy"] = int(max(BAND[0] - bb[1], dy))
    return s["_dy"]

def render_slide(s, lt, dur):
    if s["kind"] == "hook":
        return render_hook(s, lt, dur)
    img = background(s["_t0"] + lt, zoom=1.0 + 0.012 * lt)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_content(ImageDraw.Draw(layer), s, lt, dur)
    img.paste(layer, (0, _centre_dy(s, dur)), layer)
    # punch-in on every slide change
    img = zoom_frame(img, 1 + 0.06 * (1 - ease(lt / 0.22)))
    return img, ImageDraw.Draw(img)

_SMALL = {"a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "your", "my", "it", "its", "is", "at", "with", "that", "who", "you"}

def caption(d, words, frac, line_dur):
    """Short caption chunks (up to 4 words, split at punctuation) that pop in as they are spoken;
    the current word is yellow. Timing follows the characters spoken, not the word count."""
    if not words:
        return
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        is_small = w.lower().strip(",.?!") in _SMALL and i + 1 < len(words)
        small = is_small and len(cur) < 5
        if (len(cur) >= 4 and not small) or w[-1:] in ",.?!:;" or \
                (len(cur) >= 3 and len(words) - i - 1 == 1 and not is_small):
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    lens = [len(w) + 1 for w in words]
    tot = float(sum(lens))
    starts, acc = [], 0.0
    for L in lens:
        starts.append(acc / tot); acc += L
    wi = max(i for i in range(len(words)) if starts[i] <= frac) if frac > 0 else 0
    ch = next(c for c in chunks if wi in c)
    since = (frac - starts[ch[0]]) * line_dur
    pop = 1 + 0.14 * (1 - ease(since / 0.12))
    size = 78 * pop
    f = font(HEAVY, size)
    text = " ".join(words[i] for i in ch)
    rows = wrap(d, text, f, X1 - X0 - 20)
    y = CAP_Y - (len(rows) - 1) * 46 - (size - 78) / 2
    k = ch[0]
    for row in rows:
        ws = row.split()
        x = (W - d.textlength(row, font=f)) / 2
        for w in ws:
            col = ACCENT if k == wi else WHITE
            d.text((x, y), w, font=f, fill=col, stroke_width=8, stroke_fill=(6, 6, 14))
            x += d.textlength(w + " ", font=f)
            k += 1
        y += int(size * 1.15)

def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()

def run(*a, **k):
    subprocess.run(list(a), check=True, **k)

def make_sfx(path, total, slides, sr=48000):
    """Hit on frame 0, pop when the hook card lands, whoosh into each slide."""
    n = int(total * sr)
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    def add(t0, sig):
        i = int(t0 * sr)
        if i < 0:
            sig, i = sig[-i:], 0
        m = min(len(sig), n - i)
        if m > 0:
            out[i:i + m] += sig[:m]
    t = np.arange(int(0.7 * sr)) / sr
    f = 40 + 90 * np.exp(-t * 9)
    boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 5.5)
    click = rng.standard_normal(len(t)) * np.exp(-t * 90) * 0.5
    add(0, 0.9 * boom + click)
    h = slides[0]
    if h.get("kind") == "hook" and h.get("card"):
        tp = np.arange(int(0.12 * sr)) / sr
        add(h.get("card_at", 0.9), 0.35 * np.sin(2 * np.pi * 900 * tp) * np.exp(-tp * 40))
    tw = np.arange(int(0.32 * sr)) / sr
    env = np.minimum(1, tw / 0.24) ** 2 * np.minimum(1, (0.32 - tw) / 0.08)
    noise = np.convolve(rng.standard_normal(len(tw)), np.ones(24) / 24, "same")
    whoosh = noise * env * 1.6
    for s in slides[1:]:
        add(s["_t0"] - 0.24, whoosh)
    st = np.stack([out, out], 1)
    st = st / max(1e-6, np.abs(st).max()) * 0.5
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype("<i2").tobytes())

# ---------- lints ----------
def lint_hook(slides):
    """Warn when the first second asks the viewer to read too much (playbook: first-second hook)."""
    h = slides[0]
    warn = []
    if h.get("kind") != "hook":
        warn.append("first slide is not a hook")
    else:
        if len(plain(h.get("big", "")).split()) > 6:
            warn.append("hook text over 6 words")
        if h.get("top"):
            warn.append("kicker line above the hook splits attention; drop 'top'")
        if h.get("card") and len(plain(h["card"].get("text", "")).split()) > 12:
            warn.append("hook card over 12 words; show the problem or payoff in a glance")
        first = h.get("lines", [[0, ""]])[0][1]
        if len(first.split()) > 9:
            warn.append("first spoken line over 9 words")
    for w_ in warn:
        print("HOOK WARNING:", w_, file=sys.stderr)
    return warn

def words(*xs):
    return sum(len(plain(x).split()) for x in xs if x)

def lint_text(slides):
    """User rule (2026-12-03): one idea per screen, little text, points revealed one by one."""
    warn = []
    for n, s in enumerate(slides, 1):
        k = s.get("kind")
        c = s.get("card") or {}
        items = s.get("items") or []
        if k == "versus":
            items = s["known"]["items"] + s["rumour"]["items"]
        if k == "chat":
            if words(s.get("prompt")) > 30:
                warn.append(f"slide {n}: prompt over 30 words")
            if words(s.get("title"), s.get("reply")) > 14:
                warn.append(f"slide {n}: title + reply over 14 words")
        else:
            total = words(s.get("top"), s.get("big"), s.get("sub"), s.get("title"), c.get("label"), c.get("text"),
                          s.get("note"), *items,
                          *(s[x]["label"] for x in ("known", "rumour") if k == "versus"))
            if total > 20:
                warn.append(f"slide {n}: {total} words on screen (max 20)")
        if c and words(c.get("text")) > 14:
            warn.append(f"slide {n}: card text over 14 words")
        if len(items) > 3:
            warn.append(f"slide {n}: more than 3 points; split the slide")
        for it in items:
            if words(it) > 6:
                warn.append(f"slide {n}: point over 6 words: {plain(it)[:40]}")
    for w_ in warn:
        print("TEXT WARNING:", w_, file=sys.stderr)
    return warn

def _texts(s):
    k, c = s.get("kind"), s.get("card") or {}
    xs = [s.get("big"), s.get("sub"), s.get("title"), s.get("note"), s.get("reply"), c.get("text")]
    xs += s.get("items") or []
    if k == "versus":
        xs += s["known"]["items"] + s["rumour"]["items"]
    return [str(x) for x in xs if x]

def lint_style(slides):
    """User rule (2026-12-04): two fonts, bold only for what matters."""
    warn = []
    h = slides[0]
    if h.get("kind") == "hook" and "*" not in h.get("big", ""):
        warn.append("hook has no *key word*; star the one word that makes people stay")
    for n, s in enumerate(slides, 1):
        ts = _texts(s)
        if any(t.count("*") % 2 for t in ts):
            warn.append(f"slide {n}: unpaired * in on-screen text")
        hi = sum(sum(1 for w in rich(t) if any(x for _, x in w)) for t in ts)
        if hi > 3:
            warn.append(f"slide {n}: {hi} highlighted words (max 3), bold stops standing out")
    # user rule (2026-12-04): the end card says what following gets you, never a bare "Follow X"
    c = slides[-1]
    if c.get("kind") == "cta":
        sub = plain(c.get("sub", "")).strip()
        if not sub:
            warn.append("end card has no follow line; say what they get, e.g. 'Follow for AI myths, busted'")
        elif "follow" in sub.lower() and not re.search(r"\bfollow\b.*?\bfor\b(\s+\S+){3,}", sub, re.I):
            warn.append(f"end card follow line '{sub}' doesn't say what they get; use 'Follow for <what, tied to this Reel>'")
        if len(sub.split()) > 6:
            warn.append(f"end card follow line over 6 words; keep it short: 'Follow for AI myths, busted'")
    for w_ in warn:
        print("STYLE WARNING:", w_, file=sys.stderr)
    return warn

def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    wd = sys.argv[3] if len(sys.argv) > 3 else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    slides = spec["slides"]
    lint_hook(slides)
    lint_text(slides)
    lint_style(slides)
    LEAD, GAP, TAIL = 0.08, 0.18, 0.15   # tighter than the news pipeline: no dead air
    # 1) voice each line, trim edge silence
    n = 0
    for s in slides:
        s["_lines"] = []
        for ls, txt in s["lines"]:
            raw, t = f"{wd}/raw{n}.wav", f"{wd}/t{n}.wav"
            run("python3", "-I", f"{VP}/kok.py", txt, str(ls), raw)
            run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", raw, "-af",
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000",
                "-ac", "1", t)
            s["_lines"].append((t, txt, wav_dur(t)))
            n += 1
    # 2) timeline: per-line start/end, slide durations (respecting min)
    t0, parts = 0.0, []
    for i, s in enumerate(slides):
        s["_t0"] = t0
        cur = LEAD
        s["_caps"] = []
        for j, (p, txt, dl) in enumerate(s["_lines"]):
            if j:
                cur += GAP
            s["_caps"].append((cur, cur + dl, txt.split()))
            parts.append((t0 + cur, p))
            cur += dl
        dur = max(cur + TAIL, s.get("min", 0))
        s["_dur"] = round(dur * FPS) / FPS
        t0 += s["_dur"]
    total = t0
    # 3) voice track: place each line at its start time
    inputs, flt = [], []
    for k, (st, p) in enumerate(parts):
        inputs += ["-i", p]
        flt.append(f"[{k}:a]adelay={int(st * 1000)}|{int(st * 1000)}[d{k}]")
    mix = "".join(f"[d{k}]" for k in range(len(parts)))
    flt.append(f"{mix}amix=inputs={len(parts)}:normalize=0,apad=whole_dur={total}[o]")
    run("ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(flt), "-map", "[o]",
        "-t", f"{total:.3f}", "-ar", "48000", "-ac", "1", f"{wd}/vo.wav")
    # 4) frames
    silent = f"{wd}/silent.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for s in slides:
        nf = int(round(s["_dur"] * FPS))
        for f in range(nf):
            lt = f / FPS
            img, d = render_slide(s, lt, s["_dur"])
            # progress bar
            # story-style segments: one per slide, so viewers see how short it is
            gx, sx = 6, 24
            segw = (W - 2 * sx - gx * (len(slides) - 1)) / len(slides)
            for j, s2 in enumerate(slides):
                x0 = sx + j * (segw + gx)
                d.rounded_rectangle([x0, 28, x0 + segw, 36], radius=4, fill=(60, 64, 96))
                fr = 1.0 if s2["_t0"] + s2["_dur"] <= s["_t0"] + lt else max(0.0, (s["_t0"] + lt - s2["_t0"]) / s2["_dur"])
                if fr > 0:
                    d.rounded_rectangle([x0, 28, x0 + segw * min(1.0, fr), 36], radius=4, fill=ACCENT)
            for a, b, words in s["_caps"]:
                if a - 0.1 <= lt < b + GAP:
                    caption(d, words, min(0.999, max(0, (lt - a) / max(0.1, b - a))), max(0.1, b - a))
                    break
            p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    # 5) music bed + mix (same levels as the news pipeline)
    run("python3", "-I", f"{VP}/bed.py", f"{total:.3f}", f"{wd}/bedraw.wav")
    run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", f"{wd}/bedraw.wav", "-af",
        "lowpass=f=1800,aecho=0.8:0.6:90|180:0.25|0.15", f"{wd}/bed.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/vo.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
        "-ac", "2", f"{wd}/von.wav")
    make_sfx(f"{wd}/sfx.wav", total, slides)
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/von.wav", "-i", f"{wd}/bed.wav", "-i", f"{wd}/sfx.wav", "-filter_complex",
        f"[1:a]aformat=channel_layouts=stereo,volume=-14dB[b];[b][0:a]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[bd];"
        f"[2:a]aformat=channel_layouts=stereo,volume=-6dB[fx];"
        f"[0:a][bd][fx]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.89,apad=whole_dur={total}[a]",
        "-map", "[a]", "-t", f"{total:.3f}", "-ar", "48000", f"{wd}/mix.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", silent, "-i", f"{wd}/mix.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    print("slides", [s["_dur"] for s in slides], "total", round(total, 2))

if __name__ == "__main__":
    main()
