"""Build a self-contained interactive 3D viewer of the mouth rig -> docs/mouth_rig_viewer.html (works offline).
Poses are precomputed from the SAME kinematics used by the clearance checks (jaw 0..28 deg x lip 0..12 deg, 1 deg steps).
Run: PYTHONPATH=. python tools/make_viewer.py
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cad.mouth_rig import design, model
from sim import mouth_rig_check as chk
from hh.collide import World

cfg = design.load(); jl, ll = design.jaw(cfg), design.lip(cfg)
parts = model.build(cfg)
meshes = {n: chk.to_mesh(p) for n, p in parts.items()}
pf = chk.make_pose_fn(jl, ll)

COLORS = {"jaw": "#ff8c1a", "upper": "#8a7cff", "horn": "#19c39a", "coupler": "#19c39a", "lip_horn": "#19c39a",
          "lip_coupler": "#19c39a", "fixed": "#9aa0a6"}
NOTES = {"servo_main": "STS3215 envelope", "lip_servo": "ES08MA II envelope (assumed size)", "shaft": "M5 hinge shaft",
         "chin_cup": "stand-in", "lower_plates": "plate stand-ins", "upper_plates": "plate stand-ins", "palate": "dark palate plate"}
pdata = {}
for n, m in meshes.items():
    pdata[n] = {"v": np.round(m.vertices, 2).ravel().tolist(), "f": m.faces.ravel().tolist(),
                "color": COLORS[chk.CLASS[n]], "cls": chk.CLASS[n], "note": NOTES.get(n, "")}

# gap between plate rows per pose
w = World(); w.add("a", meshes["lower_plates"]); w.add("b", meshes["upper_plates"])
poses, gaps = {}, {}
for j in range(0, 29):
    for l in range(0, 13):
        T = pf({"jaw": float(j), "lip": float(l)})
        poses[f"{j},{l}"] = {n: np.round(T[n], 4).ravel().tolist() for n in T if chk.CLASS[n] != "fixed"}
        w.set_pose("a", T["lower_plates"]); w.set_pose("b", T["upper_plates"])
        gaps[f"{j},{l}"] = round(w.distance("a", "b"), 1)

three = (ROOT / "tools/vendor/three.min.js").read_text()
orbit = (ROOT / "tools/vendor/OrbitControls.js").read_text()
html = """<!doctype html><html><head><meta charset="utf-8"><title>Mouth rig viewer</title>
<style>
html,body{margin:0;height:100%;background:#15171a;color:#e8eaed;font:13px -apple-system,Segoe UI,sans-serif;overflow:hidden}
#c{position:absolute;inset:0}
#ui{position:absolute;left:12px;top:12px;background:#000a;padding:12px 14px;border-radius:8px;min-width:270px}
#ui h3{margin:0 0 8px;font-size:14px} label{display:block;margin:6px 0 2px}
input[type=range]{width:100%} button{margin:6px 4px 0 0;padding:4px 8px;background:#2b2f36;color:#e8eaed;border:1px solid #444;border-radius:5px;cursor:pointer}
#info{margin-top:8px;color:#9aa0a6;line-height:1.5} #tip{position:absolute;right:12px;bottom:12px;color:#9aa0a6;text-align:right}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle}
</style></head><body><div id="c"></div>
<div id="ui"><h3>Mouth rig (simulation model)</h3>
<label>Jaw: <b id="jv">0</b>&deg; (0&ndash;28)</label><input id="jaw" type="range" min="0" max="28" step="1" value="0">
<label>Upper lip lift: <b id="lv">0</b>&deg; (0&ndash;12)</label><input id="lip" type="range" min="0" max="12" step="1" value="0">
<div><button id="b0">Closed</button><button id="b1">Speech</button><button id="b2">Wide open</button><button id="bp">&#9654; Talk</button></div>
<label><input type="checkbox" id="fr" checked> frame / fixed parts</label>
<label><input type="checkbox" id="xr" checked> see-through</label>
<label><input type="checkbox" id="cl" checked> hide near cheek (see inside)</label>
<div id="info"></div>
<div style="margin-top:8px"><span class="sw" style="background:#ff8c1a"></span>jaw group
<span class="sw" style="background:#8a7cff"></span>upper lip <span class="sw" style="background:#19c39a"></span>linkages
<span class="sw" style="background:#9aa0a6"></span>fixed</div></div>
<div id="tip">drag = orbit &middot; right-drag = pan &middot; scroll = zoom<br>front of face points to +Y (right of screen at start)</div>
<script>__THREE__</script><script>__ORBIT__</script>
<script>
const PARTS=__PARTS__, POSES=__POSES__, GAPS=__GAPS__;
const el=document.getElementById('c');
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setSize(innerWidth,innerHeight);el.appendChild(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color(0x15171a);
const cam=new THREE.PerspectiveCamera(40,innerWidth/innerHeight,1,3000);cam.up.set(0,0,1);cam.position.set(420,-330,170);
const ctl=new THREE.OrbitControls(cam,renderer.domElement);ctl.target.set(20,20,-30);ctl.update();
scene.add(new THREE.AmbientLight(0xffffff,0.55));
const d1=new THREE.DirectionalLight(0xffffff,0.8);d1.position.set(300,-400,500);scene.add(d1);
const d2=new THREE.DirectionalLight(0xffffff,0.35);d2.position.set(-300,300,100);scene.add(d2);
const grid=new THREE.GridHelper(400,20,0x444444,0x2a2a2a);grid.rotation.x=Math.PI/2;grid.position.z=-150;scene.add(grid);
scene.add(new THREE.AxesHelper(40));
const meshes={};
for(const [n,p] of Object.entries(PARTS)){
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p.v,3));g.setIndex(p.f);g.computeVertexNormals();
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:p.color,metalness:0.1,roughness:0.6,side:THREE.DoubleSide,transparent:true,opacity:0.85}));
  m.matrixAutoUpdate=false;m.userData=p;m.name=n;scene.add(m);meshes[n]=m;
}
const I=new THREE.Matrix4();
function setPose(j,l){
  const P=POSES[j+','+l];
  for(const [n,m] of Object.entries(meshes)){ if(P[n]){m.matrix.set(...P[n]);} else m.matrix.copy(I); }
  document.getElementById('jv').textContent=j;document.getElementById('lv').textContent=l;
  document.getElementById('info').innerHTML='Mouth gap between plate rows: <b>'+GAPS[j+','+l].toFixed(1)+' mm</b>';
}
function style(){
  const xr=document.getElementById('xr').checked, fr=document.getElementById('fr').checked, cl=document.getElementById('cl').checked;
  for(const [n,m] of Object.entries(meshes)){
    const fixed=m.userData.cls==='fixed';
    m.visible=(!fixed||fr)&&!(cl&&['cheek_L','upper_plate_L','arm_L','upper_arm_L'].includes(n));
    m.material.opacity=xr?(fixed?0.28:0.85):1; m.material.depthWrite=!xr||!fixed;
  }
}
const J=document.getElementById('jaw'),L=document.getElementById('lip');
function upd(){setPose(+J.value,+L.value)}
J.oninput=L.oninput=upd;['fr','xr','cl'].forEach(id=>document.getElementById(id).onchange=style);
const preset=(j,l)=>{J.value=j;L.value=l;upd()};
b0.onclick=()=>preset(0,0);b1.onclick=()=>preset(14,6);b2.onclick=()=>preset(28,12);
let talking=false,t0=0;bp.onclick=()=>{talking=!talking;bp.innerHTML=talking?'&#9632; Stop':'&#9654; Talk'};
function loop(t){
  if(talking){const s=0.5+0.5*Math.sin(t/1000*2*Math.PI*2.2);const k=0.5+0.5*Math.sin(t/1000*0.9);
    const j=Math.round((4+16*k)*s), l=Math.round(0.45*j);J.value=Math.min(28,j);L.value=Math.min(12,l);upd();}
  ctl.update();renderer.render(scene,cam);requestAnimationFrame(loop);
}
addEventListener('resize',()=>{renderer.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()});
style();upd();requestAnimationFrame(loop);
</script></body></html>"""
html = (html.replace("__THREE__", three).replace("__ORBIT__", orbit)
        .replace("__PARTS__", json.dumps(pdata, separators=(",", ":")))
        .replace("__POSES__", json.dumps(poses, separators=(",", ":")))
        .replace("__GAPS__", json.dumps(gaps, separators=(",", ":"))))
out = ROOT / "docs" / "mouth_rig_viewer.html"
out.write_text(html)
print(f"wrote {out} ({out.stat().st_size/1e6:.1f} MB)")
