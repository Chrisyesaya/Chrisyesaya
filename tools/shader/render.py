"""Renders silk.glsl, the background of chrisyesaya.github.io, into the looping frames that build.py embeds.
Only needed to change the look or motion. Needs Chrome plus: pip install playwright pillow
Run: python tools/shader/render.py"""
import base64, io, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "frames"; OUT.mkdir(exist_ok=True)
SETS = {"silk": dict(w=570, h=495, n=36, q=48, view=1.9, at=(.15, -.2)), "screen": dict(w=214, h=143, n=24, q=45, view=1.5, at=(1.4, .5))}
INIT = """([src,w,h])=>{const c=document.createElement('canvas');c.width=w;c.height=h;const g=window.g=c.getContext('webgl',{preserveDrawingBuffer:true});g.viewport(0,0,w,h);
const m=(t,x)=>{const o=g.createShader(t);g.shaderSource(o,x);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw g.getShaderInfoLog(o);return o};
const p=window.P=g.createProgram();g.attachShader(p,m(g.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'));g.attachShader(p,m(g.FRAGMENT_SHADER,src));g.linkProgram(p);g.useProgram(p);
g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);const l=g.getAttribLocation(p,'a');g.enableVertexAttribArray(l);g.vertexAttribPointer(l,2,g.FLOAT,false,0,0)}"""
DRAW = """([t,v,x,y])=>{const L=n=>g.getUniformLocation(P,n);g.uniform2f(L('uRes'),g.canvas.width,g.canvas.height);g.uniform1f(L('uT'),t);g.uniform1f(L('uView'),v);g.uniform2f(L('uAt'),x,y);g.drawArrays(g.TRIANGLES,0,3);return g.canvas.toDataURL()}"""

if __name__ == "__main__":
    src = (HERE / "silk.glsl").read_text()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for key, s in SETS.items():
            g = b.new_page(); g.evaluate(INIT, [src, s["w"] * 2, s["h"] * 2]); total = 0
            for i in range(s["n"]):
                raw = g.evaluate(DRAW, [i / s["n"], s["view"], *s["at"]]); f = OUT / f"{key}-{i:02}.webp"
                Image.open(io.BytesIO(base64.b64decode(raw.split(",")[1]))).convert("RGB").resize((s["w"], s["h"]), Image.LANCZOS).save(f, "WEBP", quality=s["q"], method=6); total += f.stat().st_size
            print(key, total // 1024, "KB", flush=True); g.close()
