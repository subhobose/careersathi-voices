import sys, wave, numpy as np
T, out = float(sys.argv[1]), sys.argv[2]
sr = 48000; t = np.arange(int(T * sr)) / sr
# Am - F - C - G, 2.5 s each, soft detuned pad + light pluck on beat
chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 261.63, 329.63], [196.0, 246.94, 293.66]]
L = np.zeros_like(t); R = np.zeros_like(t)
seg = 2.5
for k in range(int(T / seg) + 1):
    a, b = k * seg, min(T, (k + 1) * seg + 0.6)
    i0, i1 = int(a * sr), int(b * sr)
    if i0 >= len(t): break
    tt = t[i0:i1] - a
    env = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (b - a - tt)) / 0.6)
    for f in chords[k % 4]:
        L[i0:i1] += env * (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*2*f*tt)) / 3
        R[i0:i1] += env * (np.sin(2*np.pi*f*1.003*tt) + 0.3*np.sin(2*np.pi*2*f*1.003*tt)) / 3
    # pluck on each half beat (bass root)
    for j in range(5):
        p0 = i0 + int(j * 0.5 * sr)
        if p0 >= len(t): break
        n = min(len(t) - p0, int(0.4 * sr)); pt = np.arange(n) / sr
        pl = 0.5 * np.sin(2*np.pi*chords[k % 4][0]/2*pt) * np.exp(-pt * 9)
        L[p0:p0+n] += pl; R[p0:p0+n] += pl
st = np.stack([L, R], 1)
fade = np.minimum(1, np.minimum(t / 1.5, (T - t) / 2.0))[:, None]
st = st * fade; st = st / np.abs(st).max() * 0.6
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((st * 32767).astype("<i2").tobytes())
