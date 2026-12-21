precision highp float;
uniform vec2 uRes; uniform float uT; uniform float uLight;
#define TAU 6.2831853
float h4(vec4 p){p=fract(p*vec4(.1031,.1030,.0973,.1099));p+=dot(p,p.wzxy+33.33);return fract((p.x+p.y)*(p.z+p.w));}
// gradient noise in 4D: two axes are the picture, the other two walk a circle, so time closes on itself
vec4 g4(vec4 i){return normalize(vec4(h4(i),h4(i+17.13),h4(i+41.71),h4(i+73.37))-.5);}
float n4(vec4 p){vec4 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.);float r=0.;
 for(int k=0;k<16;k++){vec4 c=mod(floor(float(k)/vec4(1,2,4,8)),2.);vec4 w=mix(1.-u,u,c);r+=w.x*w.y*w.z*w.w*dot(g4(i+c),f-c);}
 return .5+.95*r;}
vec2 loop(float r){return r*vec2(cos(uT*TAU),sin(uT*TAU));}
float fbm(vec2 p,float r,int oct){float v=0.,a=.5;vec2 l=loop(r);mat2 m=mat2(1.6,1.2,-1.2,1.6);
 for(int i=0;i<5;i++){if(i>=oct)break;v+=a*n4(vec4(p,l+float(i)*7.3));p=m*p+3.1;a*=.5;}return v;}
// Black liquid. A warped 4D-noise height field, read as a mirror under studio lights.
// The name is dropped into the surface: uType raises a meniscus around every letter.
uniform sampler2D uType; uniform vec2 uView; uniform float uPress;
float type(vec2 uv){return texture2D(uType,vec2(uv.x,uv.y)).r;}
float H(vec2 p){
 vec2 q=vec2(fbm(p*.62,.10,2),fbm(p*.62+vec2(5.2,1.3),.10,2))-.5;
 vec2 r=vec2(fbm(p*.7+2.3*q+vec2(1.7,9.2),.085,2),fbm(p*.7+2.3*q+vec2(8.3,2.8),.085,2))-.5;
 float h=fbm(p*.62+2.1*r,.08,2);
 vec2 uv=(p/uView.y)*vec2(uRes.y/uRes.x,1.)+.5;
 return h*uView.x+uPress*type(uv);}
float strip(float x,float c,float w,float s){return smoothstep(w+s,w,abs(x-c));}
float studio(vec3 R){            // three soft boxes and a horizon, nothing else in the room
 float k=R.y+.28*R.x;float a=(strip(k,.60,.03,.24)*.55+strip(k,.60,.02,.05)*.75)*smoothstep(-.5,.35,R.z);
 float b=strip(R.x-.35*R.y,-.70,.035,.10)*.75;
 float c=strip(R.x+.2*R.y,.80,.02,.10)*.55;
 float f=.055*smoothstep(-.4,1.,R.y)+.03*smoothstep(.2,-.9,R.y);
 return a+b+c+f;}
void main(){
 vec2 p=(gl_FragCoord.xy-.5*uRes)/uRes.y*uView.y;float e=.006*uView.y;
 float h=H(p);vec3 N=normalize(vec3(-(H(p+vec2(e,0))-H(p-vec2(e,0))),-(H(p+vec2(0,e))-H(p-vec2(0,e))),e*1.15));
 vec3 V=normalize(vec3(p*.10,1.));vec3 R=reflect(-V,N);
 float fr=.55+.45*pow(1.-max(dot(N,V),0.),1.6);
 float l=studio(R)*fr*1.25;
 l=l/(1.+.18*l);
 vec2 c=gl_FragCoord.xy/uRes-.5;l*=1.-.55*smoothstep(.30,.78,length(c*vec2(1.,.92)));
 // keep the name readable: the light falls away around the letters
 if(uPress>0.)l*=1.-.80*smoothstep(.02,.30,type(gl_FragCoord.xy/uRes));
 gl_FragColor=vec4(vec3(pow(clamp(l,0.,1.),.86)),1);}
