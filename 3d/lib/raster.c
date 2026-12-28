// Rendu de contrôle rapide : z-buffer, ombrage lissé, ombre portée au sol. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <string.h>
#define MINF(a,b) ((a)<(b)?(a):(b))
#define MAXF(a,b) ((a)>(b)?(a):(b))
static void tri(int W,int H,float*z,float*rgb,const float*a,const float*b,const float*c,const float*ca,const float*cb,const float*cc,int mode){
  float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(fabsf(ar)<1e-9f) return; float ia=1/ar;
  int x0=MAXF(0,floorf(MINF(a[0],MINF(b[0],c[0])))),x1=MINF(W-1,ceilf(MAXF(a[0],MAXF(b[0],c[0])))),y0=MAXF(0,floorf(MINF(a[1],MINF(b[1],c[1])))),y1=MINF(H-1,ceilf(MAXF(a[1],MAXF(b[1],c[1]))));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;float u=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))*ia,v=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))*ia,w=1-u-v;if(u<0||v<0||w<0)continue;
    float iz=u*a[2]+v*b[2]+w*c[2];int k=y*W+x;
    if(mode==1){if(iz>=z[k]*.9995f)rgb[k*3]=-fabsf(rgb[k*3]);continue;}             // ombre : marque le sol visible
    if(iz>z[k]){z[k]=iz;for(int i=0;i<3;i++)rgb[k*3+i]=u*ca[i]+v*cb[i]+w*cc[i];}}}
// v: sommets monde ; n: normales ; t: triangles ; col: couleur par triangle ; cam: R(9 lignes: droite, haut, avant) + pos(3) + focale
void draw(int W,int H,float*z,float*rgb,int nv,const float*v,const float*n,int nt,const int*t,const float*col,const float*cam,float*scr,int shadow){
  const float*R=cam,*P=cam+9;float f=cam[12];float L[3]={.45f,-.62f,.64f},M[3]={-.6f,.55f,.35f};
  for(int i=0;i<nv;i++){float q[3]={v[i*3],v[i*3+1],v[i*3+2]};if(shadow){float k=(q[2]-.001f)/L[2];q[0]-=L[0]*k;q[1]-=L[1]*k;q[2]=.001f;}
    float d[3]={q[0]-P[0],q[1]-P[1],q[2]-P[2]};float x=R[0]*d[0]+R[1]*d[1]+R[2]*d[2],y=R[3]*d[0]+R[4]*d[1]+R[5]*d[2],w=R[6]*d[0]+R[7]*d[1]+R[8]*d[2];if(w<.05f)w=.05f;scr[i*3]=W*.5f+x*f/w;scr[i*3+1]=H*.5f-y*f/w;scr[i*3+2]=1/w;}
  for(int i=0;i<nt;i++){const int*T=t+i*3;if(shadow){tri(W,H,z,rgb,scr+T[0]*3,scr+T[1]*3,scr+T[2]*3,0,0,0,1);continue;}
    float c[3][3];for(int j=0;j<3;j++){const float*m=n+T[j]*3;float a=MAXF(0,m[0]*L[0]+m[1]*L[1]+m[2]*L[2]),b=MAXF(0,m[0]*M[0]+m[1]*M[1]+m[2]*M[2]),s=.42f+.12f*m[2]+.62f*a+.18f*b;for(int k=0;k<3;k++)c[j][k]=MAXF(1e-4f,col[i*3+k]*s);}
    tri(W,H,z,rgb,scr+T[0]*3,scr+T[1]*3,scr+T[2]*3,c[0],c[1],c[2],0);}}
void normals(int nv,const float*v,int nt,const int*t,float*n){memset(n,0,nv*12);for(int i=0;i<nt;i++){const float*a=v+t[i*3]*3,*b=v+t[i*3+1]*3,*c=v+t[i*3+2]*3;float u[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]},w[3]={c[0]-a[0],c[1]-a[1],c[2]-a[2]},m[3]={u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]};for(int j=0;j<3;j++)for(int k=0;k<3;k++)n[t[i*3+j]*3+k]+=m[k];}
  for(int i=0;i<nv;i++){float l=sqrtf(n[i*3]*n[i*3]+n[i*3+1]*n[i*3+1]+n[i*3+2]*n[i*3+2])+1e-12f;for(int k=0;k<3;k++)n[i*3+k]/=l;}}
// Peau : 4 os par sommet. M : nb os * 12 (3x4)
void skin(int nv,const float*v,const unsigned char*b,const float*w,const float*M,float*o){for(int i=0;i<nv;i++){float r[3]={0,0,0};const float*p=v+i*3;for(int j=0;j<4;j++){float q=w[i*4+j];if(q<=0)continue;const float*m=M+b[i*4+j]*12;for(int k=0;k<3;k++)r[k]+=q*(m[k*4]*p[0]+m[k*4+1]*p[1]+m[k*4+2]*p[2]+m[k*4+3]);}o[i*3]=r[0];o[i*3+1]=r[1];o[i*3+2]=r[2];}}
