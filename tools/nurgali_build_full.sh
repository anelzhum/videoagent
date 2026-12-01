#!/bin/bash
# Полная сборка: Артур (m1) + середина kz_build + Артур (m2) + музыка + титры accent_titles
set -e; cd "$(dirname "$0")"; R=/home/user/videoagent
python3 $R/tools/kz_build.py Нургали $R/scripts/ru_2026-12-01_nurgali.md . calm/calm_04.m4a sources.json voice/voice_fixed.mp3 2>&1 | grep -v Warn | tail -1
V='scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p'
ffmpeg -v error -y -i final.mp4 -vf "$V" -c:v libx264 -crf 18 -af loudnorm=I=-14:TP=-2 -ar 44100 -ac 2 -c:a aac -b:a 192k full/n2.mp4; ffmpeg -v error -y -i full/n2.mp4 -c:v copy -af volume=-1.4dB -c:a aac -b:a 192k full/n2b.mp4; mv full/n2b.mp4 full/n2.mp4  # голос озвучки = голос Артура (по S-громкости)
cd full; ffmpeg -v error -y -f concat -i l.txt -c copy joined.mp4; D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 joined.mp4)
ffmpeg -v error -y -i joined.mp4 -stream_loop -1 -i $R/music/calm/calm_04.m4a -filter_complex "[1:a]volume=-17dB,afade=t=out:st=$(python3 -c "print($D-2)"):d=2[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t $D mixed.mp4
python3 $R/tools/accent_titles.py ../text_full.txt joined.mp4 titles.ass --lang ru --end $D 2>&1 | grep -v Warn | tail -1
ffmpeg -v error -y -i mixed.mp4 -vf "subtitles=titles.ass:fontsdir=$R/fonts" -c:v libx264 -crf 20 -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5 -ar 44100 -c:a aac -b:a 160k -movflags +faststart ../Нургали_ru_full.mp4
