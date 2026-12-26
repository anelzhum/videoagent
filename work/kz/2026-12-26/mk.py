import cv2,numpy as np,json
from PIL import Image
O='/tmp/claude-0/s/889151658831/scratchpad/pics/';P='/home/user/videoagent/projects/kz/'
def crop(src,out,box):
    i=Image.open(O+src).convert('RGB').crop(box); i=i.resize((1080,round(1080*i.height/i.width)),Image.LANCZOS); i.save(P+out,quality=93)
# Carlsberg убрать с майки
im=cv2.imread(O+'og/hg2.jpg'); m=np.zeros(im.shape[:2],np.uint8)
x0,x1,y0,y1=1130,1440,730,880
roi=im[y0:y1,x0:x1]; wh=((roi[:,:,1]>75)&(roi[:,:,0]>75)).astype(np.uint8)*255
m[y0:y1,x0:x1]=cv2.dilate(wh,np.ones((9,9)))
cv2.imwrite(O+'og/hg2c.jpg',cv2.inpaint(im,m,7,cv2.INPAINT_TELEA))
crop('og/hg2c.jpg','anri/pics/hg.jpg',(850,0,1457,1080))
crop('og/z5.jpg','anri/pics/zid.jpg',(765,0,1220,810))
crop('og/wp_Zidane.jpg','anri/pics/zid2.jpg',(70,0,376,544))
crop('og/hm1.jpg','anri/pics/messi.jpg',(150,0,452,538))
crop('og/a4.jpg','anri/pics/henry12.jpg',(240,0,463,396))
crop('wm/henry/Thierry_Henry_Arsenal_4.jpg','anri/pics/henry.jpg',(450,0,1650,2133))
crop('og/pa6.jpg','palermo/pics/pal_shout.jpg',(560,0,1015,810))
crop('og/pa1.jpg','palermo/pics/pal_run.jpg',(470,0,976,900))
# Анри и Месси вместе: широкое фото на размытом фоне
i=Image.open(O+'og/hm5.jpg').convert('RGB').crop((0,0,425,350)); i=i.resize((1080,889),Image.LANCZOS)
from PIL import ImageFilter,ImageEnhance
bg=ImageEnhance.Brightness(i.resize((2332,1920)).crop((400,0,1480,1920)).filter(ImageFilter.GaussianBlur(45))).enhance(.7); bg.paste(i,(0,330)); bg.save(P+'anri/pics/hm.jpg',quality=93)
c=lambda n,at=None,d=9:{k:v for k,v in dict(clip=f'raw/{n}.mp4',**{'from':0.0},to=D(n),at=at,src=SRC.get(n,'')).items() if v is not None}
ph=lambda n,at:dict(photo=f'pics/{n}.jpg',at=at)
import subprocess
H=''
def D(n): return round(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',P+H+f'/raw/{n}.mp4'])),2)
urls=dict(l.split() for l in open(O+'../urls.txt')); urls['own']='https://www.tiktok.com/@retrosoccer.ru/video/7723554388530302226'
SRC={}
for f in ('cuts.txt','cuts2.txt','cuts3.txt','cuts4.txt','cuts5.txt','cuts6.txt'):
    for l in open(O+'../raw/'+f):
        a,b,s,t,_=l.split('|'); SRC[a.split('/')[-1]]=urls.get(b,b)+f' {s}+{t}'
H='anri'
A=[c('cel',1),ph('zid',2),ph('zid2',2),ph('messi',3),ph('hm',3),c('ars1',4),c('ars2',4),ph('henry12',4),c('ger_face',5),ph('hg',6),c('start',7),c('mid',7),c('pass',8),c('wide',8),c('round',9),c('goal',9),c('crowd',9),c('ger_int',10),ph('henry',11),c('h15'),c('h14')]
json.dump(A,open(P+'anri/sources.json','w'),ensure_ascii=False,indent=1)
H='palermo'
B=[c('face',1),c('car1',2),c('car2',3),ph('pal_shout',4),c('hug2',4),c('wait',5),c('door',6),c('hug1',6),c('jump1',7),c('jump2',7),c('sing',8),ph('pal_run',9),c('cape',10),ph('pal_arms',11),c('ptear0',12),c('p9',13),c('ptear',14),c('ask',15),c('crowd'),c('final')]
i=Image.open(O+'og/pa4.jpg').convert('RGB').crop((60,0,520,366)); i=i.resize((1080,859),Image.LANCZOS)
bg=ImageEnhance.Brightness(i.resize((2414,1920)).crop((667,0,1747,1920)).filter(ImageFilter.GaussianBlur(45))).enhance(.7); bg.paste(i,(0,330)); bg.save(P+'palermo/pics/pal_arms.jpg',quality=93)
json.dump(B,open(P+'palermo/sources.json','w'),ensure_ascii=False,indent=1)
for h in('anri','palermo'): json.dump(dict(lang='ru',sub_anim=False,hook_count=1,tail=1.6,tail_last=True),open(P+h+'/config.json','w'),indent=1)
