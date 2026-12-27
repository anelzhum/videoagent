#!/usr/bin/env python3
"""Бесплатный японский закадровый голос (Kokoro, CPU). Без ElevenLabs и кредитов.

  python3 tools/anime_voice.py scripts/anime_ronaldo/end_ja.txt out.wav --model kokoro-v1.0.onnx --voices voices-v1.0.bin

Нужно: pip install kokoro-onnx "misaki[ja]"; файлы модели - github.com/thewh1teagle/kokoro-onnx, релиз model-files-v1.0.
Строка текста: пауза после, с | фраза
"""
import argparse, subprocess, wave
import numpy as np
from kokoro_onnx import Kokoro
from misaki import ja

p = argparse.ArgumentParser()
p.add_argument("text"); p.add_argument("out")
p.add_argument("--model", required=True); p.add_argument("--voices", required=True)
p.add_argument("--voice", default="jm_kumo"); p.add_argument("--speed", type=float, default=.95)
a = p.parse_args()
k, g, out, t = Kokoro(a.model, a.voices), ja.JAG2P(), [], 0
for r in open(a.text, encoding="utf-8").read().splitlines():
    if not r.strip() or r.startswith("#"):
        continue
    pause, line = (x.strip() for x in r.split("|"))
    ph = g(line); ph = ph if isinstance(ph, str) else ph[0]
    x, sr = k.create(ph, voice=a.voice, speed=a.speed, is_phonemes=True)
    print(f"{t:.2f}-{t + len(x) / sr:.2f}  {line}")
    x = np.concatenate([x, np.zeros(int(float(pause) * sr), np.float32)]); t += len(x) / sr; out.append(x)
x = np.concatenate(out)
with wave.open(a.out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
