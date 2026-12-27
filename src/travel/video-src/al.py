import sys;A_=sys.argv[1:];sys.argv=['yr.py','lib','2026']
exec(open('yr.py').read())
YS=[2008,2010,2011]+list(range(2013,2027));O={y:json.load(open(f'o{y}.json')) for y in YS};NT=sum(len(O[y]['leg']) for y in YS)
INTRO,FIN,LEN=3.2,6.0,90.;a0=1.55;b0=(LEN-INTRO-FIN-a0*len(YS))/NT
LG=[];AD=[];Y0=[];t=INTRO;base=0
for y in YS:
    Y0.append(t);T=[]
    for i,(x0,x1,a,b,km) in enumerate(O[y]['leg']):
        t0=t+.5+i*b0;A,B=AV[a],AV[b];om=math.acos(min(1,float(A@B)));u=np.linspace(0,1,61)[:,None]
        p=(np.sin((1-u)*om)*A+np.sin(u*om)*B)/math.sin(om)*(1+min(.07,.13*om)*np.sin(np.pi*u));LG.append(dict(t0=t0,t1=t0+.62,p=p,y=y,km=km,base=base));base+=km;T.append(t0+.62)
    last=t
    e=t+a0+b0*len(T);n=len(O[y]['add'])
    q=[]
    for tt,c in O[y]['add']:
        k=sum(x1<=tt+.25 for _,x1,*_ in O[y]['leg']);last=max(last+.3,(T[k-1]-.1) if k else t+.15);q.append(last)
    over=q[-1]-(e-.25)
    if over>0:q=[x-over*(i+1)/n for i,x in enumerate(q)]
    AD+=[(x,c,y) for x,(_,c) in zip(q,O[y]['add'])];t=e
KM=base;TF=t;TOTAL=LEN;FO={}
for tt,c,y in AD:FO.setdefault(c,tt)
assert len(FO)==70 and len(LG)==287,(len(FO),len(LG))
# камера: кадр держит перелёты ближайшей секунды, путь сглажен
g=np.arange(INTRO-1,TF+.05,.1);tv=[]
for x in g:
    w=[l for l in LG if l['t0']<x+.95 and l['t1']>x-.35] or [min(LG,key=lambda l:abs(l['t0']-x))]
    pp=np.vstack([l['p'][::12] for l in w]);pp/=np.linalg.norm(pp,axis=1)[:,None];v=pp.mean(0);v/=np.linalg.norm(v)
    for _ in range(12):d=pp@v;v=v+.25*pp[d.argmin()];v/=np.linalg.norm(v)
    r=math.acos(max(-1,min(1,float((pp@v).min()))));tv.append([*v,math.log(max(415,min(1350,440/math.sin(min(1.4,max(.2,r))))))])
tv=np.array(tv);k=np.exp(-.5*(np.arange(-24,25)/8.5)**2);k/=k.sum();tv=np.stack([np.convolve(np.pad(tv[:,j],24,'edge'),k,'valid') for j in range(4)],1)
def camera(t):
    q=[np.interp(t,g,tv[:,j]) for j in range(4)];lo,la=ll(np.array(q[:3]));c=[lo,max(-38,min(55,la)),q[3],722.]
    i=1-ease((t-INTRO+1.1)/1.5)
    def mix(c,d,x):dl=(d[0]-c[0]+180)%360-180;return [c[0]+dl*x,c[1]+(d[1]-c[1])*x,c[2]+(d[2]-c[2])*x,c[3]+(d[3]-c[3])*x]
    if i>0:c=mix(c,[15+(t-2)*9,28,math.log(412),890.],i)
    f=ease((t-TF-.05)/1.5)
    if f>0:c=mix(c,[25+(t-TF-1.5)*15,20,math.log(455),720.],f)
    return c[0],c[1],math.exp(c[2]),c[3]
GR=np.maximum(np.interp(V.yr,[0,230,350,480],[.93,.82,.6,0]),np.interp(V.yr,[820,945,1030,1150,1920],[0,.7,.9,.985,1])).astype(np.float32)
DY=-100
def frame(t):
    cam=camera(t);R=cam[2];img=V.BG.copy();lv=min(4.99,max(0,math.log2(60/(R*math.pi/180))+.15));a=int(lv)
    lib.globe(P(img),W,H,ctypes.byref(V.TEX[a]),ctypes.byref(V.TEX[a+1]),F(lv-a),V.PT,0,F(math.radians(cam[0])),F(math.radians(cam[1])),F(R),F(540),F(cam[3]))
    yi=max(0,int(np.searchsorted(Y0,t,'right'))-1);y=YS[yi];fin=ease((t-TF-.1)/.9);inn=1-ease((t-INTRO+.75)/.7);ui=ease((t-INTRO+.3)/.6)*(1-ease((t-TF+.05)/.45))
    got=[(tt,c) for tt,c,yy in AD if yy==y and t>=tt];cols={c:ease((t-tt)/.35) for c,tt in FO.items() if t>=tt}
    paint(img,cam,[(c,YEL,s) for c,s in cols.items() if s>.02]);V.borders(img,cam)
    buf=np.zeros((H,W,4),np.uint8);sf=cairo.ImageSurface.create_for_data(memoryview(buf).cast('B'),cairo.FORMAT_ARGB32,W,H);c=cairo.Context(sf);c.set_line_cap(1);c.set_line_join(1)
    def line(v,al,w):
        p,vis=proj(v,cam);pen=False
        for q,o in zip(p,vis):
            if not o:pen=False;continue
            c.line_to(*q) if pen else c.move_to(*q);pen=True
        for lw,k,q in((w+(5 if w>3 else 2),.5,NAVY),(w,1,(255,255,255))):c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,al*k);c.set_line_width(lw);c.stroke_preserve()
        c.new_path()
    def plane(x,y,ang,s,al=1):
        c.save();c.translate(x,y);c.rotate(ang);c.scale(s,s);c.move_to(*V.PL[0]);[c.line_to(*q) for q in V.PL[1:]];c.close_path();c.set_source_rgba(.03,.13,.3,.7*al);c.set_line_width(5);c.stroke_preserve();c.set_source_rgba(1,1,1,al);c.fill();c.restore()
    pl_=[];nf=0;km=0
    for l in LG:
        if inn>0:line(l['p'],inn*.5,1.7)
        if fin>0:line(l['p'],fin*.5,1.7)
        if t<l['t0']:continue
        x=min(1,(t-l['t0'])/(l['t1']-l['t0']));nf+=1;km+=l['km']*x
        if t>=TF+.9:continue
        if x<1:
            e=x*x*(3-2*x)*60;n=min(59,int(e));h=l['p'][n]+(l['p'][n+1]-l['p'][n])*(e-n);line(np.vstack([l['p'][:n+1],h]),1,5)
            q,vi=proj(np.stack([h,l['p'][n],l['p'][n+1]]),cam);d=q[2]-q[1]
            if vi[0]:pl_.append((*q[0],math.atan2(d[1],d[0])))
        elif l['y']==y:line(l['p'],.85*(1-fin),3)
        else:line(l['p'],(.85-.5*ease((t-Y0[YS.index(l['y'])+1])/.5))*(1-fin),2.2)
    for q in pl_:plane(*q,1.5)
    s=(t-.1)/2.4
    if 0<s<1 and inn>0:
        B=[np.array(q,float) for q in((-120,1090),(330,1240),(700,940),(1220,640))];bz=lambda s:(1-s)**3*B[0]+3*(1-s)**2*s*B[1]+3*(1-s)*s*s*B[2]+s**3*B[3];pp=[bz(x) for x in np.linspace(max(0,s-.75),s,60)]
        for i in range(59):
            for lw,k,q in((11,.4,NAVY),(5,1,(255,255,255))):c.move_to(*pp[i]);c.line_to(*pp[i+1]);c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,k*(i/59)**1.3*inn);c.set_line_width(lw);c.stroke()
        dd=bz(s)-bz(s-.01);plane(*bz(s),math.atan2(dd[1],dd[0]),2.9,inn)
    sf.flush();lib.over(P(img),P(buf),W*H);w='manrope'
    if ui>0:
        lib.shade(P(img),W,H,P((GR*ui).astype(np.float32)));put(img,txt('МОИ ПУТЕШЕСТВИЯ',w,36,800,SKY,6),540,186,ui,'m');put(img,txt(str(y),'unbounded',104,800,WH),540,302,ui*(.25+.75*ease((t-Y0[yi])/.25)),'m')
        def bar(x,y,ww,h,q,al):r=img[y:y+h,x:x+max(0,int(ww))];r[:]=(r*(1-al*ui)+np.float32(q)*al*ui).astype(np.uint8)
        put(img,txt(f'ПЕРЕЛЁТ {nf} / {NT}',w,36,800,SKY,3),84,1214+DY,ui);num(img,sp(int(km)),914,1218+DY,58,AMB,ui);put(img,txt('км',w,48,800,AMB),996,1218+DY,ui,'r');bar(84,1256+DY,912,6,WH,.2);bar(84,1256+DY,912*km/KM,6,AMB,1)
        new=[(tt,c) for c,tt in FO.items() if t>=tt];n=len(new);put(img,txt(str(n),'unbounded',122,800,AMB),84,1424+DY,ui);put(img,txt(pl(n,'страна','страны','стран')+' с 2008 года',w,34,700,WH),84,1474+DY,ui)
        if new:
            tt,cu=new[-1];p=ease((t-tt)/.2)*ui*(1-ease((t-tt-2.6)/.4))
            if p>0:
                paste(img,FS_[cu],540,1371+DY,1,p);nm=NM[cu];ws=[nm]
                if font(w,56,800).getlength(nm)>384 and ' ' in nm:
                    q=nm.split();ws=min(([' '.join(q[:i]),' '.join(q[i:])] for i in range(1,len(q))),key=lambda v:max(map(len,v)))
                z_=56 if len(ws)==1 else 46
                while max(font(w,z_,800).getlength(x) for x in ws)>384:z_-=1
                for i,x in enumerate(ws):put(img,txt(x,w,z_,800,WH),612,1371+DY+z_*.35+(i-(len(ws)-1)/2)*z_*1.1,p)
                if cu!='ru':put(img,txt('+ новая страна',w,40,800,(255,122,26)),488,1474+DY,p)
        r=img[1682:1684,84:996];r[:]=(r*(1-.27*ui)+255*.27*ui).astype(np.uint8);k=len(got);put(img,txt(str(k),'unbounded',122,800,WH),84,1806,ui);put(img,txt(pl(k,'страна','страны','стран')+f' в {y} году',w,52,800,WH),488,1780,ui)
    new=[(tt,c) for c,tt in FO.items() if t>=tt];n=len(new);fa=ease((t-INTRO+.3)/.6)
    # флаги копятся и уменьшаются, когда перестают помещаться
    si=lambda k:0 if k<=14 else 1 if k<=30 else 2 if k<=48 else 3
    st=si(n);t0=new[{1:14,2:30,3:48}[st]][0] if st else -9;m=ease((t-t0)/.45)
    def cell(i,st):
        k,g=[(7,13),(10,10),(12,9),(14,8)][st];ww=(912-g*(k-1))/k;return 84+(i%k)*(ww+g)+ww/2,1508+DY+(1540-1508-DY)*fin+ww*.375+(i//k)*(ww*.75+g),ww
    for i,(tt,k) in enumerate(new):
        x,yy,ww=cell(i,st)
        if st and m<1:
            X,Y,WW=cell(i,st-1);x,yy,ww=X+(x-X)*m,Y+(yy-Y)*m,WW+(ww-WW)*m
        fw=int(round(ww));paste(img,FC(k,fw),x,yy,1,ease((t-tt)/.2)*fa)
    if inn>0:
        put(img,txt('МОИ ПУТЕШЕСТВИЯ',w,42,800,SKY,7),540,246,inn,'m');put(img,txt('2008 - 2026','unbounded',112,800,WH),540,390,inn,'m')
        put(img,txt(f'{NT} перелётов',w,84,800,WH),540,1440,inn,'m');put(img,txt(f'70 СТРАН   /   {sp(KM)} КМ',w,37,800,AMB,3),540,1520,inn,'m')
    if fin>0:
        put(img,txt('МОИ ПУТЕШЕСТВИЯ 2008 - 2026',w,42,800,SKY,4),540,180,fin,'m');put(img,txt('70','unbounded',150,800,AMB),84,1400,fin);put(img,txt('стран с 2008 года',w,38,700,WH),84,1462,fin)
        for yy,a_,b_ in((1375,str(NT),'перелётов'),(1452,sp(KM),'км')):B=txt(b_,w,38,700,WH);put(img,B,996,yy,fin,'r');put(img,txt(a_,'unbounded',56,800,WH),996-B[3]-14,yy,fin,'r')
    return img
_fc={}
def FC(k,w_):
    if (k,w_) not in _fc:_fc[k,w_]=rflag(k,w_,int(round(w_*.75)),max(4,int(w_*.075)))
    return _fc[k,w_]
FB_={k:rflag(k,119,89) for k in FO};FS_={k:rflag(k,104,78) for k in FO};FM={k:rflag(k,57,43,5) for k in FO}
if A_[0]=='s':
    from PIL import Image
    ts=[float(x) for x in A_[2:]] or list(np.linspace(.6,89.5,36));n=9;o=Image.new('RGB',(276*n,484*-(-len(ts)//n)))
    for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((270,480),Image.LANCZOS),(i%n*276,i//n*484))
    o.save(A_[1],quality=90);print(TF,KM,[(y,round(x,1)) for y,x in zip(YS,Y0)])
else:
    a,b,out=int(A_[1]),int(A_[2]),A_[3];p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','20','-preset','fast','-threads','1','-pix_fmt','yuv420p','tmp_'+out],stdin=subprocess.PIPE)
    for i in range(a,b):p.stdin.write(frame(i/30).tobytes())
    p.stdin.close();assert p.wait()==0;os.replace('tmp_'+out,out)
