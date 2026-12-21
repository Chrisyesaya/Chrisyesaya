// 3D satin ribbon weaving through the z=0 plane. Writes front/back RGBA layers.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float x,y,z;}V;
static V v(float a,float b,float c){V r={a,b,c};return r;}
static V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static V cr(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static float dt(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V nm(V a){float l=sqrtf(dt(a,a))+1e-9;return v(a.x/l,a.y/l,a.z/l);}
static float TM=0,SB=.44f,W,H,CY,AY,AZ,HW,TW,PH,LOOPS;
static V P(float s,float t){ // s 0..1 along, t -1..1 across
  float a=s*6.2831853f*LOOPS+PH;
  float cx=-.12f*W+1.24f*W*s+.035f*W*sinf(2*a);
  float cy=CY+AY*sinf(a)+AY*.25f*sinf(2.3f*a+.7f)+AY*.085f*sinf(1.7f*a-TM);
  float cz=AZ*cosf(a*1.0f+.35f);
  float tw=TW*sinf(a*.9f+.4f)+.5f*sinf(a*2.1f)+.17f*sinf(1.4f*a-TM+1.f);
  float w=HW*(1+.22f*sinf(1.7f*a+1.f));
  // soft pleats running along the ribbon
  float pl=.075f*HW*(sinf(t*7.f+3.f*sinf(a*.8f)+.55f*sinf(2*a-TM))+.5f*sinf(t*13.f-2.f*a))*(1-.3f*t*t);
  float ct=cosf(tw),st=sinf(tw);
  return v(cx+w*t*.28f*sinf(a*.7f)+0*pl, cy+w*t*ct-pl*st, cz+w*t*st+pl*ct);
}
int main(int c,char**g){
  int w=atoi(g[1]),h=atoi(g[2]);int light=atoi(g[3]);const char*o=g[4];
  W=w;H=h;CY=atof(g[5])*h;AY=atof(g[6])*h;AZ=atof(g[7])*h;HW=atof(g[8])*h;TW=atof(g[9]);PH=atof(g[10]);LOOPS=atof(g[11]);float la=c>12?atof(g[12]):0;if(c>13)SB=atof(g[13]);if(c>14)TM=atof(g[14]);
  int S=3;int ww=w*S,hh=h*S;
  float*zb[2];float*cb[2];
  for(int k=0;k<2;k++){zb[k]=malloc(4L*ww*hh);cb[k]=calloc(4L*ww*hh,4);for(long i=0;i<(long)ww*hh;i++)zb[k][i]=-1e9;}
  int NS=5200,NT=900;
  V*p=malloc(sizeof(V)*(NS+1)*(NT+1)),*n=malloc(sizeof(V)*(NS+1)*(NT+1));
  for(int i=0;i<=NS;i++)for(int j=0;j<=NT;j++){float s=(float)i/NS,t=2.f*j/NT-1;p[i*(NT+1)+j]=P(s,t);
    V a=sub(P(s+1e-3f,t),P(s-1e-3f,t)),b=sub(P(s,t+4e-3f),P(s,t-4e-3f));n[i*(NT+1)+j]=nm(cr(a,b));}
  V L1=nm(v(-.45f*cosf(la)+.75f*sinf(la),-.75f*cosf(la)-.45f*sinf(la),.62f)),L2=nm(v(.8f,.35f,.5f)),E=v(0,0,1);V H1=nm(v(L1.x,L1.y,L1.z+1)),H2=nm(v(L2.x,L2.y,L2.z+1));
  for(int i=0;i<NS;i++)for(int j=0;j<NT;j++){
    int id[4]={i*(NT+1)+j,(i+1)*(NT+1)+j,(i+1)*(NT+1)+j+1,i*(NT+1)+j+1};
    V N=n[id[0]];int back=N.z<0;if(back)N=v(-N.x,-N.y,-N.z);
    float t=2.f*j/NT-1;
    float d=fmaxf(0,dt(N,L1)),d2=fmaxf(0,dt(N,L2));
    float sp=powf(fmaxf(0,dt(N,H1)),26),sp2=powf(fmaxf(0,dt(N,H2)),14);
    float rim=powf(1-N.z,3);
    float base[3],hi[3],lo[3];
    if(!back){float B[3]={.05f,.15f,.92f},Hh[3]={.62f,.76f,1.f},Lo[3]={.008f,.02f,.17f};if(light){float B2[3]={.50f,.63f,.98f},H2[3]={1,1,1},L2_[3]={.035f,.09f,.62f};memcpy(B,B2,12);memcpy(Hh,H2,12);memcpy(Lo,L2_,12);}if(light){float B2[3]={.42f,.57f,1.f},H2[3]={1,1,1},D2[3]={.05f,.12f,.75f};memcpy(B,B2,12);memcpy(Hh,H2,12);memcpy(Lo,D2,12);}memcpy(base,B,12);memcpy(hi,Hh,12);memcpy(lo,Lo,12);}
    else{float B[3]={.98f,.17f,.045f},Hh[3]={1.f,.74f,.52f},Lo[3]={.20f,.012f,.03f};memcpy(base,B,12);memcpy(hi,Hh,12);memcpy(lo,Lo,12);}
    float col[3];float k=.02f+1.0f*powf(d,2.3f)+.16f*d2;if(light)k=.10f+1.0f*powf(d,1.8f)+.2f*d2;
    float edge=fabsf(t)>.988f?.35f:0;
    for(int q=0;q<3;q++){col[q]=lo[q]*(1-fminf(k,1))+base[q]*k+hi[q]*(.75f*sp+.33f*sp2+.07f*rim+edge*.5f);if(col[q]>1)col[q]=1;}
    // rasterise quad by bounding box of two triangles
    V A[4];float x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
    for(int q=0;q<4;q++){A[q]=p[id[q]];A[q].x*=S;A[q].y*=S;x0=fminf(x0,A[q].x);x1=fmaxf(x1,A[q].x);y0=fminf(y0,A[q].y);y1=fmaxf(y1,A[q].y);}
    float z=(A[0].z+A[1].z+A[2].z+A[3].z)/4;float ss=(float)i/NS;for(int ly=0;ly<=(ss>SB);ly++){
    int X0=fmaxf(0,floorf(x0-.5f)),X1=fminf(ww-1,ceilf(x1+.5f)),Y0=fmaxf(0,floorf(y0-.5f)),Y1=fminf(hh-1,ceilf(y1+.5f));
    for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){
      float px=x+.5f,py=y+.5f;int in=0;
      for(int tr=0;tr<2&&!in;tr++){V a=A[0],b=A[1+tr],cc=A[2+tr];
        float e0=(b.x-a.x)*(py-a.y)-(b.y-a.y)*(px-a.x),e1=(cc.x-b.x)*(py-b.y)-(cc.y-b.y)*(px-b.x),e2=(a.x-cc.x)*(py-cc.y)-(a.y-cc.y)*(px-cc.x);
        if((e0>=-.02f&&e1>=-.02f&&e2>=-.02f)||(e0<=.02f&&e1<=.02f&&e2<=.02f))in=1;}
      if(!in)continue;long I=(long)y*ww+x;
      if(z>zb[ly][I]){zb[ly][I]=z;float*q=cb[ly]+4*I;q[0]=col[0];q[1]=col[1];q[2]=col[2];q[3]=1;}
    }}}
  for(long q=0;q<(long)ww*hh;q++)if(zb[1][q]<zb[0][q]-1e-3f)memset(cb[1]+4*q,0,16);
  for(int k=0;k<2;k++){char f[200];sprintf(f,"%s_%s.rgba",o,k?"front":"back");FILE*F=fopen(f,"wb");
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){float a[4]={0};for(int yy=0;yy<S;yy++)for(int xx=0;xx<S;xx++){float*q=cb[k]+4*((long)(y*S+yy)*ww+x*S+xx);for(int m=0;m<4;m++)a[m]+=q[m]*(m<3?1:1);}
      unsigned char u[4];for(int m=0;m<3;m++){float e=a[3]>0?a[m]/a[3]:0;e=powf(e,1/2.2f)*255+((rand()%100)/100.f-.5f)*1.2f;u[m]=e<0?0:e>255?255:e;}u[3]=a[3]/(S*S)*255;fwrite(u,1,4,F);}
    fclose(F);}
}
