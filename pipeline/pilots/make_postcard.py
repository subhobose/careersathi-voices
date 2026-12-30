"""CareerSaathi post-card Reels: the same spec.json as make_cartoon.py, drawn in the post-card look
(the user's choice, 2026-12-30: base the page on the reference carousel, Reels only).

usage: python3 -I make_postcard.py spec.json out.mp4 [workdir] [--reuse-voice]
       PREVIEW="0.3,2,10" python3 -I make_postcard.py ...   (writes a contact sheet PNG instead of a video)

Look: white background; a post header (round CS avatar, "CareerSaathi", "@careersathi_", the series in grey);
the on-screen line of each voice line in big plain text; a dark rounded box under it holding the data.
No characters, rooms, stickers or burned-in karaoke captions: the text on the card is the caption.
Slides swipe sideways like a carousel. Voice, timing, music bed, mix and the spec fields are the same as
make_cartoon.py, which this file imports and reuses (its main() does the voice and the encode).

Scenes drawn here: offer, breakdown, versus, barrace, cta. Any other kind falls back to the text lines alone,
so check a PREVIEW before using another kind.
  offer     : body = the slide's lines, one under the other as they are spoken. Box: the rows (Role, Location...),
              the yearly figure, "On paper" (guess) and, from answer_line, "Lands" (real) in large type.
  breakdown : body = the line being spoken. Box: one row per cut (label, note, amount) as each lands, then
              end_label with what lands.
  versus    : body = the line being spoken. Box: the two heads, a row per "rows" entry (a tick on "mark"),
              then the winner text.
  barrace   : body = the line being spoken. Box: head, a bar per row (code, amount, sub, pct), then the winner.
  cta       : body = question, sub; then the follow line and follow_sub.
Slide field follow_banner {"line", "text", "until"} shows a grey "Follow · text" pill under the header.
"""
import os, sys, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_cartoon as mc  # noqa: E402
from make_pilot import beat_at  # noqa: E402

W, H = mc.W, mc.H
WHITE = (255, 255, 255); BLACK = (15, 15, 17); GREY = (110, 116, 124); DARK = (28, 27, 31)
BOXT = (232, 230, 226); BOXG = (150, 148, 156); GREEN = (52, 199, 89); RED = (255, 90, 80); LINE = (219, 222, 226)
FD = '/usr/share/fonts/opentype/inter/'
_FONTS = {}


def F(name, size):
    k = (name, size)
    if k not in _FONTS:
        try:
            _FONTS[k] = ImageFont.truetype(FD + name, size)
        except OSError:  # fonts bundled for the cartoon renderer
            _FONTS[k] = mc.font(mc.HEAVY if 'Bold' in name or 'Black' in name else mc.REG, size)
    return _FONTS[k]


REG, MED, BOLD, BLK = 'InterDisplay-Regular.otf', 'Inter-Medium.otf', 'Inter-Bold.otf', 'InterDisplay-Black.otf'
X0, TXTW = 64, 900          # left margin and text width (keeps clear of Instagram's right-hand buttons)
TOP = 340                   # header top
BODY_Y = TOP + 250
BODY_SIZE, BODY_LH = 62, 82


def cash(n):
    return mc.CUR + mc.money(n)


def plain(t):
    return (t or '').replace('*', '')


def wrap(txt, font, maxw):
    out = []
    for para in plain(txt).split('\n'):
        cur = ''
        for w_ in para.split(' '):
            t = (cur + ' ' + w_).strip()
            if font.getlength(t) <= maxw or not cur:
                cur = t
            else:
                out.append(cur); cur = w_
        out.append(cur)
    return out


_AV = {}


def avatar(S):
    if S not in _AV:
        s = S * 3
        im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse((0, 0, s - 1, s - 1), fill=BLACK)
        d.text((s / 2, s / 2 + s * 0.01), 'CS', font=F(BOLD, int(s * 0.40)), fill=WHITE, anchor='mm')
        _AV[S] = im.resize((S, S), Image.LANCZOS)
    return _AV[S]


def series_label(spec):
    t = plain(spec.get('series', ''))
    letters = [c for c in t if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) < 0.7 * len(letters):
        return t
    out = []
    for i, w_ in enumerate(t.lower().split(' ')):
        if w_ in ('part', 'no.') or i == 0:
            w_ = w_[:1].upper() + w_[1:]
        out.append(w_)
    return ' '.join(out)


def ease(q):
    q = max(0.0, min(1.0, q))
    return 1 - (1 - q) ** 3


def caps_text(s, i):
    a, b, ws = s['_caps'][i]
    return ' '.join(ws)


def cur_line(s, lt):
    caps = s.get('_caps') or []
    j = 0
    for i, (a, b, ws) in enumerate(caps):
        if lt >= a - 0.1:
            j = i
    return j


# ------------------------------------------------------------------ boxes (rows of (kind, payload, appear_time))
def offer_box(s):
    rows = [('kv', (k, v), 0.0) for k, v in s.get('rows', [])]
    rows.append(('kv', (s.get('ctc_label', 'Yearly CTC'), s.get('ctc', '')), 0.0))
    if s.get('guess'):
        rows.append(('kv', ('On paper', plain(s['guess']).rstrip('?')), beat_at(s, 0) + s.get('guess_at', 0.9) - 0.9))
    if s.get('real') is not None:
        rows.append(('big', (s.get('board_label', 'a month, in hand'), cash(s['real'])), beat_at(s, s.get('answer_line', 1))))
    return rows


def breakdown_box(s):
    rows = []
    for i, r in enumerate(s['rows']):
        rows.append(('cut', (r['label'], r.get('note', ''), cash(r['amount']), r['amount']), mc.row_at(s, i)))
    total = s.get('start', 0) + sum(r['amount'] for r in s['rows'])
    tend = mc.row_at(s, len(s['rows']) - 1) + 0.9
    rows.append(('big', (s.get('end_label', 'What lands'), cash(total)), tend))
    return rows


def versus_box(s):
    rows = [('vhead', (plain(s['left']['head']), plain(s['right']['head'])), 0.0)]
    for r in s['rows']:
        rows.append(('vrow', (plain(r['left']), plain(r['right']), r.get('mark', 'none')), beat_at(s, r.get('line', 0))))
    if s.get('winner'):
        rows.append(('win', plain(s['winner']['text']), beat_at(s, s['winner']['line'])))
    return rows


def barrace_box(s):
    rows = [('head', plain(s.get('head', '')), 0.0)] if s.get('head') else []
    mx = s.get('max') or max(r.get('pct', 0) for r in s['rows']) or 1
    for r in s['rows']:
        rows.append(('bar', (plain(r.get('code', '')), plain(r.get('amount', '')), plain(r.get('sub', '')),
                             r.get('pct', 0), mx, r.get('bar_text')), beat_at(s, r.get('line', 0))))
    if s.get('winner'):
        rows.append(('win', plain(s['winner']['text']), beat_at(s, s['winner']['line'])))
    if s.get('foot'):
        rows.append(('foot', plain(s['foot']), 0.0))
    return rows


def row_h(kind, payload):
    if kind == 'kv':
        return 58
    if kind == 'big':
        return 150
    if kind == 'cut':
        return 104 if payload[1] else 64
    if kind == 'vhead':
        return 86
    if kind == 'vrow':
        a = max(len(wrap(payload[0], F(MED, 36), 330)), len(wrap(payload[1], F(MED, 36), 330)))
        return 30 + 46 * a
    if kind == 'win':
        return 96
    if kind == 'head':
        return 64
    if kind == 'bar':
        return 132
    if kind == 'foot':
        return 30 + 34 * len(wrap(payload, F(MED, 26), 780))
    return 60


def draw_box(img, rows, y, lt):
    d = ImageDraw.Draw(img)
    hgt = 56 + sum(row_h(k, p) for k, p, _ in rows)
    d.rounded_rectangle((X0, y, X0 + 952, y + hgt), 40, fill=DARK)
    xl, xr = X0 + 46, X0 + 952 - 46
    yy = y + 32
    for kind, p, t in rows:
        h = row_h(kind, p)
        if lt + 0.12 < t:
            yy += h; continue
        q = ease((lt - t + 0.12) / 0.3)
        fill = tuple(int(DARK[i] + (BOXT[i] - DARK[i]) * q) for i in range(3))
        dim = tuple(int(DARK[i] + (BOXG[i] - DARK[i]) * q) for i in range(3))
        dy = int((1 - q) * 18)
        if kind == 'kv':
            d.text((xl, yy + 8 + dy), p[0], font=F(MED, 36), fill=dim)
            d.text((xr, yy + 8 + dy), plain(p[1]), font=F(BOLD, 38), fill=fill, anchor='ra')
        elif kind == 'big':
            d.line((xl, yy + 6, xr, yy + 6), fill=(60, 58, 66), width=2)
            d.text((xl, yy + 26 + dy), plain(p[0]), font=F(MED, 36), fill=dim)
            num = p[1]
            d.text((xl, yy + 70 + dy), num, font=F(BLK, 80), fill=tuple(int(DARK[i] + (WHITE[i] - DARK[i]) * q) for i in range(3)))
        elif kind == 'cut':
            lab, note, amt, a = p
            d.text((xl, yy + 6 + dy), plain(lab), font=F(BOLD, 40), fill=fill)
            if note:
                d.text((xl, yy + 56 + dy), plain(note), font=F(MED, 30), fill=dim)
            col = RED if a < 0 else (GREEN if a > 0 else BOXT)
            colq = tuple(int(DARK[i] + (col[i] - DARK[i]) * q) for i in range(3))
            d.text((xr, yy + 6 + dy), ('−' + amt.lstrip('-−')) if a < 0 else amt, font=F(BOLD, 40), fill=colq, anchor='ra')
        elif kind == 'vhead':
            d.text((xl, yy + 10 + dy), p[0], font=F(BLK, 50), fill=fill)
            d.text((X0 + 476 + 20, yy + 10 + dy), p[1], font=F(BLK, 50), fill=fill)
            d.line((X0 + 476, yy, X0 + 476, yy + 66), fill=(70, 68, 76), width=3)
        elif kind == 'vrow':
            l, r, mark = p
            for j, (txt, x) in enumerate(((l, xl), (r, X0 + 476 + 20))):
                win = (mark == 'left' and j == 0) or (mark == 'right' and j == 1)
                col = tuple(int(DARK[i] + ((WHITE if win else BOXG)[i] - DARK[i]) * q) for i in range(3))
                wl = wrap(txt, F(MED, 36), 330 if not win else 310)
                for k, ln in enumerate(wl):
                    d.text((x, yy + 14 + dy + 46 * k), ln, font=F(BOLD if win else MED, 36), fill=col)
                if win:
                    cx = x + F(BOLD, 36).getlength(wl[0]) + 32; cy = yy + 34 + dy
                    gq = tuple(int(DARK[i] + (GREEN[i] - DARK[i]) * q) for i in range(3))
                    d.line((cx - 14, cy, cx - 3, cy + 12, cx + 17, cy - 12), fill=gq, width=7)
        elif kind == 'win':
            d.rounded_rectangle((xl - 8, yy + 14, xr + 8, yy + 82), 34, fill=tuple(int(DARK[i] + (WHITE[i] - DARK[i]) * q) for i in range(3)))
            f = F(BOLD, 38)
            while f.getlength(p) > xr - xl - 40 and f.size > 24:
                f = F(BOLD, f.size - 2)
            d.text(((xl + xr) / 2, yy + 48), p, font=f, fill=DARK, anchor='mm')
        elif kind == 'head':
            d.text((xl, yy + 10), p, font=F(BOLD, 34), fill=dim)
        elif kind == 'bar':
            code, amount, sub, pct, mx, btxt = p
            d.text((xl, yy + 4 + dy), code, font=F(BOLD, 38), fill=fill)
            d.text((xr, yy + 4 + dy), amount, font=F(BOLD, 38), fill=fill, anchor='ra')
            bw = (xr - xl) * min(1.0, pct / mx) * ease((lt - t) / 0.9)
            d.rounded_rectangle((xl, yy + 56, xr, yy + 84), 14, fill=(52, 50, 58))
            if bw > 28:
                d.rounded_rectangle((xl, yy + 56, xl + bw, yy + 84), 14, fill=BOXT)
            lab = btxt or (f'{pct:g}%' if pct else '')
            d.text((xl, yy + 92), (lab + ('   ' + sub if sub else '')).strip(), font=F(MED, 28), fill=dim)
        elif kind == 'foot':
            for k, ln in enumerate(wrap(p, F(MED, 26), 780)):
                d.text((xl, yy + 14 + 34 * k), ln, font=F(MED, 26), fill=BOXG)
        yy += h
    return y + hgt


BOXES = {'offer': offer_box, 'breakdown': breakdown_box, 'versus': versus_box, 'barrace': barrace_box}


# ------------------------------------------------------------------ the card
def header(img, spec):
    d = ImageDraw.Draw(img)
    img.paste(avatar(118), (X0, TOP), avatar(118))
    d.text((X0 + 140, TOP + 14), 'CareerSaathi', font=F(BOLD, 46), fill=BLACK)
    d.text((X0 + 140, TOP + 70), '@careersathi_', font=F(MED, 36), fill=GREY)
    sl = series_label(spec)
    if sl:
        d.text((X0, TOP + 150), sl, font=F(MED, 36), fill=GREY)


def render_card(s, lt, dur):
    spec = s['_spec']
    img = Image.new('RGB', (W, H), WHITE)
    header(img, spec)
    d = ImageDraw.Draw(img)
    kind = s['kind']
    caps = s.get('_caps') or []
    fB = F(REG, BODY_SIZE)
    y = BODY_Y
    if kind == 'cta':
        blocks = [(wrap(s.get('question', ''), F(REG, 76), TXTW), F(REG, 76), 96, beat_at(s, 0)),
                  (wrap(s.get('sub', ''), F(MED, 48), TXTW), F(MED, 48), 64, beat_at(s, 0) + 0.3)]
        y = BODY_Y + 40
        for lines, f, lh, t in blocks:
            q = ease((lt - t + 0.1) / 0.25)
            col = tuple(int(WHITE[i] + (BLACK[i] - WHITE[i]) * q) for i in range(3))
            for ln in lines:
                d.text((X0, y + int((1 - q) * 16)), ln, font=f, fill=col); y += lh
            y += 30
        tf = beat_at(s, 1) if len(caps) > 1 else max(0.5, dur * 0.35)
        q = ease((lt - tf) / 0.3)
        if lt >= tf - 0.1:
            y += 20
            d.rounded_rectangle((X0, y, X0 + 952, y + 190), 40, fill=DARK)
            fq = tuple(int(DARK[i] + (WHITE[i] - DARK[i]) * q) for i in range(3))
            gq = tuple(int(DARK[i] + (BOXG[i] - DARK[i]) * q) for i in range(3))
            ft = plain(s.get('follow', 'Follow')); ff = F(BOLD, 46)
            while ff.getlength(ft) > 952 - 46 - 200 - 70 and ff.size > 26:
                ff = F(BOLD, ff.size - 2)
            d.text((X0 + 46, y + 40), ft, font=ff, fill=fq)
            d.text((X0 + 46, y + 108), plain(s.get('follow_sub', '')), font=F(MED, 36), fill=gq)
            bx = X0 + 952 - 46 - 200
            d.rounded_rectangle((bx, y + 60, bx + 200, y + 130), 35, fill=fq)
            d.text((bx + 100, y + 95), 'Follow', font=F(BOLD, 36), fill=DARK, anchor='mm')
        return img
    if kind == 'offer' or kind not in BOXES:
        # every line of the slide, stacked as spoken
        for i in range(len(caps)):
            t = caps[i][0]
            q = 1.0 if (i == 0 and s.get('_first')) else ease((lt - t + 0.12) / 0.25)
            lines = wrap(caps_text(s, i), fB, TXTW)
            if lt + 0.12 >= t or (i == 0 and s.get('_first')):
                col = tuple(int(WHITE[k] + (BLACK[k] - WHITE[k]) * q) for k in range(3))
                for ln in lines:
                    d.text((X0, y + int((1 - q) * 14)), ln, font=fB, fill=col); y += BODY_LH
            else:
                y += BODY_LH * len(lines)
            y += 18
    else:
        # only the line being spoken, in a fixed 3-line area
        if caps:
            j = cur_line(s, lt)
            t = caps[j][0]
            q = 1.0 if (j == 0 and s.get('_first')) else ease((lt - t + 0.1) / 0.22)
            col = tuple(int(WHITE[k] + (BLACK[k] - WHITE[k]) * q) for k in range(3))
            yy = y
            for ln in wrap(caps_text(s, j), fB, TXTW)[:3]:
                d.text((X0, yy + int((1 - q) * 14)), ln, font=fB, fill=col); yy += BODY_LH
        y += BODY_LH * 3 + 10
    if kind in BOXES:
        if '_box' not in s:
            s['_box'] = BOXES[kind](s)
        draw_box(img, s['_box'], y + 20, lt)
    return img


def follow_pill(img, spec, s, lt):
    fb = s.get('follow_banner')
    if not fb:
        return
    tb = beat_at(s, fb['line'])
    if lt < tb or (fb.get('until') is not None and lt >= beat_at(s, fb['until'])):
        return
    d = ImageDraw.Draw(img)
    txt = 'Follow  ·  ' + plain(fb['text'])
    f = F(BOLD, 34); w = f.getlength(txt)
    q = ease((lt - tb) / 0.3)
    y = TOP - 110 + int((1 - q) * 20)
    d.rounded_rectangle((X0, y, X0 + w + 64, y + 64), 32, fill=BLACK)
    d.text((X0 + 32, y + 32), txt, font=f, fill=WHITE, anchor='lm')


def progress(img, slides, s, lt):
    d = ImageDraw.Draw(img)
    n = len(slides)
    cur = slides.index(s)
    cx0 = W / 2 - (n - 1) * 15
    for j in range(n):
        d.ellipse((cx0 + j * 30 - 7, 1560 - 7, cx0 + j * 30 + 7, 1560 + 7), fill=(0, 149, 246) if j == cur else LINE)


def no_badge(img, spec, gt):
    pass


def no_caption(img, words, lt, line_dur):
    pass


# ------------------------------------------------------------------ sound: a soft tick per line, swipe per slide, chime on answers
def make_sfx(path, total, slides, sr=48000):
    n = int(total * sr) + 1
    out = np.zeros(n)
    rng = np.random.default_rng(5)

    def add(t0, sig, g):
        i = int(max(0, t0) * sr); m = min(len(sig), n - i)
        if m > 0:
            out[i:i + m] += g * sig[:m]

    def T(dd):
        return np.arange(int(dd * sr)) / sr

    def tick():
        t = T(0.06); return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 80)

    def swipe():
        t = T(0.28)
        env = np.minimum(1, t / 0.12) ** 2 * np.minimum(1, (0.28 - t) / 0.08)
        return np.convolve(rng.standard_normal(len(t)), np.ones(30) / 30, 'same') * env * 2

    def chime():
        t = T(0.8)
        return (np.sin(2 * np.pi * 1046 * t) + 0.5 * np.sin(2 * np.pi * 1568 * t)) * np.exp(-t * 5)

    for s in slides:
        t0 = s['_t0']
        if s is not slides[0]:
            add(t0 - 0.05, swipe(), 0.8)
        for a, b, ws in s.get('_caps') or []:
            add(t0 + a, tick(), 0.25)
        for kind, p, t in (s.get('_box') or BOXES.get(s['kind'], lambda x: [])(s)):
            if kind in ('big', 'win'):
                add(t0 + t, chime(), 0.35)
            elif kind in ('cut', 'vrow', 'bar') and t > 0:
                add(t0 + t, tick(), 0.4)
    st = np.stack([out, out], 1)
    st = st / max(1e-6, np.abs(st).max()) * 0.5
    with wave.open(path, 'wb') as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(sr)
        w_.writeframes((st * 32767).astype('<i2').tobytes())


# ------------------------------------------------------------------ wire into make_cartoon's main
_orig_frame_at = mc.frame_at


def frame_at(spec, slides, s, lt, prev_last):
    for i, s2 in enumerate(slides):
        s2['_spec'] = spec
        s2['_first'] = (i == 0)
    img, base = _orig_frame_at(spec, slides, s, lt, prev_last)
    img = img.convert('RGBA')
    follow_pill(img, spec, s, lt)
    return img.convert('RGB'), base


for k in ('phone', 'offer', 'breakdown', 'cta', 'myth', 'quiz', 'versus', 'speedround', 'teardown', 'barrace',
          'hearing', 'series_end'):
    mc.RENDER[k] = render_card
mc.badge = no_badge
mc.caption = no_caption
mc.progress = lambda img, slides, s, lt: None  # no dots: the box can reach them
mc.follow_banner = lambda img, spec, s, lt: None
mc.make_sfx = make_sfx
mc.frame_at = frame_at
_orig_render = render_card


def _render_with_spec(s, lt, dur):
    return _orig_render(s, lt, dur)


if __name__ == '__main__':
    import json as _json
    _load = _json.load

    def _load_and_tag(fp, *a, **k):
        spec = _load(fp, *a, **k)
        if isinstance(spec, dict) and 'slides' in spec:
            for i, s2 in enumerate(spec['slides']):
                s2['_spec'] = spec
                s2['_first'] = (i == 0)
        return spec
    mc.json.load = _load_and_tag
    mc.main()
