import sys,os,json; sys.path.insert(0,os.environ['G']+'/Art/Animation')
from three import *
out={}
for k,f in (("ReachOld",31),("ReachNew",30),("ReachWorn",30)):
    a=np.load(f"{make.OUT}/final/Elias/T{k}.npz"); lr,lp=a['lr'].astype(float),a['lp'].astype(float); G,Q=r.fk(lr,lp); h=i['hand_r']; g=Q[:,h]+np.einsum('tij,j->ti',G[:,h],r.grip['r']); tr=[]
    for t in range(len(lr)):
        R=np.eye(3) if t<f else G[t,h]@G[f,h].T; p=g[min(max(t,f),len(lr)-1)] if t>=f else g[f]; up=R@np.array([0,0,1.]); x=R@np.array([1.,0,0]); tr.append([*rig.flip_p(p).tolist(),*rig.flip_p(up).tolist(),*rig.flip_p(x).tolist()])
    out[k]=tr; print(k,'touch at',np.round(tr[f][:3],1),'end',np.round(tr[-1],2))
json.dump(out,open(rig.ROOT+'/Saved/AnimFbx/new/bottle.json','w'))
