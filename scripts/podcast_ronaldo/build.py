"""w/build.py <clip.py> : собрать clip.json: выравнивание исправленного текста по словам whisper"""
import sys,json,re,difflib
C={};exec(open(sys.argv[1]).read(),C)
n=lambda s:re.sub(r'[^\wәіңғүұқөһ]','',s.lower())
words=[]
for (a,b,src,txt) in C['P']:
    R=[w for f in src.split() for w in json.load(open(f'c/{f}.json')) if a-.15<=w[0]<b-.02]
    R.sort(); T=txt.split(); N,M=len(T),len(R)
    # DP: соответствие слов (1:1), пропуски штрафуются
    D=[[0]*(M+1) for _ in range(N+1)];B={}
    for i in range(1,N+1): D[i][0]=-.35*i;B[i,0]=1
    for j in range(1,M+1): D[0][j]=-.2*j;B[0,j]=2
    for i in range(1,N+1):
        for j in range(1,M+1):
            s=difflib.SequenceMatcher(None,n(T[i-1]),n(R[j-1][2])).ratio()
            D[i][j],B[i,j]=max((D[i-1][j-1]+s-.3,0),(D[i-1][j]-.35,1),(D[i][j-1]-.2,2))
    i,j=N,M;al=[None]*N
    while i or j:
        m=B[i,j]
        if m==0: al[i-1]=R[j-1][:2];i-=1;j-=1
        elif m==1: i-=1
        else: j-=1
    k=0
    while k<N:
        if al[k] is None:
            e=k
            while e<N and al[e] is None: e+=1
            x=al[k-1][1] if k else a; y=al[e][0] if e<N else b
            if y-x<.12*(e-k):
                if k: # занять у соседа
                    x=al[k-1][0]; q=e-k+1; tot=sum(len(T[z])+1 for z in range(k-1,e)); t=x
                    for z in range(k-1,e): d=(y-x)*(len(T[z])+1)/tot; al[z]=[t,t+d]; t+=d
                    k=e; continue
            tot=sum(len(T[z])+1 for z in range(k,e)); t=x
            for z in range(k,e): d=(y-x)*(len(T[z])+1)/tot; al[z]=[t,t+d]; t+=d
            k=e
        else: k+=1
    for t,(x,y) in zip(T,al): words.append([round(max(x,a),2),round(min(y,b),2),t.replace('_',' ')])
S='/tmp/claude-0/s/825647259035/scratchpad/'
out=dict(video='dl/src.mp4',shots=C['SH'],logo='/root/.claude/uploads/21d96782-8f10-5bed-984c-3a622d0cd989/878c41ae-image.png',emoji=f"a/big_{C['E']}.png",title=C['TT'],parts=[[a,b] for a,b,_,_ in C['P']],cam=C.get('CAM',[]),words=words,overlays=C['OV'])
if 'PT' in C: out['plate_top']=C['PT']
if 'PY' in C: out['plate_y']=C['PY']
if 'SPLIT' in C: out['split']=C['SPLIT']
if 'TAIL' in C: out['tail']=C['TAIL']
json.dump(out,open(sys.argv[1].replace('.py','.json'),'w'),ensure_ascii=False,indent=0)
print(sys.argv[1],'%.1f s'%sum(b-a for a,b,_,_ in C['P']),' '.join(f'{w[0]:.1f}{w[2]}' for w in words))
