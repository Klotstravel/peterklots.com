import sys,json,math,os,subprocess,ctypes,datetime as dt
MODE=sys.argv[1];YEAR=sys.argv[2];ARGS=sys.argv[3:];sys.argv=['x','none']
import numpy as np,cv2,cairocffi as cairo
import vid as V
from vid import W,H,FPS,ease,proj,vec,put,txt,num,NAVY,WH,AMB,SKY,ORG,sp,font
lib=V.lib;F=V.F;P=lambda z:z.ctypes.data_as(ctypes.c_void_p);YEL=(255,204,24);LB=(148,214,250)
D=json.load(open('/home/claude/mk/d.json'));AP=D['a'];NM={c[0]:c[1] for c in D['c']};FIRST={c[0]:c[2] for c in D['c']}
NUM={c[0]:('xk' if c[0]=='xk' else c[3]) for c in D['c']};FLG=np.load('flags.npz');CITY=lambda a:AP[a][0].split(',')[0]
pl=lambda n,a,b,c:a if n%10==1 and n%100!=11 else b if 1<n%10<5 and not 10<n%100<15 else c
# ---- геометрия стран
def geo(fn):
    d=json.load(open('/home/claude/v/node_modules/world-atlas/'+fn));a,b=d['transform']['scale'];e,f=d['transform']['translate'];A=[np.cumsum(np.array(q,float),axis=0)*[a,b]+[e,f] for q in d['arcs']];o={}
    for g in d['objects']['countries']['geometries']:
        k='xk' if g['properties']['name']=='Kosovo' else g.get('id')
        if k not in NUM.values():continue
        for p in (g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]):
            R=[vec(np.vstack([A[i] if i>=0 else A[~i][::-1] for i in r])) for r in p];c=R[0].mean(0);c/=np.linalg.norm(c);o.setdefault(k,[]).append((c,math.acos(min(1,float((R[0]@c).min()))),R))
    for k in o:o[k].sort(key=lambda q:-q[1])
    return o
G=[geo('countries-50m.json'),geo('countries-10m.json')]
CEN={c:(G[1][NUM[c]][0][0],G[1][NUM[c]][0][1]) for c in NUM}
def ll(v):v=v/np.linalg.norm(v);return math.degrees(math.atan2(v[0],v[2])),math.degrees(math.asin(v[1]))
AV={a:vec(AP[a][2:4])[0] for a in AP}
MSK=(37.62,55.75);SPB=(30.2,59.93);HEL=(24.96,60.16);STO=(18.1,59.33);VFA=(25.84,-18.09);LJU=(14.5,46.05);BUD=(19.04,47.5);MIL=(9.19,45.46);MUC=(11.58,48.14);GOA=(8.93,44.41);TAS=(69.24,41.3);TLV=(34.78,32.08);DUS=(6.78,51.22);SOF=(23.32,42.7);BEG=(20.46,44.81);TIV=(18.72,42.4);VNO=(25.28,54.69);SAR=(18.41,43.86)
F1=[SPB,(29.2,60.0),(27,59.93),(25.1,59.98),HEL];F2=[HEL,(24.8,59.93),(23,59.66),(21.2,59.6),(19.7,59.72),(18.9,59.5),STO];F3=F2[::-1][:-2]+F1[::-1][1:]
FER=[(114.152,22.289),(114.09,22.272),(114.045,22.225),(113.95,22.175),(113.8,22.15),(113.66,22.165),(113.565,22.197)];CAN=(113.27,23.0);KWL=(110.3,25.3);ZJJ=(110.45,29.12);CDU=(104.07,30.66)
# после какого рейса (счёт с 0) -> цепочки: (вид, точки, страна по приезду)
GR_={'2011':{0:[[('rail',[MSK,(36.2,52.97),(36.23,50.0),(30.73,46.48)],'ua')]]},
'2015':{8:[[('car',[VNO,(24.11,56.95)],'lv'),('car',[(24.11,56.95),(24.75,59.44)],'ee'),('car',[(24.75,59.44),VNO],0)]]},
'2016':{16:[[('boat',F1,'fi'),('boat',F2,'se'),('boat',F3,0)]]},
'2017':{5:[[('car',[VFA,(25.91,-24.65)],'bw'),('car',[(25.91,-24.65),(28.28,-15.42)],'zm'),('car',[(28.28,-15.42),VFA],0)]]},
'2018':{-1:[[('rail',[MSK,(32.05,54.78),(27.56,53.9)],'by'),('rail',[(27.56,53.9),VNO],'lt')]],4:[[('none',[(12.453,41.903)],'va')]],24:[[('car',[TAS,(68.77,38.56)],'tj'),('car',[(68.77,38.56),TAS],0)]]},
'2019':{0:[[('car',[MUC,(16.37,48.21)],'at'),('car',[(16.37,48.21),MUC],0)]],23:[[('car',[GOA,(7.42,43.73)],'mc'),('car',[(7.42,43.73),GOA],0)]]},
'2021':{8:[[('car',[LJU,(11.9,46.45)],'it'),('car',[(11.9,46.45),(15.98,45.81)],'hr'),('car',[(15.98,45.81),LJU],0)]],10:[[('car',[BUD,(17.11,48.15)],'sk'),('car',[(17.11,48.15),BUD],0)]]},
'2022':{10:[[('car',[MIL,(7.45,46.95)],'ch'),('car',[(7.45,46.95),(9.52,47.14)],'li'),('car',[(9.52,47.14),MIL],0)]]},
'2023':{1:[[('car',[TLV,(35.93,31.95)],'jo'),('car',[(35.93,31.95),TLV],0)]],12:[[('car',[DUS,(6.13,49.61)],'lu'),('car',[(6.13,49.61),(4.9,52.37)],'nl'),('car',[(4.9,52.37),DUS],0)]]},
'2024':{13:[[('car',[(26.1,44.43),SOF],'bg'),('car',[SOF,(21.43,42.0)],'mk'),('car',[(21.43,42.0),SOF],0)]]},
'2025':{19:[[('car',[TIV,SAR],'ba'),('car',[SAR,TIV],0),('car',[TIV,(21.17,42.66)],'xk'),('car',[(21.17,42.66),TIV],0)]]},
'2026':{1:[[('car',[BEG,SAR],'ba'),('car',[SAR,BEG],0)]],11:[[('boat',FER,'mo'),('boat',FER[::-1],0)],[('rail',[(114.165,22.304),CAN],'cn'),('rail',[CAN,KWL],0),('rail',[KWL,ZJJ],0),('rail',[ZJJ,CDU],0)]]}}.get(YEAR,{})
GC={q[2] for v in GR_.values() for ch in v for q in ch if q[2]};RIDE=[]
def poly(pts):
    if len(pts)>2:
        Q=np.array(pts,float);Q=np.vstack([2*Q[0]-Q[1],Q,2*Q[-1]-Q[-2]]);o=[]
        for i in range(1,len(Q)-2):
            for u in np.linspace(0,1,16,endpoint=False):o.append(.5*(2*Q[i]+(Q[i+1]-Q[i-1])*u+(2*Q[i-1]-5*Q[i]+4*Q[i+1]-Q[i+2])*u*u+(3*Q[i]-Q[i-1]-3*Q[i+1]+Q[i+2])*u**3))
        pts=np.vstack([o,Q[-2]])
    v=vec(np.array(pts,float));o=[v[0]]
    for a_,b_ in zip(v[:-1],v[1:]):o+=[a_+(b_-a_)*x for x in np.linspace(0,1,24 if len(v)<4 else 3)[1:]]
    o=np.array(o);o/=np.linalg.norm(o,axis=1)[:,None];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))];return o,d/max(d[-1],1e-9)
# ---- события года
FY=[(i,*f) for i,f in enumerate(D['f']) if f[0][:4]==YEAR];day=lambda s:dt.date.fromisoformat(s)
land={};start=[];side={}
L=[(c[0],c[2]) for c in D['yy'][YEAR] ];cc=lambda a:AP[a][1]
for c,a in L:
    if c in GC:continue
    if c=='ru' and -1 in GR_:start.append(c);continue
    tch=[k for k,f in enumerate(FY) if cc(f[3])==c]
    if a[:4]<YEAR or len(a)==4:
        if FY and cc(FY[0][2])==c:start.append(c)
        elif tch:land.setdefault(tch[0],[]).append(c)
        else:start.append(c)
        continue
    if len(a)==10:
        n=[k for k in tch if abs((day(FY[k][1])-day(a)).days)<=1]
        if n:land.setdefault(n[0],[]).append(c);continue
        k=max([k for k,f in enumerate(FY) if f[1]<=a],default=-1);side.setdefault(k,[]).append((a,c));continue
    n=[k for k in tch if FY[k][1][:7]==a[:7]]
    if n:land.setdefault(n[0],[]).append(c);continue
    m=day(a+'-15');cand=[k for k,f in enumerate(FY) if -35<=(day(f[1])-m).days<=16] or [max([k for k,f in enumerate(FY) if day(f[1])<=m],default=-1)]
    k=max(cand,key=lambda k:float(AV[FY[k][3]]@CEN[c][0]) if k>=0 else -1);side.setdefault(k,[]).append((a,c))
INTRO=3.2;FIN=4.0
def build(f):
    t=INTRO+.1;EV=[];LEG=[];ADD=[];KEY=[];RIDE.clear()
    for c in start:ADD.append((t,c));t+=.55*f
    base=0
    def sides(k,t):
        assert k not in side,(k,side)
        for ch in GR_.get(k,[]):
            pp=vec(np.vstack([np.array(q[1],float) for q in ch]));v=pp.max(0)+pp.min(0);v/=np.linalg.norm(v);r=math.acos(min(1,float((pp@v).min())));m=ch[0][0]
            R=1900 if m=='none' else min(24000 if ch[0][1] is FER else 6500,(330 if len(ch)<4 else 380)/math.sin(max(r,1e-3)));lo,la=ll(v);t+=.75*max(.7,f);KEY.append((t,lo,la,R));t0=t
            for m,pts,c in ch:
                if m=='none':ADD.append((t,c));t+=.8;continue
                du=1.2 if c else .85;o,d=poly(pts);RIDE.append(dict(k=m,t0=t,t1=t+du,p=o,d=d,ch=t0,back=not c and m=='boat'))
                if c:ADD.append((t+du-.12,c))
                t+=du+(.3 if c else .08)
            for q in RIDE:
                if q['ch']==t0:q['end']=t
            t+=.25;KEY.append((t-.1,lo,la,R))
        return t
    t=sides(-1,t)
    for k,(i,d,a,b,km) in enumerate(FY):
        A,B=AV[a],AV[b];om=math.acos(min(1,float(A@B)));u=np.linspace(0,1,101)[:,None];p=(np.sin((1-u)*om)*A+np.sin(u*om)*B)/math.sin(om)*(1+min(.07,.13*om)*np.sin(np.pi*u))
        du=min(1.9,.85+om*.9)*f;l=dict(t0=t,t1=t+du,a=a,b=b,p=p,om=om,km=km,base=base,n=k+1);base+=km;LEG.append(l)
        R=max(620,min(2500,500/(2*math.sin(om/2))))
        for q,tt in((.32,t+.04),(.68,t+du-.04)):lo,la=ll(p[int(q*100)]);KEY.append((tt,lo,la*.94 if R<900 else la,R))
        t+=du
        for c in land.get(k,[]):ADD.append((t-.18*f,c));t+=.6*max(.75,f)
        t+=.1*f;t=sides(k,t)
    return t+.35,LEG,ADD,KEY,base
f=1.
while True:
    TF,LEG,ADD,KEY,KM=build(f)
    if TF+FIN<=60 or f<.35:break
    f*=.97
TOTAL=TF+FIN;ORDER=[c for _,c in ADD];NF=len(LEG)
assert sorted(ORDER)==sorted(c for c,_ in L),(ORDER,L)
NEW=[(t,c) for t,c in ADD if FIRST[c][:4]==YEAR];BEFORE=[c for c in NM if FIRST[c][:4]<YEAR]
CY=765;K=[(0,2,24,398,890),(INTRO-1.0,24,27,412,890)]+[(*k,CY) for k in KEY]
lo,la=ll(sum(AV[l['a']]+AV[l['b']] for l in LEG));la=max(-20,min(35,la))
K+=[(TF+1.3,lo-6,la,430,690),(TOTAL,lo+10,la,430,690)];K[0]=(0,lo-24,la*.8,398,890);K[1]=(INTRO-1.0,lo-4,la*.9,412,890)
K.sort();K=[k for i,k in enumerate(K) if i==0 or k[0]>K[i-1][0]+.02]
lon=np.degrees(np.unwrap(np.radians([k[1] for k in K])))
V.K=K;V.KT=np.array([k[0] for k in K]);V.KV=np.array([[lon[i],k[2],math.log(k[3]),k[4]] for i,k in enumerate(K)])
GR=np.maximum(np.interp(V.yr,[0,230,350,480],[.93,.82,.6,0]),np.interp(V.yr,[900,1030,1120,1250,1920],[0,.7,.9,.985,1])).astype(np.float32)
def rflag(c,w,h,r=9):
    im=cv2.resize(FLG[c],(w,h),interpolation=cv2.INTER_AREA);m=np.zeros((h*4,w*4),np.uint8);r*=4;cv2.rectangle(m,(r,0),(w*4-r,h*4),255,-1);cv2.rectangle(m,(0,r),(w*4,h*4-r),255,-1)
    for x in(r,w*4-r-1):
        for y in(r,h*4-r-1):cv2.circle(m,(x,y),r,255,-1)
    return np.dstack([im,cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)])
FB={c:rflag(c,119,89) for c in NM if c in ORDER};FS={c:rflag(c,104,78) for c in FB}
def paste(img,s,cx,cy,z=1,al=1):
    if z!=1:s=cv2.resize(s,None,fx=z,fy=z,interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_LINEAR)
    put(img,(s,s.shape[1]/2,s.shape[0]/2,0),cx,cy,al)
def paint(img,cam,cols):
    """cols: [(страна, цвет, сила)]"""
    R=cam[2];g=G[R>1800];lo,la=math.radians(cam[0]),math.radians(cam[1]);fw=np.array([math.cos(la)*math.sin(lo),math.sin(la),math.cos(la)*math.cos(lo)]);reach=math.asin(min(1,1150/R)) if R>1150 else 1.58
    ed=np.zeros((H,W),np.uint8);grp={}
    for c,q,s in cols:grp.setdefault((q,round(s,2)),[]).append(c)
    for (q,s),cs in grp.items():
        m=np.zeros((H,W),np.uint8);dots=[]
        for c in cs:
            big=0
            for cen,rad,rs in g[NUM[c]]:
                if math.acos(max(-1,min(1,float(cen@fw))))>rad+reach:continue
                if rad*R<1.2:continue
                L_=[]
                for r in rs:
                    z=r@fw
                    if z.max()<=0:continue
                    r2=r
                    if z.min()<0:
                        r2=r.copy();b=z<0;r2[b]-=np.outer(z[b],fw);r2[b]/=np.maximum(1e-9,np.linalg.norm(r2[b],axis=1))[:,None]
                    p=proj(r2,cam)[0];k=np.r_[True,np.abs(np.diff(np.round(p/1.4),axis=0)).sum(1)>0];L_.append(np.round(np.clip(p[k],-6000,8000)*16).astype(np.int32))
                if not L_:continue
                cv2.fillPoly(m,L_,255,cv2.LINE_AA,4);cv2.polylines(ed,L_,True,255,2 if R<900 else 3,cv2.LINE_AA,4)
            cen,rad,_=g[NUM[c]][0]
            if rad*R<9 and cen@fw>0:p=proj(cen,cam)[0][0];dots.append(p);cv2.circle(ed,(int(p[0]*16),int(p[1]*16)),int((9 if R>700 else 5)*16),255,2,cv2.LINE_AA,4)
        for p in dots:cv2.circle(m,(int(p[0]*16),int(p[1]*16)),int((9 if R>700 else 5)*16),255,-1,cv2.LINE_AA,4)
        lib.tint(P(img),P(m),W*H,F(q[0]),F(q[1]),F(q[2]),F(.86*s))
    lib.tint(P(img),P(ed),W*H,F(255),F(255),F(255),F(.85))
def frame(t):
    cam=V.camera(t);R=cam[2];img=V.BG.copy();lv=min(4.99,max(0,math.log2(60/(R*math.pi/180))+.15));a=int(lv)
    lib.globe(P(img),W,H,ctypes.byref(V.TEX[a]),ctypes.byref(V.TEX[a+1]),F(lv-a),V.PT,4 if R>1500 else 0,F(math.radians(cam[0])),F(math.radians(cam[1])),F(R),F(540),F(cam[3]))
    got={c:tt for tt,c in ADD if t>=tt};cols=[]
    for c in got:cols.append((c,YEL,ease((t-got[c])/.35)))
    paint(img,cam,cols);V.borders(img,cam)
    fin=ease((t-TF-.1)/.9);inn=1-ease((t-INTRO+.75)/.7);ui=ease((t-INTRO+.3)/.6)*(1-ease((t-TF+.05)/.45))
    buf=np.zeros((H,W,4),np.uint8);sf=cairo.ImageSurface.create_for_data(memoryview(buf).cast('B'),cairo.FORMAT_ARGB32,W,H);c=cairo.Context(sf);c.set_line_cap(1);c.set_line_join(1)
    def line(v,al,w,dash=False):
        p,vis=proj(v,cam);pen=False
        for q,o in zip(p,vis):
            if not o or abs(q[0])>9000 or abs(q[1])>9000:pen=False;continue
            c.line_to(*q) if pen else c.move_to(*q);pen=True
        if dash:c.set_dash([2,14]);c.set_source_rgba(.03,.13,.3,.85*al);c.set_line_width(5);c.stroke();c.set_dash([]);return
        for lw,k,q in((w+(6 if w>3 else 3),.6,NAVY),(w,1,(255,255,255))):c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,al*k);c.set_line_width(lw);c.stroke_preserve()
        c.new_path()
    act=None;pln=None;ends=[]
    for i,l in enumerate(LEG):
        if t<INTRO and inn>0:line(l['p'],inn*.9,2.6)
        if t<l['t0']-.2:continue
        act=l;u=(t-l['t0'])/(l['t1']-l['t0']);far=(1 if t<l['t1']+.3 else max(0,1-max(0,R-1700)/900))
        if u<0:ends=[l['a'],l['b']];line(l['p'],ease((t-l['t0']+.2)/.2)*far,4,True);continue
        x=min(1,u);x=(x*x*(3-2*x)*.6+x*.4)*100
        if u<1:
            n=min(99,int(x));h=l['p'][n]+(l['p'][n+1]-l['p'][n])*(x-n);line(l['p'][n:],1,4,True);line(np.vstack([l['p'][:n+1],h]),1,6);q=proj(np.stack([h,l['p'][n],l['p'][n+1]]),cam)[0];pln=(q[0],q[2]-q[1]);ends=[l['a'],l['b']]
        else:
            last=i==NF-1 or t<LEG[i+1]['t0'];al=max(.95 if last else .6,0)*far;al=max(al,fin*.85)
            if al>0:line(l['p'],al,(5 if last else 3.4) if fin<=0 else 2.6)
            if last and t<l['t1']+.4:ends=[l['b']]
    for e in ends:
        q,v=proj(AV[e],cam)
        if v[0]:
            for r_,k in((13,NAVY),(9.5,WH),(5.5,ORG)):c.set_source_rgb(*(z/255 for z in k));c.arc(*q[0],r_,0,7);c.fill()
    def plane(x,y,ang,s,al=1):
        g=cairo.RadialGradient(x,y,0,x,y,36*s)
        for o_,k in((0,.5),(.5,.18),(1,0)):g.add_color_stop_rgba(o_,.02,.12,.3,k*al)
        c.set_source(g);c.arc(x,y,36*s,0,7);c.fill();c.save();c.translate(x,y);c.rotate(ang);c.scale(s,s);c.move_to(*V.PL[0]);[c.line_to(*q) for q in V.PL[1:]];c.close_path();c.set_source_rgba(.03,.13,.3,.7*al);c.set_line_width(4);c.stroke_preserve();c.set_source_rgba(1,1,1,al);c.fill();c.restore()
    def rr(x,y,w,h,r):c.new_sub_path();c.arc(x+w-r,y+r,r,-1.5708,0);c.arc(x+w-r,y+h-r,r,0,1.5708);c.arc(x+r,y+h-r,r,1.5708,3.1416);c.arc(x+r,y+r,r,3.1416,4.7124);c.close_path()
    def car(x,y,ang,s,al,kind='car'):
        def col(q,a):c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,a)
        c.save();c.translate(x,y);g=cairo.RadialGradient(0,0,0,0,0,66)
        for o_,k in((0,.6),(.55,.25),(1,0)):g.add_color_stop_rgba(o_,.02,.12,.3,k*al)
        c.set_source(g);c.arc(0,0,66,0,7);c.fill();c.rotate(ang)
        if kind=='rail':
            c.scale(1.3,1.3);col((3,12,36),.5*al);rr(-36,-13,72,26,12);c.fill();col(WH,al);rr(-33,-10,66,20,9);c.fill();col((40,120,190),al)
            for wx in(-25,-11,3):rr(wx,-6,10,12,2.5);c.fill()
            rr(18,-6,9,12,4);c.fill();c.restore();return
        if kind=='boat':
            c.scale(.95,.95);RED=(226,28,38)
            for j in range(9):
                for sy in(-1,1):col(WH,.5*(1-j/9)*al);c.arc(-36-j*7,sy*(11+j*1.6),4.2-j*.25,0,7);c.fill()
            def hull(y0,g):c.new_sub_path();c.move_to(-34,y0-6-g);c.line_to(20,y0-6-g);c.curve_to(32,y0-5-g,38,y0-1,44,y0);c.curve_to(38,y0+1,32,y0+5+g,20,y0+6+g);c.line_to(-34,y0+6+g);c.close_path()
            for g_,q in((5,NAVY),(2.4,(255,255,255)),(0,RED)):
                col(q,(.55 if g_>3 else 1)*al)
                for y0 in(-12,12):hull(y0,g_);c.fill()
                rr(-30-g_,-13-g_,48+2*g_,26+2*g_,6);c.fill()
            col((120,10,20),al);rr(5,-10,9,20,3.5);c.fill();col((255,84,84),al);rr(-25,-9,26,18,4);c.fill();col((120,10,20),al)
            for wx in(-21,-13,-5):rr(wx,-6,4,12,1.5);c.fill()
            c.restore();return
        c.scale(s,s);col((16,20,34),al)
        for wx in(-20,10):
            for wy in(-21,13):rr(wx,wy,13,8,3);c.fill()
        rr(-28,-17,57,34,11);col(WH,al);c.set_line_width(5);c.stroke_preserve();col((226,28,38),al);c.fill();col((16,24,48),al);rr(4,-12,11,24,4);c.fill();rr(-19,-11,7,22,3);c.fill();col((255,96,96),al);rr(-10,-11,12,22,4);c.fill();c.restore()
    if pln:plane(*pln[0],math.atan2(pln[1][1],pln[1][0]),1.8)
    for q in RIDE:
        if t<q['t0']-.25 or q['k']=='car' or q['back']:continue
        x=min(1,max(0,(t-q['t0'])/(q['t1']-q['t0'])));x=x*x*(3-2*x);n=max(1,int(np.searchsorted(q['d'],x)));al=max((1 if t<q['end']+.3 else .6*max(0,1-max(0,R-1700)/900)),fin*.85)*(1-.0)
        h=np.array([np.interp(x,q['d'],q['p'][:,j]) for j in range(3)])
        if x>0 and al>0:line(np.vstack([q['p'][:n],h]),al,5 if t<q['end']+.3 else 3)
    for i,q in enumerate(RIDE):
        nx=RIDE[i+1]['t0'] if i+1<len(RIDE) and RIDE[i+1]['ch']==q['ch'] else None;first=i==0 or RIDE[i-1]['ch']!=q['ch']
        if t<q['t0']-(.25 if first else 0) or (nx and t>=nx):continue
        al=(ease((t-q['t0']+.25)/.25) if first else 1)*(1 if nx else 1-ease((t-q['t1']-.12)/.3))
        if al<=0:continue
        x=min(1,max(0,(t-q['t0'])/(q['t1']-q['t0'])));x=x*x*(3-2*x);at=lambda x:np.array([np.interp(min(1,max(0,x)),q['d'],q['p'][:,j]) for j in range(3)])
        z=proj(np.stack([at(x),at(x-.02),at(x+.02)]),cam)[0];d_=z[2]-z[1];car(*z[0],math.atan2(d_[1],d_[0]),1.45,al,q['k'])
    s=(t-.1)/2.4
    if 0<s<1.15 and inn>0:
        B=[np.array(q,float) for q in((-120,1090),(330,1240),(700,940),(1220,640))];bz=lambda s:(1-s)**3*B[0]+3*(1-s)**2*s*B[1]+3*(1-s)*s*s*B[2]+s**3*B[3];e=min(1,s);pp=[bz(x) for x in np.linspace(max(0,e-.75),e,60)]
        for i in range(59):
            for lw,k,q in((11,.4,NAVY),(5,1,(255,255,255))):c.move_to(*pp[i]);c.line_to(*pp[i+1]);c.set_source_rgba(q[0]/255,q[1]/255,q[2]/255,k*(i/59)**1.3*inn);c.set_line_width(lw);c.stroke()
        dd=bz(e)-bz(e-.01)
        if s<1:plane(*bz(e),math.atan2(dd[1],dd[0]),2.9,inn)
    sf.flush();lib.over(P(img),P(buf),W*H)
    w='manrope'
    if ui>0:
        lib.shade(P(img),W,H,P((GR*ui).astype(np.float32)));put(img,txt('МОИ ПУТЕШЕСТВИЯ',w,36,800,SKY,6),540,186,ui,'m');put(img,txt(YEAR,'unbounded',104,800,WH),540,302,ui,'m')
        l=act or LEG[0];nl,nr=CITY(l['a']),CITY(l['b']);A,Bb=txt(nl,w,54,800,WH,0,385),txt(nr,w,54,800,WH,0,385);put(img,A,84,1122,ui);put(img,Bb,996,1122,ui,'r');m=(84+A[3]+996-Bb[3])/2
        def bar(x,y,ww,h,q,al):r=img[y:y+h,x:x+max(0,int(ww))];r[:]=(r*(1-al*ui)+np.float32(q)*al*ui).astype(np.uint8)
        buf[:]=0;c.set_source_rgba(1,206/255,92/255,ui);c.set_line_width(5);c.move_to(m-42,1105);c.line_to(m+42,1105);c.move_to(m+25,1089);c.line_to(m+42,1105);c.line_to(m+25,1121);c.stroke()
        km=0
        if act:u=min(1,max(0,(t-l['t0'])/(l['t1']-l['t0'])));km=int(l['base']+l['km']*(u*u*(3-2*u)*.6+u*.4))
        bar(84,1150,912,2,WH,.25);put(img,txt(f'РЕЙС {l["n"]} / {NF}',w,36,800,SKY,3),84,1214,ui);num(img,sp(km),914,1218,58,AMB,ui);put(img,txt('км',w,48,800,AMB),996,1218,ui,'r');bar(84,1256,912,6,WH,.2);bar(84,1256,912*km/KM,6,AMB,1)
    al=max(ui,fin)
    if al>0:
        n=len(got);cur=ADD[n-1] if n else None
        if ui>0:
            put(img,txt(str(n),'unbounded',122,800,WH),84,1424,ui);put(img,txt(f'{pl(n,"страна","страны","стран")} в {YEAR} году',w,34,700,WH),84,1474,ui)
            if cur:
                d=t-cur[0];p=ease(d/.3)*(1-ease((d-2.6)/.4));up=ease(d/.3);z=1+.35*(1-up);paste(img,FS[cur[1]],522,1371,1,ui*p);nm=NM[cur[1]];ws=[nm]
                if font(w,56,800).getlength(nm)> 400 and ' ' in nm:
                    q=nm.split();ws=min(([' '.join(q[:i]),' '.join(q[i:])] for i in range(1,len(q))),key=lambda v:max(map(len,v)))
                z_=56 if len(ws)==1 else 46
                while max(font(w,z_,800).getlength(x) for x in ws)> 400:z_-=1
                for i,x in enumerate(ws):put(img,txt(x,w,z_,800,WH),596,1371+z_*.35+(i-(len(ws)-1)/2)*z_*1.1,ui*p)
                if FIRST[cur[1]][:4]==YEAR and cur[1] not in start:put(img,txt('+ новая страна',w,40,800,(255,122,26)),470,1474,ui*p)
            sf.flush();lib.over(P(img),P(buf),W*H)
        for i,(tt,k) in enumerate(ADD[:n]):
            x,y=84+(i%7)*132.2+59.5,1510+44.5+(i//7)*102;p=ease((t-tt)/.3);z=1
            paste(img,FB[k],x,y,z,al*p)
        tot=len(BEFORE)+sum(t>=q for q,_ in NEW);dl=min([t-q for q,_ in NEW if t>=q],default=9);fl=max(0,1-dl/.8);r=img[1748:1750,84:996];r[:]=(r*(1-.27*al)+255*.27*al).astype(np.uint8)
        put(img,txt('Всего стран с 2008 года',w,36,700,SKY),84,1812,al);q=tuple(int(a+(b-a)*round(fl,1)) for a,b in zip(WH,YEL));put(img,txt(str(tot),'unbounded',54+int(14*round(fl,1)),800,q),996,1818,al,'r')
    if inn>0:
        put(img,txt('МОИ ПУТЕШЕСТВИЯ',w,42,800,SKY,7),540,246,inn,'m');put(img,txt(YEAR,'unbounded',140,800,WH),540,404,inn,'m')
        put(img,txt(f'{NF} {pl(NF,"перелёт","перелёта","перелётов")}',w,84,800,WH),540,1440,inn,'m');put(img,txt(f'{len(L)} {pl(len(L),"СТРАНА","СТРАНЫ","СТРАН")}   /   {sp(KM)} КМ',w,37,800,AMB,3),540,1520,inn,'m')
    if fin>0:
        put(img,txt(f'МОИ ПУТЕШЕСТВИЯ {YEAR}',w,42,800,SKY,6),540,180,fin,'m');n=len(L)
        put(img,txt(str(n),'unbounded',150,800,AMB),84,1360,fin);put(img,txt(f'{pl(n,"страна","страны","стран")} в {YEAR} году',w,38,700,WH),84,1420,fin)
        for y,a_,b_ in((1335,str(NF),pl(NF,"перелёт","перелёта","перелётов")),(1412,sp(KM),'км')):
            B=txt(b_,w,38,700,WH);put(img,B,996,y,fin,'r');put(img,txt(a_,'unbounded',56,800,WH),996-B[3]-14,y,fin,'r')
    return img
if MODE=='s':
    from PIL import Image
    n=7;ts=[float(x) for x in ARGS[1:]] or list(np.arange(.5,TOTAL,TOTAL/28));o=Image.new('RGB',(366*n,644*-(-len(ts)//n)))
    for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((360,640),Image.LANCZOS),(i%n*366,i//n*644))
    o.save(ARGS[0],quality=90);print(YEAR,'длина',round(TOTAL,1),'f',round(f,2),'рейсов',NF,'км',KM);print([(round(t,1),c) for t,c in ADD])
elif MODE=='i':print(YEAR,round(TOTAL,1),round(f,2),NF,KM,len(L),len(BEFORE),[(c,FY[k][2]+FY[k][3] if k>=0 else '-') for k,v in side.items() for _,c in v],'старт',start,'прилёт',{FY[k][3]:v for k,v in land.items()})
elif MODE in('g','o','lib'):pass
elif MODE=='n':print(int(TOTAL*FPS))
else:
    a,b,out=int(ARGS[0]),int(ARGS[1]),ARGS[2]
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','20','-preset','fast','-threads','1','-pix_fmt','yuv420p','tmp_'+out],stdin=subprocess.PIPE)
    for i in range(a,b):p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close();assert p.wait()==0;os.replace('tmp_'+out,out)
if MODE=='g':
    from PIL import Image
    ts=[]
    for q in RIDE:ts+=[q['t0']+.6]
    for tt,k in ADD:
        if k=='va':ts+=[tt+.5]
    o=Image.new('RGB',(306*len(ts),540))
    for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((300,533),Image.LANCZOS),(i*306,0))
    o.save(ARGS[0])
if MODE=='o':json.dump(dict(leg=[[l['t0'],l['t1'],l['a'],l['b'],l['km']] for l in LEG],add=ADD),open(ARGS[0],'w'))
