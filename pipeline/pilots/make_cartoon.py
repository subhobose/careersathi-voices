"""CareerSaathi pilot series, cartoon version: spec.json -> voiced, captioned 1080x1920 cartoon Short.

usage: python3 -I make_cartoon.py spec.json out.mp4 [workdir] [--reuse-voice]
       PREVIEW="0.5,1.2,3.1" python3 -I make_cartoon.py ...   (writes those frames as PNGs, no video)

Same spec format, voice (Kokoro af_heart), music bed and mix as make_pilot.py; the daily
pipeline (../tips/make_tips.py) is untouched. What changes is the picture: a cartoon world
drawn by toon.py, with a job seeker who reacts to every beat and a shady "HR" scammer.

Scenes
  phone    : evening room. A cartoon phone pops in on frame 0 and the seeker jumps in below it.
             Messages pop in; the seeker gets rupee eyes at the money line. An alarm clock counts
             3-2-1, then a comic "SCAM!" burst slams in at the verdict and the seeker panics.
             The scammer pops up; each red flag gets a marker loop and a sticker while he sweats.
             Outro: a cage drops on him and a green "Report: call 1930" sticker lands.
  offer    : day room. An offer letter pops in with sparkles, the CTC gets a marker sweep, the seeker
             cheers with star eyes and dreams of the guess. At the answer the dream pops, a board
             drops and rolls to the real figure, the letter droops and the seeker's face falls.
  breakdown: a counter board, a money jar whose level drops, and a cartoon object per cut
             (row "icon": target, piggy, hourglass, shield, coin); notes fly from the jar to it.
  cta      : the seeker waves under a speech bubble with the question; the "Follow for more"
             button springs in and a cartoon cursor taps it.
  hearing, series_end: a hearing room for news-story series; see hearing.py.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tips"))
import make_tips as mt  # noqa: E402
import make_pilot as mp  # noqa: E402
import toon  # noqa: E402
try:  # hearing-room scenes for news series; optional, so the daily run works with only the three files
    import hearing  # noqa: E402
except ImportError:
    hearing = None
from make_tips import W, H, FPS, font, HEAVY, REG, ease, ease_back, plain, draw_rich, wav_dur, run, wrap  # noqa: E402
from make_pilot import inr, beat_at, chunks3, msg_time, verdict_time  # noqa: E402
from toon import Pen, OUT, WHITE, PAPER, YEL, RED, GRN, Character, pose_state, place, room_frame, mix, star_pts, clamp01  # noqa: E402

VP = mt.VP
INK = (28, 22, 44)
CUR = "₹"          # spec "currency"; "₹" keeps Indian digit grouping, anything else gets 1,000,000 grouping


def money(n):
    """Digits of an amount in the spec's currency style, no sign: 120000 -> '1,20,000' (₹) or '120,000'."""
    if CUR == "₹":
        return inr(abs(n))
    return f"{int(round(abs(n))):,}"
CAP_Y = 1078
CAP_SIZE = 80


def lerp(a, b, q):
    return a + (b - a) * q


def popscale(q, s=1.8):
    return ease_back(q, s) if q < 1 else 1.0


def paste_c(frame, im, cx, cy, sc=1.0, rot=0.0, alpha=1.0):
    """Composite an RGBA sprite centred at (cx, cy), scaled and rotated."""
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
    if x >= 0 and y >= 0 and x + im.width <= frame.width and y + im.height <= frame.height:
        frame.alpha_composite(im, (x, y))
    else:
        frame.paste(im, (x, y), im) if False else _paste_clip(frame, im, x, y)


def _paste_clip(frame, im, x, y):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(frame.width, x + im.width), min(frame.height, y + im.height)
    if x1 <= x0 or y1 <= y0:
        return
    frame.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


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


# ------------------------------------------------------------------ shared props
def sticker(text, col, size=40, rot=0, fg=WHITE):
    """Label sticker: coloured pill, white border, dark outline; RGBA."""
    tmp = Pen(10, 10)
    tw = tmp.tlen(text, size)
    w, h = tw + 64, size * 1.75
    p = Pen(w + 30, h + 30, 15, 15)
    p.rr(0, 0, w, h, h / 2, WHITE, ow=6)
    p.rr(8, 8, w - 8, h - 8, h / 2 - 8, col, ow=0)
    p.text(w / 2, h / 2 + 2, text, size, fg)
    im = p.get()
    return im.rotate(rot, resample=Image.BICUBIC, expand=True) if rot else im


_burst = {}


def burst(text, col=RED, w=760, h=500):
    """Comic starburst with a word in it; cached."""
    k = (text, col, w, h)
    if k not in _burst:
        p = Pen(w, h, w / 2, h / 2)
        jit = [1.0, 0.86, 1.08, 0.9, 0.97, 1.1, 0.88, 1.02]
        p.poly(star_pts(0, 0, w * 0.48, n=14, inner=0.72, sx=1.0, sy=h / w, jitter=jit, rot=-80), YEL, ow=12)
        p.poly(star_pts(0, 0, w * 0.37, n=14, inner=0.76, sx=1.0, sy=h / w, jitter=jit[::-1], rot=-70), col, ow=0)
        p.text(0, 8, text, 150, WHITE, stroke=10)
        _burst[k] = p.get().rotate(-8, resample=Image.BICUBIC, expand=True)
    return _burst[k]


def alarm_clock(n, t):
    p = Pen(240, 260, 120, 140)
    sh = math.sin(t * 60) * 6
    for s in (-1, 1):
        p.ell(s * 62, -84, 30, 22, (250, 210, 60))
        p.line([(s * 40, 70), (s * 56, 100)], OUT, 10)
    p.line([(0, -98), (0, -118)], OUT, 10)
    p.ell(0, 0, 92, 92, (236, 64, 76), ow=10)
    p.ell(0, 0, 70, 70, WHITE, ow=6)
    p.text(0, 6, str(n), 86, INK)
    im = p.get()
    return im.rotate(sh, resample=Image.BICUBIC)


def check_sprite(amount, stamp_q=0.0, stamp="BOUNCED"):
    """A cartoon paper check for the phone opener; stamp_q 0..1 slams a red stamp across it."""
    p = Pen(420, 250, 210, 125)
    p.rr(-196, -104, 196, 104, 16, (214, 240, 218), ow=9)
    p.rr(-176, -84, 176, 84, 8, (214, 240, 218), ow=4, out=(120, 180, 140))
    p.text(-150, -58, "PAY TO: YOU", 26, (60, 110, 80), face=REG, anchor="lm")
    p.rr(40, -78, 176, -38, 8, WHITE, ow=4)
    p.text(108, -58, "CHECK", 24, (60, 110, 80), anchor="mm")
    p.text(0, 6, amount, 74, INK)
    p.line([(30, 62), (60, 44), (84, 66), (110, 46), (150, 60)], OUT, 5)
    p.line([(-150, 70), (-30, 70)], (120, 180, 140), 4)
    im = p.get()
    if stamp_q > 0:
        q = clamp01(stamp_q)
        st = Pen(420, 250, 210, 125)
        st.rr(-170, -46, 170, 46, 14, (0, 0, 0, 0), ow=10, out=RED)
        st.text(0, 4, stamp, 64, RED)
        sim = st.get().rotate(14, resample=Image.BICUBIC)
        sc = 1.8 - 0.8 * popscale(q, 2.2)
        sim = sim.resize((max(1, int(sim.width * sc)), max(1, int(sim.height * sc))), Image.BILINEAR)
        paste_c(im, sim, 210, 125, 1.0)
    return im


def _stamp(im, stamp_q, stamp, cx, cy, w=170):
    q = clamp01(stamp_q)
    st = Pen(2 * w + 80, 140, w + 40, 70)
    st.rr(-w, -46, w, 46, 14, (0, 0, 0, 0), ow=10, out=RED)
    st.text(0, 4, stamp, 64, RED)
    sim = st.get().rotate(14, resample=Image.BICUBIC)
    sc = 1.8 - 0.8 * popscale(q, 2.2)
    sim = sim.resize((max(1, int(sim.width * sc)), max(1, int(sim.height * sc))), Image.BILINEAR)
    paste_c(im, sim, cx, cy, 1.0)


def box_sprite(label, stamp_q=0.0, stamp="STOLEN"):
    """A cartoon parcel for the phone opener (spec "opener": "box"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 380, 230, 190)
    p.rr(-200, -150, 200, 170, 12, (214, 164, 108), ow=9)
    p.poly([(-200, -150), (-150, -186), (250, -186), (200, -150)], (232, 186, 130), ow=8)
    p.rr(-26, -150, 26, 170, 0, (240, 214, 170), ow=0)
    p.line([(-200, -150), (200, -150)], OUT, 8)
    p.rr(-170, 10, 60, 140, 8, WHITE, ow=6)
    p.text(-55, 44, "SHIP TO:", 28, (90, 86, 110))
    p.text(-55, 96, label, 34, INK)
    for k in range(3):
        p.line([(90 + k * 26, 40), (90 + k * 26, 130)], OUT, 4 + (k % 2) * 4)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 150)
    return im


def id_sprite(label, stamp_q=0.0, stamp="DON'T SEND"):
    """A cartoon ID card for the phone opener (spec "opener": "id"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 300, 230, 150)
    p.rr(-200, -120, 200, 120, 22, (206, 228, 250), ow=9)
    p.rr(-200, -120, 200, -64, 22, (150, 30, 60), ow=0)
    p.rr(-200, -86, 200, -64, 0, (150, 30, 60), ow=0)
    p.line([(-200, -64), (200, -64)], OUT, 6)
    p.text(0, -92, "ID CARD", 34, WHITE)
    p.rr(-176, -44, -66, 92, 10, (240, 244, 250), ow=5)
    p.ell(-121, -2, 26, 26, (150, 156, 176), ow=0)
    p.ell(-121, 66, 42, 26, (150, 156, 176), ow=0)
    p.rr(-176, 60, -66, 92, 0, (240, 244, 250), ow=0)
    p.rr(-176, -44, -66, 92, 10, (0, 0, 0, 0), ow=5)
    p.text(-40, -18, label, 34, INK, anchor="lm")
    p.text(-40, 30, "No. 4821 0937", 28, (90, 86, 110), face=REG, anchor="lm")
    p.line([(-40, 74), (150, 74)], (160, 170, 190), 6)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 150, w=200)
    return im


def login_sprite(label, stamp_q=0.0, stamp="FAKE PAGE"):
    """A fake sign-in card for the phone opener (spec "opener": "login"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 380, 230, 190)
    p.rr(-200, -160, 200, 170, 24, (250, 250, 255), ow=9)
    p.rr(-200, -160, 200, -96, 24, (40, 150, 90), ow=0)
    p.rr(-200, -120, 200, -96, 0, (40, 150, 90), ow=0)
    p.line([(-200, -96), (200, -96)], OUT, 6)
    p.text(0, -128, label, 32, WHITE)
    p.rr(-170, -70, 170, -20, 10, WHITE, ow=5)
    p.text(-150, -45, "Email", 26, (150, 156, 176), face=REG, anchor="lm")
    p.rr(-170, 2, 170, 52, 10, WHITE, ow=5)
    for k in range(7):
        p.ell(-140 + k * 30, 27, 8, 8, INK, ow=0)
    p.rr(-170, 80, 170, 140, 16, (54, 110, 226), ow=6)
    p.text(0, 110, "SIGN IN", 32, WHITE)
    p.rr(130, -60, 166, -28, 4, (255, 196, 61), ow=4)
    p.arc(148, -60, 12, 14, 180, 360, OUT, 5)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 190, w=200)
    return im


def app_sprite(label, t, stamp_q=0.0, stamp="SPYWARE"):
    """An app-install card with a filling progress bar for the phone opener (spec "opener": "app"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 380, 230, 190)
    p.rr(-200, -160, 200, 170, 24, (250, 250, 255), ow=9)
    p.rr(-170, -136, -70, -36, 22, (240, 130, 40), ow=6)
    p.ell(-120, -86, 26, 26, WHITE, ow=0)
    p.ell(-120, -86, 12, 12, (240, 130, 40), ow=0)
    p.text(-50, -104, label, 30, INK, anchor="lm")
    p.text(-50, -64, "Required to join", 24, (150, 156, 176), face=REG, anchor="lm")
    q = clamp01(t / 1.2)
    p.rr(-170, -6, 170, 30, 18, (226, 230, 240), ow=5)
    if q > 0.05:
        p.rr(-170, -6, -170 + 340 * q, 30, 18, (54, 110, 226), ow=0)
    p.text(0, 60, "Installing... %d%%" % int(100 * q), 26, (110, 116, 136), face=REG)
    p.rr(-170, 92, 170, 146, 16, (54, 110, 226), ow=6)
    p.text(0, 119, "OPEN", 32, WHITE)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 190, w=200)
    return im


def transfer_sprite(amount, t, stamp_q=0.0, stamp="STOLEN"):
    """A bank 'money received' card for the phone opener (spec "opener": "transfer"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 380, 230, 190)
    p.rr(-200, -160, 200, 170, 24, (236, 248, 246), ow=9)
    p.rr(-170, -136, -70, -36, 22, (20, 150, 160), ow=6)
    p.text(-120, -86, "$", 56, WHITE)
    p.text(-50, -104, "Money received", 30, INK, anchor="lm")
    p.text(-50, -64, "Into YOUR account", 24, (110, 130, 140), face=REG, anchor="lm")
    q = clamp01(t / 0.8)
    p.text(0, 24, "+ " + amount, 78, (20, 130, 90))
    p.rr(-170, 92, 170, 146, 16, (20, 150, 160), ow=6)
    p.text(0, 119, "SEND IT ON" if q >= 1 else "Arriving...", 30, WHITE)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 190, w=200)
    return im


def giftcard_sprite(amount, t, stamp_q=0.0, stamp="SCAM"):
    """A store gift card with a scratch-off PIN strip for the phone opener (spec "opener": "giftcard"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 320, 230, 160)
    p.rr(-210, -140, 210, 140, 26, (230, 70, 110), ow=9)
    p.rr(-210, -140, 210, -60, 26, (250, 200, 70), ow=0)
    p.text(0, -100, "GIFT CARD", 40, INK)
    p.text(0, -12, amount, 80, WHITE)
    q = clamp01(t / 0.8)
    p.rr(-170, 56, 170, 112, 14, (190, 190, 196) if q < 1 else (250, 248, 236), ow=6)
    p.text(0, 84, "Scratch for PIN" if q < 1 else "PIN  8F2K-77QX", 28, INK)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 160, w=200)
    return im


def visa_sprite(amount, t, stamp_q=0.0, stamp="SCAM"):
    """A 'work visa fee' invoice with a PAY NOW button for the phone opener (spec "opener": "visa"); stamp_q 0..1 slams a red stamp on it."""
    p = Pen(460, 320, 230, 160)
    p.rr(-210, -140, 210, 140, 26, (244, 246, 252), ow=9)
    p.rr(-210, -140, 210, -66, 26, (40, 60, 140), ow=0)
    p.d.rectangle(p.B(-205, -90, 205, -66), fill=(40, 60, 140))
    p.text(-30, -103, "WORK VISA", 38, WHITE)
    p.ell(150, -103, 24, 24, (250, 200, 70), ow=4)
    p.line([(130, -103), (170, -103)], OUT, 3, cap=False)
    p.text(0, -36, "Processing fee", 28, (110, 116, 136), face=REG)
    p.text(0, 20, amount, 74, INK)
    q = clamp01(t / 0.8)
    p.rr(-150, 66, 150, 120, 18, RED if q >= 1 else (220, 120, 120), ow=6)
    p.text(0, 94, "PAY NOW", 30, WHITE)
    im = p.get()
    if stamp_q > 0:
        _stamp(im, stamp_q, stamp, 230, 160, w=200)
    return im


def passbook_sprite(head, text, t):
    """A PF passbook that opens to show its balance (spec "opener": "passbook")."""
    p = Pen(560, 480, 280, 240)
    p.rr(-236, -186, 246, 214, 14, mix((30, 110, 170), OUT, 0.4), ow=0)
    p.rr(-246, -196, 236, 204, 14, (30, 110, 170), ow=9)
    p.rr(-226, -176, 216, 184, 8, (250, 248, 236), ow=5)
    p.line([(-5, -176), (-5, 184)], (200, 196, 184), 6)
    p.text(-115, -130, head, 34, (30, 110, 170))
    for k in range(4):
        p.line([(-200, -70 + k * 50), (-30, -70 + k * 50)], (200, 196, 184), 5)
    y = -110
    for ln in wrap_words(text, 9)[:3]:
        p.text(110, y, ln, 40, INK)
        y += 56
    p.rr(30, 90, 190, 150, 12, (255, 196, 61), ow=5)
    p.text(110, 120, "UAN", 34, INK)
    return p.get().rotate(3 * math.sin(t * 2.2), resample=Image.BICUBIC)


def resume_sprite(head, t):
    """A resume page with a stopwatch counting 6 to 1 and an eye skimming it (spec "opener": "resume")."""
    p = Pen(560, 560, 280, 280)
    p.rr(-200, -200, 222, 244, 10, mix((236, 214, 170), OUT, 0.35), ow=0)
    p.rr(-210, -210, 212, 234, 10, (255, 253, 246), ow=9)
    p.rr(-186, -186, 188, -120, 8, (0, 160, 205), ow=0)
    p.text(0, -153, head, 40, WHITE)
    y = -84
    for k in range(4):
        p.rr(-176, y, -60, y + 16, 6, (0, 160, 205), ow=0)
        for j in range(2):
            p.line([(-176, y + 40 + j * 24), (170 - ((k + j) % 3) * 50, y + 40 + j * 24)], (200, 196, 184), 7)
        y += 76
    n = max(1, 6 - int(t / 0.38))
    sx, sy = 170, -196
    p.ell(sx, sy, 62, 62, (255, 252, 240), ow=8)
    p.rr(sx - 12, sy - 88, sx + 12, sy - 60, 4, OUT, ow=0)
    p.text(sx, sy + 4, f"{n}s", 50, RED)
    ex = -60 + 120 * math.sin(t * 5)
    p.ell(ex, 214, 54, 30, WHITE, ow=7)
    p.ell(ex + 10 * math.cos(t * 5), 214, 18, 18, INK, ow=0)
    return p.get().rotate(2 * math.sin(t * 2.4), resample=Image.BICUBIC)


def envelope_sprite():
    """An open envelope the offer letter rises out of (spec "opener": "envelope")."""
    p = Pen(860, 360, 430, 180)
    p.rr(-400, -140, 400, 160, 18, (240, 226, 196), ow=9)
    p.poly([(-400, -140), (0, 60), (400, -140)], (226, 208, 172), ow=8)
    p.poly([(-400, 160), (-40, -20), (40, -20), (400, 160)], (232, 216, 182), ow=7)
    p.ell(0, 40, 40, 40, (204, 150, 10), ow=6)
    p.text(0, 44, CUR, 44, WHITE)
    return p.get()


def call_sprite(head, text, t):
    """An incoming-call card for the myth opener (spec "opener": "call")."""
    p = Pen(560, 520, 280, 260)
    p.rr(-230, -220, 242, 252, 40, mix((40, 60, 140), OUT, 0.4), ow=0)
    p.rr(-240, -230, 230, 240, 40, (30, 36, 60), ow=9)
    p.text(-5, -170, "INCOMING CALL", 34, (150, 220, 230))
    ring = 0.5 + 0.5 * math.sin(t * 14)
    p.ell(-5, -60, 70 + 10 * ring, 70 + 10 * ring, (20, 150, 160), ow=0)
    p.ell(-5, -60, 62, 62, (240, 240, 250), ow=6)
    p.ell(-5, -82, 22, 22, (150, 156, 176), ow=0)
    p.ell(-5, -30, 38, 22, (150, 156, 176), ow=0)
    p.text(-5, 46, head, 40, WHITE)
    y = 102
    for ln in wrap_words(text, 18)[:2]:
        p.text(-5, y, ln, 36, (200, 206, 226))
        y += 46
    p.ell(-120, 196, 34, 34, (226, 60, 70), ow=6)
    p.ell(110, 196, 34, 34, (40, 180, 100), ow=6)
    return p.get().rotate(4 * math.sin(t * 30) * max(0.0, math.sin(t * 3)), resample=Image.BICUBIC)


def memo_sprite(head, text, t):
    """A pinned paper memo for the myth opener (spec "opener": "memo")."""
    p = Pen(520, 460, 260, 230)
    p.rr(-210, -170, 222, 204, 10, mix((250, 214, 182), OUT, 0.35), ow=0)
    p.rr(-220, -180, 210, 190, 10, (255, 252, 240), ow=9)
    p.rr(-200, -150, 190, -86, 8, (226, 80, 140), ow=0)
    p.text(-5, -118, head, 40, WHITE)
    y = -40
    for ln in wrap_words(text, 15):
        p.text(-5, y, ln, 44, INK)
        y += 58
    for i in range(3):
        p.line([(-150, 120 + i * 24), (150 - i * 50, 120 + i * 24)], (200, 196, 184), 6)
    p.ell(-5, -168, 22, 22, RED, ow=6)
    return p.get().rotate(3 * math.sin(t * 2.4), resample=Image.BICUBIC)


def wrap_words(text, n):
    out, cur = [], ""
    for w_ in text.split():
        if cur and len(cur) + 1 + len(w_) > n:
            out.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    return out + ([cur] if cur else [])


def point_card(text):
    p = Pen(820, 150, 10, 10)
    p.rr(6, 10, 806, 136, 34, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 800, 126, 34, WHITE, ow=8)
    p.ell(70, 63, 40, 40, (30, 160, 96), ow=6)
    p.line([(50, 64), (66, 82), (92, 46)], WHITE, 11)
    p.text(130, 66, plain(text), 50, INK, anchor="lm")
    return p.get()


def wall_clock(t, speed):
    """Big wall clock whose hands race forward (speed in minute-hand turns per second)."""
    p = Pen(420, 420, 210, 210)
    p.ell(0, 0, 190, 190, (128, 104, 206), ow=10)
    p.ell(0, 0, 160, 160, WHITE, ow=7)
    for a in range(0, 360, 30):
        r = math.radians(a)
        p.ell(132 * math.cos(r), 132 * math.sin(r), 9 if a % 90 == 0 else 5, 9 if a % 90 == 0 else 5, OUT, ow=0)
    m = math.radians(-90 + 360 * speed * t)
    h = math.radians(-90 + 150 + 30 * speed * t)
    p.line([(0, 0), (78 * math.cos(h), 78 * math.sin(h))], OUT, 16)
    p.line([(0, 0), (124 * math.cos(m), 124 * math.sin(m))], RED, 10)
    p.ell(0, 0, 16, 16, OUT, ow=0)
    return p.get()


def sparkle(frame, x, y, r, a=1.0):
    if r < 3:
        return
    p = Pen(r * 2.4, r * 2.4, r * 1.2, r * 1.2)
    p.poly(star_pts(0, 0, r, n=4, inner=0.32), YEL, ow=5)
    paste_c(frame, p.get(), x, y, alpha=a)


def speed_lines(frame, cx, cy, q, col=(255, 255, 255)):
    if q <= 0 or q >= 1:
        return
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(200 * (1 - q))
    for i in range(28):
        ang = i * math.tau / 28 + 0.11 * (i % 3)
        r0 = 420 + 90 * q + 60 * (i % 4)
        r1 = r0 + 160 + 80 * (i % 2)
        d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))],
               fill=col + (a,), width=10 if i % 2 else 6)
    frame.alpha_composite(lay)


# ------------------------------------------------------------------ phone scene
PX0, PX1, PY0, PY1 = 190, 890, 186, 1000
SX0, SX1, SY0, SY1 = PX0 + 24, PX1 - 24, PY0 + 24, PY1 - 24
HDR = 112
MSG, MLH = 36, 46
BX, BW = SX0 + 24, 572
SCREEN = (238, 242, 250)
RX0, RY0 = PX0 - 30, PY0 - 30            # phone layer origin on the frame
RW, RH = PX1 - PX0 + 60, PY1 - PY0 + 60


def layout(s):
    if "_lay" in s:
        return s["_lay"]
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    y = SY0 + HDR + 22
    out = []
    for m in s["messages"]:
        lines = mt.rich_lines(d, m, MSG, BW - 46)
        w = max(max(lw for _, lw in lines) + 46, 200)
        h = len(lines) * MLH + 40
        out.append((BX, y, BX + w, y + h))
        y += h + 20
    s["_lay"] = out
    return out


def mini_scammer(p, cx, cy, r):
    p.ell(cx, cy, r, r, (128, 76, 186), ow=5)
    p.ell(cx, cy + r * 0.12, r * 0.68, r * 0.74, (214, 160, 118), ow=4)
    for sx in (-1, 1):
        p.rr(cx + sx * r * 0.3 - r * 0.26, cy - r * 0.08, cx + sx * r * 0.3 + r * 0.26, cy + r * 0.22, 6, (24, 22, 36), ow=0)
    p.line([(cx - r * 0.3, cy + r * 0.42), (cx + r * 0.3, cy + r * 0.42)], (52, 34, 34), 6)


def phone_base(s):
    if "_pbase" in s:
        return s["_pbase"]
    p = Pen(RW, RH, -RX0, -RY0)
    p.rr(PX0 + 8, PY0 + 12, PX1 + 8, PY1 + 12, 76, mix((54, 40, 100), OUT, 0.4), ow=0)
    p.rr(PX0, PY0, PX1, PY1, 76, (44, 196, 180), ow=10)
    p.rr(PX1 - 4, PY0 + 170, PX1 + 10, PY0 + 260, 6, (34, 160, 148), ow=5)
    p.rr(SX0, SY0, SX1, SY1, 54, SCREEN, ow=7)
    for yy in range(SY0 + HDR + 40, SY1 - 30, 64):
        for xx in range(SX0 + 40, SX1 - 20, 64):
            p.ell(xx, yy, 3, 3, (224, 230, 242), ow=0)
    p.d.rounded_rectangle(p.B(SX0 + 3, SY0 + 3, SX1 - 3, SY0 + HDR), radius=52 * p.s, fill=(104, 86, 210))
    p.d.rectangle(p.B(SX0 + 3, SY0 + 60, SX1 - 3, SY0 + HDR), fill=(104, 86, 210))
    p.line([(SX0 + 4, SY0 + HDR), (SX1 - 4, SY0 + HDR)], OUT, 6, cap=False)
    p.rr((PX0 + PX1) / 2 - 60, SY0 + 10, (PX0 + PX1) / 2 + 60, SY0 + 34, 12, OUT, ow=0)
    if s.get("no_villain"):
        p.ell(SX0 + 76, SY0 + 66, 36, 36, (255, 196, 61), ow=5)
        p.text(SX0 + 76, SY0 + 66, (s.get("contact", "?") or "?")[0], 34, OUT)
    else:
        mini_scammer(p, SX0 + 76, SY0 + 66, 36)
    p.text(SX0 + 128, SY0 + 54, s.get("contact", ""), 32, WHITE, anchor="lm")
    p.text(SX0 + 128, SY0 + 88, s.get("status", "online"), 24, (170, 255, 200), face=REG, anchor="lm")
    s["_pbase"] = p.get()
    return s["_pbase"]


def bubble(s, i):
    key = f"_bub{i}"
    if key in s:
        return s[key]
    bx0, by0, bx1, by1 = layout(s)[i]
    w, h = bx1 - bx0, by1 - by0
    p = Pen(w + 40, h + 40, 20, 20)
    p.rr(5, 7, w + 5, h + 7, 24, (200, 206, 224), ow=0)
    p.poly([(-12, 0), (30, 0), (30, 30)], WHITE, ow=5)
    p.rr(0, 0, w, h, 24, WHITE, ow=5)
    p.d.rectangle(p.B(4, 3, 30, 26), fill=WHITE)
    draw_rich(p.d, s["messages"][i], MSG * p.s, (23 + p.ox) * p.s, (14 + p.oy) * p.s, (BW - 46) * p.s,
              color=INK, hicolor=RED, lh=MLH * p.s)
    p.text(w - 14, h - 12, f"10:{14 + i:02d} am", 18, (140, 146, 170), face=REG, anchor="rs")
    s[key] = p.get()
    return s[key]


def loop_marker(p, box, q, seed):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + 24, (y1 - y0) / 2 + 13
    n = 90
    pts = []
    for k in range(int(n * 1.1 * q) + 1):
        a = math.radians(-160) + k / n * math.tau
        wob = 1 + 0.035 * math.sin(3 * a + seed) + 0.02 * math.sin(7 * a + seed * 2)
        grow = 1 + 0.06 * k / n
        pts.append((cx + rx * wob * grow * math.cos(a), cy + ry * wob * grow * math.sin(a)))
    if len(pts) > 1:
        p.line(pts, (226, 34, 56), 9)


def scam_keys(s):
    if "_keys" in s:
        return s["_keys"]
    tv = verdict_time(s)
    fl = s.get("flags") or []
    tf = [beat_at(s, f["line"]) for f in fl]
    to = beat_at(s, s["outro"]["line"]) if s.get("outro") else None
    rich_i = next((i for i, m in enumerate(s["messages"]) if CUR in m), 2)
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, looky=-1, eyes="normal", mouth="smile"),
          dict(t=msg_time(s, rich_i) + 0.15, eyes="rupee", mouth="grin", pose="hold", hop=True, blush=1),
          dict(t=min(tv - 0.5, 1.9), eyes="normal", mouth="flat", pose="think", lookx=0.8, looky=-0.8, brow=1, blush=0),
          dict(t=tv, eyes="shocked", mouth="open_o", pose="cheeks", sweat=1, hop=True, brow=1, browy=-14, looky=0, lookx=0),
          dict(t=tv + 1.1, eyes="wide", mouth="frown", pose="down", sweat=0.4, browy=0)]
    sc = []
    reacts = [dict(eyes="squint", mouth="flat", pose="pointl", brow=-1, sweat=0),
              dict(eyes="flat", mouth="wobble", pose="shrug", brow=0.6),
              dict(eyes="squint", mouth="frown", pose="pointl", brow=-1)]
    sreacts = [dict(mouth="smirk", pose="wave", sweat=0.0, brow=-0.6),
               dict(mouth="sneer", pose="shrug", sweat=0.45, brow=0.4),
               dict(mouth="grin", pose="hold_up", bag=1, sweat=0.8, brow=-0.6)]
    for i, t in enumerate(tf):
        k = dict(t=t, **reacts[i % len(reacts)])
        sc_k = dict(t=t + (0.12 if i else 0.05), **sreacts[i % len(sreacts)])
        if i == 0:
            k.update(x=780, dur=0.45)
            sc_k.update(y=1330, ease="back", dur=0.5)
        sk.append(k)
        sc.append(sc_k)
    if to is not None:
        sk.append(dict(t=to + 0.35, eyes="happy", mouth="grin", pose="thumbs", hop=True, brow=0, sweat=0))
        sc.append(dict(t=to + 0.3, mouth="open_o", slip=1, pose="cheeks", bag=0, sweat=1, brow=1, browy=-10))
    s["_keys"] = (sk, sc, tv, tf, to)
    return s["_keys"]


SEEKER = Character("seeker", 0.0)
SCAMMER = Character("scammer", 0.9)


def render_phone(s, lt, dur):
    sk, sc, tv, tf, to = scam_keys(s)
    img = room_frame(s.get("_room_override", "evening"), s["_t0"] + lt)
    bubs = layout(s)
    # phone layer
    lay = phone_base(s).copy()
    for i in range(len(s["messages"])):
        a = (lt - msg_time(s, i)) / 0.25
        if a <= 0:
            continue
        b = bubble(s, i)
        bx0, by0, bx1, by1 = bubs[i]
        sc_ = 0.4 + 0.6 * popscale(a)
        cx, cy = bx0 + (bx1 - bx0) / 2 - RX0, by0 + (by1 - by0) / 2 - RY0
        paste_c(lay, b, cx - (1 - sc_) * (bx1 - bx0) / 2, cy, sc_)
    # red flags: marker loops and stickers
    if tf and lt >= tf[0]:
        p = Pen(RW, RH, -RX0, -RY0)
        for j, (f, t) in enumerate(zip(s["flags"], tf)):
            if lt >= t:
                loop_marker(p, bubs[f["msg"]], ease((lt - t) / 0.45), j * 1.7)
        lay.alpha_composite(p.get())
        for j, (f, t) in enumerate(zip(s["flags"], tf)):
            q = (lt - t - 0.3) / 0.28
            if q <= 0:
                continue
            key = f"_stk{j}"
            if key not in s:
                s[key] = sticker(plain(f["label"]), RED, 38, rot=(6 if j % 2 else -5))
            st = s[key]
            bx0, by0, bx1, by1 = bubs[f["msg"]]
            cx = min(bx1 + 10, PX1 + 20 - st.width / 2) - RX0
            paste_c(lay, st, cx, by0 - 6 - RY0, 1.6 - 0.6 * popscale(q, 2.2))
    # small SCAM burst parked in the header
    if s.get("verdict") and lt >= tv + 1.0:
        m = ease((lt - tv - 1.0) / 0.45)
        if m >= 1:
            paste_c(lay, burst(s["verdict"]["text"] + "!"), SX1 - 112 - RX0, SY0 + 62 - RY0, 0.27)
    # report sticker over the greeting
    if to is not None and lt >= to:
        q = (lt - to) / 0.3
        if "_rep" not in s:
            s["_rep"] = sticker(plain(s["outro"]["text"]), (30, 170, 96), 50, rot=-3)
        bx0, by0, bx1, by1 = bubs[0]
        paste_c(lay, s["_rep"], (SX0 + SX1) / 2 - RX0, (by0 + by1) / 2 - RY0, 1.5 - 0.5 * popscale(q, 2.0))
    # phone: pops in, buzzes when messages land
    a = lt / 0.5
    psc = 0.5 + 0.5 * popscale(a, 1.6)
    rot = -12 * (1 - ease(a)) if a < 1 else 0
    buzz = sum(math.sin((lt - msg_time(s, i)) * 70) * max(0, 1 - (lt - msg_time(s, i)) / 0.18)
               for i in range(len(s["messages"])) if lt >= msg_time(s, i))
    rot += 1.6 * buzz
    paste_c(img, lay, RX0 + RW / 2, RY0 + RH / 2 + (1 - ease(a)) * 200, psc, rot)
    # opener: a check flies in and gets stamped at the verdict (spec "opener": "check")
    if s.get("opener") == "check":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-30, -8, ease(min(q, 1.0))) + 3 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, check_sprite(s.get("check", "$2,950"), sq), x + 20, 200, 0.82 * (1 - out_q), rot)
    # opener: a parcel slides in and gets stamped at the verdict (spec "opener": "box")
    elif s.get("opener") == "box":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-24, -6, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, box_sprite(s.get("box", "YOU"), sq, s.get("box_stamp", "STOLEN")), x + 20, 230, 0.72 * (1 - out_q), rot)
    # opener: an ID card slides in and gets stamped at the verdict (spec "opener": "id")
    elif s.get("opener") == "id":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-20, -7, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, id_sprite(s.get("id_label", "YOUR ID"), sq, s.get("id_stamp", "DON'T SEND")), x + 10, 220, 0.74 * (1 - out_q), rot)
    # opener: a fake sign-in card slides in and gets stamped at the verdict (spec "opener": "login")
    elif s.get("opener") == "login":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-22, -6, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, login_sprite(s.get("login_label", "VIEW YOUR OFFER"), sq, s.get("login_stamp", "FAKE PAGE")), x + 10, 240, 0.72 * (1 - out_q), rot)
    # opener: an app-install card slides in, fills, and gets stamped at the verdict (spec "opener": "app")
    elif s.get("opener") == "app":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-18, -5, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, app_sprite(s.get("app_label", "Interview App"), lt - 0.5, sq, s.get("app_stamp", "SPYWARE")), x + 10, 240, 0.72 * (1 - out_q), rot)
    # opener: a 'money received' card slides in and gets stamped at the verdict (spec "opener": "transfer")
    elif s.get("opener") == "transfer":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-18, -5, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, transfer_sprite(s.get("transfer", "$1,800"), lt - 0.5, sq, s.get("transfer_stamp", "STOLEN")), x + 10, 240, 0.72 * (1 - out_q), rot)
    elif s.get("opener") == "giftcard":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-18, -5, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, giftcard_sprite(s.get("giftcard", "$500"), lt - 0.5, sq, s.get("giftcard_stamp", "SCAM")), x + 10, 240, 0.72 * (1 - out_q), rot)
    elif s.get("opener") == "visa":
        q = (lt - 0.15) / 0.45
        out_q = clamp01((lt - tv - 1.2) / 0.3)
        if q > 0 and out_q < 1:
            x = lerp(1300, 820, ease_back(min(q, 1.0), 1.3))
            rot = lerp(-18, -5, ease(min(q, 1.0))) + 2 * math.sin(lt * 5)
            sq = (lt - tv) / 0.3 if lt >= tv else 0.0
            paste_c(img, visa_sprite(s.get("visa", "$850"), lt - 0.5, sq, s.get("visa_stamp", "SCAM")), x + 10, 240, 0.72 * (1 - out_q), rot)
    # alarm clock countdown over line 0
    elif s.get("verdict"):
        t0, step = 0.3, max(0.5, (tv - 0.3) / 3)
        if t0 <= lt < tv + 0.25:
            n = max(1, 3 - int((lt - t0) / step))
            q = ((lt - t0) % step) / step if lt < tv else 1.0
            out_q = clamp01((lt - tv) / 0.25)
            cs = (0.6 + 0.4 * popscale((lt - t0) / 0.3)) * (1 + 0.12 * (1 - ease(q / 0.2))) * (1 - out_q)
            paste_c(img, alarm_clock(n, lt), 900, 232, cs)
    # characters
    place(img, SCAMMER, pose_state(sc, lt, {"x": 280, "y": 2400, "pose": "down", "mouth": "smirk", "brow": -0.6}), lt) \
        if tf and lt >= tf[0] - 0.05 and not s.get("no_villain") else None
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    # cage drops on the scammer
    if to is not None and lt >= to + 0.15 and not s.get("no_villain"):
        q = (lt - to - 0.15) / 0.4
        top = lerp(-300, 1120, ease_back(q, 1.4) if q < 1 else 1)
        cg = Pen(460, H, 0, 0)
        for x in range(40, 440, 62):
            cg.limb([(x, top + 10), (x, H + 40)], (156, 162, 186), 20, ow=7)
        cg.rr(16, top - 26, 444, top + 26, 18, (126, 132, 160), ow=8)
        cg.rr(196, top + 330, 264, top + 400, 12, (250, 196, 60), ow=6)
        cg.arc(230, top + 330, 22, 28, 180, 360, OUT, 9)
        _paste_clip(img, cg.get(), 50, 0)
    # verdict burst
    if s.get("verdict") and tv <= lt < tv + 1.45:
        q = (lt - tv) / 0.25
        m = ease((lt - tv - 1.0) / 0.45)
        speed_lines(img, 540, 600, (lt - tv) / 0.7)
        sc_ = (1.6 - 0.6 * popscale(q, 2.0)) * (1 - 0.73 * m)
        cx = lerp(540, SX1 - 112, m)
        cy = lerp(600, SY0 + 62, m)
        paste_c(img, burst(s["verdict"]["text"] + "!"), cx, cy, sc_)
    # camera
    z, cy = 1.0, H / 2
    keys = [(0.0, 1.0, H / 2), (tv, 1.03, 700)] + [(t, 1.03, (bubs[f["msg"]][1] + bubs[f["msg"]][3]) / 2 + 150)
                                                  for f, t in zip(s.get("flags") or [], tf)]
    if to is not None:
        keys.append((to, 1.0, H / 2))
    for (ta, za, ca), (tb, zb, cb) in zip(keys, keys[1:] + [keys[-1]]):
        if lt >= ta:
            qz = ease((lt - tb) / 0.5) if lt >= tb else 0
            z, cy = lerp(za, zb, qz), lerp(ca, cb, qz)
    img = zoom_at(img, z, W / 2, cy)
    if s.get("verdict") and 0 <= lt - tv < 0.35:
        img = shake(img, 1 - (lt - tv) / 0.35, lt)
    if to is not None and 0 <= lt - to - 0.55 < 0.25:
        img = shake(img, 0.5 * (1 - (lt - to - 0.55) / 0.25), lt)
    return img


# ------------------------------------------------------------------ offer letter
LX, LY, LW, LH = 170, 186, 740, 530


def draw_letter(s, lt):
    p = Pen(LW + 40, LH + 40, 20, 20)
    p.rr(8, 12, LW + 8, LH + 12, 24, (150, 190, 176), ow=0)
    p.rr(0, 0, LW, LH, 24, PAPER, ow=9)
    p.d.rounded_rectangle(p.B(5, 5, LW - 5, 34), radius=20 * p.s, fill=(54, 98, 200))
    p.d.rectangle(p.B(5, 22, LW - 5, 34), fill=(54, 98, 200))
    p.poly([(LW - 74, 0), (LW, 74), (LW - 74, 74)], (226, 222, 210), ow=7)
    p.rr(40, 56, 104, 120, 14, (54, 98, 200), ow=5)
    p.text(72, 90, plain(s.get("company", "Y"))[:1], 42, WHITE)
    p.text(124, 88, plain(s.get("company", "")), 30, (80, 80, 96), face=REG, anchor="lm")
    p.text(40, 196, plain(s.get("title", "OFFER LETTER")), 54, INK, anchor="ls")
    y = 250
    for k, v in s.get("rows") or []:
        p.text(40, y, k, 29, (130, 130, 146), face=REG, anchor="ls")
        p.text(214, y, v, 29, INK, face=REG, anchor="ls")
        y += 42
    p.line([(40, y - 12), (LW - 40, y - 12)], (220, 214, 200), 4, cap=False)
    p.text(40, y + 40, s.get("ctc_label", "Annual CTC"), 31, (130, 130, 146), face=REG, anchor="ls")
    ctc = plain(s["ctc"])
    tw = p.tlen(ctc, 110)
    base = y + 158
    q = ease((lt - 0.45) / 0.3)
    if q > 0:
        p.rr(30, base - 96, 30 + (tw + 26) * q, base + 18, 16, YEL, ow=0)
    p.text(42, base, ctc, 110, INK, anchor="ls")
    # gold seal
    p.poly(star_pts(LW - 92, 196, 56, n=12, inner=0.82), (255, 196, 61), ow=6)
    p.ell(LW - 92, 196, 36, 36, (255, 214, 92), ow=4)
    p.poly(star_pts(LW - 92, 196, 18, inner=0.45), (232, 150, 40), ow=0)
    return p.get()


def dream(text):
    p = Pen(740, 250, 370, 125)
    blobs = [(-250, 10, 80), (-150, -40, 96), (-20, -60, 104), (120, -44, 98), (240, 0, 84), (150, 52, 86),
             (0, 60, 92), (-160, 52, 84)]
    for x, y, r in blobs:
        p.ell(x, y, r, r * 0.82, WHITE, ow=10)
    for x, y, r in blobs:
        p.ell(x, y, r - 6, r * 0.82 - 6, WHITE, ow=0)
    p.text(0, 4, text, 58, INK)
    return p.get()


def odometer(img, cx, cy, val, size, col, stroke=0):
    """Rolling digits: each digit slides as the value passes it; commas and ₹ stay put."""
    d = ImageDraw.Draw(img)
    f = font(HEAVY, size)
    v = max(0.0, val)
    iv = int(math.floor(v + 1e-6))
    txt = CUR + money(iv)
    tw = d.textlength(txt, font=f)
    x = cx - tw / 2
    digits = [c for c in txt if c.isdigit()]
    nd = len(digits)
    k = 0
    cellh = int(size * 1.1)
    for c in txt:
        cw = d.textlength(c, font=f)
        if not c.isdigit():
            d.text((x, cy), c, font=f, fill=col, anchor="lm", stroke_width=stroke, stroke_fill=OUT)
        else:
            pos = nd - 1 - k
            frac = (v - iv) if pos == 0 else clamp01((v % 10 ** pos) - (10 ** pos - 1))
            dig = int(c)
            cell = Image.new("RGBA", (int(cw + 2 * stroke + 4), cellh), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cell)
            yy = cellh / 2 + frac * cellh
            cd.text((stroke + 2, yy), c, font=f, fill=col, anchor="lm", stroke_width=stroke, stroke_fill=OUT)
            if frac > 0.001:
                cd.text((stroke + 2, yy - cellh), str((dig + 1) % 10), font=f, fill=col, anchor="lm",
                        stroke_width=stroke, stroke_fill=OUT)
            img.alpha_composite(cell, (int(x - stroke - 2), int(cy - cellh / 2)))
            k += 1
        x += cw


def board(w, h, dark=(44, 36, 78)):
    p = Pen(w + 20, h + 20, 10, 10)
    p.rr(0, 6, w, h + 6, 34, mix(dark, OUT, 0.5), ow=0)
    p.rr(0, 0, w, h, 34, dark, ow=9)
    p.rr(14, 14, w - 14, h - 14, 24, dark, ow=4, out=(255, 196, 61))
    return p.get()


def offer_keys(s):
    if "_keys" in s:
        return s["_keys"]
    ta = beat_at(s, s.get("answer_line", 1))
    tg = s.get("guess_at", 1.0)
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="wide", mouth="grin", looky=-1),
          dict(t=0.5, eyes="star", mouth="grin", pose="cheer", hop=True),
          dict(t=tg, eyes="happy", mouth="grin", pose="hold", blush=1, looky=-1),
          dict(t=ta, eyes="flat", mouth="frown", pose="down", sweat=1, blush=0, y=1352, brow=1, hop=False, tilt=-4),
          dict(t=ta + 1.0, eyes="wide", mouth="wobble", tilt=0, brow=1)]
    s["_keys"] = (sk, ta, tg)
    return s["_keys"]


def render_offer(s, lt, dur):
    sk, ta, tg = offer_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    paper = draw_letter(s, lt)
    a = lt / 0.5
    droop = ease((lt - ta) / 0.5) if lt >= ta else 0
    rot = (-10 * (1 - ease(a)) - 2) + 7 * droop
    sc = 0.5 + 0.5 * popscale(a, 1.6)
    if s.get("opener") == "drop":
        dq = clamp01(lt / 0.5)
        yoff = -1500 * (1 - dq) ** 2 if dq < 1 else -40 * math.sin(math.pi * clamp01((lt - 0.5) / 0.25))
        paste_c(img, paper, LX + LW / 2, LY + LH / 2 + 28 * droop + yoff, 1.0, rot * 0.3 + (4 if dq < 1 else 0))
    elif s.get("opener") == "spin":
        sq_ = ease_back(clamp01(lt / 0.6), 1.2)
        paste_c(img, paper, LX + LW / 2, LY + LH / 2 + 28 * droop, max(0.05, sq_), rot + 360 * (1 - ease(clamp01(lt / 0.6))))
    elif s.get("opener") == "slide":
        sq_ = ease_back(clamp01(lt / 0.55), 1.1)
        paste_c(img, paper, LX + LW / 2 + 1200 * (1 - sq_), LY + LH / 2 + 28 * droop, 1.0, rot + 14 * (1 - ease(clamp01(lt / 0.55))))
    elif s.get("opener") == "envelope":
        rq = ease(clamp01((lt - 0.05) / 0.55))
        paste_c(img, paper, LX + LW / 2, LY + LH / 2 + 28 * droop + 260 * (1 - rq), 1.0, rot * rq)
        eq = ease(clamp01((lt - 0.55) / 0.45))
        if eq < 1:
            if "_env" not in s:
                s["_env"] = envelope_sprite()
            paste_c(img, s["_env"], LX + LW / 2, LY + LH - 60 + 900 * eq, 1.0, 6 * eq)
    else:
        paste_c(img, paper, LX + LW / 2, LY + LH / 2 + 28 * droop, sc, rot)
    for i, (x, y, ph) in enumerate(((180, 210, 0.0), (900, 260, 0.2), (150, 640, 0.35), (930, 700, 0.1))):
        q = (lt - 0.35 - ph) / 0.9
        if 0 < q < 1 and lt < ta:
            sparkle(img, x, y, 30 * math.sin(math.pi * q), 1.0)
    # dream cloud, then the board with the real figure
    if tg <= lt < ta + 0.2:
        if "_dream" not in s:
            s["_dream"] = dream(plain(s.get("dream", s["guess"])))
        q = (lt - tg) / 0.35
        if lt < ta:
            paste_c(img, s["_dream"], 540, 868 + 8 * math.sin(lt * 4), 0.3 + 0.7 * popscale(q, 1.8))
        else:
            pq = (lt - ta) / 0.2
            paste_c(img, s["_dream"], 540, 868, 1 + 0.3 * pq, alpha=1 - pq)
    if ta <= lt < ta + 0.45:
        d = ImageDraw.Draw(img)
        q = (lt - ta) / 0.45
        for i in range(12):
            ang = i * math.tau / 12
            r = 120 + 300 * ease(q)
            x, y = 540 + r * math.cos(ang) * 1.3, 868 + r * math.sin(ang) * 0.6
            rr = 18 * (1 - q)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=WHITE, outline=OUT, width=4)
    if lt >= ta + 0.05:
        q = (lt - ta - 0.05) / 0.4
        if "_board" not in s:
            s["_board"] = board(660, 220)
        by = 876
        paste_c(img, s["_board"], 540, by, 0.3 + 0.7 * popscale(q, 1.8))
        k = ease((lt - ta - 0.2) / 1.1)
        if q >= 0.12:
            odometer(img, 540, by - 22, s["start"] + (s["real"] - s["start"]) * k, 116, YEL)
            d = ImageDraw.Draw(img)
            d.text((540, by + 72), s.get("board_label", "a month, in hand"), font=font(REG, 34), fill=(236, 232, 250), anchor="mm")
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    if 0 <= lt - ta < 0.3:
        img = shake(img, 0.6 * (1 - (lt - ta) / 0.3), lt)
    return img


# ------------------------------------------------------------------ breakdown
def obj_sprite(kind, t, amount, row=None):
    p = Pen(330, 330, 165, 165)
    if kind == "target":
        for r, c in ((130, RED), (100, WHITE), (70, RED), (40, WHITE), (14, RED)):
            p.ell(0, 0, r, r, c, ow=7)
        p.limb([(26, -26), (150, -150)], (150, 100, 60), 12, ow=6)
        p.poly([(140, -160), (170, -170), (160, -140)], (240, 90, 100), ow=5)
        p.poly([(12, -12), (40, -24), (24, -40)], (110, 116, 130), ow=5)
    elif kind == "piggy":
        wob = 3 * math.sin(t * 6)
        p.ell(0, 10, 128, 100, (255, 156, 180))
        for sx in (-70, -30, 40, 80):
            p.rr(sx - 16, 80, sx + 16, 130, 10, (255, 156, 180), ow=6)
        p.ell(0, 10, 122, 94, (255, 156, 180), ow=0)
        p.poly([(-70, -70), (-40, -120), (-20, -76)], (255, 140, 168), ow=6)
        p.ell(-120, 18, 34, 28, (255, 130, 160), ow=6)
        for sx in (-128, -112):
            p.ell(sx, 18, 5, 8, (150, 60, 90), ow=0)
        p.ell(-62, -18, 9, 11, OUT, ow=0)
        p.rr(-20, -88, 40, -76, 6, (150, 60, 90), ow=0)
        p.arc(130, 0, 20, 20, 270, 520, OUT, 7)
        # padlock
        p.arc(60 + wob, 0, 34, 40, 180, 360, (130, 136, 156), 14)
        p.rr(14 + wob, 0, 106 + wob, 84, 14, (255, 196, 61), ow=7)
        p.ell(60 + wob, 34, 10, 10, OUT, ow=0)
        p.rr(56 + wob, 36, 64 + wob, 62, 3, OUT, ow=0)
    elif kind == "hourglass":
        sand = (t * 0.35) % 1.0
        p.rr(-110, -150, 110, -122, 12, (176, 120, 84), ow=7)
        p.rr(-110, 122, 110, 150, 12, (176, 120, 84), ow=7)
        p.poly([(-86, -122), (86, -122), (14, 0), (86, 122), (-86, 122), (-14, 0)], (220, 244, 255), ow=7)
        top = 100 * (1 - sand)
        p.poly([(-top * 0.7, -top * 0.9 - 6), (top * 0.7, -top * 0.9 - 6), (0, -6)], (240, 190, 90), ow=0) if top > 8 else None
        bh = 30 + 70 * sand
        p.poly([(-78, 116), (78, 116), (0, 116 - bh)], (240, 190, 90), ow=0)
        p.line([(0, -6), (0, 112)], (240, 190, 90), 5, cap=False)
        for sx in (-120, 120):
            p.limb([(sx * 0.82, -122), (sx * 0.82, 122)], (176, 120, 84), 12, ow=6)
        p.text(0, 196 - 30, "5 yrs", 40, INK)
    elif kind == "shield":
        p.poly([(0, -150), (120, -104), (110, 40), (0, 150), (-110, 40), (-120, -104)], GRN, ow=10)
        p.poly([(0, -118), (90, -84), (82, 30), (0, 116), (-82, 30), (-90, -84)], (90, 220, 140), ow=0)
        p.line([(-50, -2), (-12, 40), (60, -52)], WHITE, 26)
        p.line([(-50, -2), (-12, 40), (60, -52)], WHITE, 22)
    elif kind == "tag":
        # swinging price tag with the row's "tag" text (e.g. a tax rate)
        col = tuple((row or {}).get("tag_color", RED))
        sw = 6 * math.sin(t * 3.2)
        im = Pen(330, 330, 165, 165)
        im.poly([(-120, -60), (60, -60), (130, 0), (60, 60), (-120, 60)], col, ow=10)
        im.ell(78, 0, 14, 14, WHITE, ow=6)
        im.line([(78, 0), (150, -110)], OUT, 6)
        im.text(-34, 4, (row or {}).get("tag", "%"), 64, WHITE, stroke=6)
        return im.get().rotate(-14 + sw, resample=Image.BICUBIC)
    elif kind == "coin":
        spin = abs(math.cos(t * 2.2))
        rx = 120 * (0.35 + 0.65 * spin)
        p.ell(0, 0, rx + 10, 120, (214, 150, 30))
        p.ell(0, 0, rx, 110, (255, 204, 60), ow=6)
        if spin > 0.45:
            p.text(0, 6, CUR, int(130 * spin), (196, 132, 20))
    return p.get()


ICON_REACT = {
    "target": dict(eyes="squint", mouth="frown", pose="shrug", brow=0.8, sweat=0.3),
    "piggy": dict(eyes="shocked", mouth="open_o", pose="cheeks", brow=1, sweat=0.9, hop=True),
    "hourglass": dict(eyes="flat", mouth="flat", pose="think", brow=0.2, sweat=0.2, lookx=0.7, looky=-0.6),
    "shield": dict(eyes="star", mouth="grin", pose="cheer", brow=0, sweat=0, hop=True, lookx=0, looky=0),
    "coin": dict(eyes="normal", mouth="smile", pose="shrug", brow=0.4, sweat=0),
    "tag": dict(eyes="squint", mouth="flat", pose="think", brow=0.5, sweat=0, lookx=0.6, looky=-0.6),
}


def jar(level, t):
    p = Pen(330, 520, 165, 30)
    p.rr(-130, 40, 130, 470, 64, (214, 240, 252), ow=9)
    top, bot = 452 - 370 * level, 452
    if level > 0.01:
        p.d.rounded_rectangle(p.B(-112, top, 112, bot), radius=44 * p.s, fill=(78, 186, 110))
        y = bot - 30
        while y > top + 12:
            p.line([(-100, y), (100, y)], (52, 150, 84), 5, cap=False)
            y -= 34
        p.line([(-112, top + 4), (112, top + 4)], (120, 214, 146), 8, cap=False)
    p.rr(-96, 6, 96, 52, 14, (255, 196, 61), ow=7)
    p.rr(-60, 220, 60, 300, 16, WHITE, ow=6)
    p.text(0, 262, CUR, 60, (40, 150, 80))
    p.rr(-104, 80, -84, 400, 10, (255, 255, 255), ow=0)
    return p.get()


def bill():
    p = Pen(110, 70, 55, 35)
    p.rr(-48, -28, 48, 28, 8, (88, 196, 116), ow=5)
    p.ell(0, 0, 16, 16, (150, 226, 170), ow=4)
    return p.get()


def row_at(s, i):
    """When breakdown row i lands: its own "line" (default i) plus an optional "delay" in seconds."""
    r = s["rows"][i]
    return beat_at(s, r.get("line", i)) + r.get("delay", 0.0)


def bd_keys(s):
    if "_keys" in s:
        return s["_keys"]
    rows = s["rows"]
    sk = [dict(t=0.0, eyes="wide", mouth="wobble", pose="down", brow=1, sweat=0.5, y=1330)]
    for i, r in enumerate(rows):
        k = dict(ICON_REACT.get(r.get("icon", "coin"), {}))
        k.update(r.get("react", {}))
        k["t"] = row_at(s, i) + 0.3
        sk.append(k)
    tend = row_at(s, len(rows) - 1) + 0.9
    sk.append(dict(t=tend + 0.3, eyes="happy", mouth="smile", pose="thumbs", sweat=0, brow=0, lookx=0, looky=0))
    s["_keys"] = (sk, tend)
    return s["_keys"]


def render_breakdown(s, lt, dur):
    sk, tend = bd_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    rows = s["rows"]
    val = s["start"]
    for i, r in enumerate(rows):
        val += r["amount"] * ease((lt - row_at(s, i) - 0.4) / 0.45)
    done = lt >= tend
    # counter board
    if "_board" not in s:
        s["_board"] = board(860, 230)
    paste_c(img, s["_board"], 540, 300)
    d = ImageDraw.Draw(img)
    d.text((540, 228), plain(s.get("label", "")), font=font(REG, 34), fill=(236, 232, 250), anchor="mm")
    pop = 1 + 0.1 * (1 - ease((lt - tend) / 0.25)) if done else 1
    odometer(img, 540, 324, val, int(126 * pop), YEL if done else WHITE)
    if done and s.get("end_label"):
        q = (lt - tend) / 0.3
        key = "_endstk"
        if key not in s:
            s[key] = sticker(s["end_label"], YEL, 40, rot=-3, fg=INK)
        paste_c(img, s[key], 540, 440, 1.4 - 0.4 * popscale(q, 2.0))
    # jar, level follows the counter
    paste_c(img, jar(val / s.get("jar_max", s["start"]) * 0.92, lt), 260, 470 + 250)
    # current object and its label
    for i, r in enumerate(rows):
        t = row_at(s, i)
        nxt = row_at(s, i + 1) if i + 1 < len(rows) else 1e9
        if lt < t or lt >= nxt + 0.2:
            continue
        q = (lt - t) / 0.35
        out = clamp01((lt - nxt) / 0.2)
        sc = popscale(q, 1.8) * (1 - out)
        if sc <= 0.02:
            continue
        paste_c(img, obj_sprite(r.get("icon", "coin"), lt, r["amount"], r), 770, 570, sc * 0.88)
        lab = Image.new("RGBA", (460, 300), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lab)
        ld.text((230, 30), plain(r["label"]), font=font(HEAVY, 44), fill=INK, anchor="mm", stroke_width=6, stroke_fill=WHITE)
        good = r["amount"] >= 0
        amt = CUR + "0" if r["amount"] == 0 else (("−" if r["amount"] < 0 else "+") + CUR + money(r["amount"]))
        if not r.get("hide_amount"):
            ld.text((230, 100), amt, font=font(HEAVY, 66), fill=(30, 160, 90) if good else (220, 40, 56), anchor="mm",
                    stroke_width=5, stroke_fill=WHITE)
        if r.get("note"):
            yy = 160
            for row in wrap(ld, plain(r["note"]), font(REG, 32), 440):
                ld.text((230, yy), row, font=font(REG, 32), fill=INK, anchor="mm", stroke_width=5, stroke_fill=(214, 244, 232))
                yy += 40
        lq = clamp01((lt - t - 0.1) / 0.3)
        paste_c(img, lab, 770, 925 + (1 - ease(lq)) * 40, 1.0, alpha=min(1.0, lq * 2) * (1 - out))
        # notes fly from the jar to the object
        if r["amount"] > 0:
            for k in range(4):
                fq = (lt - t - 0.3 - k * 0.12) / 0.5
                if 0 < fq < 1:
                    x = lerp(770, 260, ease(fq))
                    y = lerp(570, 560, fq) - 200 * math.sin(math.pi * fq)
                    paste_c(img, bill(), x, y, 1.0, -fq * 540)
        if r["amount"] < 0:
            for k in range(3):
                fq = (lt - t - 0.3 - k * 0.12) / 0.5
                if 0 < fq < 1:
                    x = lerp(260, 770, ease(fq))
                    y = lerp(560, 570, fq) - 200 * math.sin(math.pi * fq)
                    paste_c(img, bill(), x, y, 1.0, fq * 540)
        elif r["amount"] == 0:
            for k, (dx, dy) in enumerate(((-150, -120), (150, -110), (-130, 140), (140, 130))):
                fq = (lt - t - 0.3 - k * 0.08) / 0.6
                if 0 < fq < 1:
                    sparkle(img, 770 + dx, 570 + dy, 34 * math.sin(math.pi * fq))
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1330, "pose": "down"}), lt)
    return img

# ------------------------------------------------------------------ myth ("IS IT TRUE?")
def gift_box(open_q, t):
    """Gift box; open_q 0..1 lifts and tips the lid."""
    p = Pen(560, 620, 280, 330)
    p.rr(-190, -40, 190, 250, 22, (46, 190, 110), ow=10)
    p.rr(-34, -40, 34, 250, 0, YEL, ow=7)
    ly = -40 - 115 * ease(open_q) + 10 * math.sin(t * 9) * open_q * (1 - open_q)
    lr = -18 * ease(open_q)
    lid = Pen(500, 240, 250, 120)
    lid.rr(-215, -40, 215, 50, 18, (36, 170, 96), ow=10)
    lid.rr(-34, -40, 34, 50, 0, YEL, ow=7)
    for s in (-1, 1):
        lid.ell(s * 62, -78, 66, 40, YEL, ow=8)
    lid.ell(0, -64, 30, 30, (255, 180, 30), ow=8)
    im = p.get()
    li = lid.get().rotate(lr, resample=Image.BICUBIC, expand=False)
    im.alpha_composite(li, (280 - 250, int(330 + ly - 10 - 120)))
    return im


def myth_keys(s):
    if "_keys" in s:
        return s["_keys"]
    tv = beat_at(s, s["verdict"]["line"])
    tsc = s.get("scare_at", 1.1)
    tb = tv + 1.25
    tl = beat_at(s, s.get("bars", {}).get("line", 2))
    first = dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="star", mouth="grin", pose="cheer", hop=True)
    if s.get("opener") == "clock":
        first.update(eyes="flat", mouth="wobble", pose="down", sweat=0.7, hop=False, brow=0.6)
    elif s.get("opener") == "memo":
        first.update(eyes="wide", mouth="flat", pose="down", hop=False, brow=0.4)
    elif s.get("opener") == "call":
        first.update(eyes="wide", mouth="open_o", pose="cheeks", hop=False, brow=0.5)
    elif s.get("opener") == "resume":
        first.update(eyes="wide", mouth="wobble", pose="down", hop=False, brow=0.6, sweat=0.5)
    elif s.get("opener") == "passbook":
        first.update(eyes="wide", mouth="open_o", pose="cheeks", hop=False, brow=0.6, sweat=0.4)
    sk = [first,
          dict(t=tsc, eyes="shocked", mouth="open_o", pose="cheeks", sweat=1, brow=1, hop=True),
          dict(t=tv, eyes="happy", mouth="grin", pose="thumbs", sweat=0, brow=0, hop=True),
          dict(t=tb, eyes="normal", mouth="smile", pose="point", lookx=0, looky=-0.9),
          dict(t=tl, eyes="happy", mouth="smile", pose="hold", looky=-0.5)]
    s["_keys"] = (sk, tv, tsc, tb, tl)
    return s["_keys"]


def render_myth(s, lt, dur):
    sk, tv, tsc, tb, tl = myth_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    if lt < tv + 0.25:
        out = clamp01((lt - tv) / 0.25)
        sc = (0.3 + 0.7 * popscale(lt / 0.45, 1.8)) * (1 - out)
        if s.get("opener") == "clock":
            spd = 0.9 if lt < tsc else 0.15
            paste_c(img, wall_clock(lt if lt < tsc else tsc + (lt - tsc) * 0.15, spd), 540, 600, sc)
        elif s.get("opener") == "memo":
            mq = ease(clamp01(lt / 0.45))
            paste_c(img, memo_sprite(s.get("memo_head", "MEMO"), s.get("memo", ""), lt), 540, lerp(-200, 600, mq) if lt < 0.45 else 600,
                    (1 - out), -6 + 6 * mq)
        elif s.get("opener") == "call":
            mq = ease_back(clamp01(lt / 0.45), 1.3)
            paste_c(img, call_sprite(s.get("memo_head", "NEW JOB"), s.get("memo", ""), lt), lerp(1400, 540, mq), 600,
                    (1 - out), lerp(12, 0, mq))
        elif s.get("opener") == "passbook":
            mq = ease_back(clamp01(lt / 0.45), 1.3)
            paste_c(img, passbook_sprite(s.get("memo_head", "PF"), s.get("memo", ""), lt), 540, lerp(-300, 610, mq),
                    (1 - out), lerp(8, 0, mq))
        elif s.get("opener") == "resume":
            mq = ease_back(clamp01(lt / 0.45), 1.3)
            paste_c(img, resume_sprite(s.get("memo_head", "RESUME"), lt if lt < tsc + 1.2 else tsc + 1.2), 540, lerp(1500, 610, mq),
                    (1 - out), lerp(-10, 0, mq))
        else:
            paste_c(img, gift_box(clamp01((lt - 0.3) / 0.35), lt), 540, 600, sc)
        if "_gtag" not in s:
            s["_gtag"] = sticker(s["gift"], YEL, 54, rot=4, fg=INK)
        q = (lt - 0.25) / 0.35
        if q > 0:
            paste_c(img, s["_gtag"], 540, 248, popscale(q, 2.0) * (1 - out))
        # confetti out of the box
        d = ImageDraw.Draw(img)
        for i in range(18 if s.get("opener") not in ("clock", "memo", "call", "resume", "passbook") else 0):
            fq = (lt - 0.35 - (i % 6) * 0.05) / 1.3
            if 0 < fq < 1 and lt < tv:
                ang = math.radians(-160 + i * 140 / 17)
                x = 540 + math.cos(ang) * 420 * ease(fq)
                y = 470 + math.sin(ang) * 380 * ease(fq) + 520 * fq * fq
                c = (RED, YEL, (54, 110, 226), WHITE, (46, 190, 110))[i % 5]
                rr = 14
                d.rounded_rectangle([x - rr, y - rr * 0.5, x + rr, y + rr * 0.5], radius=4, fill=c, outline=OUT, width=3)
        if lt >= tsc:
            if "_scare" not in s:
                s["_scare"] = sticker(s["scare"], RED, 56, rot=-6)
            q = (lt - tsc) / 0.3
            paste_c(img, s["_scare"], 540, 880, (1.6 - 0.6 * popscale(q, 2.0)) * (1 - out))
    # FALSE burst, then parked as a small stamp
    if lt >= tv:
        q = (lt - tv) / 0.35
        b = burst(s["verdict"]["text"], col=(30, 160, 96))
        if lt < tb:
            paste_c(img, b, 540, 620, 0.3 + 0.75 * popscale(q, 2.2))
        else:
            mq = ease((lt - tb) / 0.35)
            paste_c(img, b, lerp(540, 860, mq), lerp(620, 262, mq), lerp(1.05, 0.34, mq), lerp(0, 8, mq))
        if 0 <= lt - tv < 0.45:
            speed_lines(img, 540, 620, (lt - tv) / 0.45)
    # bracket bar
    bs = s.get("bars")
    if bs and lt >= tb + 0.1:
        bx0, bx1, by0, by1, yl = 400, 680, 360, 980, 500
        gq = ease((lt - tb - 0.1) / 0.5)
        top = by1 - (by1 - by0) * gq
        d = ImageDraw.Draw(img)
        lowc, hic = (54, 110, 226), (234, 56, 70)
        p = Pen(W, H)
        p.rr(bx0 + 10, top + 12, bx1 + 10, by1 + 12, 26, mix((250, 214, 182), OUT, 0.35), ow=0)
        p.rr(bx0, max(top, yl), bx1, by1, 26, lowc, ow=9)
        if top < yl:
            p.rr(bx0, top, bx1, yl + 26, 26, hic, ow=9)
            p.rr(bx0 + 5, yl - 4, bx1 - 5, yl + 30, 0, lowc, ow=0)
            p.line([(bx0 + 3, yl), (bx1 - 3, yl)], OUT, 9, cap=False)
        bar = p.get()
        img.alpha_composite(bar)
        d = ImageDraw.Draw(img)
        if gq > 0.6:
            d.text(((bx0 + bx1) / 2, (yl + by1) / 2), bs["below"], font=font(HEAVY, 110), fill=WHITE, anchor="mm",
                   stroke_width=8, stroke_fill=OUT)
        if top < yl - 60:
            d.text(((bx0 + bx1) / 2, (top + yl) / 2 + 4), bs["above"], font=font(HEAVY, 84), fill=WHITE, anchor="mm",
                   stroke_width=8, stroke_fill=OUT)
        # dashed bracket line and its label
        lq = ease((lt - tb - 0.5) / 0.35)
        if lq > 0:
            x = 150
            while x < 150 + 860 * lq:
                d.line([(x, yl), (min(x + 34, 1010), yl)], fill=OUT, width=10)
                x += 58
            if "_lline" not in s:
                s["_lline"] = sticker(bs["line_label"], YEL, 36, rot=-3, fg=INK)
            paste_c(img, s["_lline"], 880, yl - 58, popscale(lq, 2.0))
        # notes left of the bar
        for key, y, col, tt in (("above_note", 400, (234, 56, 70), tb + 0.75), ("below_note", 760, (54, 110, 226), tl + 0.2)):
            if bs.get(key) and lt >= tt:
                sk_ = "_n" + key
                if sk_ not in s:
                    s[sk_] = sticker(bs[key], col, 42, rot=-4)
                nq = (lt - tt) / 0.3
                im = s[sk_]
                paste_c(img, im, max(24 + im.width / 2, 200), y, popscale(nq, 2.0))
    # point cards, one per line (spec "points": [{"text", "line"}])
    for i, pt in enumerate(s.get("points") or []):
        t = beat_at(s, pt["line"])
        if lt >= t:
            k = "_pt%d" % i
            if k not in s:
                s[k] = point_card(pt["text"])
            q = (lt - t) / 0.35
            paste_c(img, s[k], 540 + (1 - ease(clamp01(q))) * 600, 470 + i * 160, 0.6 + 0.4 * popscale(q, 2.0))
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    if 0 <= lt - tsc < 0.25 and lt < tv:
        img = shake(img, 0.5 * (1 - (lt - tsc) / 0.25), lt)
    if 0 <= lt - tv < 0.3:
        img = shake(img, 0.7 * (1 - (lt - tv) / 0.3), lt)
    return img


# ------------------------------------------------------------------ cta
def render_cta(s, lt, dur):
    dark = s.get("_room", "day") in ("evening", "store")
    img = room_frame(s.get("_room", "day"), s["_t0"] + lt)
    tf = beat_at(s, 1)
    keys = [dict(t=0.0, y=1330, x=300, eyes="happy", mouth="grin", pose="wave", ease="back", dur=0.45),
            dict(t=tf + 0.8, eyes="star", mouth="grin", pose="cheer", hop=True)]
    # speech bubble with the question
    if "_bub" not in s:
        # measure the text first so the bubble grows to fit a 3-line question plus its sub line
        m = Pen(960, 900, 30, 30)
        ym = draw_rich(m.d, s["question"], 92 * m.s, 60 * m.s + m.ox * m.s, 60 * m.s + m.oy * m.s, 780 * m.s,
                       color=INK, hicolor=(226, 34, 56), base=HEAVY, align="center", lh=104 * m.s)
        if s.get("sub"):
            ym = draw_rich(m.d, s["sub"], 52 * m.s, 60 * m.s + m.ox * m.s, ym + 20 * m.s, 780 * m.s, color=(90, 86, 110),
                           align="center", lh=64 * m.s)
        bh = max(420, int((ym / m.s - m.oy) + 44))
        p = Pen(960, bh + 140, 30, 30)
        p.poly([(160, bh - 20), (270, bh - 20), (150, bh + 80)], WHITE, ow=10)
        p.rr(0, 0, 900, bh, 64, WHITE, ow=10)
        p.d.rectangle(p.B(150, bh - 40, 280, bh - 8), fill=WHITE)
        dd = p.d
        y = draw_rich(dd, s["question"], 92 * p.s, 60 * p.s + p.ox * p.s, 60 * p.s + p.oy * p.s, 780 * p.s,
                      color=INK, hicolor=(226, 34, 56), base=HEAVY, align="center", lh=104 * p.s)
        if s.get("sub"):
            draw_rich(dd, s["sub"], 52 * p.s, 60 * p.s + p.ox * p.s, y + 20 * p.s, 780 * p.s, color=(90, 86, 110),
                      align="center", lh=64 * p.s)
        s["_bub"] = p.get()
    q = lt / 0.4
    paste_c(img, s["_bub"], 540, 230 + s["_bub"].height / 2, 0.3 + 0.7 * popscale(q, 1.6))
    if lt >= tf:
        q = (lt - tf) / 0.35
        if "_btn" not in s:
            txt = plain(s.get("follow", "Follow for more"))
            p = Pen(10, 10)
            tw = p.tlen(txt, 66)
            p = Pen(tw + 160, 170, 15, 15)
            p.rr(0, 8, tw + 130, 148, 70, mix(YEL, OUT, 0.45), ow=0)
            p.rr(0, 0, tw + 130, 140, 70, YEL, ow=10)
            p.text((tw + 130) / 2, 72, txt, 66, INK)
            s["_btn"] = p.get()
        tap = tf + 0.85
        press = 1 - 0.08 * math.sin(math.pi * clamp01((lt - tap) / 0.2))
        paste_c(img, s["_btn"], 540, 870, (0.3 + 0.7 * popscale(q, 2.0)) * press)
        if lt >= tap:
            rq = (lt - tap) / 0.5
            if rq < 1:
                d = ImageDraw.Draw(img)
                for k in range(2):
                    rr = 30 + 160 * ease(clamp01(rq - k * 0.25))
                    d.ellipse([700 - rr, 900 - rr * 0.6, 700 + rr, 900 + rr * 0.6], outline=WHITE, width=8)
        if s.get("follow_sub"):
            d = ImageDraw.Draw(img)
            fq = ease((lt - tf - 0.2) / 0.3)
            d.text((540, 990 + (1 - fq) * 20), plain(s["follow_sub"]), font=font(HEAVY, 46),
                   fill=WHITE if dark else INK, anchor="mm", stroke_width=6 if dark else 0, stroke_fill=OUT)
        # cartoon cursor
        cq = (lt - tf - 0.4) / 0.45
        if cq > 0:
            cx = lerp(1000, 700, ease(cq))
            cy = lerp(1300, 900, ease(cq)) + (10 if tap <= lt < tap + 0.15 else 0)
            p = Pen(140, 170, 40, 20)
            p.limb([(0, 0), (0, 60)], WHITE, 34, ow=8)
            p.rr(-22, 40, 70, 130, 30, WHITE, ow=8)
            for fx in (22, 44):
                p.line([(fx, 50), (fx, 80)], OUT, 5)
            paste_c(img, p.get(), cx + 30, cy + 55, 1.0, 12)
    if s.get("_room") == "evening" and "_cg" not in s:
        s["_cg"] = True
    place(img, SEEKER, pose_state(keys, lt, {"x": 300, "y": 2300, "pose": "wave"}), lt)
    return img


# ------------------------------------------------------------------ quiz
OPT_COLS = ((54, 110, 226), (240, 130, 40), (128, 92, 214))


def q_card(text):
    rows = wrap_words(plain(text), 24)
    h = 70 + 74 * len(rows)
    p = Pen(940, h + 24, 10, 10)
    p.rr(8, 14, 928, h + 8, 40, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 920, h, 40, WHITE, ow=9)
    for i, r in enumerate(rows):
        p.text(460, 35 + 37 + 74 * i, r, 60, INK)
    return p.get()


def opt_chip(letter, text, col, state=0):
    """state 0 plain, 1 right (green, tick), 2 wrong (grey, cross)."""
    p = Pen(900, 150, 10, 10)
    fill = WHITE if state == 0 else ((30, 160, 96) if state == 1 else (206, 206, 214))
    fg = INK if state == 0 else (WHITE if state == 1 else (120, 120, 132))
    p.rr(6, 12, 886, 136, 40, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 880, 124, 40, fill, ow=8)
    p.ell(72, 62, 44, 44, col if state != 2 else (160, 160, 172), ow=6)
    p.text(72, 64, letter, 52, WHITE)
    size = 54 if p.tlen(text, 54) < 680 else 44
    p.text(138, 64, plain(text), size, fg, anchor="lm")
    if state == 1:
        p.ell(812, 62, 40, 40, WHITE, ow=6)
        p.line([(790, 64), (806, 80), (834, 44)], (30, 160, 96), 11)
    elif state == 2:
        p.line([(140, 62), (720, 62)], RED, 10)
    return p.get()


def quiz_keys(s):
    if "_keys" in s:
        return s["_keys"]
    tv = beat_at(s, s["reveal_line"])
    tb = tv + 1.3
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="wide", mouth="flat", pose="think", hop=True, brow=0.5),
          dict(t=0.9, eyes="normal", mouth="wobble", pose="think", looky=-0.9, lookx=0.3, brow=0.6),
          dict(t=tv, eyes="star", mouth="grin", pose="cheer", hop=True, brow=0, looky=0, lookx=0),
          dict(t=tb, eyes="happy", mouth="smile", pose="point", looky=-0.9)]
    s["_keys"] = (sk, tv, tb)
    return s["_keys"]


def render_quiz(s, lt, dur):
    sk, tv, tb = quiz_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    if "_qc" not in s:
        s["_qc"] = q_card(s["question"])
    qy = 250 + s["_qc"].height / 2
    q = lt / 0.4
    paste_c(img, s["_qc"], 540, lerp(-300, qy, ease_back(clamp01(q), 1.4)), 1.0, lerp(-8, 0, ease(clamp01(q))))
    top = 250 + s["_qc"].height + 30
    ans = s["answer"]
    for i, o in enumerate(s["options"]):
        t = 0.25 + i * 0.15
        if lt < t:
            continue
        st = 0 if lt < tv else (1 if i == ans else 2)
        k = "_o%d_%d" % (i, st)
        if k not in s:
            s[k] = opt_chip("ABC"[i], o, OPT_COLS[i % 3], st)
        y = top + 75 + i * 160
        x = 540 + (1 - ease(clamp01((lt - t) / 0.35))) * (900 if i % 2 else -900)
        sc, al = 1.0, 1.0
        if lt >= tv:
            pq = (lt - tv) / 0.35
            if i == ans:
                sc = 1.0 + 0.12 * math.sin(math.pi * clamp01(pq))
            if lt >= tb:
                mq = ease((lt - tb) / 0.4)
                if i == ans:
                    y = lerp(y, top + 75, mq)
                else:
                    al = 1 - mq
                    y += 260 * mq
        if al > 0.02:
            paste_c(img, s[k], x, y, sc, 0, al)
    if 0 <= lt - tv < 0.45:
        speed_lines(img, 540, top + 75 + ans * 160, (lt - tv) / 0.45)
    # 3-2-1 countdown until the reveal
    c0 = 0.7
    if c0 <= lt < tv:
        n = 3 - int(3 * (lt - c0) / max(0.3, tv - c0))
        paste_c(img, alarm_clock(max(1, n), lt), 170, 1300, 0.9 * popscale((lt - c0) / 0.3, 1.8))
    # point cards under the answer
    for i, pt in enumerate(s.get("points") or []):
        t = beat_at(s, pt["line"])
        if lt >= max(t, tb + 0.4):
            k = "_pt%d" % i
            if k not in s:
                s[k] = point_card(pt["text"])
            q = (lt - max(t, tb + 0.4)) / 0.35
            paste_c(img, s[k], 540 + (1 - ease(clamp01(q))) * 600, top + 195 + i * 128, 0.6 + 0.4 * popscale(q, 2.0))
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    if 0 <= lt - tv < 0.3:
        img = shake(img, 0.6 * (1 - (lt - tv) / 0.3), lt)
    return img


# ------------------------------------------------------------------ versus
def vs_head(text, col):
    p = Pen(470, 130, 10, 10)
    p.rr(6, 12, 456, 122, 34, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 450, 110, 34, col, ow=9)
    p.text(225, 57, text, 56 if p.tlen(text, 56) < 400 else 46, WHITE, stroke=6)
    return p.get()


def vs_card(text, good):
    rows = wrap_words(plain(text), 15)
    h = max(128, 40 + 56 * len(rows))
    tint = (226, 248, 234) if good else ((240, 240, 246) if good is None else (253, 228, 230))
    p = Pen(470, h + 24, 10, 10)
    p.rr(6, 12, 456, h + 8, 30, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 450, h, 30, tint, ow=7)
    p.ell(46, 46, 26, 26, (30, 160, 96) if good else ((150, 150, 166) if good is None else RED), ow=5)
    if good is None:
        p.ell(46, 46, 7, 7, WHITE, ow=0)
    elif good:
        p.line([(33, 47), (43, 58), (60, 35)], WHITE, 8)
    else:
        p.line([(36, 36), (56, 56)], WHITE, 8); p.line([(56, 36), (36, 56)], WHITE, 8)
    y0 = h / 2 - 56 * (len(rows) - 1) / 2
    for i, r in enumerate(rows):
        p.text(250, y0 + 56 * i, r, 44, INK)
    return p.get()


def vs_disc(t):
    p = Pen(190, 190, 95, 95)
    p.ell(0, 0, 80, 80, YEL, ow=10)
    p.text(0, 6, "VS", 74, INK)
    return p.get()


def versus_keys(s):
    if "_keys" in s:
        return s["_keys"]
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="wide", mouth="open_o", pose="cheeks", hop=True, brow=0.4)]
    for i, r in enumerate(s["rows"]):
        t = beat_at(s, r["line"])
        sk.append(dict(t=t, eyes="normal", mouth="smile", pose="pointl", lookx=-0.8, looky=-0.6, brow=0))
        sk.append(dict(t=t + 0.6, eyes="flat", mouth="wobble", pose="point", lookx=0.8, looky=-0.6, brow=0.5))
    w = s.get("winner")
    if w:
        sk.append(dict(t=beat_at(s, w["line"]), eyes="happy", mouth="grin", pose="thumbs", lookx=0, looky=0, hop=True, brow=0))
    s["_keys"] = sk
    return sk


def render_versus(s, lt, dur):
    sk = versus_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    L, R = s["left"], s["right"]
    if "_hl" not in s:
        s["_hl"] = vs_head(L["head"], BADGE_COLS.get(L.get("col", "green"), (30, 160, 96)))
        s["_hr"] = vs_head(R["head"], BADGE_COLS.get(R.get("col", "red"), RED))
    hq = clamp01(lt / 0.4)
    paste_c(img, s["_hl"], lerp(-300, 285, ease_back(hq, 1.3)), 350, 1.0, lerp(-10, -3, hq))
    paste_c(img, s["_hr"], lerp(1380, 795, ease_back(hq, 1.3)), 350, 1.0, lerp(10, 3, hq))
    # divider
    d = ImageDraw.Draw(img)
    dq = ease(clamp01((lt - 0.2) / 0.5))
    if dq > 0:
        d.line([(540, 440), (540, 440 + 520 * dq)], fill=OUT, width=10)
    vq = (lt - 0.3) / 0.35
    if vq > 0:
        paste_c(img, vs_disc(lt), 540, 350, popscale(vq, 2.0), lerp(-180, 0, ease(clamp01(vq))))
    y = 455
    for i, r in enumerate(s["rows"]):
        t = beat_at(s, r["line"])
        if i:
            y += 18
        kl, kr = "_vl%d" % i, "_vr%d" % i
        if kl not in s:
            # optional "mark": "left"/"right" ticks that side and leaves the other neutral (polls)
            mk = r.get("mark")
            s[kl] = vs_card(r["left"], True if mk in (None, "left") else None)
            s[kr] = vs_card(r["right"], False if mk is None else (True if mk == "right" else None))
        h = max(s[kl].height, s[kr].height) - 24
        cy = y + h / 2 + 12
        if lt >= t:
            q = (lt - t) / 0.35
            paste_c(img, s[kl], 285 - (1 - ease(clamp01(q))) * 700, cy, 0.7 + 0.3 * popscale(q, 2.0))
        if lt >= t + 0.45:
            q = (lt - t - 0.45) / 0.35
            paste_c(img, s[kr], 795 + (1 - ease(clamp01(q))) * 700, cy, 0.7 + 0.3 * popscale(q, 2.0))
        y += h
    w = s.get("winner")
    if w and lt >= beat_at(s, w["line"]):
        if "_win" not in s:
            s["_win"] = sticker(w["text"], (30, 160, 96), 52, rot=-4)
        q = (lt - beat_at(s, w["line"])) / 0.3
        paste_c(img, s["_win"], 540, 350, 1.25 * popscale(q, 2.0), -4)
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    return img

# ------------------------------------------------------------------ speedround
def sr_card(n, text, col=(54, 110, 226)):
    rows = wrap_words(plain(text), 19)
    h = max(150, 44 + 64 * len(rows))
    p = Pen(940, h + 24, 10, 10)
    p.rr(6, 12, 926, h + 8, 36, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 920, h, 36, WHITE, ow=8)
    p.ell(66, h / 2, 40, 40, col, ow=6)
    p.text(66, h / 2 + 2, str(n), 50, WHITE)
    y0 = h / 2 - 64 * (len(rows) - 1) / 2
    for i, r in enumerate(rows):
        p.text(128, y0 + 64 * i + 2, r, 52, INK, anchor="lm")
    return p.get()


def sr_keys(s):
    if "_keys" in s:
        return s["_keys"]
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="wide", mouth="open_o", pose="cheeks", hop=True, brow=0.4)]
    for it in s["items"]:
        ta, ts = beat_at(s, it["line"]), beat_at(s, it["stamp"])
        sk.append(dict(t=ta, eyes="normal", mouth="wobble", pose="think", looky=-0.9, lookx=0.2, brow=0.6))
        if it["verdict"]:
            sk.append(dict(t=ts, eyes="happy", mouth="grin", pose="thumbs", hop=True, looky=0, lookx=0, brow=0))
        else:
            sk.append(dict(t=ts, eyes="wide", mouth="open_o", pose="cheeks", hop=True, looky=0, lookx=0, brow=0.7))
    s["_keys"] = sk
    return sk


def render_speedround(s, lt, dur):
    sk = sr_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    if "_hd" not in s:
        s["_hd"] = sticker(s.get("head", "TRUE OR FALSE?"), YEL, 64 if len(s.get("head", "")) < 16 else 52, rot=-3, fg=INK)
    hq = (lt - 0.05) / 0.35
    fb = s.get("follow_banner")
    ha = 1.0 if not fb else 1 - clamp01((lt - beat_at(s, fb["line"]) + 0.2) / 0.25)
    if hq > 0 and ha > 0.02:
        paste_c(img, s["_hd"], 540, 282, popscale(hq, 2.0), -3, ha)
    y = 372
    for i, it in enumerate(s["items"]):
        k = "_c%d" % i
        if k not in s:
            s[k] = sr_card(i + 1, it["text"], BADGE_COLS.get(s.get("num_col", "blue"), (54, 110, 226)))
        h = s[k].height - 24
        cy = y + h / 2 + 12
        ta, ts = beat_at(s, it["line"]), beat_at(s, it["stamp"])
        if lt >= ta:
            q = (lt - ta) / 0.35
            paste_c(img, s[k], 540 + (1 - ease(clamp01(q))) * (900 if i % 2 else -900), cy, 0.7 + 0.3 * popscale(q, 2.0))
            if s.get("timer", True) and ta + 0.4 <= lt < ts:
                left = ts - lt
                paste_c(img, alarm_clock(max(1, int(math.ceil(left))), lt), 960, cy - h / 2 + 10, 0.42)
        if lt >= ts:
            sk_ = "_s%d" % i
            if sk_ not in s:
                good = it["verdict"]
                s[sk_] = sticker(it.get("tag", "TRUE" if good else "FALSE"), (30, 160, 96) if good else RED, 54 if "tag" not in it else 40, rot=-12)
            q = (lt - ts) / 0.3
            paste_c(img, s[sk_], 865, cy, lerp(2.2, 1.0, ease(clamp01(q))), -12, clamp01(q * 3))
            if 0 <= lt - ts < 0.4:
                speed_lines(img, 865, cy, (lt - ts) / 0.4)
        y += h + 22
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    for it in s["items"]:
        d = lt - beat_at(s, it["stamp"])
        if 0 <= d < 0.25:
            img = shake(img, 0.5 * (1 - d / 0.25), lt)
    return img


# ------------------------------------------------------------------ teardown (offer letter, clause by clause)
def td_paper(s, lt):
    W = 940
    cl = s["clauses"]
    rows = [wrap_words(plain(c["v"]), 28) for c in cl]
    H = 210 + sum(64 + 52 * len(r) for r in rows) + 30
    p = Pen(W + 40, H + 40, 20, 20)
    p.rr(8, 12, W + 8, H + 12, 24, (150, 190, 176), ow=0)
    p.rr(0, 0, W, H, 24, PAPER, ow=9)
    p.d.rounded_rectangle(p.B(5, 5, W - 5, 34), radius=20 * p.s, fill=(54, 98, 200))
    p.d.rectangle(p.B(5, 22, W - 5, 34), fill=(54, 98, 200))
    p.text(40, 110, plain(s.get("title", "OFFER LETTER")), 58, INK, anchor="ls")
    p.text(40, 160, plain(s.get("company", "")), 32, (110, 110, 126), face=REG, anchor="ls")
    p.line([(40, 182), (W - 40, 182)], (220, 214, 200), 4, cap=False)
    y = 226
    for c, r in zip(cl, rows):
        t = beat_at(s, c["line"])
        q = ease((lt - t) / 0.45)
        p.text(40, y, plain(c["k"]).upper(), 28, (130, 130, 146), face=REG, anchor="ls")
        y += 12
        for j, row in enumerate(r):
            yy = y + 52 * j + 40
            if q > 0:
                tw = p.tlen(row, 42)
                qq = clamp01(q * len(r) - j)
                if qq > 0:
                    p.rr(32, yy - 40, 32 + (tw + 18) * qq, yy + 10, 10, (255, 226, 92), ow=0)
            p.text(40, yy, row, 42, INK, anchor="ls")
        y += 52 * len(r) + 52
    return p.get(), H


def td_keys(s):
    if "_keys" in s:
        return s["_keys"]
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="star", mouth="grin", pose="cheer", hop=True)]
    for c in s["clauses"]:
        t = beat_at(s, c["line"])
        sk.append(dict(t=t, eyes="squint", mouth="flat", pose="think", looky=-0.9, lookx=0.2, brow=0.6, hop=False))
        if c.get("note"):
            sk.append(dict(t=beat_at(s, c.get("note_line", c["line"])) + 0.5, **c.get("react", dict(eyes="shocked", mouth="open_o", pose="cheeks", brow=1, sweat=0.6, hop=True, looky=0))))
    s["_keys"] = sk
    return sk


def render_teardown(s, lt, dur):
    sk = td_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    paper, H = td_paper(s, lt)
    a = ease_back(clamp01(lt / 0.55), 1.1)
    top = 225
    paste_c(img, paper, 540 + 1200 * (1 - a), top + H / 2 + 20, 1.0, 10 * (1 - ease(clamp01(lt / 0.55))))
    rows = [wrap_words(plain(c["v"]), 28) for c in s["clauses"]]
    y = top + 20 + 226
    for i, c in enumerate(s["clauses"]):
        if c.get("note"):
            tn = beat_at(s, c.get("note_line", c["line"])) + 0.5
            if lt >= tn:
                k = "_n%d" % i
                if k not in s:
                    s[k] = sticker(c["note"], BADGE_COLS.get(c.get("col", "red"), RED), 40, rot=-5)
                q = (lt - tn) / 0.3
                paste_c(img, s[k], 1040 - s[k].width / 2, y + 52 * len(rows[i]) + 30, popscale(q, 2.0), -5)
        y += 12 + 52 * len(rows[i]) + 52
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    return img

# ------------------------------------------------------------------ barrace (share of pay kept, country by country)
def br_row(r, fill_q):
    """One country row: coloured code chip, amount, a track that fills to r["pct"]."""
    p = Pen(960, 176, 10, 10)
    p.rr(6, 12, 946, 162, 30, mix((236, 240, 246), OUT, 0.3), ow=0)
    p.rr(0, 0, 940, 150, 30, WHITE, ow=7)
    col = BADGE_COLS.get(r.get("col", "blue"), (54, 110, 226))
    p.rr(22, 18, 172, 72, 20, col, ow=5)
    p.text(97, 47, plain(r["code"]), 40 if len(r["code"]) < 4 else (30 if len(r["code"]) <= 6 else 23), WHITE)
    p.text(194, 47, plain(r["amount"]), 44, INK, anchor="lm")
    if r.get("sub"):
        p.text(918, 47, plain(r["sub"]), 28, (120, 120, 136), face=REG, anchor="rm")
    x0, x1, y0, y1 = 22, 918, 88, 134
    p.rr(x0, y0, x1, y1, 23, (232, 234, 240), ow=4)
    mx = r.get("_max", 100.0)
    unit = r.get("_unit")
    pct = r["pct"] * fill_q
    if pct > 0.005 * mx:
        xe = x0 + (x1 - x0) * min(1.0, pct / mx)
        p.rr(x0, y0, max(x0 + 46, xe), y1, 23, col, ow=4)
        if r.get("bar_text") is not None:
            lab = r["bar_text"]
        elif unit:
            lab = ("%.1f %s" % (pct, unit)) if r["pct"] % 1 else ("%d %s" % (round(pct), unit))
        else:
            lab = ("%.1f%%" % pct) if r["pct"] % 1 else ("%d%%" % round(pct))
        if not lab:
            pass
        elif xe - x0 > 170:
            p.text(xe - 16, 112, lab, 38, WHITE, anchor="rm", stroke=4)
        else:
            p.text(xe + 14, 112, lab, 38, INK, anchor="lm")
    return p.get()


def br_keys(s):
    if "_keys" in s:
        return s["_keys"]
    sk = [dict(t=0.0, y=1330, ease="back", dur=0.5, eyes="wide", mouth="open_o", pose="cheeks", hop=True, brow=0.4)]
    for r in s["rows"]:
        t = beat_at(s, r["line"])
        sk.append(dict(t=t, eyes="normal", mouth="wobble", pose="think", looky=-0.9, lookx=0.2, brow=0.6))
        sk.append(dict(t=t + 0.9, **r.get("react", dict(eyes="happy", mouth="smile", pose="pointl", looky=-0.6, lookx=-0.6, brow=0))))
    w = s.get("winner")
    if w:
        sk.append(dict(t=beat_at(s, w["line"]), eyes="star", mouth="grin", pose="cheer", hop=True, lookx=0, looky=0, brow=0))
    s["_keys"] = sk
    return sk


def render_barrace(s, lt, dur):
    sk = br_keys(s)
    img = room_frame(s.get("_room_override", "day"), s["_t0"] + lt)
    if "_hd" not in s:
        s["_hd"] = sticker(s.get("head", "WHO KEEPS MORE?"), YEL, 60, rot=-3, fg=INK)
    hq = (lt - 0.05) / 0.35
    fb = s.get("follow_banner")
    ha = 1.0 if not fb else 1 - clamp01((lt - beat_at(s, fb["line"]) + 0.2) / 0.25)
    if hq > 0 and ha > 0.02:
        paste_c(img, s["_hd"], 540, 282, popscale(hq, 2.0), -3, ha)
    y = 345
    for i, r in enumerate(s["rows"]):
        t = beat_at(s, r["line"])
        if lt >= t:
            q = (lt - t) / 0.35
            fq = ease(clamp01((lt - t - 0.3) / 0.9))
            if s.get("max"):
                r["_max"] = float(s["max"])
            if s.get("unit"):
                r["_unit"] = s["unit"]
            im = br_row(r, fq)
            paste_c(img, im, 540 + (1 - ease(clamp01(q))) * (900 if i % 2 else -900), y + 80, 0.7 + 0.3 * popscale(q, 2.0))
            if r.get("note") and lt >= t + 1.3:
                k = "_n%d" % i
                if k not in s:
                    s[k] = sticker(r["note"], BADGE_COLS.get(r.get("note_col", "red"), RED), 34, rot=-6)
                nq = (lt - t - 1.3) / 0.3
                paste_c(img, s[k], 900 - s[k].width / 2 + 40, y + 6, popscale(nq, 2.0), -6)
        y += 154
    w = s.get("winner")
    if w and w.get("text") and lt >= beat_at(s, w["line"]):
        if "_win" not in s:
            s["_win"] = sticker(w["text"], (30, 160, 96), 46, rot=-4)
        q = (lt - beat_at(s, w["line"])) / 0.3
        paste_c(img, s["_win"], 540, 282, 1.15 * popscale(q, 2.0), -4)
        if 0 <= lt - beat_at(s, w["line"]) < 0.4:
            speed_lines(img, 540, 282, (lt - beat_at(s, w["line"])) / 0.4)
    if s.get("foot"):
        if "_ft" not in s:
            tw = Pen(10, 10).tlen(plain(s["foot"]), 26, face=REG)
            fp = Pen(tw + 60, 60, 5, 5)
            fp.rr(0, 0, tw + 48, 46, 23, WHITE, ow=4)
            fp.text(tw / 2 + 24, 24, plain(s["foot"]), 26, (60, 60, 76), face=REG)
            s["_ft"] = fp.get()
        paste_c(img, s["_ft"], 540, y + 30, 1.0, 0, clamp01(lt / 0.5))
    place(img, SEEKER, pose_state(sk, lt, {"x": 540, "y": 1750, "pose": "down"}), lt)
    return img


RENDER = {"phone": render_phone, "offer": render_offer, "breakdown": render_breakdown, "cta": render_cta,
          "myth": render_myth, "quiz": render_quiz, "versus": render_versus,
          "speedround": render_speedround, "teardown": render_teardown,
          "barrace": render_barrace}
if hearing:
    RENDER.update(hearing=hearing.render_hearing, series_end=hearing.render_series_end)


# ------------------------------------------------------------------ overlays
BADGE_COLS = {"red": RED, "yellow": YEL, "green": (30, 160, 96), "blue": (54, 110, 226),
              "orange": (240, 130, 40), "purple": (128, 92, 214),
              "pink": (226, 80, 140), "teal": (20, 150, 160), "brown": (150, 100, 60),
              "navy": (40, 60, 140), "lime": (118, 185, 0),
              "maroon": (150, 30, 60), "gold": (204, 150, 10), "cyan": (0, 160, 205), "magenta": (186, 40, 170),
              "indigo": (75, 60, 180), "coral": (240, 100, 80)}


def badge(img, spec, gt):
    txt = spec.get("series", "")
    if not txt:
        return
    key = "_badge"
    if key not in spec:
        col = BADGE_COLS.get(spec.get("series_color", "red"), YEL)
        light = col == YEL
        p = Pen(10, 10)
        tw = p.tlen(txt, 40)
        p = Pen(tw + 110, 110, 15, 15)
        p.rr(0, 6, tw + 80, 76, 35, mix(col, OUT, 0.45), ow=0)
        p.rr(0, 0, tw + 80, 70, 35, col, ow=7)
        p.text((tw + 80) / 2, 37, txt, 40, INK if light else WHITE)
        spec[key] = p.get()
    a = gt / 0.4
    paste_c(img, spec[key], W / 2, 126 - (1 - ease(a)) * 120, 0.6 + 0.4 * popscale(a, 2.0), -2 + 2 * ease(a))


def follow_banner(img, spec, s, lt):
    """Slide field "follow_banner": {"line": n, "text": "..."} pins a FOLLOW ask under the badge from that line on."""
    fb = s.get("follow_banner")
    if not fb:
        return
    tb = beat_at(s, fb["line"])
    if lt < tb:
        return
    if fb.get("until") is not None and lt >= beat_at(s, fb["until"]):
        return
    if "_fban" not in s:
        col = BADGE_COLS.get(spec.get("series_color", "red"), YEL)
        a = sticker("FOLLOW", RED, 40)
        b = sticker(fb["text"], col, 40, fg=INK if col == YEL else WHITE)
        im = Image.new("RGBA", (a.width + b.width - 10, max(a.height, b.height)), (0, 0, 0, 0))
        im.alpha_composite(b, (a.width - 10, (im.height - b.height) // 2))
        im.alpha_composite(a, (0, (im.height - a.height) // 2))
        s["_fban"] = im
    q = (lt - tb) / 0.35
    sc = min(1.0, 1000 / s["_fban"].width) * (0.6 + 0.4 * popscale(q, 2.0))
    paste_c(img, s["_fban"], W / 2, 236 - (1 - ease(q)) * 60, sc)


def caption(img, words, lt, line_dur):
    """Karaoke captions: 2-3 words at a time; each word springs in as it's spoken and a yellow box slides to it."""
    if not words:
        return
    lens = [len(w) + 1 for w in words]
    tot = float(sum(lens))
    starts, acc = [], 0.0
    for L in lens:
        starts.append(acc / tot * line_dur); acc += L
    wi = max(i for i in range(len(words)) if starts[i] <= lt) if lt > 0 else 0
    ch = next(c for c in chunks3(words) if wi in c)
    d = ImageDraw.Draw(img)
    f = font(HEAVY, CAP_SIZE)
    sp = d.textlength(" ", font=f)
    rows, cur, cw = [], [], 0
    for k in ch:
        w = d.textlength(words[k], font=f)
        if cur and cw + sp + w > 860:
            rows.append(cur); cur, cw = [], 0
        cur.append(k); cw += (sp if cw else 0) + w
    rows.append(cur)
    boxes = {}
    lh = int(CAP_SIZE * 1.22)
    y = CAP_Y - (len(rows) - 1) * lh / 2
    for row in rows:
        ws = [d.textlength(words[k], font=f) for k in row]
        x = W / 2 - (sum(ws) + sp * (len(row) - 1)) / 2
        for k, w in zip(row, ws):
            boxes[k] = (x, y, w)
            x += w + sp
        y += lh
    # sliding highlight box
    q = ease((lt - starts[wi]) / 0.1)
    bx, by, bw = boxes[wi]
    if wi - 1 in boxes:
        px, py, pw = boxes[wi - 1]
        bx, by, bw = lerp(px, bx, q), lerp(py, by, q), lerp(pw, bw, q)
    d.rounded_rectangle([bx - 18, by - CAP_SIZE * 0.62, bx + bw + 18, by + CAP_SIZE * 0.6], radius=22,
                        fill=YEL, outline=OUT, width=6)
    for k in ch:
        if k > wi:
            continue
        x, y, w = boxes[k]
        sq = (lt - starts[k]) / 0.16
        sc = 0.6 + 0.4 * popscale(sq, 2.2)
        fk = font(HEAVY, CAP_SIZE * sc)
        if k == wi:
            d.text((x + w / 2, y), words[k], font=fk, fill=INK, anchor="mm")
        else:
            d.text((x + w / 2, y), words[k], font=fk, fill=WHITE, anchor="mm", stroke_width=9, stroke_fill=OUT)


def progress(img, slides, s, lt):
    d = ImageDraw.Draw(img)
    gx, sx = 6, 24
    segw = (W - 2 * sx - gx * (len(slides) - 1)) / len(slides)
    for j, s2 in enumerate(slides):
        x0 = sx + j * (segw + gx)
        d.rounded_rectangle([x0, 28, x0 + segw, 38], radius=5, fill=(255, 255, 255, 110), outline=OUT, width=2)
        fr = clamp01((s["_t0"] + lt - s2["_t0"]) / s2["_dur"])
        if fr > 0:
            d.rounded_rectangle([x0, 28, x0 + segw * fr, 38], radius=5, fill=YEL, outline=OUT, width=2)


# ------------------------------------------------------------------ sound
def make_sfx(path, total, slides, sr=48000):
    n = int(total * sr)
    out = np.zeros(n)
    rng = np.random.default_rng(11)

    def add(t0, sig, g=1.0):
        i = int(max(0, t0) * sr)
        m = min(len(sig), n - i)
        if m > 0:
            out[i:i + m] += g * sig[:m]

    def T(d):
        return np.arange(int(d * sr)) / sr

    def tone(f, d, dec):
        t = T(d)
        return np.sin(2 * np.pi * f * t) * np.exp(-t * dec)

    def sweep(f0, f1, d, dec=3.0):
        t = T(d)
        f = f0 * (f1 / f0) ** (t / d)
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * dec) * np.minimum(1, t / 0.01)

    def boing():
        t = T(0.55)
        f = 170 * (1 + 0.55 * np.exp(-t * 5) * np.sin(2 * np.pi * 15 * t)) * (1 + 0.6 * t)
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 4.5)

    def pop():
        t = T(0.09)
        f = 1400 * np.exp(-t * 30) + 300
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 45)

    def noise(d, smooth, dec):
        t = T(d)
        return np.convolve(rng.standard_normal(len(t)), np.ones(smooth) / smooth, "same") * np.exp(-t * dec)

    def hit():
        t = T(0.6)
        boom = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-t * 10)) / sr) * np.exp(-t * 5)
        return boom + 0.8 * noise(0.6, 6, 14)

    def clank():
        return sum(tone(f, 0.8, 5 + i) * a for i, (f, a) in enumerate(((523, 1), (1371, 0.6), (2213, 0.45), (3190, 0.3))))

    def ding():
        return tone(1320, 0.9, 4) + 0.5 * tone(1980, 0.9, 5) + 0.25 * tone(2640, 0.9, 6)

    def coins():
        s = np.zeros(int(0.5 * sr))
        for k in range(4):
            c = tone(3000 + 500 * k, 0.15, 30)
            i = int(k * 0.07 * sr)
            s[i:i + len(c)] += c[:len(s) - i]
        return s

    def swish():
        t = T(0.3)
        env = np.minimum(1, t / 0.18) ** 2 * np.minimum(1, (0.3 - t) / 0.08)
        return np.convolve(rng.standard_normal(len(t)), np.ones(20) / 20, "same") * env * 2

    tick = tone(2100, 0.05, 90)
    for s in slides:
        t0 = s["_t0"]
        if s is not slides[0]:
            add(t0 - 0.05, swish(), 0.9)
        k = s["kind"]
        if k == "phone":
            sk, sc, tv, tf, to = scam_keys(s)
            add(t0, pop(), 0.8); add(t0 + 0.05, boing(), 0.5)
            for i in range(len(s["messages"])):
                add(t0 + msg_time(s, i), pop(), 0.45)
            rich_i = next((i for i, m in enumerate(s["messages"]) if CUR in m), 2)
            add(t0 + msg_time(s, rich_i) + 0.15, coins(), 0.35)
            if s.get("verdict"):
                if s.get("opener") == "check":
                    add(t0 + 0.15, swish(), 0.7); add(t0 + 0.45, coins(), 0.5); add(t0 + 0.5, ding(), 0.3)
                elif s.get("opener") in ("box", "id", "login", "app", "transfer", "giftcard", "visa"):
                    add(t0 + 0.15, swish(), 0.7); add(t0 + 0.55, clank(), 0.4); add(t0 + 0.6, pop(), 0.4)
                else:
                    step = max(0.5, (tv - 0.3) / 3)
                    for j in range(3):
                        add(t0 + 0.3 + j * step, tick, 0.6)
                        add(t0 + 0.3 + j * step + 0.12, tick, 0.35)
                add(t0 + tv, hit(), 1.0)
            for j, t in enumerate(tf):
                add(t0 + t, sweep(500, 900, 0.25, 6), 0.25)
                add(t0 + t + 0.3, pop(), 0.6)
                if j == 0:
                    add(t0 + t, sweep(300, 1500, 0.45, 1.5), 0.3)
            if to is not None:
                add(t0 + to, ding(), 0.35)
                add(t0 + to + 0.5, clank(), 0.45)
        elif k == "offer":
            sk, ta, tg = offer_keys(s)
            add(t0, pop(), 0.8); add(t0 + 0.05, boing(), 0.45)
            if s.get("opener") == "envelope":
                add(t0 + 0.05, swish(), 0.6); add(t0 + 0.6, swish(), 0.4)
            elif s.get("opener") == "drop":
                add(t0 + 0.05, sweep(1600, 500, 0.4, 2), 0.35); add(t0 + 0.5, clank(), 0.55)
            elif s.get("opener") == "spin":
                add(t0 + 0.02, sweep(400, 1800, 0.55, 3), 0.4); add(t0 + 0.6, ding(), 0.45)
            elif s.get("opener") == "slide":
                add(t0 + 0.02, swish(), 0.7); add(t0 + 0.55, clank(), 0.45)
            add(t0 + 0.45, sweep(800, 1600, 0.25, 4), 0.25)
            add(t0 + 0.5, ding(), 0.3)
            add(t0 + tg, sweep(600, 1200, 0.4, 2), 0.2)
            add(t0 + ta, pop(), 1.0); add(t0 + ta, sweep(900, 220, 0.6, 1.5), 0.35)
            add(t0 + ta + 0.1, hit(), 0.5)
        elif k == "myth":
            sk, tv, tsc, tb, tl = myth_keys(s)
            add(t0, pop(), 0.8); add(t0 + 0.05, boing(), 0.45)
            if s.get("opener") == "clock":
                for j in range(int(tsc / 0.11)):
                    add(t0 + 0.1 + j * 0.11, tick, 0.5 if j % 2 else 0.3)
            elif s.get("opener") == "memo":
                add(t0 + 0.1, swish(), 0.6); add(t0 + 0.45, pop(), 0.5); add(t0 + 0.6, sweep(1400, 500, 0.35, 2), 0.2)
            elif s.get("opener") == "passbook":
                add(t0 + 0.1, swish(), 0.6); add(t0 + 0.45, clank(), 0.4); add(t0 + 0.55, coins(), 0.3)
            elif s.get("opener") == "resume":
                add(t0 + 0.1, swish(), 0.6)
                for j in range(6):
                    add(t0 + 0.2 + j * 0.38, tick, 0.5)
            elif s.get("opener") == "call":
                add(t0 + 0.1, swish(), 0.6)
                for j in range(4):
                    add(t0 + 0.15 + j * 0.22, sweep(1300, 1500, 0.12, 8), 0.22)
            else:
                add(t0 + 0.3, ding(), 0.35); add(t0 + 0.4, coins(), 0.35)
            add(t0 + tsc, hit(), 0.6); add(t0 + tsc, sweep(900, 300, 0.4, 3), 0.25)
            add(t0 + tv, hit(), 1.0); add(t0 + tv + 0.05, sweep(400, 1600, 0.4, 2), 0.35); add(t0 + tv + 0.25, ding(), 0.4)
            for pt in s.get("points") or []:
                add(t0 + beat_at(s, pt["line"]), swish(), 0.4); add(t0 + beat_at(s, pt["line"]) + 0.25, ding(), 0.35)
            if s.get("bars"):
                add(t0 + tb + 0.1, swish(), 0.5)
                add(t0 + tb + 0.5, pop(), 0.5)
                add(t0 + tb + 0.75, pop(), 0.6)
                add(t0 + tl + 0.2, pop(), 0.6)
        elif k == "quiz":
            sk, tv, tb = quiz_keys(s)
            add(t0, pop(), 0.8); add(t0 + 0.05, swish(), 0.6)
            for i in range(len(s["options"])):
                add(t0 + 0.25 + i * 0.15, pop(), 0.5)
            for j in range(int(max(0, tv - 0.7) / 0.25)):
                add(t0 + 0.7 + j * 0.25, tick, 0.4)
            add(t0 + tv, hit(), 0.9); add(t0 + tv + 0.05, sweep(400, 1600, 0.4, 2), 0.35); add(t0 + tv + 0.2, ding(), 0.45)
            add(t0 + tb, swish(), 0.4)
            for pt in s.get("points") or []:
                tp = max(beat_at(s, pt["line"]), tb + 0.4)
                add(t0 + tp, swish(), 0.4); add(t0 + tp + 0.25, ding(), 0.3)
        elif k == "teardown":
            add(t0, swish(), 0.7); add(t0 + 0.5, pop(), 0.5)
            for c in s["clauses"]:
                tc = beat_at(s, c["line"])
                add(t0 + tc, sweep(1300, 1500, 0.4, 8), 0.2)
                if c.get("note"):
                    tn = beat_at(s, c.get("note_line", c["line"])) + 0.5
                    add(t0 + tn, pop(), 0.6); add(t0 + tn + 0.05, hit(), 0.5)
        elif k == "speedround":
            add(t0, pop(), 0.8); add(t0 + 0.05, boing(), 0.4)
            for it in s["items"]:
                ta, ts = beat_at(s, it["line"]), beat_at(s, it["stamp"])
                add(t0 + ta, swish(), 0.5); add(t0 + ta + 0.25, pop(), 0.4)
                for j in range(int(max(0, ts - ta - 0.4) / 0.5)):
                    add(t0 + ta + 0.4 + j * 0.5, tick, 0.3)
                add(t0 + ts, hit(), 0.9)
                if it["verdict"]:
                    add(t0 + ts + 0.15, ding(), 0.5)
                else:
                    add(t0 + ts + 0.1, sweep(700, 250, 0.3, 4), 0.35)
        elif k == "versus":
            add(t0, swish(), 0.7); add(t0 + 0.35, clank(), 0.5); add(t0 + 0.4, pop(), 0.6)
            for r in s["rows"]:
                tr = beat_at(s, r["line"])
                add(t0 + tr, swish(), 0.45); add(t0 + tr + 0.3, ding(), 0.3)
                add(t0 + tr + 0.45, swish(), 0.45); add(t0 + tr + 0.75, sweep(700, 300, 0.25, 5), 0.25)
            if s.get("winner"):
                tw = beat_at(s, s["winner"]["line"])
                add(t0 + tw, pop(), 0.7); add(t0 + tw + 0.1, ding(), 0.45)
        elif k == "barrace":
            add(t0, pop(), 0.8); add(t0 + 0.05, boing(), 0.4)
            for r in s["rows"]:
                tr = beat_at(s, r["line"])
                add(t0 + tr, swish(), 0.5)
                add(t0 + tr + 0.3, sweep(400, 1400, 0.9, 3), 0.25)
                add(t0 + tr + 1.2, ding(), 0.4)
            if s.get("winner"):
                tw = beat_at(s, s["winner"]["line"])
                add(t0 + tw, hit(), 0.9); add(t0 + tw + 0.1, coins(), 0.45)
        elif k == "breakdown":
            for i, r in enumerate(s["rows"]):
                tb = t0 + row_at(s, i)
                add(tb, pop(), 0.5)
                if r["amount"] < 0:
                    add(tb + 0.3, swish(), 0.4); add(tb + 0.75, coins(), 0.3)
                else:
                    add(tb + 0.3, ding(), 0.4)
            add(t0 + bd_keys(s)[1], ding(), 0.35)
        elif k in ("hearing", "series_end"):
            hearing.sfx(add, s, t0, dict(pop=pop, hit=hit, swish=swish, clank=clank, ding=ding, boing=boing, sweep=sweep))
        elif k == "cta":
            add(t0 + 0.05, boing(), 0.4)
            tf = beat_at(s, 1)
            add(t0 + tf, pop(), 0.6)
            add(t0 + tf + 0.85, pop(), 0.7); add(t0 + tf + 0.9, ding(), 0.3)
    st = np.stack([out, out], 1)
    st = st / max(1e-6, np.abs(st).max()) * 0.5
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype("<i2").tobytes())


# ------------------------------------------------------------------ main
def frame_at(spec, slides, s, lt, prev_last):
    img = RENDER[s["kind"]](s, lt, s["_dur"]).convert("RGBA")
    if prev_last is not None and lt < 0.3:
        e = ease(lt / 0.3)
        canvas = Image.new("RGBA", (W, H))
        canvas.paste(prev_last, (int(-W * e), 0))
        canvas.paste(img, (int(W * (1 - e)), 0))
        if 0.1 < e < 0.9:
            bl = canvas.resize((W // 12, H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
            canvas = Image.blend(canvas, bl, 0.55 * math.sin(math.pi * e))
        img = canvas
    base = img.copy()
    badge(img, spec, s["_t0"] + lt)
    follow_banner(img, spec, s, lt)
    progress(img, slides, s, lt)
    for a, b, ws in s["_caps"]:
        if a - 0.1 <= lt < b + 0.16:
            caption(img, ws, max(0.0, lt - a), max(0.1, b - a))
            break
    return img.convert("RGB"), base


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    reuse = "--reuse-voice" in sys.argv
    spec_path, out = args[0], args[1]
    wd = args[2] if len(args) > 2 else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    slides = spec["slides"]
    global CUR
    CUR = spec.get("currency", "₹")
    toon.CUR = CUR
    SEEKER.lanyard = bool(spec.get("seeker_lanyard"))
    room_kind = spec.get("room") or ("evening" if slides[0]["kind"] == "phone" else "day")
    for s in slides:
        s["_room"] = room_kind
        if spec.get("room"):
            s["_room_override"] = room_kind
    LEAD, GAP, TAIL = 0.08, 0.16, 0.15
    n = 0
    for s in slides:
        s["_lines"] = []
        for ln in s["lines"]:
            ls, txt = ln[0], ln[1]
            raw, t = f"{wd}/raw{n}.wav", f"{wd}/t{n}.wav"
            if not (reuse and os.path.exists(t)):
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
    mp.lint(slides, total)
    if slides[0]["kind"] == "myth" and beat_at(slides[0], slides[0]["verdict"]["line"]) > 3.5:
        print("WARNING: verdict lands at %.1fs; aim for about 3s" % beat_at(slides[0], slides[0]["verdict"]["line"]))
    prev = os.environ.get("PREVIEW")
    if prev:
        times = [float(x) for x in prev.split(",")]
        frames = []
        for gt in times:
            idx = max(i for i, s in enumerate(slides) if s["_t0"] <= gt + 1e-6)
            s = slides[idx]
            lt = gt - s["_t0"]
            pl = None
            if idx > 0 and lt < 0.3:
                ps = slides[idx - 1]
                pl = RENDER[ps["kind"]](ps, ps["_dur"] - 1 / FPS, ps["_dur"]).convert("RGBA")
            im, _ = frame_at(spec, slides, s, lt, pl)
            frames.append(im)
        cols = min(6, len(frames))
        rows_ = (len(frames) + cols - 1) // cols
        tw, th = W // 3, H // 3
        sheet = Image.new("RGB", (cols * tw, rows_ * (th + 40)), (20, 20, 20))
        sd = ImageDraw.Draw(sheet)
        for i, (gt, im) in enumerate(zip(times, frames)):
            x, y = (i % cols) * tw, (i // cols) * (th + 40)
            sheet.paste(im.resize((tw, th), Image.BILINEAR), (x, y + 40))
            sd.text((x + 8, y + 8), f"{gt:.2f}s", font=font(HEAVY, 26), fill=(255, 255, 255))
        sheet.save(out)
        print("total", round(total, 2), "slides", [s["_dur"] for s in slides])
        return
    inputs, flt = [], []
    for k, (st, p) in enumerate(parts):
        inputs += ["-i", p]
        flt.append(f"[{k}:a]adelay={int(st * 1000)}|{int(st * 1000)}[d{k}]")
    flt.append("".join(f"[d{k}]" for k in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0,apad=whole_dur={total}[o]")
    run("ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(flt), "-map", "[o]",
        "-t", f"{total:.3f}", "-ar", "48000", "-ac", "1", f"{wd}/vo.wav")
    silent = f"{wd}/silent.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    prev_last = None
    for s in slides:
        nf = int(round(s["_dur"] * FPS))
        last = None
        for f in range(nf):
            im, base = frame_at(spec, slides, s, f / FPS, prev_last)
            p.stdin.write(im.tobytes())
            last = base
        prev_last = last
    p.stdin.close(); p.wait()
    run("python3", "-I", f"{VP}/bed.py", f"{total:.3f}", f"{wd}/bedraw.wav")
    run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", f"{wd}/bedraw.wav", "-af",
        "lowpass=f=2400,aecho=0.8:0.6:90|180:0.2|0.12", f"{wd}/bed.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/vo.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
        "-ac", "2", f"{wd}/von.wav")
    make_sfx(f"{wd}/sfx.wav", total, slides)
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/von.wav", "-i", f"{wd}/bed.wav", "-i", f"{wd}/sfx.wav", "-filter_complex",
        "[1:a]aformat=channel_layouts=stereo,volume=-14dB[b];[b][0:a]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[bd];"
        "[2:a]aformat=channel_layouts=stereo,volume=-7dB[fx];"
        f"[0:a][bd][fx]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.89,apad=whole_dur={total}[a]",
        "-map", "[a]", "-t", f"{total:.3f}", "-ar", "48000", f"{wd}/mix.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", silent, "-i", f"{wd}/mix.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    s0 = slides[0]
    print("slides", [s["_dur"] for s in slides], "total", round(total, 2),
          "answer at", round(verdict_time(s0) if s0["kind"] == "phone" else
                             beat_at(s0, s0["verdict"]["line"] if s0["kind"] == "myth" else s0.get("answer_line", 1)), 2))


if __name__ == "__main__":
    main()
