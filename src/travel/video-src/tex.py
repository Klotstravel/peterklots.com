import json,numpy as np,cv2,cairocffi as cairo,gc
D='src/mpl_toolkits/basemap_data/'
rd=lambda f:cv2.cvtColor(cv2.imread(D+f),cv2.COLOR_BGR2RGB)
BM=rd('bmng.jpg');SR=rd('shadedrelief.jpg')
L=cv2.cvtColor(SR,cv2.COLOR_RGB2GRAY).astype(np.float32);lm=(SR[...,2].astype(np.int16)-SR[...,0]<26).astype(np.float32);LB=cv2.GaussianBlur(L*lm,(0,0),14)/(cv2.GaussianBlur(lm,(0,0),14)+1e-3);LB=np.where(lm>0,LB,L);REL=np.clip((L-LB)*2+128,0,255).astype(np.uint8)
BMB=cv2.medianBlur(BM,3)
d=json.load(open('/home/claude/v/node_modules/world-atlas/countries-10m.json'))
sx,sy=d['transform']['scale'];tx,ty=d['transform']['translate']
arcs=[np.cumsum(np.array(a,float),axis=0)*[sx,sy]+[tx,ty] for a in d['arcs']]
use={}
def ring(r):
    p=np.vstack([arcs[i] if i>=0 else arcs[~i][::-1] for i in r]);p[:,0]=np.unwrap(p[:,0],period=360);return p
rings=[]
for g in d['objects']['countries']['geometries']:
    for poly in (g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]):
        rings.append([ring(r) for r in poly])
        for r in poly:
            for i in r:
                k=i if i>=0 else ~i;use[k]=use.get(k,0)+1
inner=[arcs[k] for k,n in use.items() if n>1]
def vect(lo0,la1,ppd,w,h):
    s=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(s);c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    s2=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c2=cairo.Context(s2);c2.set_line_width(max(1.1,ppd/75))
    def go(cc,p,close):
        for off in (-360,0,360):
            x=(p[:,0]+off-lo0)*ppd;y=(la1-p[:,1])*ppd
            if x.max()<-5 or x.min()>w+5 or y.max()<-5 or y.min()>h+5:continue
            cc.move_to(x[0],y[0])
            for a,b in zip(x[1:],y[1:]):cc.line_to(a,b)
            if close:cc.close_path()
    for poly in rings:
        for r in poly:go(c,r,True)
        c.fill()
    for a in inner:go(c2,a,False);c2.stroke()
    f=lambda q:(q.flush(),np.frombuffer(q.get_data(),np.uint8).reshape(h,q.get_stride())[:,:w].copy())[1]
    return f(s),f(s2)
def up(src,lo0,la1,ppd,y0,y1,w):
    sp=src.shape[1]/360
    xs=((np.arange(w)+.5)/ppd+lo0+180)*sp-.5;ys=(90-(la1-(np.arange(y0,y1)+.5)/ppd))*sp-.5
    mx,my=np.meshgrid(xs.astype(np.float32),ys.astype(np.float32))
    return cv2.remap(src,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def build(lo0,la1,ppd,w,h):
    M,Bo=vect(lo0,la1,ppd,w,h);G=cv2.resize(M,(w//8,h//8),interpolation=cv2.INTER_AREA);G=cv2.GaussianBlur(G,(0,0),max(1.2,ppd*.35/8));
    out=np.empty((h,w,3),np.uint8)
    for y0 in range(0,h,600):
        y1=min(h,y0+600)
        bm=up(BMB,lo0,la1,ppd,y0,y1,w).astype(np.float32);rel=(up(REL,lo0,la1,ppd,y0,y1,w).astype(np.float32)-128)/128
        r,g,b=bm[...,0],bm[...,1],bm[...,2]
        t=ss(35,175,r)[...,None];sn=ss(150,215,b)[...,None]
        de=ss(26,62,g)[...,None];gr=np.float32([66,132,72])*(1-de)+np.float32([128,178,92])*de;land=gr*(1-t)+np.float32([230,206,154])*t
        land=land*(1-sn)+np.float32([250,252,253])*sn
        land*=(1+np.clip(rel*.55,-.42,.4))[...,None]
        m=M[y0:y1].astype(np.float32)/255
        lake=ss(8,24,b-np.maximum(r,g)+4)*(1-sn[...,0]);m=m*(1-lake)
        v=ss(18,95,.3*r+.45*g+.25*b)[...,None]
        sea=np.float32([22,88,164])*(1-v)+np.float32([74,160,212])*v
        yy=cv2.resize(G[y0//8:max(y0//8+1,-(-y1//8))],(w,y1-y0),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
        sea+=np.float32([52,52,26])*(yy*1.1)[...,None]
        a=m[...,None];o=sea*(1-a)+land*a
        
        out[y0:y1]=np.clip(o,0,255)
    return out
if __name__=='__main__':
    for n,(a,b,c_,d_,p) in dict(ice=(-28,-10,62,68,260),bal=(12,26,40,48.5,260),chi=(99,119,18,34.5,170),hk=(112.6,115.2,21.5,23.3,800)).items():
        np.save(f'p_{n}.npy',build(a,d_,p,int((b-a)*p),int((d_-c_)*p)));gc.collect()
    T=build(-180,90,60,21600,10800)
    for l in range(6):
        np.save(f't{l}.npy',T);T=cv2.resize(T,(T.shape[1]//2,T.shape[0]//2),interpolation=cv2.INTER_AREA)
