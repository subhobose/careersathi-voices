import sys, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("/tmp/kokoro/kokoro-v1.0.onnx", "/tmp/kokoro/voices-v1.0.bin")
text, ls, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
s, sr = k.create(text, voice="af_heart", speed=round(1.0 / ls, 3), lang="en-us")
sf.write(out, s, sr)
