import subprocess,wave,numpy as np
SR=48000
def load(p,g=0): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-af',f'volume={g}dB,acompressor=threshold=-28dB:ratio=2.2:attack=8:release=180','-ac','1','-ar',str(SR),'-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout,np.float32)
x=load('work/narr_user.wav'); x=np.concatenate([x,np.zeros(20*SR-len(x),np.float32),load('work/narr_user2.wav',-5)])  # с 20-й секунды - последняя строка
# кусок речи (с, до) и пауза после него
P=[(0,1.16,.05),(1.45,3.98,.25),(4.39,5.89,0),(6.18,7.20,.7),(8.98,9.42,.12),(10.23,12.39,2.3),(12.76,13.97,.1),(14.77,16.75,.75),(20.2,20.8,.05),(21.57,22.85,1.8)]
out=[];t=0;dry=wet=None;n=int(.02*SR)
for i,(a,b,g) in enumerate(P):
    c=x[int(a*SR):int(b*SR)].copy(); c[:n]*=np.linspace(0,1,n); c[-n:]*=np.linspace(1,0,n)
    print(f'{34.7+t:.2f}-{34.7+t+len(c)/SR:.2f}'); 
    if i==8: k9=int(t*SR)
    c=np.concatenate([c,np.zeros(int(g*SR),np.float32)]); out.append(c); t+=len(c)/SR
y=np.concatenate(out)
# ощущение пространства (реверберация зала, без повторов голоса) - только на последней фразе, чуть-чуть
k=k9; e=y[k:].copy(); f=lambda n:np.fft.rfftfreq(n,1/SR)
tt=np.arange(int(2.2*SR))/SR; ir=np.random.default_rng(3).normal(size=len(tt))*np.exp(-tt*6.9/1.8)*np.clip(tt/.03,0,1); ir/=np.sqrt((ir**2).sum())
n=1<<int(np.ceil(np.log2(len(e)+len(ir)))); q=f(n); H=1/(1+(q/3000)**2)*(q/250)**2/(1+(q/250)**2)
w=np.fft.irfft(np.fft.rfft(e,n)*np.fft.rfft(ir,n)*H,n)[:len(e)]
r=lambda x:np.sqrt((x[:int(2*SR)]**2).mean())
y[k:]=e+(w*r(e)/r(w)*10**(-13/20)).astype(np.float32)
y*=.8/np.abs(y).max()
o=wave.open('work/narr_cut.wav','wb');o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((y*32767).astype(np.int16).tobytes())
