# blender -b game.blend --python dump.py -- out.npz : every mesh as plain numbers, in metres
import bpy,sys,numpy as np
out=sys.argv[sys.argv.index('--')+1]; D={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data; n=o.name; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]; D[n+'/v']=v
    ls=np.empty(len(me.polygons),int); lt=ls.copy(); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li)
    D[n+'/ls'],D[n+'/lt'],D[n+'/li']=ls,lt,li
    e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',e); D[n+'/e']=e.reshape(-1,2)
    if me.uv_layers: u=np.empty(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv',u); D[n+'/uv']=u.reshape(-1,2)
    cn=np.empty(len(me.loops)*3,dtype=np.float32); me.corner_normals.foreach_get('vector',cn); D[n+'/cn']=cn.reshape(-1,3)
    for a in ('layer','panel','kind'):
        if a in me.attributes and me.attributes[a].domain=='FACE': k=np.empty(len(me.polygons),int); me.attributes[a].data.foreach_get('value',k); D[n+'/'+a]=k
    if o.vertex_groups:
        W=np.zeros((len(v),8)); B=np.full((len(v),8),-1)
        for q in me.vertices:
            g=sorted(q.groups,key=lambda g:-g.weight)[:8]
            for k,x in enumerate(g): W[q.index,k]=x.weight; B[q.index,k]=x.group
        D[n+'/w'],D[n+'/b']=W,B; D[n+'/g']=np.array([g.name for g in o.vertex_groups])
np.savez(out,**D); print('DUMP',{k:x.shape for k,x in D.items() if k.endswith('/v') or k.endswith('/w')})
