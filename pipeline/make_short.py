import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
OUT = sys.argv[1]
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
ACCENT = (255, 196, 61)
WHITE = (245, 245, 250)
MUTED = (170, 176, 196)

# (duration seconds, kind, data)
SLIDES = [
    (3.0, "hook", ("Interview next week?", "Steal these 5 AI prompts")),
    (4.6, "tip", ("1", "Mock interviewer", "Act as a strict interviewer for a junior backend role. Ask one question at a time and grade my answer out of 10.")),
    (4.6, "tip", ("2", "Resume grill", "Read my resume and ask the 5 toughest questions an interviewer would ask about it.")),
    (4.6, "tip", ("3", "Explain, then quiz", "Explain database indexing like I'm a fresher, then quiz me with 3 questions.")),
    (4.6, "tip", ("4", "Find my bug", "Here's my solution. Point out the bug and the time complexity. Don't rewrite it.")),
    (4.6, "tip", ("5", "Decode the JD", "From this job description, list the skills they'll test and give me a 7-day plan.")),
    (3.5, "cta", ("Save this for later", "Follow CareerSaathi for AI tools that help your tech career")),
]

def font(path, size):
    return ImageFont.truetype(path, size)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

def background(t):
    img = Image.new("RGB", (W, H), (12, 14, 28))
    d = ImageDraw.Draw(img)
    # vertical gradient
    for y in range(0, H, 8):
        k = y / H
        c = (int(12 + 18 * k), int(14 + 8 * k), int(28 + 40 * k))
        d.rectangle([0, y, W, y + 8], fill=c)
    # slow drifting glow blobs
    glow = Image.new("RGB", (W // 4, H // 4), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    for i, col in enumerate([(90, 60, 200), (30, 140, 190), (200, 120, 40)]):
        cx = W / 8 + math.sin(t * 0.4 + i * 2.1) * W / 10 + i * W / 12
        cy = H / 8 + math.cos(t * 0.3 + i * 1.7) * H / 10 + i * H / 14
        r = 70 + 15 * math.sin(t * 0.7 + i)
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((W, H))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L")), 0.55)
    return img

def draw_centered(d, lines, fnt, y, color, gap=1.2, alpha_shift=0):
    for ln in lines:
        w = d.textlength(ln, font=fnt)
        d.text(((W - w) / 2, y + alpha_shift), ln, font=fnt, fill=color)
        y += int(fnt.size * gap)
    return y

def render(kind, data, lt, dur, t_global, total):
    img = background(t_global)
    d = ImageDraw.Draw(img)
    a = ease(lt / 0.35)        # entrance
    off = int((1 - a) * 80)
    # progress bar
    d.rectangle([0, 0, W, 14], fill=(40, 44, 70))
    d.rectangle([0, 0, int(W * t_global / total), 14], fill=ACCENT)
    if kind == "hook":
        top, big = data
        f1, f2 = font(SEMI, 68), font(BOLD, 118)
        y = 640 + off
        y = draw_centered(d, wrap(d, top, f1, 940), f1, y, MUTED)
        y += 40
        pulse = 1 + 0.03 * math.sin(lt * 10)
        f2p = font(BOLD, int(118 * pulse))
        draw_centered(d, wrap(d, big, f2p, 960), f2p, y, ACCENT, gap=1.12)
    elif kind == "tip":
        num, title, prompt = data
        fn, ft = font(BOLD, 220), font(BOLD, 96)
        d.text((90, 330 + off), num, font=fn, fill=ACCENT)
        y = 600 + off
        for ln in wrap(d, title, ft, 900):
            d.text((90, y), ln, font=ft, fill=WHITE); y += 112
        # prompt card, typed on
        fp = font(MONO, 50)
        shown = prompt[: int(len(prompt) * ease((lt - 0.3) / 2.2))]
        lines = wrap(d, prompt, fp, 820)
        card_h = 90 + len(lines) * 68 + 40
        cy = y + 50
        d.rounded_rectangle([70, cy, W - 70, cy + card_h], radius=36, fill=(24, 28, 52), outline=(80, 90, 140), width=3)
        d.text((110, cy + 28), "PROMPT", font=font(SEMI, 38), fill=MUTED)
        yy, used = cy + 90, 0
        for ln in wrap(d, prompt, fp, 820):
            seg = shown[used: used + len(ln)]
            d.text((110, yy), seg, font=fp, fill=WHITE)
            used += len(ln) + 1; yy += 68
        d.text((90, H - 260), "Copy it. Paste it. Practise.", font=font(SEMI, 52), fill=MUTED)
    else:
        top, sub = data
        f1, f2 = font(BOLD, 110), font(SEMI, 64)
        y = 700 + off
        y = draw_centered(d, wrap(d, top, f1, 960), f1, y, ACCENT, gap=1.12)
        y += 60
        draw_centered(d, wrap(d, sub, f2, 900), f2, y, WHITE)
    return img

if len(sys.argv) > 2:
    ds = [float(x) for x in sys.argv[2].split(",")]
    SLIDES = [(d, k, v) for d, (_, k, v) in zip(ds, SLIDES)]
total = sum(s[0] for s in SLIDES)
cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
       "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
t0 = 0.0
for dur, kind, data in SLIDES:
    n = int(round(dur * FPS))
    for i in range(n):
        lt = i / FPS
        p.stdin.write(render(kind, data, lt, dur, t0 + lt, total).tobytes())
    t0 += dur
p.stdin.close()
p.wait()
print("total seconds", total, "exit", p.returncode)
