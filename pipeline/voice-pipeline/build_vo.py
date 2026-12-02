import sys, subprocess, wave, struct
wd = sys.argv[1]
GAP_IN, LEAD, TAIL, MIN = 0.25, 0.10, 0.22, {}
slides = {}
for ln in open(f"{wd}/map.txt"):
    s, n = map(int, ln.split()); slides.setdefault(s, []).append(n)
parts, durs = [], []
def dur(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate()
for s in sorted(slides):
    items = [f"t{n}.wav" for n in slides[s]]
    total = LEAD + sum(dur(f"{wd}/{i}") for i in items) + GAP_IN * (len(items) - 1) + TAIL
    total = round(total * 30) / 30 + 0.0
    durs.append(total)
    # build per-slide audio with exact length
    flt, inputs = [], []
    for k, i in enumerate(items):
        inputs += ["-i", f"{wd}/{i}"]
    chain = f"anullsrc=r=48000:cl=mono:d={LEAD}[l];"
    seq = "[l]"
    for k in range(len(items)):
        if k: chain += f"anullsrc=r=48000:cl=mono:d={GAP_IN}[g{k}];"; seq += f"[g{k}]"
        seq += f"[{k}:a]"
    cnt = 2 * len(items)
    chain += f"{seq}concat=n={cnt}:v=0:a=1,apad=whole_dur={total}[o]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", chain, "-map", "[o]", "-t", str(total), "-ar", "48000", f"{wd}/slide{s}.wav"], check=True)
    parts.append(f"slide{s}.wav")
open(f"{wd}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{wd}/list.txt", "-c", "pcm_s16le", f"{wd}/vo.wav"], check=True)
open(f"{wd}/durs.txt", "w").write(",".join(f"{d:.3f}" for d in durs))
print("slides", durs, "total", sum(durs))
