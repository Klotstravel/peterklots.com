import numpy as np,ctypes,math,sys,subprocess,os,re
import cairocffi as cairo,cv2
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,30
lib=ctypes.CDLL('./g.so');F=ctypes.c_float
class Tx(ctypes.Structure):_fields_=[('t',ctypes.c_void_p),('w',ctypes.c_int),('h',ctypes.c_int),('lo0',F),('la1',F),('ppd',F)]
ARR=[np.load(f't{l}.npy',mmap_mode='r') for l in range(6)]
def mk(a,lo,la,ppd):return Tx(a.ctypes.data,a.shape[1],a.shape[0],lo,la,ppd)
TEX=[mk(a,-180,90,a.shape[1]/360) for a in ARR]
PA=[(np.load(f'p_{n}.npy'),lo,la,p) for n,lo,la,p in (('ice',-28,68,260),('bal',12,48.5,260),('chi',99,34.5,170),('hk',112.6,23.3,800))]
PT=(Tx*4)(*[mk(*x) for x in PA])
AMB=(255,206,92);SKY=(170,222,250);ORG=(255,98,20);BLU=(24,92,214);NAVY=(8,34,78);WH=(247,250,255);RED=(236,44,52)
A=dict(TLV=(34.87,32.0),DME=(37.9,55.41),BEG=(20.31,44.82),BUD=(19.26,47.44),KEF=(-22.6,63.98),LTN=(-.37,51.87),LHR=(-.45,51.47),ADD=(38.8,8.98),HKG=(113.92,22.31),TFU=(104.44,30.31),
 HK=(114.152,22.289),MAC=(113.557,22.197),CAN=(113.26,23.13),KWL=(110.29,25.27),YS=(110.49,24.78),ZJJ=(110.48,29.12),CDU=(104.07,30.66))
N=dict(TLV='Тель-Авив',DME='Москва',BEG='Белград',BUD='Будапешт',KEF='Рейкьявик',LTN='Лондон',LHR='Лондон',ADD='Аддис-Абеба',HKG='Гонконг',TFU='Чэнду',HK='Гонконг',MAC='Макао',CAN='Гуанчжоу',KWL='Гуйлинь',YS='Яншо',ZJJ='Чжанцзяцзе',CDU='Чэнду')
# километры - те же, что на сайте
KMS={}
for a,b,k in re.findall(r'\["2026-\d\d-\d\d","(\w+)","(\w+)",(\d+)',open('/home/claude/site/pub/data.js').read()):KMS.setdefault((a,b),int(k))
INTRO=2.9
S=[(4.6,'1 - 16 ЯНВАРЯ','Москва'),(5.7,'1 - 21 МАЯ','Босния и Сербия'),(10.4,'21 МАЯ - 12 ИЮЛЯ','Исландия'),(5.15,'5 - 10 СЕНТЯБРЯ','Лондон'),(7.8,'10 - 25 СЕНТЯБРЯ','Снова Исландия'),(18.3,'31 ОКТЯБРЯ - 14 НОЯБРЯ','Гонконг, Макао, Китай')]
FIN=4.3;T0=[];t=INTRO
for s in S:T0.append(t);t+=s[0]
TF=t;TOTAL=TF+FIN
exec(open('roads.py').read())
def spline(P,n=16):
    C=np.array(P,float)[:-1];M=len(C);o=[]
    for i in range(M):
        p0,p1,p2,p3=[C[(i+k)%M] for k in(-1,0,1,2)]
        for u in np.linspace(0,1,n,endpoint=False):o.append(.5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u**3))
    o.append(o[0]);return np.array(o)
def vec(p):
    p=np.atleast_2d(np.asarray(p,float));lo,la=np.radians(p[:,0]),np.radians(p[:,1]);return np.stack([np.cos(la)*np.sin(lo),np.sin(la),np.cos(la)*np.cos(lo)],1)
LEG=[]
def fly(s,a,b,t0,t1):
    A_,B_=vec(A[a])[0],vec(A[b])[0];om=math.acos(A_@B_);u=np.linspace(0,1,101)[:,None]
    v=(np.sin((1-u)*om)*A_+np.sin(u*om)*B_)/math.sin(om)*(1+min(.07,.13*om)*np.sin(np.pi*u))
    LEG.append(dict(k='air',s=s,a=a,b=b,t0=T0[s]+t0,t1=T0[s]+t1,p=v,om=om,km=KMS[a,b]))
def land(s,a,b,t0,t1,boat=False):
    A_,B_=vec(A[a])[0],vec(A[b])[0];om=math.acos(A_@B_);u=np.linspace(0,1,41)[:,None]
    LEG.append(dict(k='boat' if boat else 'rail',s=s,a=a,b=b,t0=T0[s]+t0,t1=T0[s]+t1,p=(np.sin((1-u)*om)*A_+np.sin(u*om)*B_)/math.sin(om),om=om))
def ferry(s,a,b,pts,t0,t1):
    P=np.array([pts[0]]+pts+[pts[-1]],float);o=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1:i+3]
        for u in np.linspace(0,1,14,endpoint=False):o.append(.5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u**3))
    o.append(P[-1]);o=np.array(o);d=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))];q=np.linspace(0,d[-1],81);o=np.stack([np.interp(q,d,o[:,k]) for k in(0,1)],1)
    LEG.append(dict(k='boat',s=s,a=a,b=b,t0=T0[s]+t0,t1=T0[s]+t1,p=vec(o),om=.01))
FER=[(114.152,22.289),(114.09,22.272),(114.045,22.225),(113.95,22.175),(113.8,22.15),(113.66,22.165),(113.565,22.197)]
def drive(s,pts,t0,t1,laps,base,total,title):
    o=vec(spline(pts));d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))];LEG.append(dict(k='car',s=s,t0=T0[s]+t0,t1=T0[s]+t1,p=o,d=d/d[-1],laps=laps,base=base,total=total,title=title))
fly(0,'DME','TLV',3.2,4.4)
fly(1,'TLV','BEG',.3,1.6);drive(1,BALK,1.9,5.5,1,0,1,'На машине по Балканам')
fly(2,'BEG','BUD',.25,.8);fly(2,'BUD','KEF',.9,2.1);drive(2,RING,2.6,3.7,1,0,6,'На машине по Исландии');drive(2,ROUTE,3.7,8.5,5,1,6,'На машине по Исландии');fly(2,'KEF','BUD',8.7,9.5);fly(2,'BUD','TLV',9.55,10.15)
fly(3,'TLV','LTN',.3,1.7)
fly(4,'LHR','KEF',.3,1.4);drive(4,ROUTE,1.9,5.85,2,0,2,'На машине по Исландии');fly(4,'KEF','BUD',6.0,6.9);fly(4,'BUD','TLV',6.95,7.6)
fly(5,'TLV','ADD',.3,1.5);fly(5,'ADD','HKG',3.8,5.1)
ferry(5,'HK','MAC',FER,5.9,6.9);ferry(5,'MAC','HK',FER[::-1],7.75,8.25);land(5,'HK','CAN',8.65,9.05);land(5,'CAN','KWL',10.0,10.55);land(5,'KWL','YS',10.7,11.25,True);land(5,'YS','ZJJ',12.55,13.1);land(5,'ZJJ','CDU',14.2,14.8)
fly(5,'TFU','ADD',15.95,17.15);fly(5,'ADD','TLV',17.2,18.1)
AIR=[l for l in LEG if l['k']=='air'];NF=len(AIR);acc=0
for i,l in enumerate(AIR):l['n']=i+1;l['base']=acc;acc+=l['km']
KM=acc
def ll(v):return math.degrees(math.atan2(v[0],v[2])),math.degrees(math.asin(v[1]/np.linalg.norm(v)))
# камера: время, долгота, широта, радиус, высота центра
CY=690
K=[(0,2,24,398,890),(INTRO-1.0,24,27,412,890)]
for l in LEG:
    if l['k']!='air':continue
    R=max(610,min(2300,470/(2*math.sin(l['om']/2))))
    for f,tt in((.32,l['t0']+.05),(.68,l['t1']-.05)):
        lo,la=ll(l['p'][int(f*100)]);K.append((tt,lo,la*.94 if R<900 else la,R,CY))
def ck(s,a,b,lo,la,R):K.extend([(T0[s]+a,lo,la,R,CY),(T0[s]+b,lo,la,R,CY)])
ck(0,.5,2.95,37.6,53.5,1500);ck(1,1.85,5.5,18.75,44.35,7600);ck(2,2.6,8.45,-18.9,64.85,8300);ck(3,1.95,4.9,-1,51.4,2300);ck(4,1.9,5.8,-18.9,64.85,8300);ck(5,1.8,3.6,38.8,10,1500);ck(5,5.7,8.2,113.86,22.24,34000);ck(5,8.7,11.9,112.0,23.75,6600);ck(5,12.45,15.7,108.2,27.8,4500)
K+=[(TF+1.4,30,30,455,690),(TOTAL,62,26,455,690)];K.sort()
KT=np.array([k[0] for k in K]);KV=np.array([[k[1],k[2],math.log(k[3]),k[4]] for k in K])
def camera(t):
    i=int(max(0,min(len(K)-2,np.searchsorted(KT,t,'right')-1)));h=KT[i+1]-KT[i];u=min(1,max(0,(t-KT[i])/h))
    def tg(j):
        if j<=0 or j>=len(K)-1:return np.zeros(4)
        a=(KV[j]-KV[j-1])/(KT[j]-KT[j-1]);b=(KV[j+1]-KV[j])/(KT[j+1]-KT[j]);return np.where(a*b>0,2*a*b/(a+b+1e-12),0)
    q=u*u;c=q*u;v=(2*c-3*q+1)*KV[i]+(c-2*q+u)*h*tg(i)+(3*q-2*c)*KV[i+1]+(c-q)*h*tg(i+1)
    return v[0],v[1],math.exp(v[2]),v[3]
def ease(x):x=min(1,max(0,x));return x*x*x*(x*(6*x-15)+10)
def soft(x):x=min(1,max(0,x));return x*x*(3-2*x)*.6+x*.4
def proj(v,cam):
    lo,la=math.radians(cam[0]),math.radians(cam[1]);R,cy=cam[2],cam[3];v=np.atleast_2d(v)
    e=np.array([math.cos(lo),0,-math.sin(lo)]);n=np.array([-math.sin(la)*math.sin(lo),math.cos(la),-math.sin(la)*math.cos(lo)]);f=np.array([math.cos(la)*math.sin(lo),math.sin(la),math.cos(la)*math.cos(lo)])
    x,y,z=v@e,v@n,v@f;return np.stack([540+R*x,cy-R*y],1),(z>0)|(x*x+y*y>1)
fc={}
def font(n,s,w):
    if (n,s,w) not in fc:f=ImageFont.truetype(n+'.ttf',s);f.set_variation_by_axes([w]);fc[n,s,w]=f
    return fc[n,s,w]
tc={}
def txt(s,n,size,w,col,track=0,maxw=0,sh=True):
    key=(s,n,size,w,col,track,maxw,sh)
    if key in tc:return tc[key]
    f=font(n,size,w);wd=lambda f:sum(f.getlength(c)+track for c in s)-track if track else f.getlength(s)
    while maxw and wd(f)>maxw:size-=1;f=font(n,size,w)
    a,d=f.getmetrics();P=14;im=Image.new('RGBA',(int(wd(f))+2*P+2,a+d+2*P),(0,0,0,0))
    def dr(I,c):
        D=ImageDraw.Draw(I)
        if track:
            x=P
            for ch in s:D.text((x,P+a),ch,font=f,fill=c,anchor='ls');x+=f.getlength(ch)+track
        else:D.text((P,P+a),s,font=f,fill=c,anchor='ls')
    from PIL import ImageFilter
    if sh==2:ImageDraw.Draw(im).text((P,P+a),s,font=f,fill=NAVY+(255,),stroke_width=5,stroke_fill=NAVY+(235,),anchor='ls')
    elif sh:dr(im,(4,26,64,200));im=im.filter(ImageFilter.GaussianBlur(5))
    top=Image.new('RGBA',im.size,(0,0,0,0));dr(top,col+(255,));im=Image.alpha_composite(im,top)
    tc[key]=(np.array(im),P,P+a,wd(f));return tc[key]
def put(img,T,x,y,al=1,anchor='l'):
    if al<=0:return
    im,px,py,w=T;x=x-(w if anchor=='r' else w/2 if anchor=='m' else 0)-px;y=y-py;x,y=int(round(x)),int(round(y));h_,w_=im.shape[:2]
    x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w_),min(H,y+h_)
    if x1<=x0 or y1<=y0:return
    l=im[y0-y:y1-y,x0-x:x1-x];a=l[...,3:].astype(np.float32)*(al/255);r=img[y0:y1,x0:x1];r[:]=(l[...,:3]*a+r*(1-a)+.5).astype(np.uint8)
def num(img,s,xr,y,size,col,al,n='manrope',w=800):
    """цифры в ячейках одной ширины, чтобы счётчик не дрожал"""
    f=font(n,size,w);cw=max(f.getlength(c) for c in '0123456789');tot=[(c,cw if c.isdigit() else f.getlength(c)) for c in s];x=xr-sum(b for _,b in tot)
    for c,b in tot:
        if c.strip():put(img,txt(c,n,size,w,col),x+b/2,y,al,'m')
        x+=b
sp=lambda n:f'{n:,}'.replace(',',' ')
rng=np.random.default_rng(4);BG=np.zeros((H,W,3),np.float32);yy=np.linspace(0,1,H)[:,None];BG[:]=(np.float32([9,44,98])+np.float32([16,52,74])*np.exp(-((yy-.45)/.3)**2)[...,None])
for _ in range(420):
    x,y=rng.integers(2,W-2),rng.integers(2,H-2);b=rng.random()**4*120+8;BG[y,x]+=b*np.float32([.8,.9,1.1])
    if b>95:BG[y-1:y+2,x-1:x+2]+=b*.22
BG=np.clip(BG,0,255).astype(np.uint8)
yr=np.arange(H);GT=np.interp(yr,[0,230,350,480],[.93,.82,.6,0]);GB=np.interp(yr,[830,960,1050,1180,1920],[0,.7,.9,.985,1]);GR=np.maximum(GT,GB).astype(np.float32)
PL=[(30,0),(27,-3.2),(20,-4.4),(9,-4.6),(-6,-27),(-11,-27),(-4,-4.6),(-18,-3.8),(-25,-11.5),(-29,-11.5),(-25.5,0)];PL+=[(x,-y) for x,y in PL[-2:0:-1]]
import json
def inner(fn):
    d=json.load(open('/home/claude/v/node_modules/world-atlas/'+fn));a,b=d['transform']['scale'];e,f=d['transform']['translate'];use={}
    for g in d['objects']['countries']['geometries']:
        for p in (g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]):
            for r in p:
                for i in r:k=i if i>=0 else ~i;use[k]=use.get(k,0)+1
    o=[np.cumsum(np.array(d['arcs'][k],float),axis=0)*[a,b]+[e,f] for k,n in use.items() if n>1]
    return vec(np.vstack(o)),np.cumsum([len(q) for q in o])[:-1]
BRD=[inner('countries-50m.json'),inner('countries-10m.json')]
def borders(img,cam):
    R=cam[2];v,cut=BRD[R>1800];p,_=proj(v,cam);lo,la=math.radians(cam[0]),math.radians(cam[1])
    z=v@np.array([math.cos(la)*math.sin(lo),math.sin(la),math.cos(la)*math.cos(lo)]);ok=(z>.05)&(p[:,0]>-400)&(p[:,0]<W+400)&(p[:,1]>-400)&(p[:,1]<H+400)
    L=[]
    for q,o in zip(np.split(p,cut),np.split(ok,cut)):
        if not o.any():continue
        ix=np.nonzero(o)[0]
        for s_ in np.split(ix,np.nonzero(np.diff(ix)>1)[0]+1):
            if len(s_)<2:continue
            g=q[s_];k=np.r_[True,(np.abs(np.diff(np.round(g/1.6),axis=0)).sum(1)>0)];k[-1]=True;L.append(np.round(g[k]*16).astype(np.int32))
    m=np.zeros((H,W),np.uint8);m2=m.copy();th=2 if R<900 else 3 if R<4000 else 4
    cv2.polylines(m2,L,False,255,th+3,cv2.LINE_AA,4);cv2.polylines(m,L,False,255,th,cv2.LINE_AA,4)
    ys,xs=np.nonzero(m2)
    if len(ys)==0:return
    px=img[ys,xs].astype(np.float32);a=m2[ys,xs][:,None]/255*.30;px+=(np.float32([20,60,50])-px)*a;a=m[ys,xs][:,None]/255*.88;px+=(255-px)*a;img[ys,xs]=px.astype(np.uint8)
Z=np.load('ph.npz');SHOW={0:[('78f17e05',.1),('eac5681d',1.15),('73ecd9c2',2.2)],1:[('cabin',1.6),('road',2.9),('uvac',4.2)],
 2:[(k,2.1+i*1.08) for i,k in enumerate('08ff630f f7d91e5f d9aa4b30 9af10cfe lup ce6b1aac'.split())],3:[('43700f2d',1.65),('e2899e1c',2.8),('a4f67ead',3.95)],
 4:[('0cfbfad9',1.4),('ea94f906',2.5),('7508e35b',3.6),('bade189f',4.7)],
 5:[('12dccb94',1.5),('6697bf8f',2.6),('71b756d6',5.35),('7b4de034',6.85),('3925e061',9.0),('41fa9847',10.45),('4d05e2bd',11.5),('c24586c5',13.05),('9383be8d',14.75)]}
POS=[(-6,-26,4),(5,30,-6),(-3,-8,10),(7,34,0),(-7,-34,-4),(3,12,8)]
def film(ph):
    p=448;bx,by=20,58;w,h=p+2*bx,p+2*by;M=26;k=3;m=np.zeros((h*k,w*k),np.uint8)
    cv2.rectangle(m,(0,14*k),(w*k,h*k-14*k),255,-1);cv2.rectangle(m,(14*k,0),(w*k-14*k,h*k),255,-1)
    for x in(14*k,w*k-14*k-1):
        for y in(14*k,h*k-14*k-1):cv2.circle(m,(x,y),14*k,255,-1)
    hol=np.zeros_like(m);n=9;st=w/n
    for i in range(n):
        x=st*(i+.5)
        for y in(27,h-27):
            a,b=int((x-13)*k),int((y-11)*k);cv2.rectangle(hol,(a+4*k,b),(a+22*k,b+22*k),255,-1);cv2.rectangle(hol,(a,b+4*k),(a+26*k,b+18*k),255,-1)
            for q in(4,22):
                for z in(4,18):cv2.circle(hol,(a+q*k,b+z*k),4*k,255,-1)
    f=lambda q:cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)[...,None]/255
    m,hol=f(m),f(hol);im=np.zeros((h,w,3),np.float32)+np.float32([24,24,30]);im=im*(1-hol)+np.float32([236,240,246])*hol
    im[by-3:by+p+3,bx-3:bx+p+3]=(250,250,250);im[by:by+p,bx:bx+p]=ph
    o=np.zeros((h+2*M,w+2*M,4),np.float32);sh=np.zeros((h+2*M,w+2*M),np.float32);sh[M+8:M+8+h,M:M+w]=.62;sh=cv2.GaussianBlur(sh,(0,0),11)
    a=np.zeros_like(sh);a[M:M+h,M:M+w]=m[...,0];o[M:M+h,M:M+w,:3]=im*m
    o[...,3]=a+sh*(1-a);o[...,:3]+=np.float32([4,20,48])*(sh*(1-a))[...,None];return o   # цвет уже умножен на прозрачность
FILM={k[2:]:film(Z[k]) for k in Z.files};SC={}
def photos(img,sc,d,g):
    L=[(j,k,a) for j,(k,a) in enumerate(SHOW.get(sc,[])) if d>=a]
    if not L:return
    end=ease((d-S[sc][0]+.4)/.38);x0,y0,w,h=130,1166,820,650;reg=img[y0:y0+h,x0:x0+w].astype(np.float32)
    for j,k,a in L[-4:]:
        u=min(1,(d-a)/.42);e=1-(1-u)**3;an,dx,dy=POS[j%6];fresh=u<1 or end>0
        al=min(1,u*2.6)*(1-end)
        if len(L)>4 and j==L[-4][0]:al*=1
        key=(sc,j)
        if not fresh and key in SC:sp_=SC[key]
        else:
            q=FILM[k];ch,cw=q.shape[:2];z=(1.32-.32*e)*(1-.08*end);M=cv2.getRotationMatrix2D((cw/2,ch/2),an+(1-e)*(9 if j%2 else -9),z)
            M[0,2]+=w/2+dx-cw/2;M[1,2]+=h/2+dy-ch/2-(1-e)*60+end*70
            sp_=cv2.warpAffine(q,M,(w,h),flags=cv2.INTER_LINEAR)
            if not fresh:SC[key]=sp_
        reg=reg*(1-sp_[...,3:]*al)+sp_[...,:3]*al
    img[y0:y0+h,x0:x0+w]=np.clip(img[y0:y0+h,x0:x0+w]*(1-g)+reg*g,0,255).astype(np.uint8)
def frame(t):
    cam=camera(t);R=cam[2];img=BG.copy();lv=math.log2(max(1e-6,(21600/360)/(R*math.pi/180)))+.15
    lv=min(4.99,max(0,lv));a=int(lv);np_=4 if R>1500 else 0
    lib.globe(img.ctypes.data_as(ctypes.c_void_p),W,H,ctypes.byref(TEX[a]),ctypes.byref(TEX[a+1]),F(lv-a),PT,np_,F(math.radians(cam[0])),F(math.radians(cam[1])),F(R),F(540),F(cam[3]))
    borders(img,cam)
    sc=max([i for i in range(len(S)) if t>=T0[i]],default=-1);inn=t<INTRO;fin=ease((t-TF-.2)/1.0)
    ui=ease((t-INTRO+.25)/.6)*(1-ease((t-TF+.1)/.5))
    buf=np.zeros((H,W,4),np.uint8);sf=cairo.ImageSurface.create_for_data(memoryview(buf).cast('B'),cairo.FORMAT_ARGB32,W,H);c=cairo.Context(sf);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND)
    col=lambda q,a:c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,max(0,min(1,a)))
    def path(v):
        p,vis=proj(v,cam);pen=False
        for q,o in zip(p,vis):
            if not o or abs(q[0])>9000 or abs(q[1])>9000:pen=False;continue
            c.line_to(*q) if pen else c.move_to(*q);pen=True
    def glow(v,a,w=5,cc=ORG):
        path(v)
        for lw,k,q in((w+9,.22,NAVY),(w+4.5,.95,WH),(w,1,cc)):col(q,a*k);c.set_line_width(lw);c.stroke_preserve()
        c.new_path()
    act=None;cars=[];intro_a=1-ease((t-INTRO+.75)/.7);dots={}
    for l in LEG:
        air=l['k']=='air'
        if inn and intro_a>0:
            if air:glow(l["p"],intro_a*.95,3.4)
        if t<l['t0']-.25:continue
        u=(t-l['t0'])/(l['t1']-l['t0']);on=u<1.0
        if l['k']=='car':
            if l['s']!=sc or t>T0[sc]+S[sc][0]:continue
            x=min(1,max(0,u));q=(soft(x) if l['laps']==1 else x*x*(3-2*x)*.5+x*.5)*l['laps'];lap=min(l['laps'],int(q)+1);fr=q%1 if q<l['laps'] else 1.
            at=lambda f:np.array([np.interp(f%1,l['d'],l['p'][:,k]) for k in range(3)])
            nxt=[m for m in LEG if m['t0']>=l['t1']-.01];end=nxt[0]['t0'] if nxt else 1e9
            al=1-ease((t-end+(-.1 if nxt and nxt[0]['k']=='car' else .4))/(.6 if nxt and nxt[0]['k']=='car' else .3))*(.6 if nxt and nxt[0]['k']=='car' else 1);al*=1-ease((t-T0[sc]-S[sc][0]+(3.5 if sc==2 else 0)+.0)/.6) if sc==2 and l['d'][-1] and l['total']==6 and l['base']==0 else 1
            if al>0 and x>0:
                glow(l['p'] if q>=1 else np.vstack([l['p'][l['d']<fr],at(fr)]),al,6)
                more=nxt and nxt[0]['k']=='car' and t>=l['t1']
                if not more:
                    h=proj(np.stack([at(fr),at(fr-.006),at(fr+.006)]),cam)[0];cars.append((h[0],h[2]-h[1],al))
            if act is None or t>=l['t0']-.25:act=(l,min(1,max(0,u)),lap)
            continue
        uu=soft(u) if air else ease(u);same=l['s']==sc and t<TF
        if u<=0:
            act=(l,0,0);dots[l['a']]=dots[l['b']]=2;c.set_dash([2,14]);path(l['p']);col(NAVY,.8*ease((u*(l['t1']-l['t0'])+.25)/.25));c.set_line_width(4);c.stroke();c.set_dash([]);continue
        a=1. if same else .32
        a=max(a,fin*.9)
        if R>2620 and air:a*=max(0,1-(R-2620)/500)
        n=max(1,int(uu*(len(l['p'])-1)));cur=l['p'][:n+1]
        w=(6 if on else 5) if same else 3
        if fin>0:w=3.2
        glow(cur,a,w,ORG if air else BLU)
        if on:
            c.set_dash([2,14]);path(l['p'][n:]);col(NAVY,.8);c.set_line_width(5);c.stroke();c.set_dash([])
            x=uu*(len(l['p'])-1);i0=min(len(l['p'])-2,int(x));h=l['p'][i0]+(l['p'][i0+1]-l['p'][i0])*(x-i0)
            pp=proj(np.stack([h,l['p'][i0],l['p'][i0+1]]),cam)[0];cars.append((pp[0],pp[2]-pp[1],l['k']))
            act=(l,uu,0)
            dots[l['a']]=dots[l['b']]=2
        else:
            if same and t<l['t1']+.35:act=(l,1,0)
            for q in(l['a'],l['b']):dots.setdefault(q,1 if same else .5)
    if inn and intro_a>0:
        for l in AIR:
            for q in(l['a'],l['b']):dots[q]=intro_a
    vis_city=[]
    for k,a in dots.items():
        p,v=proj(vec(A[k]),cam)
        if not v[0]:continue
        x,y=p[0]
        if a==2:
            col((3,12,36),.9);c.arc(x,y,13,0,7);c.fill();col(WH,1);c.set_line_width(4);c.arc(x,y,13,0,7);c.stroke();col(ORG,1);c.arc(x,y,5.5,0,7);c.fill()
        else:
            a=max(a,fin);col(NAVY,a*.9);c.arc(x,y,8.5,0,7);c.fill();col(WH,a);c.arc(x,y,5,0,7);c.fill()
    def rr(x,y,w,h,r):c.new_sub_path();c.arc(x+w-r,y+r,r,-1.5708,0);c.arc(x+w-r,y+h-r,r,0,1.5708);c.arc(x+r,y+h-r,r,1.5708,3.1416);c.arc(x+r,y+r,r,3.1416,4.7124);c.close_path()
    def plane(x,y,ang,s,al=1):
        g=cairo.RadialGradient(x,y,0,x,y,62*s/1.7)
        for o_,k in((0,.62),(.45,.24),(1,0)):g.add_color_stop_rgba(o_,1,.74,.36,k*al)
        c.set_source(g);c.arc(x,y,62*s/1.7,0,7);c.fill()
        c.save();c.translate(x,y);c.rotate(ang);c.scale(s,s);c.move_to(*PL[0])
        for q in PL[1:]:c.line_to(*q)
        c.close_path();col((3,12,36),.55*al);c.set_line_width(4);c.stroke_preserve();col((255,255,255),al);c.fill();c.restore()
    for q,d,k in cars:
        ang=math.atan2(d[1],d[0]);x,y=q
        if k=='air':plane(x,y,ang,1.7);continue
        if k=='boat':
            z=1.45 if R>15000 else .8;c.save();c.translate(x,y);c.rotate(ang);c.scale(z,z)
            for j in range(9):
                for sy in(-1,1):col(WH,.5*(1-j/9));c.arc(-36-j*7,sy*(11+j*1.6),4.2-j*.25,0,7);c.fill()
            def hull(y0,g):c.new_sub_path();c.move_to(-34,y0-6-g);c.line_to(20,y0-6-g);c.curve_to(32,y0-5-g,38,y0-1,44,y0);c.curve_to(38,y0+1,32,y0+5+g,20,y0+6+g);c.line_to(-34,y0+6+g);c.close_path()
            for g_,q in((5,NAVY),(2.4,(255,255,255)),(0,RED)):
                col(q,.55 if g_>3 else 1)
                for y0 in(-12,12):hull(y0,g_);c.fill()
                rr(-30-g_,-13-g_,48+2*g_,26+2*g_,6);c.fill()
            col((120,10,20),1);rr(5,-10,9,20,3.5);c.fill();col((255,84,84),1);rr(-25,-9,26,18,4);c.fill();col((120,10,20),1)
            for wx in(-21,-13,-5):rr(wx,-6,4,12,1.5);c.fill()
            c.restore();continue
        c.save();c.translate(x,y);c.rotate(ang)
        if k=='rail':
            c.scale(1.25,1.25);col((3,12,36),.5);rr(-36,-13,72,26,12);c.fill();col(WH,1);rr(-33,-10,66,20,9);c.fill();col((40,120,190),1)
            for wx in(-25,-11,3):rr(wx,-6,10,12,2.5);c.fill()
            rr(18,-6,9,12,4);c.fill()
        else:
            al=k;g=cairo.RadialGradient(0,0,0,0,0,74)
            for o_,z in((0,.55),(.5,.2),(1,0)):g.add_color_stop_rgba(o_,1,.74,.36,z*al)
            c.set_source(g);c.arc(0,0,74,0,7);c.fill();c.scale(1.5,1.5);col((16,20,34),al)
            for wx in(-20,10):
                for wy in(-21,13):rr(wx,wy,13,8,3);c.fill()
            rr(-28,-17,57,34,11);col(WH,al);c.set_line_width(5);c.stroke_preserve();col(RED,al);c.fill()
            col((16,24,48),al);rr(4,-12,11,24,4);c.fill();rr(-19,-11,7,22,3);c.fill();col(WH,al);rr(-10,-11,12,22,4);c.fill()
        c.restore()
    sf.flush();P_=lambda z:z.ctypes.data_as(ctypes.c_void_p)
    lib.over(P_(img),P_(buf),W*H)
    # подписи городов вблизи
    def lab(name,pos,al,dx=0,dy=-26,an='m'):
        if al<=0:return
        p,v=proj(vec(pos),cam)
        if v[0] and p[0][1]+dy<945:put(img,txt(name,'manrope',40 if cam[2]>15000 else 36,800,WH,0,0,2),p[0][0]+dx,p[0][1]+dy,al,an)
    if sc>=0 and t<TF:
        d=t-T0[sc]
        if sc==1:
            al=1-ease((d-5.5)/.2)
            for n,p,dx,dy,an,w in(('Белград',(20.46,44.8),14,-34,'m',0),('Баня-Лука',(17.19,44.77),-20,12,'r',.24),('Травник',(17.67,44.23),22,-4,'l',.34),('Блидинье',(17.5,43.65),-20,14,'r',.44),('Фоча',(18.77,43.51),6,-24,'m',.62),('Молитва',(19.97,43.37),10,56,'m',.76)):
                a_=ease((d-1.75-3.6*w)/.35)*al;q,_=proj(vec(p),cam)
                if a_>0:cv2.circle(img,(int(q[0][0]*16),int(q[0][1]*16)),int(7*16*a_),(247,250,255),-1,cv2.LINE_AA,4)
                lab(n,p,a_,dx,dy,an)
        for s_,n,k,a0,a1 in((0,'Москва','DME',.35,3.05),(3,'Лондон','LTN',1.65,4.9),(5,'Аддис-Абеба','ADD',1.45,3.6)):
            if sc==s_:
                a_=ease((d-a0)/.3)*(1-ease((d-a1)/.25));q,_=proj(vec(A[k]),cam)
                if a_>.02:
                    for r_,c_ in((13,NAVY),(9.5,WH),(5.5,ORG)):cv2.circle(img,(int(q[0][0]*16),int(q[0][1]*16)),int(r_*16*a_),c_,-1,cv2.LINE_AA,4)
                lab(n,A[k],a_,0,-30)
        if sc in(2,4):
            a0,a1=(2.4,8.6) if sc==2 else(1.7,5.95);lab('Рейкьявик',(-21.9,64.13),ease((d-a0)/.4)*(1-ease((d-a1+.25)/.25)),-14,82)
        if sc==5:
            al=1-ease((d-15.7)/.2)
            for n,k,tt,dx,dy,an in(('Гонконг','HK',5.5,14,-34,'m'),('Макао','MAC',5.65,-26,12,'r'),('Гуанчжоу','CAN',9.0,24,-14,'l'),('Гуйлинь','KWL',10.45,-24,2,'r'),('Яншо','YS',11.15,24,26,'l'),('Чжанцзяцзе','ZJJ',13.0,22,-20,'l'),('Чэнду','CDU',14.7,0,-32,'m')):
                lab(n,A[k],ease((d-tt)/.35)*al,dx,dy,an)
    g=ui
    if g>0:
        lib.shade(P_(img),W,H,P_((GR*g).astype(np.float32)))
        i=max(0,sc);d=t-T0[i]
        aw=ease((d+.15)/.45) if i or 1 else 1
        if i<len(S)-1:aw*=1-ease((d-S[i][0]+.25)/.25)
        r=(1-ease((d+.15)/.6))*26
        put(img,txt(S[i][1],'manrope',37,800,AMB,5),540,236+r,g*aw,'m');nm=S[i][2];k2=1
        if i==5 and d<5.1:nm='Эфиопия';k2=1-ease((d-4.85)/.25)
        elif i==5:k2=ease((d-5.1)/.3)
        put(img,txt(nm,'manrope',82,800,WH,0,940),540,334+r,g*aw*k2,'m');photos(img,i,d,g)
        if act is None:
            q=[m for m in LEG if m['t1']<=t];act=(q[-1],1,q[-1].get('laps',0)) if q else (LEG[0],0,0)
        l,u,lap=act;x0,x1=84,996
        if l['k']=='car':put(img,txt(l['title'],'manrope',56,800,WH),x0,1022,g)
        else:
            nl,nr=N[l['a']],N[l['b']];put(img,txt(nl,'manrope',56,800,WH,0,390),x0,1022,g);put(img,txt(nr,'manrope',56,800,WH,0,390),x1,1022,g,'r')
            wl=txt(nl,'manrope',56,800,WH,0,390)[3];wr=txt(nr,'manrope',56,800,WH,0,390)[3];m=(x0+wl+x1-wr)/2
            ar=np.zeros((60,130,4),np.uint8);s2=cairo.ImageSurface.create_for_data(memoryview(ar).cast('B'),cairo.FORMAT_ARGB32,130,60);c2=cairo.Context(s2);q=AMB if l['k']=='air' else SKY
            c2.set_source_rgba(q[2]/255,q[1]/255,q[0]/255,1);c2.set_line_width(5);c2.set_line_cap(1);c2.set_line_join(1);c2.move_to(22,30);c2.line_to(108,30);c2.move_to(90,14);c2.line_to(108,30);c2.line_to(90,46);c2.stroke();s2.flush()
            o=ar.copy();aa=o[...,3:].astype(np.float32).clip(1)/255;o[...,:3]=(o[...,:3]/aa).clip(0,255).astype(np.uint8)
            put(img,(o,65,30,0),m,1003,g)
        done=[q for q in AIR if t>=q['t0']];km=0;n=1
        if done:
            q=done[-1];n=q['n'];km=q['base']+int(q['km']*soft((t-q['t0'])/(q['t1']-q['t0'])))
        if l['k']=='air':tx=f'РЕЙС  {l["n"]:02d} / {NF}'
        elif l['k']=='car':tx=f'КРУГ  {l["base"]+lap} / {l["total"]}' if l['total']>1 else 'БЕЛГРАД - БЕЛГРАД'
        else:tx='НА ПОЕЗДЕ' if l['k']=='rail' else 'НА КОРАБЛЕ' if l['a']=='KWL' else 'НА КАТАМАРАНЕ'
        put(img,txt(tx,'manrope',38,700,SKY,3),x0,1118,g)
        num(img,sp(km),x1-82,1122,62,AMB,g);put(img,txt('км','manrope',50,800,AMB),x1,1122,g,'r')
        def bar(x,y,w,h,cc,a):
            r=img[y:y+h,x:x+max(0,int(w))];r[:]=(r*(1-a*g)+np.float32(cc)*a*g).astype(np.uint8)
        bar(x0,1050,x1-x0,2,WH,.22);bar(x0,1156,x1-x0,6,WH,.2);bar(x0,1156,(x1-x0)*km/KM,6,AMB,1)
    if t<INTRO+.1:
        o=1-ease((t-INTRO+.85)/.6);f=lambda a:ease((t-a)/.6)*o
        put(img,txt('МОИ ПУТЕШЕСТВИЯ','manrope',44,800,SKY,8),540,262,max(o*.999*(t<.05),f(-.5)),'m')
        put(img,txt('2026','unbounded',170,800,WH),0,0,0,'m')
        put(img,txt('2026','unbounded',128,800,WH),540,408,max(f(-.4),0),'m')
        put(img,txt('14 перелётов','manrope',84,800,WH),540,1420,f(-.2),'m');put(img,txt('10 СТРАН И РЕГИОНОВ   /   10 АЭРОПОРТОВ','manrope',34,800,AMB,3),540,1494,f(-.1),'m')
        # самолёт пролетает мимо Земли
        s=(t-.1)/2.15
        if 0<s<1.15:
            B0,B1,B2,B3=[np.array(q,float) for q in((-120,1090),(330,1240),(700,940),(1220,640))]
            bz=lambda s:(1-s)**3*B0+3*(1-s)**2*s*B1+3*(1-s)*s*s*B2+s**3*B3
            buf[:]=0;e=min(1,s);pp=[bz(x) for x in np.linspace(max(0,e-.75),e,70)]
            for i in range(69):
                k=(i/69)**1.3
                for lw,z in((12,.5),(6,1)):c.move_to(*pp[i]);c.line_to(*pp[i+1]);col(WH if lw>9 else ORG,k*z*o);c.set_line_width(lw);c.stroke()
            dd=bz(e)-bz(e-.01)
            if s<1:plane(*bz(e),math.atan2(dd[1],dd[0]),2.9,o)
            sf.flush();lib.over(P_(img),P_(buf),W*H)
    if t>TF:
        f=lambda a:ease((t-TF-a)/.7)
        put(img,txt('МОИ ПУТЕШЕСТВИЯ 2026','manrope',44,800,SKY,6),540,176,f(.5),'m')
        num(img,sp(int(KM*ease((t-TF-.6)/1.5))),540+font('unbounded',118,800).getlength('44 454')/2+10,1330,112,AMB,f(.5),'unbounded')
        put(img,txt('километров по воздуху','manrope',50,800,WH),540,1408,f(.7),'m')
        for i,(a,b) in enumerate((('14','перелётов'),('10','стран и регионов'),('1,1','раза вокруг Земли'))):
            x=(190,520,866)[i];put(img,txt(a,'unbounded',66,800,WH),x,1548,f(.9+i*.15),'m');put(img,txt(b,'manrope',31,700,SKY),x,1602,f(.9+i*.15),'m')
    return img
if __name__=='__main__':
    if sys.argv[1]=='s':
        ims=[Image.fromarray(frame(float(x))).resize((432,768),Image.LANCZOS) for x in sys.argv[3:]];n=6;o=Image.new('RGB',(438*n,774*-(-len(ims)//n)))
        for i,m in enumerate(ims):o.paste(m,(i%n*438,i//n*774))
        o.save(sys.argv[2],quality=90);print(TOTAL,KM,NF,T0,TF)
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3]);out=sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-preset','veryfast','-threads','1','-pix_fmt','yuv420p','tmp_'+out],stdin=subprocess.PIPE)
        for i in range(a,b):p.stdin.write(frame(i/FPS).tobytes())
        p.stdin.close();assert p.wait()==0;os.replace('tmp_'+out,out)
