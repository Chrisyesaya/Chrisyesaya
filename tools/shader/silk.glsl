// The black silk of chrisyesaya.github.io (source/src/components/Silk.jsx), made to loop.
precision highp float;
uniform vec2 uRes; uniform float uT; uniform float uView; uniform vec2 uAt;
const vec2 uMouse=vec2(.5);
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);}
float fbm(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<4;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
// the site drifts for ever; here the drift walks a circle, so the last frame meets the first
float H(vec2 p,float t){
  vec2 c=.24*vec2(cos(t),sin(t));
  vec2 q=vec2(fbm(p*.7+c),fbm(p*.7+vec2(4.2,1.3)-.7*c.yx));
  float n=fbm(p*1.1+q*1.8);
  return sin(p.x*2.6+p.y*1.4+n*5.2+.9*sin(t))*.55+n*.45;
}
void main(){
  vec2 p=(gl_FragCoord.xy-.5*uRes)/uRes.y*uView+uAt;
  p+= (uMouse-.5)*.18;
  float t=uT*6.2831853;
  float e=.012;
  float h=H(p,t);
  float dx=H(p+vec2(e,0.),t)-h;
  float dy=H(p+vec2(0.,e),t)-h;
  vec3 N=normalize(vec3(-dx,-dy,e*1.8));
  vec3 L=normalize(vec3(-.45+uMouse.x*.5,.65-uMouse.y*.3,.6));
  vec3 V=vec3(0.,0.,1.);
  float diff=max(dot(N,L),0.);
  float spec=pow(max(dot(reflect(-L,N),V),0.),11.);
  float rim=pow(1.-max(N.z,0.),2.);
  // the README shows it much smaller than the site does, so the sheen is a little broader
  float lum=.012+diff*.13+spec*.72+rim*.06;
  gl_FragColor=vec4(vec3(lum),1.);
}
