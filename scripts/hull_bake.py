"""Blender background export of private hull models and combat texture atlases."""
import bpy,struct,math,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
D=Path(__file__).resolve().parents[1]/'artifacts/r101-dev'
def bake(idx,surf,colors):
    tri=np.load(D/f'source{idx}-0.npy')
    tex=np.load(D/f'color{idx}.npy')
    # Preserve the retail UV islands and their painted lighting. Project the
    # hard surface paint and local occlusion of the studio model into each island.
    y,x=np.mgrid[:512,:512]/4.-.375
    a,b=np.clip(x.astype(int),0,126),np.clip(y.astype(int),0,126)
    u,v=(np.clip(x-a,0,1)**1)[...,None],np.clip(y-b,0,1)[...,None]
    u,v=u*u*(3-2*u),v*v*(3-2*v)
    col=(1-v)*((1-u)*tex[b,a]+u*tex[b,a+1])+v*((1-u)*tex[b+1,a]+u*tex[b+1,a+1])
    color=col[:,:,:3]
    low=sum(np.roll(color,h,axis=axis) for h in (-3,3) for axis in (0,1))*.25
    color[:]=np.clip((color+(color-low)*.78-105)*1.08+105,0,255)
    accum=np.zeros_like(color)
    weight=np.zeros((512,512))
    for t in tri:
        p=t[:,:2]*512-.5
        start=np.maximum(np.floor(p.min(0)).astype(int),0)
        end=np.minimum(np.ceil(p.max(0)).astype(int)+1,512)
        mat=np.c_[p,np.ones(3)]
        if abs(np.linalg.det(mat))<1e-4:continue
        y,x=np.mgrid[start[1]:end[1],start[0]:end[0]]
        q=np.c_[x.ravel(),y.ravel(),np.ones(x.size)]@np.linalg.inv(mat)
        inside=q.min(1)>=-.001
        xyz=q[inside]@t[:,2:]
        n=Vector(t[1,2:]-t[0,2:]).cross(Vector(t[2,2:]-t[0,2:])).normalized()
        for i,j,pt in zip(y.ravel()[inside],x.ravel()[inside],xyz):
            point=Vector(pt)
            hit,normal,face,distance=surf.find_nearest(point,.16)
            if hit is None:continue
            paint=colors[face]
            facing=abs(normal.dot(n))
            w=(1-distance/.17)*(.45+.55*facing)
            tone=color[i,j]
            # Suppress mismatched paint at seams or UV regions shared by two parts.
            if np.linalg.norm(paint-tone)>250:w*=.42
            occ=surf.ray_cast(hit+normal*.0025,normal,.056)[0] is not None
            blend=np.clip(paint*(.77+.25*facing)*(.8 if occ else 1.),0,255)
            accum[i,j]+=w*blend
            weight[i,j]+=w
    mix=np.minimum(weight,.92)[...,None]*.56
    color[:]=color*(1-mix)+mix*accum/np.maximum(weight[...,None],.00001)
    col[:,:,3]=128
    print('Atlas',idx,'covered',int((weight>0).sum()),flush=True)
    return np.ascontiguousarray(np.clip(col+.5,0,255),np.uint8)
def export(idx,name,out):
    bpy.ops.wm.open_mainfile(filepath=str(D.parents[2]/(name+'-Blender')/(name+'.blend')))
    hd=next(c for c in bpy.context.scene.collection.children if c.name.startswith('02'))
    dg=bpy.context.evaluated_depsgraph_get()
    vs=[]; fs=[]; paints=[]
    vertices={}; faces=[]
    for obj in hd.objects:
        if obj.type!='MESH':continue
        mesh=obj.evaluated_get(dg).data
        m=mesh.materials[0]
        paint=np.power(m.diffuse_color[:3],.45)
        glow=m.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value
        base=len(vs)
        vs.extend(v.co.copy() for v in mesh.vertices)
        for face in mesh.loop_triangles:
            fs.append(tuple(base+k for k in face.vertices))
            paints.append(paint*255)
        if obj.name.startswith('Marking') or max(obj.dimensions)<.055 and not glow:continue
        # Retain continuous hard surface shells. Small cylinders are represented
        # as hexagons. Coarse and coplanar detail is carried by the atlas.
        me=obj.data
        if len(me.vertices)>60 and not any(s in obj.name for s in ('glass','windshield','arc','ion','core','aperture','rim','Shield','Radial','vector','Canopy')):
            continue
        if any(s in obj.name for s in (' iris','Inlay','Fastener','Socket','Latch','Flush screw')):continue
        rgba=[min(255,round(v*255)) for v in paint]+[min(255,int(glow*80))]
        for face in me.loop_triangles:
            if face.area<.00013 and not glow:continue
            corners=[]
            for k in face.vertices:
                pt=me.vertices[k]
                n=pt.normal if me.polygons[face.polygon_index].use_smooth else face.normal
                key=struct.pack('<3h3b4Bx',*[round(v*8192) for v in pt.co],*[round(v*127) for v in n],*rgba)
                corners.append(vertices.setdefault(key,len(vertices)))
            if len(set(corners))==3:faces.append(corners)
    tex=bake(idx,BVHTree.FromPolygons(vs,fs,all_triangles=True),paints)
    a,b=[np.load(D/f'source{idx}-{h}.npy') for h in (0,1)]
    print(name,len(vertices),len(faces),flush=True)
    assert len(vertices)<65535
    out.write(struct.pack('<4I',len(a),len(b),len(vertices),len(faces)))
    for blob in [tex.tobytes(),a.tobytes(),b.tobytes(),b''.join(vertices),np.array(faces,'<u2').tobytes()]:out.write(blob)
with (D/'tf6-ships.bin').open('wb') as out:
    out.write(b'TF6ART01')
    for idx,name in enumerate(['Phoenix','Rynex-R','Syrinx'],1):export(idx,name,out)

path=D/'tf6-ships.bin'
check=2166136261
for value in path.read_bytes():
    check=((check^value)*16777619)&0xffffffff
with path.open('ab') as out:
    out.write(struct.pack('<I',check))
