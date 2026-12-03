"""CareerSaathi tips-style Short: spec.json -> voiced, captioned 1080x1920 mp4.

usage: python3 -I make_tips.py spec.json out.mp4 [workdir]

Spec (see example-resume-bullets.json):
  {"slides": [{"kind": "hook"|"chat"|"card"|"steps"|"cta",
               "min": seconds (optional, minimum slide length),
               "lines": [[length_scale, "voice line"], ...],
               ...kind fields...}]}

Kinds
  hook  : big 3-7 word text on screen from frame 0, plus an optional example card
          fields: top, big, card {style: bad|good|plain, label, text}
  chat  : chat window; user prompt types on, optional AI reply bubble appears
          fields: step ("STEP 1"), title, prompt, reply
  card  : one result card (bad/good/plain) with a title
          fields: step, title, card {style, label, text}, note
  versus: drama/conspiracy format, two stacked boxes
          fields: step, title, known {label, items[]}, rumour {label, items[]}
  steps : short numbered checklist
          fields: step, title, items [..]
  cta   : 1-2 s close, fields: big, sub

Voice: Kokoro (af_heart) via ../voice-pipeline/kok.py, model in /tmp/kokoro/.
Every spoken line is shown as a caption with the current word highlighted.
Reveal rule: one idea per screen, points appear one by one as the voice reaches them
(steps item i with spoken line i, versus boxes with lines 1 and 2, card notes with the last
line, the hook card at card_at seconds, default 0.9). Keep 20 words or fewer on screen,
3 points max, 6 words per point; the renderer prints TEXT WARNING lines otherwise.
"""
import json, math, os, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
VP = os.path.join(HERE, "..", "voice-pipeline")
W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
XBOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
if not os.path.exists(XBOLD):
    XBOLD = BOLD
ACCENT = (255, 196, 61)
WHITE = (245, 245, 250)
MUTED = (170, 176, 196)
RED = (255, 92, 92)
GREEN = (72, 220, 140)
PANEL = (22, 26, 50)
# safe area: keep text inside x 80..1000, y 120..1500 (Shorts/Reels UI covers the rest)
X0, X1 = 80, 1000
CAP_Y = 1330

_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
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

_bg_base = None
def background(t):
    global _bg_base
    if _bg_base is None:
        _bg_base = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(_bg_base)
        for y in range(0, H, 4):
            k = y / H
            d.rectangle([0, y, W, y + 4], fill=(int(12 + 14 * k), int(14 + 6 * k), int(28 + 30 * k)))
    glow = Image.new("RGB", (W // 8, H // 8))
    g = ImageDraw.Draw(glow)
    for i, col in enumerate([(70, 50, 170), (25, 110, 160), (170, 100, 35)]):
        cx = W / 16 + math.sin(t * 0.4 + i * 2.1) * W / 20 + i * W / 24
        cy = H / 16 + math.cos(t * 0.3 + i * 1.7) * H / 20 + i * H / 28
        r = 34 + 7 * math.sin(t * 0.7 + i)
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(20)).resize((W, H))
    return Image.blend(_bg_base, Image.composite(glow, _bg_base, glow.convert("L")), 0.45)

def centered(d, lines, fnt, y, color, gap=1.18):
    for ln in lines:
        w = d.textlength(ln, font=fnt)
        d.text(((W - w) / 2, y), ln, font=fnt, fill=color)
        y += int(fnt.size * gap)
    return y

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

def card(d, c, y, appear=1.0, strike=0.0):
    """Draw an example card; returns bottom y."""
    style = c.get("style", "plain")
    col = {"bad": RED, "good": GREEN}.get(style, (90, 100, 150))
    ft, fl = font(SEMI, 54), font(BOLD, 38)
    lines = wrap(d, c["text"], ft, X1 - X0 - 120)
    h = 110 + len(lines) * 70 + 30
    off = int((1 - ease(appear)) * 60)
    y += off
    d.rounded_rectangle([X0, y, X1, y + h], radius=34, fill=PANEL, outline=col, width=5)
    if c.get("label"):
        d.text((X0 + 40, y + 34), c["label"].upper(), font=fl, fill=col)
    icon(d, style, X1 - 60, y + 54, 30)
    yy = y + 100
    for ln in lines:
        d.text((X0 + 40, yy), ln, font=ft, fill=WHITE)
        if strike > 0 and style == "bad":
            lw = d.textlength(ln, font=ft) * min(1, strike)
            d.line([X0 + 36, yy + 34, X0 + 44 + lw, yy + 34], fill=RED, width=7)
        yy += 70
    return y + h

def header(d, step, title, lt):
    y = 170
    if step:
        f = font(BOLD, 40)
        w = d.textlength(step, font=f)
        d.rounded_rectangle([X0, y, X0 + w + 48, y + 66], radius=33, fill=ACCENT)
        d.text((X0 + 24, y + 11), step, font=f, fill=(20, 20, 30))
        y += 100
    if title:
        f = font(XBOLD, 84)
        for ln in wrap(d, title, f, X1 - X0):
            d.text((X0, y), ln, font=f, fill=WHITE)
            y += 98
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

def render_slide(s, lt, dur):
    img = background(s["_t0"] + lt)
    d = ImageDraw.Draw(img)
    k = s["kind"]
    if k == "hook":
        # text is fully on screen at frame 0: no fade-in on the hook
        y = 250
        if s.get("top"):
            y = centered(d, wrap(d, s["top"], font(SEMI, 60), X1 - X0), font(SEMI, 60), y, MUTED) + 20
        punch = 1 + 0.06 * max(0, 1 - lt / 0.25)
        fb = font(XBOLD, int(124 * punch))
        y = centered(d, wrap(d, s["big"], fb, X1 - X0), fb, y, ACCENT, gap=1.1) + 60
        if s.get("card"):
            ca = s.get("card_at", 0.9)
            if lt < ca:
                return img, d
            b = card(d, s["card"], y, (lt - ca) / 0.3, strike=(lt - ca - 0.5) / 0.6 if s.get("strike", True) else 0)
            if s.get("note"):
                d.text((X0, b + 24), s["note"], font=font(SEMI, 38), fill=MUTED)
    elif k == "chat":
        y = header(d, s.get("step"), s.get("title"), lt)
        fp = font(MONO, 40)
        typed = ease((lt - 0.2) / max(0.6, min(2.2, dur * 0.45)))
        prompt = s["prompt"]
        lines = wrap(d, prompt, fp, X1 - X0 - 150)
        bh = 40 + len(lines) * 54 + 30
        rh_all = (40 + len(wrap(d, s["reply"], font(SEMI, 42), X1 - X0 - 170)) * 56 + 70) if s.get("reply") else 0
        d.rounded_rectangle([X0 - 10, y, X1 + 10, min(CAP_Y - 40, y + 90 + bh + rh_all + 50)], radius=40,
                            fill=(16, 19, 38), outline=(70, 80, 130), width=3)
        d.text((X0 + 30, y + 24), "AI chat", font=font(SEMI, 36), fill=MUTED)
        by = y + 90
        d.rounded_rectangle([X0 + 90, by, X1 - 20, by + bh], radius=30, fill=(48, 58, 120))
        shown, used, yy = prompt[: int(len(prompt) * typed)], 0, by + 30
        for ln in lines:
            d.text((X0 + 120, yy), shown[used: used + len(ln)], font=fp, fill=WHITE)
            used += len(ln) + 1
            yy += 54
        if s.get("reply") and typed >= 1:
            r0 = max(0.2 + max(0.6, min(2.2, dur * 0.45)) + 0.3, beat(s, 1, 2, dur))
            ra = ease((lt - r0) / 0.4)
            if ra > 0:
                fr = font(SEMI, 42)
                rl = wrap(d, s["reply"], fr, X1 - X0 - 170)
                ry = by + bh + 40 + int((1 - ra) * 40)
                rh = 40 + len(rl) * 56 + 30
                d.rounded_rectangle([X0 + 10, ry, X1 - 110, ry + rh], radius=30, fill=(40, 44, 66))
                yy = ry + 30
                for ln in rl:
                    d.text((X0 + 40, yy), ln, font=fr, fill=WHITE)
                    yy += 56
    elif k == "card":
        y = header(d, s.get("step"), s.get("title"), lt)
        b = card(d, s["card"], y, (lt - 0.05) / 0.35)
        nl = len(s.get("_caps") or [])
        if s.get("note") and lt >= (beat(s, nl - 1, nl, dur) if nl > 1 else 0.8):
            for j, ln in enumerate(wrap(d, s["note"], font(SEMI, 40), X1 - X0)):
                d.text((X0, b + 30 + j * 52), ln, font=font(SEMI, 40), fill=MUTED)
    elif k == "versus":
        # drama format: "what we know" vs "what's rumoured", side by side rows
        y = header(d, s.get("step"), s.get("title"), lt)
        fl, fi = font(BOLD, 40), font(SEMI, 46)
        for col_i, (blk, col) in enumerate([(s["known"], GREEN), (s["rumour"], ACCENT)]):
            a = ease((lt - beat(s, col_i, 2, dur)) / 0.35)
            if a <= 0:
                continue
            lines = [wrap(d, it, fi, X1 - X0 - 110) for it in blk["items"]]
            h = 100 + sum(len(l) * 58 + 18 for l in lines) + 20
            yy0 = y + int((1 - a) * 50)
            d.rounded_rectangle([X0, yy0, X1, yy0 + h], radius=30, fill=PANEL, outline=col, width=5)
            d.text((X0 + 36, yy0 + 30), blk["label"].upper(), font=fl, fill=col)
            yy = yy0 + 96
            for l in lines:
                d.ellipse([X0 + 40, yy + 18, X0 + 56, yy + 34], fill=col)
                for ln in l:
                    d.text((X0 + 80, yy), ln, font=fi, fill=WHITE); yy += 58
                yy += 18
            y = yy0 + h + 36
    elif k == "steps":
        y = header(d, s.get("step"), s.get("title"), lt)
        fi = font(BOLD, 58)
        n = len(s["items"])
        for i, it in enumerate(s["items"]):
            a = ease((lt - beat(s, i, n, dur)) / 0.3)
            if a <= 0:
                continue
            x = X0 + int((1 - a) * 60)
            d.ellipse([x, y + 4, x + 64, y + 68], fill=ACCENT)
            num = str(i + 1)
            d.text((x + 32 - d.textlength(num, font=font(BOLD, 44)) / 2, y + 10), num, font=font(BOLD, 44), fill=(20, 20, 30))
            for j, ln in enumerate(wrap(d, it, fi, X1 - X0 - 100)):
                d.text((x + 96, y + j * 70), ln, font=fi, fill=WHITE)
            y += 70 * len(wrap(d, it, fi, X1 - X0 - 100)) + 40
    elif k == "cta":
        fb, fs = font(XBOLD, 110), font(SEMI, 60)
        y = centered(d, wrap(d, s["big"], fb, X1 - X0), fb, 560, ACCENT, gap=1.1) + 50
        if s.get("sub"):
            centered(d, wrap(d, s["sub"], fs, X1 - X0), fs, y, WHITE)
    return img, d

def caption(d, words, frac):
    """Current spoken line, current word in yellow."""
    if not words:
        return
    f = font(XBOLD, 62)
    cur = min(len(words) - 1, int(frac * len(words)))
    rows, row = [], []
    for i, w in enumerate(words):
        t = " ".join(x for _, x in row + [(i, w)])
        if row and d.textlength(t, font=f) > X1 - X0 - 40:
            rows.append(row); row = []
        row.append((i, w))
    rows.append(row)
    y = CAP_Y + (2 - min(2, len(rows))) * 40
    for row in rows[:3]:
        t = " ".join(w for _, w in row)
        x = (W - d.textlength(t, font=f)) / 2
        for i, w in row:
            col = ACCENT if i == cur else WHITE
            d.text((x, y), w, font=f, fill=col, stroke_width=6, stroke_fill=(8, 8, 16))
            x += d.textlength(w + " ", font=f)
        y += 76

def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()

def run(*a, **k):
    subprocess.run(list(a), check=True, **k)

def lint_hook(slides):
    """Warn when the first second asks the viewer to read too much (playbook: first-second hook)."""
    h = slides[0]
    warn = []
    if h.get("kind") != "hook":
        warn.append("first slide is not a hook")
    else:
        if len(h.get("big", "").split()) > 6:
            warn.append("hook text over 6 words")
        if h.get("top"):
            warn.append("kicker line above the hook splits attention; drop 'top'")
        if h.get("card") and len(h["card"].get("text", "").split()) > 12:
            warn.append("hook card over 12 words; show the problem or payoff in a glance")
        first = h.get("lines", [[0, ""]])[0][1]
        if len(first.split()) > 9:
            warn.append("first spoken line over 9 words")
    for w_ in warn:
        print("HOOK WARNING:", w_, file=sys.stderr)
    return warn

def words(*xs):
    return sum(len(str(x).split()) for x in xs if x)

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
                warn.append(f"slide {n}: point over 6 words: {it[:40]}")
    for w_ in warn:
        print("TEXT WARNING:", w_, file=sys.stderr)
    return warn

def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    wd = sys.argv[3] if len(sys.argv) > 3 else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    slides = spec["slides"]
    lint_hook(slides)
    lint_text(slides)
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
            d.rectangle([0, 0, W, 12], fill=(40, 44, 70))
            d.rectangle([0, 0, int(W * (s["_t0"] + lt) / total), 12], fill=ACCENT)
            for a, b, words in s["_caps"]:
                if a - 0.1 <= lt < b + GAP:
                    caption(d, words, min(0.999, max(0, (lt - a) / max(0.1, b - a))))
                    break
            p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    # 5) music bed + mix (same levels as the news pipeline)
    run("python3", "-I", f"{VP}/bed.py", f"{total:.3f}", f"{wd}/bedraw.wav")
    run("ffmpeg", "-nostdin", "-y", "-v", "error", "-i", f"{wd}/bedraw.wav", "-af",
        "lowpass=f=1800,aecho=0.8:0.6:90|180:0.25|0.15", f"{wd}/bed.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/vo.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
        "-ac", "2", f"{wd}/von.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", f"{wd}/von.wav", "-i", f"{wd}/bed.wav", "-filter_complex",
        f"[1:a]aformat=channel_layouts=stereo,volume=-14dB[b];[b][0:a]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[bd];"
        f"[0:a][bd]amix=inputs=2:duration=first:normalize=0,apad=whole_dur={total}[a]",
        "-map", "[a]", "-t", f"{total:.3f}", "-ar", "48000", f"{wd}/mix.wav")
    run("ffmpeg", "-y", "-v", "error", "-i", silent, "-i", f"{wd}/mix.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    print("slides", [s["_dur"] for s in slides], "total", round(total, 2))

if __name__ == "__main__":
    main()
