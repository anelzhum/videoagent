import sys,json,subprocess
sys.path.insert(0,'tools'); import anime_finish as f
S='work/'
subprocess.run(['ffmpeg','-v','error','-y','-i','work/narr_cut.wav','-af','volume=10dB,alimiter=limit=0.95:attack=4:release=80:level=0','-ar','48000','work/narr_loud.wav'],check=True)
f.tail('work/anime_full3.mp4',S+'a.wav',32.75,24.25,['music/calm/calm_22.m4a',20.6,33.2,4.5,52.6,3],['work/narr_loud.wav',34.7,0],[(8.1,10.65,-7.5,2.6)])  # пространство на голосе отца
m=subprocess.run(['ffmpeg','-i',S+'a.wav','-af','loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json','-f','null','-'],capture_output=True,text=True).stderr
j=json.loads(m[m.rindex('{'):])
ln='loudnorm=I=-14:TP=-1.2:LRA=20:'+':'.join(f"measured_{k}={j['input_'+v]}" for k,v in (('I','i'),('TP','tp'),('LRA','lra'),('thresh','thresh')))+f":offset={j['target_offset']}"
subprocess.run(['ffmpeg','-v','error','-y','-i','work/anime_final.mp4','-i',S+'a.wav','-map','0:v','-map','1:a','-c:v','copy','-af',ln,'-ar','48000','-c:a','aac','-b:a','256k','-movflags','+faststart','work/ronaldo_anime_kk.mp4'],check=True)
