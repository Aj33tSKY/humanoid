"""Split Head_v2 reference OBJ into per-instance STLs (mm, assembly coordinates). Usage: split_obj.py <obj> <outdir>"""
import sys, re, numpy as np, trimesh
from pathlib import Path
obj, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
V=[]; inst=[]; cur=None
with open(obj,"rb") as f:
    for line in f:
        t=line[:2]
        if t==b"v ":
            V.append(line.split()[1:4])
        elif t==b"g ":
            n=line[2:].strip().decode(errors="ignore")
            if not n.startswith("mesh"):
                cur={"name":n,"faces":[]}; inst.append(cur)
        elif t==b"f " and cur is not None:
            idx=[int(p.split(b"/")[0]) for p in line.split()[1:]]
            for k in range(1,len(idx)-1): cur["faces"].append((idx[0],idx[k],idx[k+1]))
V=np.array(V,dtype=np.float64)*1000.0
seen={}
for it in inst:
    if not it["faces"]: continue
    F=np.array(it["faces"])-1
    used=np.unique(F); remap=np.full(len(V),-1); remap[used]=np.arange(len(used))
    m=trimesh.Trimesh(V[used],remap[F],process=False)
    base=re.sub(r"[^A-Za-z0-9]+","_",it["name"]).strip("_")
    seen[base]=seen.get(base,0)+1
    m.export(out/f"{base}__{seen[base]:02d}.stl")
print(len(inst),"instances ->",out)
