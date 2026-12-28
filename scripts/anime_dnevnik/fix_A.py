import cv2, numpy as np, subprocess
c=cv2.VideoCapture('work/dnevnik/A1.mp4'); W,H=480,854
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-i','work/dnevnik/A1.mp4','-map','0:v','-map','1:a','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p','-c:a','copy','work/dnevnik/A1_fix.mp4'],stdin=subprocess.PIPE)
Y,X=np.mgrid[0:H,0:W].astype(np.float32); i=0
while 1:
    ok,f=c.read()
    if not ok: break
    t=i/24
    if t<2.44:
        u=np.clip((t-.3)/2,-.15,1.1); cx=208-4*u; cy=392-8*u
        g=np.exp(-((X-cx)/30)**2-((Y-cy)/50)**2)*15; g*=np.clip((272-X)/40,0,1)
        f=cv2.remap(f,(X-g).astype(np.float32),Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    elif 3.36<=t<4.7:
        h=f.astype(np.float32); b_,g_,r_=h[...,0],h[...,1],h[...,2]; m=np.clip((r_-b_-35)/30,0,1)*np.clip((r_-120)/40,0,1); m=cv2.GaussianBlur(m,(0,0),1)[...,None]
        f=(h*(1-m)+np.clip(h*np.array([1.17,1.15,1.11],np.float32)+np.array([6,5,4],np.float32),0,255)*m).clip(0,255).astype(np.uint8)
    p.stdin.write(f.tobytes()); i+=1
p.stdin.close(); p.wait(); print(i)
