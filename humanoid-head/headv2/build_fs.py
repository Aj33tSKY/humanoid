"""Assemble featurescript/HeadParts.fs from _gen outputs. Run after gen_parts.py."""
import json
from pathlib import Path
D = Path(__file__).parent/"featurescript"
rep = json.load(open(D/"_gen/fit_report.json")); specs = (D/"_gen/specs.fs.txt").read_text()
HEADER = 'FeatureScript 3132;\nimport(path : "onshape/std/common.fs", version : "3132.0");\n'
helper = '''
function buildLayers(context is Context, id is Id, spec is map, holeClearance is ValueWithUnits, clean is boolean)
{
    const O = vector(spec.o[0], spec.o[1], spec.o[2]) * millimeter;
    const N = normalize(vector(spec.n[0], spec.n[1], spec.n[2]));
    var X = vector(spec.x[0], spec.x[1], spec.x[2]);
    X = normalize(X - dot(X, N) * N);
    const nLayers = size(spec.layers);
    for (var li = 0; li < nLayers; li += 1)
    {
        const L = spec.layers[li];
        const sid = id + ("sk" ~ li);
        var sk = newSketchOnPlane(context, sid, { "sketchPlane" : plane(O + N * (L.z0 * millimeter), N, X) });
        for (var k = 0; k < size(L.loops); k += 1)
        {
            const lp = L.loops[k];
            const m = size(lp);
            for (var j = 0; j < m; j += 1)
            {
                const p = lp[j];
                const q = lp[(j + 1) % m];
                skLineSegment(sk, "l" ~ k ~ "_" ~ j, {
                            "start" : vector(p[0], p[1]) * millimeter,
                            "end" : vector(q[0], q[1]) * millimeter
                        });
            }
        }
        for (var c = 0; c < size(L.circles); c += 1)
        {
            const ci = L.circles[c];
            skCircle(sk, "c" ~ c, {
                        "center" : vector(ci[0], ci[1]) * millimeter,
                        "radius" : ci[2] * millimeter + holeClearance / 2
                    });
        }
        skSolve(sk);
        opExtrude(context, id + ("ex" ~ li), {
                    "entities" : qSketchRegion(sid),
                    "direction" : N,
                    "endBound" : BoundingType.BLIND,
                    "endDepth" : L.t * millimeter
                });
        if (clean)
        {
            opDeleteBodies(context, id + ("del" ~ li), { "entities" : qCreatedBy(sid, EntityType.BODY) });
        }
    }
    if (nLayers > 1)
    {
        opBoolean(context, id + "union", {
                    "tools" : qBodyType(qCreatedBy(id, EntityType.BODY), BodyType.SOLID),
                    "operationType" : BooleanOperationType.UNION
                });
    }
}
'''
def feat(title, exp, body, extra=""):
    return f'''annotation {{ "Feature Type Name" : "{title}" }}
export const {exp} = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {{
        annotation {{ "Name" : "Hole clearance (added to diameter)" }}
        isLength(definition.holeClearance, {{ (millimeter) : [-0.5, 0.2, 1.0] }} as LengthBoundSpec);
        annotation {{ "Name" : "Delete sketch clutter (try; untick if it errors)", "Default" : false }}
        definition.clean is boolean;
{extra}    }}
    {{
{body}    }});
'''
out = [HEADER, "// Head_v2 rebuilt parts: stacked extrusions fitted from the reference mesh, in assembly coordinates (mm).\n", helper, "\n// ---- fitted data ----\n", specs, "\n// ---- one feature for everything ----\n"]
extra = ('        annotation { "Name" : "Lower face (jaw, mouth, lips)", "Default" : true }\n        definition.lower is boolean;\n'
         '        annotation { "Name" : "Upper face (eyes, lids, brows)", "Default" : true }\n        definition.upper is boolean;\n')
lo = "".join(f'        buildLayers(context, id + "p{i}", SPEC_{k}, definition.holeClearance, definition.clean);\n' for i,(k,v) in enumerate(rep.items()) if v[-1]=="lower")
up = "".join(f'        buildLayers(context, id + "p{i}", SPEC_{k}, definition.holeClearance, definition.clean);\n' for i,(k,v) in enumerate(rep.items()) if v[-1]=="upper")
out.append(feat("Head parts (all)", "allHeadParts", f"        if (definition.lower)\n        {{\n{lo}        }}\n        if (definition.upper)\n        {{\n{up}        }}\n", extra))
out.append("\n// ---- single-part features ----\n")
for k, v in rep.items():
    out.append(feat(f"Head part: {v[0]}", f"part_{k}", f"        buildLayers(context, id, SPEC_{k}, definition.holeClearance, definition.clean);\n"))
(D/"HeadParts.fs").write_text("\n".join(out))
print(len(rep), "parts;", (D/"HeadParts.fs").stat().st_size//1024, "KB")
