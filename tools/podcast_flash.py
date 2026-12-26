# склейки готового ролика: планы короче порога
import sys,subprocess,numpy as np
for f in sys.argv[1:]:
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','crop=1080:1000:0:270,scale=36:33:flags=area,format=rgb24','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(r,np.uint8).reshape(-1,33*36*3).astype(np.int16); d=np.abs(np.diff(a,axis=0)).mean(1)
    c=[0]+[i+1 for i in range(len(d)) if d[i]>13 and d[i]>2.2*np.median(d[max(0,i-6):i+7])]+[len(a)]
    print(f.split('/')[-1],len(a)); print('  короткие:',[(round(x/25,2),y-x) for x,y in zip(c,c[1:]) if y-x<20]); print('  все:',[round(x/25,2) for x in c])
