#!/bin/bash
# Склейка аниме-ролика: начало (A) + папа из черновика 2 (D) + удар (B). Кадры держим 8/12 fps, как в референсе.
# bash tools/anime_assemble.sh A.mp4 D.mp4 B.mp4 draft1.mp4 out.mp4
set -e
seg(){ echo "[$1:v]trim=$2:$3,setpts=PTS-STARTPTS,${6}fps=$4,fps=24,scale=${W:-480}:${H:-854},setsar=1,format=yuv420p[$5]"; }
LIFT="eq=gamma=1.28:contrast=1.04:saturation=1.05,"
F="$(seg 0 0 3.9583 8 a1 $LIFT);$(seg 0 3.9583 5.7917 12 a2);$(seg 0 5.7917 7.8333 12 a3);$(seg 0 7.8333 10.4 8 a4);$(seg 0 10.4 11 12 a5)"
F="$F;$(seg 1 9.2917 21.25 24 d1)"
F="$F;$(seg 2 1.0 2.4583 8 b1);$(seg 2 2.4583 3.875 8 b2);$(seg 2 3.875 4.625 12 b3)"
F="$F;$(seg 2 4.625 5.875 12 b4x);[b4x]tpad=stop_mode=clone:stop_duration=0.1667[b4];$(seg 2 5.9583 6.1667 12 b5)"
# полёт мяча с толпой у ворот вырезан, сетка замедлена на его место (звук не сдвигается)
F="$F;[2:v]trim=6.8333:8,setpts=(PTS-STARTPTS)*1.5,fps=12,fps=24,scale=${W:-480}:${H:-854},setsar=1,format=yuv420p[b6];$(seg 2 8 10.4167 8 b7)"
# уход в белый растянут: 0,58 с -> 1,9 с плавно, потом 1 с белого
F="$F;[2:v]trim=10.4167:11,setpts=(PTS-STARTPTS)*3.25,framerate=fps=24,scale=${W:-480}:${H:-854},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1.1,fade=t=out:st=1.4:d=0.6:color=white,trim=0:2.9,setpts=PTS-STARTPTS[b8]"
F="$F;[a1][a2][a3][a4][a5][d1][b1][b2][b3][b4][b5][b6][b7][b8]concat=n=14:v=1:a=0[v]"
F="$F;[0:a]atrim=0:11,asetpts=PTS-STARTPTS,afade=t=out:st=10.8:d=0.2[x0];[1:a]atrim=9.2917:21.25,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st=11.8:d=0.15[x1];[2:a]atrim=1.0:11,asetpts=PTS-STARTPTS,afade=t=in:d=0.05[x2];[x0][x1][x2]concat=n=3:v=0:a=1[m]"
# тихие волны из черновика 1: без них перед папой полная тишина
F="$F;[3:a]atrim=5.4:7.25,asetpts=PTS-STARTPTS,volume=${WAVES:-10}dB,afade=t=in:d=0.3,afade=t=out:st=1.35:d=0.5,adelay=10900:all=1[w];[m][w]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0,apad=pad_dur=3[a]"
ffmpeg -v error -y -i "$1" -i "$2" -i "$3" -i "$4" -filter_complex "$F" -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 192k -movflags +faststart "$5"
