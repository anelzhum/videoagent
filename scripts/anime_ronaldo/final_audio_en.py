"""Звук версии «английский + казахский»: музыка в конце без первых двух нот (правка владелицы 2026-12-28), ролик 55,3 с вместо 59,7.
Нужны work/anime_full3.mp4, work/narr_loud.wav (final_audio.py), work/ronaldo_anime_en_kk_long.mp4 (картинка из anime_finish.py)."""
import json, subprocess, sys, wave
import numpy as np
sys.path.insert(0, 'tools'); import anime_finish as f
T = 1327 / 24            # длина ролика
SS, AT, CUT = 26.75, 34.2, 46.75  # с какой секунды трека (сразу после удара 2-й ноты), куда, конец фразы в треке
sr = f.SR
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(SS), '-t', str(CUT - SS), '-i', 'music/calm/calm_22.m4a', '-f', 'f32le', '-ac', '2', '-ar', str(sr), '-'], capture_output=True, check=True).stdout
m = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
m[-int(.6 * sr):] *= np.linspace(1, 0, int(.6 * sr))[:, None] ** .7
# последняя нота дотягивается мягким залом до конца ролика
n = int((T - AT) * sr); out = np.zeros((n, 2), np.float32); out[:len(m)] = m
t = np.arange(int(5 * sr)) / sr; rng = np.random.default_rng(5); s = len(m) - int(3.2 * sr); size = 1 << 20
q = np.fft.rfftfreq(size, 1 / sr); tone = 1 / (1 + (q / 2500) ** 2) * (q / 150) ** 2 / (1 + (q / 150) ** 2)
for c in range(2):
    ir = rng.normal(size=len(t)) * np.exp(-t * 6.9 / 5) * np.clip(t / .08, 0, 1); ir /= np.sqrt((ir ** 2).sum())
    d = m[s:, c] * np.clip(np.arange(len(m) - s) / (.8 * sr), 0, 1)
    w = np.fft.irfft(np.fft.rfft(d, size) * np.fft.rfft(ir, size) * tone, size)[:n - s]
    out[s:s + len(w), c] += 2.6 * w
with wave.open('work/end_music_en.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
f.tail('work/anime_full3.mp4', 'work/a_en.wav', 32.75, T - 35.458333, ['work/end_music_en.wav', 0, AT, 4.5, 52.6, 3], ['work/narr_loud.wav', 34.7, 0], [(8.1, 10.65, -7.5, 2.6)])
j = subprocess.run(['ffmpeg', '-i', 'work/a_en.wav', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(j[j.rindex('{'):])
ln = 'loudnorm=I=-14:TP=-1.2:LRA=20:' + ':'.join(f"measured_{k}={j['input_' + v]}" for k, v in (('I', 'i'), ('TP', 'tp'), ('LRA', 'lra'), ('thresh', 'thresh'))) + f":offset={j['target_offset']}"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'work/ronaldo_anime_en_kk_long.mp4', '-i', 'work/a_en.wav', '-map', '0:v', '-map', '1:a', '-t', f'{T:.4f}', '-c:v', 'copy', '-af', ln, '-ar', '48000', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', 'work/ronaldo_anime_en_kk.mp4'], check=True)
