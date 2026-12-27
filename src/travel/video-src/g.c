#include <math.h>
#include <stdint.h>
#include <stddef.h>
#define PI 3.14159265f
typedef struct{const uint8_t*t;int w,h;float lo0,la1,ppd;} Tx;
static inline void smp(const Tx*T,float u,float v,int wrap,float*o){
  int x=(int)floorf(u),y=(int)floorf(v);float fx=u-x,fy=v-y;
  if(y<0){y=0;fy=0;} if(y>T->h-2){y=T->h-2;fy=1;}
  int x1;if(wrap){x=((x%T->w)+T->w)%T->w;x1=(x+1)%T->w;}else{if(x<0)x=0;if(x>T->w-2)x=T->w-2;x1=x+1;}
  const uint8_t*a=T->t+((size_t)y*T->w+x)*3,*b=T->t+((size_t)y*T->w+x1)*3,*c=a+(size_t)T->w*3,*d=b+(size_t)T->w*3;
  for(int q=0;q<3;q++)o[q]=(a[q]*(1-fx)+b[q]*fx)*(1-fy)+(c[q]*(1-fx)+d[q]*fx)*fy;
}
void globe(uint8_t*img,int W,int H,const Tx*A,const Tx*B,float mix,const Tx*P,int np,float lon0,float lat0,float R,float cx,float cy){
  float s0=sinf(lat0),c0=cosf(lat0);float gw=26+R*.055f;if(gw>75)gw=75;
  #pragma omp parallel for schedule(dynamic,16)
  for(int j=0;j<H;j++){uint8_t*o=img+(size_t)j*W*3;
    for(int i=0;i<W;i++,o+=3){
      float x=(i+.5f-cx)/R,y=(cy-j-.5f)/R,r2=x*x+y*y,r=sqrtf(r2);
      float edge=(1-r)*R+.5f;if(edge>1)edge=1;
      if(r>=1||edge<1){float d=(r-1)*R;if(d<0)d=0;if(d<gw*5){float k=(.62f+.38f*(-.55f*x+.8f*y)/r);float a=k*(.75f*expf(-d/(gw*.22f))+.38f*expf(-d/gw));
        o[0]=fminf(255,o[0]+110*a);o[1]=fminf(255,o[1]+190*a);o[2]=fminf(255,o[2]+255*a);}}
      if(edge<=0)continue;
      float z=sqrtf(fmaxf(0,1-r2));
      float lat=asinf(fmaxf(-1,fminf(1,y*c0+z*s0))),lon=lon0+atan2f(x,z*c0-y*s0);
      float lo=lon*180/PI,la=lat*180/PI;if(lo>180)lo-=360;if(lo<-180)lo+=360;
      float c[3],e[3];
      smp(A,(lo+180)*A->ppd-.5f,(90-la)*A->ppd-.5f,1,c);
      if(mix>0){smp(B,(lo+180)*B->ppd-.5f,(90-la)*B->ppd-.5f,1,e);for(int q=0;q<3;q++)c[q]+=(e[q]-c[q])*mix;}
      for(int k=0;k<np;k++){float u=(lo-P[k].lo0)*P[k].ppd,v=(P[k].la1-la)*P[k].ppd;
        float m=fminf(fminf(u,P[k].w-u),fminf(v,P[k].h-v));if(m>2){smp(P+k,u-.5f,v-.5f,0,e);float w=fminf(1,m/120);for(int q=0;q<3;q++)c[q]+=(e[q]-c[q])*w;}}
      float sh=.86f+.2f*fmaxf(0,-.42f*x+.5f*y+.76f*z);
      float rim=powf(1-z,2.6f);
      for(int q=0;q<3;q++)c[q]*=sh*(1-.35f*rim);
      float hl=.55f+.45f*(-.55f*x+.8f*y);
      c[0]+=(170-c[0])*rim*.6f*hl;c[1]+=(220-c[1])*rim*.65f*hl;c[2]+=(255-c[2])*rim*.75f*hl;
      for(int q=0;q<3;q++)o[q]=(uint8_t)(o[q]*(1-edge)+fmaxf(0,fminf(255,c[q]))*edge);
    }}
}
void shade(uint8_t*img,int W,int H,const float*col){ /* col: per row alpha toward deep navy */
  #pragma omp parallel for
  for(int j=0;j<H;j++){float a=col[j];if(a<=0)continue;uint8_t*o=img+(size_t)j*W*3;for(int i=0;i<W;i++,o+=3){o[0]=o[0]*(1-a)+9*a;o[1]=o[1]*(1-a)+46*a;o[2]=o[2]*(1-a)+98*a;}}
}
void over(uint8_t*img,const uint8_t*b,int n){
  #pragma omp parallel for
  for(int i=0;i<n;i++){const uint8_t*s=b+4*(size_t)i;if(!s[3])continue;uint8_t*o=img+3*(size_t)i;int k=255-s[3];
    for(int q=0;q<3;q++){int v=s[2-q]+(o[q]*k+127)/255;o[q]=v>255?255:v;}}
}
void tint(uint8_t*img,const uint8_t*m,int n,float r,float g,float b,float a){
  #pragma omp parallel for
  for(int i=0;i<n;i++){if(!m[i])continue;float k=a*m[i]/255.f;uint8_t*o=img+3*(size_t)i;float l=(.3f*o[0]+.55f*o[1]+.15f*o[2])/140.f;l=.82f+.18f*(l>1.6f?1.6f:l);
    float c[3]={r*l,g*l,b*l};for(int q=0;q<3;q++){float v=o[q]+(c[q]-o[q])*k;o[q]=v>255?255:v;}}
}
