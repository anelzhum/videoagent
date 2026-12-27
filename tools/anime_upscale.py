#!/usr/bin/env python3
"""Бесплатное увеличение аниме-видео до 1080x1920 (Real-ESRGAN animevideov3, CPU).

  python3 tools/anime_upscale.py in.mp4 out.mp4 --weights realesr-animevideov3.pth [--start 0 --seconds 5]

Веса: https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth
Повторяющиеся кадры (аниме держит рисунок) не пересчитываются. Нужен torch (CPU).
"""
import argparse, subprocess, time
import numpy as np, torch
from torch import nn
from torch.nn import functional as F


class Net(nn.Module):
    def __init__(self, nf=64, n=16, up=4):
        super().__init__()
        b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(n):
            b += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        b.append(nn.Conv2d(nf, 3 * up * up, 3, 1, 1))
        self.body, self.up, self.shuffle = nn.ModuleList(b), up, nn.PixelShuffle(up)

    def forward(self, x):
        o = x
        for layer in self.body:
            o = layer(o)
        return self.shuffle(o) + F.interpolate(x, scale_factor=self.up, mode="nearest")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("dst"); p.add_argument("--weights", required=True)
    p.add_argument("--start", type=float, default=0); p.add_argument("--seconds", type=float)
    p.add_argument("--threads", type=int, default=torch.get_num_threads())
    a = p.parse_args()
    torch.set_num_threads(a.threads)
    w, h, fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
        "stream=width,height,r_frame_rate", "-of", "csv=p=0", a.src], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(w), int(h)
    net = Net(); net.load_state_dict(torch.load(a.weights, map_location="cpu", weights_only=True)["params"]); net.eval()
    cut = ["-ss", str(a.start)] + (["-t", str(a.seconds)] if a.seconds else [])
    r = subprocess.Popen(["ffmpeg", "-v", "error", *cut, "-i", a.src, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    o = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w*4}x{h*4}", "-r", fps, "-i", "-",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1", "-c:v", "libx264", "-crf", "15", "-preset", "fast",
        "-pix_fmt", "yuv420p", a.dst], stdin=subprocess.PIPE)
    prev = out = None; n = done = 0; t = time.time()
    while len(raw := r.stdout.read(w * h * 3)) == w * h * 3:
        x = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        if prev is None or np.abs(x.astype(np.int16) - prev).mean() > 0.35:
            with torch.inference_mode():
                y = net(torch.from_numpy(x.copy()).permute(2, 0, 1)[None].float() / 255)
            out = (y[0].clamp(0, 1) * 255).round().byte().permute(1, 2, 0).numpy().tobytes()
            prev = x.astype(np.int16); done += 1
        o.stdin.write(out); n += 1
    o.stdin.close(); o.wait()
    print(f"{n} кадров, посчитано {done}, {time.time() - t:.0f} с")


if __name__ == "__main__":
    main()
