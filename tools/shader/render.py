"""Renders liquid.glsl into the looping frames that build.py embeds. Only needed to change the look or motion.
Needs Chrome plus: pip install playwright pillow numpy scipy fonttools
Run: python tools/shader/render.py [set ...]"""
import base64, io, json, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
from scipy.ndimage import gaussian_filter
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "frames"; OUT.mkdir(exist_ok=True)
FONT = str(HERE.parent / "fonts" / "display.ttf")
# css size, output scale, frames, quality, relief, units of noise per height, how hard the name presses in
SETS = {
    "header": dict(w=840, h=440, k=1.1, n=36, q=38, relief=1.5, view=2.3, press=.14, name=(40, 114.3, 38)),
    "header-m": dict(w=320, h=290, k=1.7, n=36, q=36, relief=1.5, view=2.2, press=.11, name=(20, 42.4, 24)),
    "footer": dict(w=840, h=96, k=1.1, n=24, q=38, relief=1.5, view=.62, press=0, name=None),
    "footer-m": dict(w=320, h=64, k=1.7, n=24, q=36, relief=1.5, view=.62, press=0, name=None),
}
JS_INIT = """([src,w,h,tex])=>{const c=document.getElementById('c');c.width=w;c.height=h;const g=window.g=c.getContext('webgl',{preserveDrawingBuffer:true});
g.getExtension('OES_texture_float');g.getExtension('OES_texture_float_linear');g.viewport(0,0,w,h);
const m=(t,x)=>{const o=g.createShader(t);g.shaderSource(o,x);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw g.getShaderInfoLog(o);return o};
const p=window.P=g.createProgram();g.attachShader(p,m(g.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'));g.attachShader(p,m(g.FRAGMENT_SHADER,src));g.linkProgram(p);g.useProgram(p);
g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);const l=g.getAttribLocation(p,'a');g.enableVertexAttribArray(l);g.vertexAttribPointer(l,2,g.FLOAT,false,0,0);
const s=atob(tex.d),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);
g.bindTexture(g.TEXTURE_2D,g.createTexture());g.texImage2D(g.TEXTURE_2D,0,g.LUMINANCE,tex.w,tex.h,0,g.LUMINANCE,g.FLOAT,new Float32Array(u.buffer));
for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE);for(const k of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,k,g.LINEAR);}"""
JS_DRAW = """([t,u])=>{const L=n=>g.getUniformLocation(P,n);g.uniform2f(L('uRes'),g.canvas.width,g.canvas.height);g.uniform1f(L('uT'),t);g.uniform2f(L('uView'),u.relief,u.view);g.uniform1f(L('uPress'),u.press);g.drawArrays(g.TRIANGLES,0,3);return g.canvas.toDataURL()}"""

def meniscus(s):
    a = np.zeros((s["h"], s["w"]))
    if s["name"]:
        x, size, y = s["name"]; im = Image.new("L", (s["w"] * 2, s["h"] * 2)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, size * 2)
        for i, t in enumerate(("Christopher", "Yesaya")):
            d.text((2 * (x - size * .045), 2 * (y + size * .73 + i * size * .98)), t, font=f, fill=255, anchor="ls")
        a = gaussian_filter(np.asarray(im, float) / 255, size * .30)[::2, ::2]
    return dict(d=base64.b64encode(a[::-1].astype("<f4").tobytes()).decode(), w=s["w"], h=s["h"])

if __name__ == "__main__":
    src = (HERE / "liquid.glsl").read_text()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for key in sys.argv[1:] or SETS:
            s = SETS[key]; g = b.new_page(); g.set_content("<canvas id=c></canvas>")
            g.evaluate(JS_INIT, [src, s["w"] * 2, s["h"] * 2, meniscus(s)])
            size = round(s["w"] * s["k"]), round(s["h"] * s["k"]); total = 0
            for i in range(s["n"]):
                raw = g.evaluate(JS_DRAW, [i / s["n"], {k: s[k] for k in ("relief", "view", "press")}])
                im = Image.open(io.BytesIO(base64.b64decode(raw.split(",")[1]))).convert("L").resize(size, Image.LANCZOS)
                for theme in ("dark", "light"):      # light is the same liquid as ink on white
                    o = im if theme == "dark" else im.point(lambda v: 255 - round(v * .94))
                    f = OUT / f"{key}-{theme}-{i:02}.webp"; o.convert("RGB").save(f, "WEBP", quality=s["q"], method=6); total += f.stat().st_size
            print(key, total // 2048, "KB per theme", flush=True); g.close()
