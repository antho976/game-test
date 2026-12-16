import sys,os; sys.path[:0]=[os.environ['G']+'/Art/Animation',os.environ['M']]
import numpy as np, three, wear, measure, rig, layer
from rig import slerp
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
r=three.r; W=wear.Wear(r); i=r.ix; lr,lp=three.new_talk(); raw=three.grip(lr,lp); z=lambda a,s:r.fk(a,lp)[1][:,i['hand_'+s],2]
out=None
for weight in (.25,):
    a,told=W.settle_arms(lr,lp,(74,4,-10),weight=weight); print('weight',weight,told); T=len(lr); at=np.arange(0,T,4); c=lr.copy()
    for s in 'lr':
        bones=[i[b+s] for b in('upperarm_','lowerarm_')]; need=np.ones(len(at)); grid=np.linspace(0,1,6)
        D=[]
        for w in grid:
            x=lr.copy()
            for b in bones: x[:,b]=slerp(lr[:,b],a[:,b],np.full(T,w))
            _,d=W.clip(x,lp,4); D.append(np.maximum(d['hand_'+s],d['sleeve_'+s]))
        D=np.array(D); best=D.min(0); need=np.array([grid[np.argmax(D[:,k]<=max(1.5,best[k]+.5))] for k in range(len(at))]); w=np.interp(np.arange(T),at,need); w=gaussian_filter1d(maximum_filter1d(w,9,mode='nearest'),7,mode='nearest'); print(' ',s,'needs',need.round(1).tolist())
        for b in bones: c[:,b]=slerp(lr[:,b],a[:,b],w)
    c,deg=W.keep_out(layer.clean(c),lp,wide=15,soft=7,gap=-1.2); t,d=W.clip(c,lp,3); h=three.grip(c,lp); v=lambda x:np.linalg.norm(np.diff(x,axis=0),axis=1)
    print('  rest',deg,{n:f'{x.max():.1f} {100*(x>1).mean():.0f}%' for n,x in d.items() if n!='collar'},'alike',np.corrcoef(v(raw),v(h))[0,1].round(3),'top of hands raw',[z(lr,s).max().round() for s in 'lr'],'now',[z(c,s).max().round() for s in 'lr'],measure.check(r,c,lp),flush=True); np.savez(f'{three.NEW}talk3.npz',lr=c,lp=lp)
