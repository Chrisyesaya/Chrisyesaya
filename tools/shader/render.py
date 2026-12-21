"""Renders liquid.glsl into the looping frames that build.py embeds. Only needed to change the look or motion.
Needs Chrome plus: pip install playwright pillow numpy
Run: python tools/shader/render.py [set ...]"""
import base64, io, pathlib, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "frames"; OUT.mkdir(exist_ok=True)
# css size, output scale, frames, quality, relief, units of noise per height, soft edges (left/right, top, bottom)
SETS = {
    "hero": dict(w=840, h=330, k=1.1, n=36, q=38, relief=1.5, view=1.85, edge=(.16, .16, .42)),
    "hero-m": dict(w=320, h=200, k=1.8, n=36, q=38, relief=1.5, view=1.7, edge=(.12, .14, .42)),
    "end": dict(w=840, h=150, k=1.1, n=24, q=38, relief=1.5, view=.95, edge=(.22, .55, .22)),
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

def edges(s, size):
    """The liquid has no frame: it dissolves into the page on every side."""
    w, h = size; x, y = np.linspace(0, 1, w), np.linspace(0, 1, h); a, b, c = s["edge"]
    st = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    return st(np.minimum(x, 1 - x) / a)[None, :] * (st(y / b) * st((1 - y) / c))[:, None]

if __name__ == "__main__":
    src = (HERE / "liquid.glsl").read_text()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for key in sys.argv[1:] or SETS:
            s = SETS[key]; g = b.new_page(); g.set_content("<canvas id=c></canvas>")
            g.evaluate(JS_INIT, [src, s["w"] * 2, s["h"] * 2, dict(d=base64.b64encode(np.zeros(4, "<f4").tobytes()).decode(), w=2, h=2)])
            size = round(s["w"] * s["k"]), round(s["h"] * s["k"]); total = 0; fade = edges(s, size)
            for i in range(s["n"]):
                raw = g.evaluate(JS_DRAW, [i / s["n"], {k: s[k] for k in ("relief", "view")} | {"press": 0}])
                im = Image.open(io.BytesIO(base64.b64decode(raw.split(",")[1]))).convert("L").resize(size, Image.LANCZOS)
                # ink on pure white, so on GitHub's light page the picture has no visible edge
                ink = np.clip(np.asarray(im, float) * 1.12 - 5, 0, 255) * fade * .86
                f = OUT / f"{key}-{i:02}.webp"; Image.fromarray((255 - ink).astype("uint8")).convert("RGB").save(f, "WEBP", quality=s["q"], method=6); total += f.stat().st_size
            print(key, total // 1024, "KB", flush=True); g.close()
