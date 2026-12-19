# Testdata: en kube 1 × 1 × 1 som STL (binær), PLY (tekst), Collada (cm, flyttet 1 m) og 3DS. Brukes av test_motor.py.
import struct

import numpy as np


def lag(d):
    # kube 1×1×1 i STL (binær), PLY (tekst), DAE og 3DS
    V=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
    F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    with open(d+'/k.stl','wb') as f:
        f.write(b'\0'*80+struct.pack('<I',len(F)))
        for t in F: f.write(struct.pack('<3f',0,0,0)+V[t].astype('<f4').tobytes()+b'\0\0')
    with open(d+'/k.ply','w') as f:
        f.write('ply\nformat ascii 1.0\nelement vertex 8\nproperty float x\nproperty float y\nproperty float z\nelement face 6\nproperty list uchar int vertex_indices\nend_header\n')
        for v in V: f.write('%g %g %g\n'%tuple(v))
        for q in [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]: f.write('4 %d %d %d %d\n'%tuple(q))
    pos=' '.join('%g'%x for x in V.ravel()); idx=' '.join(str(i) for i in F.ravel())
    open(d+'/k.dae','w').write(f'''<?xml version="1.0"?><COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><asset><unit meter="0.01"/><up_axis>Z_UP</up_axis></asset>
    <library_geometries><geometry id="g"><mesh><source id="p"><float_array id="pa" count="24">{pos}</float_array></source><vertices id="v"><input semantic="POSITION" source="#p"/></vertices>
    <triangles count="12"><input semantic="VERTEX" source="#v" offset="0"/><p>{idx}</p></triangles></mesh></geometry></library_geometries>
    <library_visual_scenes><visual_scene id="s"><node><translate>100 0 0</translate><instance_geometry url="#g"/></node></visual_scene></library_visual_scenes><scene><instance_visual_scene url="#s"/></scene></COLLADA>''')
    def ch(cid, body):
        return struct.pack('<HI', cid, 6 + len(body)) + body
    mesh=ch(0x4110,struct.pack('<H',8)+V.astype('<f4').tobytes())+ch(0x4120,struct.pack('<H',12)+b''.join(struct.pack('<4H',*t,0) for t in F))
    obj=ch(0x4000,b'Kube\0'+ch(0x4100,mesh))
    open(d+'/k.3ds','wb').write(ch(0x4D4D,ch(0x3D3D,obj)))
    return d

