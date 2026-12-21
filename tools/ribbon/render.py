"""Renders the satin ribbon. Only needed to change its shape or colours.
Run inside tools/ribbon: gcc -O3 -ffast-math ribbon.c -o r -lm && python render.py"""
import subprocess,io,base64,sys,json
from PIL import Image,ImageFilter
def layers(w,h,light,P,la,sb):
    subprocess.run(['./r',str(w),str(h),str(light),'o',*map(str,P),str(la),str(sb)],check=True)
    return [Image.frombytes('RGBA',(w,h),open(f'o_{k}.rgba','rb').read()) for k in('back','front')]
def enc(im,q=80):
    b=io.BytesIO();im.save(b,'WEBP',quality=q,alpha_quality=85,method=6);return b.getvalue()
CFG={'':(840,440,(.64,.25,.5,.25,1.5,2.2,1.0),.452),'m-':(400,370,(.60,.19,.5,.21,1.5,2.2,1.0),.452)}
import pathlib;O=pathlib.Path(__file__).resolve().parent;O.mkdir(exist_ok=True)
for m,(w,h,P,sb) in CFG.items():
    for th in('dark','light'):
        A=layers(2*w,2*h,int(th=='light'),P,0,sb);B=layers(2*w,2*h,int(th=='light'),P,.95,sb)
        for n,im in(('back',A[0]),('front',A[1]),('back2',B[0]),('front2',B[1])):
            d=enc(im);(O/f'{m}{th}-{n}.webp').write_bytes(d);print(m,th,n,len(d)//1024,end=' | ')
        a=A[1].split()[3].resize((w//2,h//2));s=Image.new('L',a.size);s.paste(a,(0,4));s=s.filter(ImageFilter.GaussianBlur(5))
        z=Image.new('RGBA',a.size,(0,0,0,0));z.putalpha(s);(O/f'{m}{th}-shadow.webp').write_bytes(enc(z,60))
        print()
