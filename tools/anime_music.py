#!/usr/bin/env python3
"""Бесплатная аниме-музыка на этом же компьютере: открытая модель ACE-Step 1.5 turbo (MIT), 88 секунд музыки ~ за 1,5 минуты.

  python3 -m venv --system-site-packages v && v/bin/pip install diffusers transformers accelerate huggingface_hub soundfile
  v/bin/python -c "from huggingface_hub import snapshot_download as d; d('Runware/acestep-v15-turbo-diffusers', local_dir='m')"   # 6 ГБ
  v/bin/python tools/anime_music.py m описание.txt 1,2,3 88 имя      # варианты 1,2,3 -> имя_1.wav ...; рядом ly.txt со строением ([Intro: ...] [Climax: ...] [Outro: ...])

Больше ничего тяжёлого одновременно не запускать: нужно ~8 ГБ памяти.
"""
import torch,sys,time,soundfile as sf
from diffusers import AceStepPipeline
torch.set_num_threads(4); t0=time.time()
p=AceStepPipeline.from_pretrained(sys.argv[1],torch_dtype=torch.float32 if 'f32' in sys.argv else torch.bfloat16)
print('загружено',round(time.time()-t0),flush=True)
P=open(sys.argv[2]).read().strip()
for s in map(int,sys.argv[3].split(',')):
    a=p(prompt=P,lyrics=open('ly.txt').read(),audio_duration=float(sys.argv[4]),num_inference_steps=8,bpm=84,keyscale='D major',timesignature='4',generator=torch.Generator().manual_seed(s)).audios[0]
    a=a.float().cpu().numpy(); a=a.T if a.shape[0]<8 else a
    sf.write(f'{sys.argv[5]}_{s}.wav',a,p.vae.config.get('sampling_rate',48000)); print('готово',s,a.shape,round(time.time()-t0),flush=True)
