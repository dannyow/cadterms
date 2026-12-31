// Orthographic triangle rasterizer and screen-space ambient occlusion
#include <cmath>
#include <vector>
#include <algorithm>
using namespace std;
struct P {float x,y,z;};
extern "C" void draw(int w,int h,int n,P *pts,float *rgb,P *normal,unsigned char *material,unsigned char *out,int finish){
 vector<float> depth(w*h,-1e5);
 vector<float> colors(w*h*3);
 vector<int> face(w*h,-1);
 for(int i=0;i<n;++i){
  P a=pts[i*3],b=pts[i*3+1],c=pts[i*3+2];
  float u=b.x-a.x,v=b.y-a.y,s=c.x-a.x,t=c.y-a.y,det=u*t-v*s;
  if(det>=-1.e-7)continue;
  for(int y=max(0,(int)min({a.y,b.y,c.y}));y<=min(float(h-1),max({a.y,b.y,c.y}));y++)
   for(int x=max(0,(int)min({a.x,b.x,c.x}));x<=min(float(w-1),max({a.x,b.x,c.x}));x++){
    float l=((x-a.x)*t-(y-a.y)*s)/det,k=(u*(y-a.y)-v*(x-a.x))/det;
    if(min({l,k,1-l-k})<-.00001)continue;
    int j=x+w*y;
    float z=a.z+l*(b.z-a.z)+k*(c.z-a.z);
    if(z>depth[j]){
      depth[j]=z;face[j]=i;
      for(int channel=0;channel<3;channel++){
        float *p=rgb+9*i;
        colors[3*j+channel]=p[channel]*(1-l-k)+p[channel+3]*l+p[channel+6]*k;
      }
    }
   }
 }
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
  int j=x+y*w,i=face[j];if(i<0)continue;
  float oc=0,edge=0;
  for(int d:{2,6,16,36,64}){
   float o=0;
   for(int k=-1;k<=1;k++)for(int l=-1;l<=1;l++)if(k||l){
    int xx=x+k*d,yy=y+l*d;if(xx<0||xx>=w||yy<0||yy>=h)continue;
    float delta=depth[yy*w+xx]-depth[j];
    int other=face[yy*w+xx];
    if(d==2 && other>=0){
      P u=normal[i],v=normal[other];
      if(delta < -6 || (fabs(delta)<6 && u.x*v.x+u.y*v.y+u.z*v.z<.88))
        edge=max(edge,(float)(.11+.045*(-k-l)));
    }
    o+=clamp(delta/d-2.0f,0.f,1.f);
   }
   oc+=o*.023;
  }
  float f=max(.48f,1-oc)*float(1.05-.09*x/w-.045*y/h);
  for(int a=0;a<3;a++){
   float b=colors[3*j+a];
   if((finish==63||finish==65)&&material[i]==1){
    float q=(x+.72*y)/w;
    if(finish==63)b=(q<.51?78+q*140:q<.59?252:q<.62?114:q<.77?230:q<.8?253:185-q*70)+a*8;
    else b+=(255-b)*.93*exp(-pow((q-.69)/.065,2));
   }
   out[j*4+a]=clamp(b*f+(255-b*f)*edge,0.f,255.f);
  }
  out[j*4+3]=255;
 }
}
