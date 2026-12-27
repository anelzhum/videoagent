import subprocess,wave,numpy as np
SR=48000
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','work/narr_user.wav','-af','acompressor=threshold=-28dB:ratio=2.2:attack=8:release=180','-ac','1','-ar',str(SR),'-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout,np.float32)
# кусок речи (с, до) и пауза после него
P=[(0,1.16,.05),(1.45,3.98,.25),(4.39,5.89,0),(6.18,7.20,.7),(8.98,9.42,.12),(10.23,12.39,2.3),(12.76,13.97,.1),(14.77,16.95,3.5)]
out=[];t=0;dry=wet=None;n=int(.02*SR)
for i,(a,b,g) in enumerate(P):
    c=x[int(a*SR):int(b*SR)].copy(); c[:n]*=np.linspace(0,1,n); c[-n:]*=np.linspace(1,0,n)
    print(f'{34.7+t:.2f}-{34.7+t+len(c)/SR:.2f}'); 
    if i==6: k=int(t*SR)
    c=np.concatenate([c,np.zeros(int(g*SR),np.float32)]); out.append(c); t+=len(c)/SR
y=np.concatenate(out)
# лёгкое эхо только на посвящении: повторы тише и глуше
e=y[k:].copy(); w=np.zeros_like(e); src=e
f=np.fft.rfftfreq(len(e),1/SR)
for j,(d,v) in enumerate([(.28,.30),(.56,.17),(.84,.09),(1.12,.045)]):
    s=np.fft.irfft(np.fft.rfft(e)/(1+(f/(3200/(1+.4*j)))**2),len(e)); m=int(d*SR); w[m:]+=(v*s[:-m]).astype(np.float32)
y[k:]=e+w
y*=.8/np.abs(y).max()
o=wave.open('work/narr_cut.wav','wb');o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((y*32767).astype(np.int16).tobytes())
