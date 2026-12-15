import json
R=json.load(open('/Users/ajeet/Desktop/humanoid/humanoid-head/headv3/out/blender/plate_clearance.json'))
pp=[r for r in R if r[1].startswith('GP_')]; ps=[r for r in R if not r[1].startswith('GP_')]
print('pairs',len(R),'plate-plate',len(pp),'plate-skeleton',len(ps),'| skeleton pairs below 0:',sum(r[2]<0 for r in ps))
for r in sorted(ps,key=lambda r:r[2]):
    if not r[0].endswith('_R') and r[2]<0.3: print('  ',r[0][3:],r[1],r[2],r[3],r[4])
