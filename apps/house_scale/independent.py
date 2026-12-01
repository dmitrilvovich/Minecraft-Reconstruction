"""Independent certificate checker: projected texels, physical depths, fresh restricted-domain bounds.
Does not load the native kernel or production ray/texture code. No enumeration on house stages.
"""
from pathlib import Path
import csv,json,math,sys,time
from collections import defaultdict
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'faces'))
from screen_oracle import Painter,FACES,NAMES,OFF,cost
if not __debug__:raise RuntimeError('certification requires Python assertions enabled')
NUM=13;V=16;INF=2**48
STATE=np.repeat(np.arange(NUM),np.diff(OFF));MBIT=1<<STATE;VB=1<<np.arange(V)
EXT=np.array([sum(1<<i for i,s in enumerate(STATE) if mask&(1<<int(s))) for mask in range(8192)],'int32')
read=lambda p:json.loads(Path(p).read_bytes())
def put(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def image(p):return np.array(Image.open(p).convert('RGB'))
def vals(m):return [i for i in range(NUM) if m&(1<<i)]
class Ref:
    def __init__(self,assets,cfg,gains,mode,bg,obs):
        self.cc=cfg['cells'];self.n=n=len(self.cc);x,y,w,h=cfg['working_rectangle'];self.crop=np.s_[y:y+h,x:x+w]
        self.bg=bg;self.obs=obs;safe=np.ones(65536,bool);self.data=[]
        for a in range(0,n,5):
            seg=self.cc[a:a+5];p=Painter(assets,dict(cfg,cells=seg)).layers(gains,mode)
            safe &=p.mask.ravel()
            for c in range(len(seg)):
                ix=np.flatnonzero(p.ge[c,0][0].ravel()>=0);ds=np.stack([p.ge[c,k][1].ravel()[ix] for k in range(3)],1)
                faces=np.stack([p.ge[c,k][0].ravel()[ix] for k in range(3)],1)
                self.data.append((ix,ds,faces,p.rgb[c].reshape(V,-1,3)[:,ix].transpose(1,0,2).copy()))
        self.safe=safe.reshape(256,256);self.mask=np.ones(bg.shape[:2],bool);self.mask[self.crop]=self.safe
        by_pixel=defaultdict(list);self.index=[{} for _ in self.cc]
        for c,(ix,ds,_,_) in enumerate(self.data):
            for j,z in enumerate(ix):
                if not safe[z]:continue
                kinds=np.isfinite(ds[j]);hit=sum(1<<s for s in range(1,13) if kinds[(s-1)%3])
                by_pixel[int(z)].append((float(ds[j,0]),c,hit,float(max(ds[j,kinds])),float(min(ds[j,kinds]))))
                self.index[c][int(z)]=j
        groups=defaultdict(list)
        for z,owners in by_pixel.items():
            owners.sort()
            # Check every legal shape entry orders the cells as their full volume does.
            assert all(left[3]<right[4]-1.e-9 for left,right in zip(owners,owners[1:]))
            groups[tuple((c,hm) for _,c,hm,_,_ in owners)].append(z)
        self.by_pixel=by_pixel;self.active=len(by_pixel);self.maxpath=max(map(len,groups),default=0)
        B=bg[self.crop].reshape(-1,3);O=obs[self.crop].reshape(-1,3)
        nonhit=self.mask.copy();temp=nonhit[self.crop].copy();temp.reshape(-1)[list(by_pixel)]=False;nonhit[self.crop]=temp
        self.constant=int(cost(bg[nonhit],obs[nonhit]).sum())
        G=len(groups);L=max(1,self.maxpath);self.I=np.full((G,L),n,'int32');self.H=np.zeros((G,L),'int32');self.P=np.empty(G,'int64')
        self.C=np.zeros((G,L,V),'int64')
        for g,(opts,z) in enumerate(groups.items()):
            self.P[g]=cost(B[z],O[z]).sum()
            for k,(c,hh) in enumerate(opts):
                self.I[g,k]=c;self.H[g,k]=EXT[hh];sel=[self.index[c][i] for i in z]
                self.C[g,k]=cost(self.data[c][3][sel],O[z,None,:]).sum(0)
    def draw(self,states,vs=None):
        n=self.n;depth=np.full(65536,np.inf);own=np.full(65536,-1,'int32');faces=np.full(65536,-1,'int8');r=self.bg[self.crop].copy().reshape(-1,3)
        for c,(s,(ix,z,f,_)) in enumerate(zip(states,self.data)):
            if not s:continue
            k=(s-1)%3;v=z[:,k];take=(v<depth[ix])&self.safe.flat[ix];j=ix[take];own[j]=c;faces[j]=f[take,k];depth[j]=v[take]
        O=self.obs[self.crop].reshape(-1,3);chosen=[]
        for c,(s,(ix,_,_,rgb)) in enumerate(zip(states,self.data)):
            u=own[ix]==c;ii=ix[u];a=rgb[u,int(OFF[s]):int(OFF[s+1])]
            v=int(cost(a,O[ii,None,:]).sum(0).argmin()) if vs is None else vs[c];chosen.append(v);r[ii]=a[:,v]
        full=self.bg.copy();full[self.crop]=r.reshape(256,256,3)
        return int(cost(full[self.mask],self.obs[self.mask]).sum()),chosen,full,own.reshape(256,256),faces.reshape(256,256)
    def owner_ambiguity(self,boxes):
        counts={'pixels_with_multiple_owners':0,'pixels_with_multiple_faces':0,'pixels_with_both_background_and_a_block_possible':0}
        for z,path in self.by_pixel.items():
            owners=set();faces=set()
            for box in boxes:
                for _,c,hit,_,_ in path:
                    m=box[c]
                    for s in vals(m&hit):
                        owners.add(c);faces.add(int(self.data[c][2][self.index[c][z],(s-1)%3]))
                    if not m&~hit:break
                else:owners.add(-1);faces.add(-1)
            counts['pixels_with_multiple_owners']+=len(owners)>1
            counts['pixels_with_multiple_faces']+=len(faces)>1
            counts['pixels_with_both_background_and_a_block_possible']+=-1 in owners and len(owners)>1
        return counts
    def raw(self,d,upper=False):
        # Analyze a fresh box of concrete variants. A single possible cell is paid
        # coherently across all groups which force that owner. Other groups relax independently.
        dom=np.array([*d,65535],'int32');a=dom[self.I];hit=self.H&a;skip=(a&~self.H)!=0
        reach=np.ones(skip.shape,bool);reach[:,1:]=np.logical_and.accumulate(skip[:,:-1],axis=1)
        hp=(hit!=0)&reach;plate=skip.all(1);num=hp.sum(1);fixed=(num==1)&~plate;unknown=(num+plate)>1
        rr,kk=np.nonzero(hp&fixed[:,None]);I=self.I;C=self.C
        fc=np.zeros((self.n+1,V),'int64');np.add.at(fc,I[rr,kk],C[rr,kk])
        allow=(dom[:,None]&VB)!=0;ff=np.where(allow,fc,INF);lo=int(ff[:self.n].min(1).sum()+self.P[num==0].sum())+self.constant
        rr,kk=np.nonzero(hp&unknown[:,None]);ng=self.P.size
        gl=np.where(plate,self.P,INF)
        ok=(hit[rr,kk,None]&VB)!=0
        if len(rr):np.minimum.at(gl,rr,np.where(ok,C[rr,kk],INF).min(1))
        lo+=int(gl[unknown].sum())
        if not upper:return lo
        # One legal fixed variant for each state gives an upper bound on the cost
        # of every completion. Choices are shared across all potentially owned pixels.
        vs=np.zeros_like(allow);mx=np.zeros(self.n+1,'int64')
        for s in range(NUM):
            choices=ff[:,OFF[s]:OFF[s+1]];j=choices.argmin(1);v=choices[np.arange(self.n+1),j];enabled=v<INF
            vs[np.arange(self.n+1)[enabled],(OFF[s]+j)[enabled]]=True;mx=np.maximum(mx,np.where(enabled,v,0))
        hi=self.constant+int(mx[:self.n].sum()+self.P[num==0].sum());gu=np.where(plate,self.P,0)
        if len(rr):np.maximum.at(gu,rr,np.where(ok&vs[I[rr,kk]],C[rr,kk],0).max(1))
        return lo,hi+int(gu[unknown].sum())
    def conditional(self,box,c,s):
        d=EXT[list(box)].copy();out=[]
        for j in range(OFF[s],OFF[s+1]):
            d[c]=1<<j;out.append(self.raw(d))
        return min(out)
def replay(ref,result,trace):
    opt=result['best_cost'];assert result['status']=='CERTIFIED'
    st=[result['initial_domains']];win=[];rejected=removed=closed=prunes=steps=0;start=time.perf_counter()
    # Domain partitions and box volumes below are mathematical integers, never float.
    vol=lambda b:math.prod(int(v).bit_count() for v in b)
    for node in trace:
        b=st.pop().copy()
        for cap,changes in node['steps']:
            assert cap>=opt
            before=b.copy();assert len({i for i,_ in changes})==len(changes)
            for c,m in changes:
                assert m!=b[c] and (m&~b[c])==0
                for s in vals(b[c]&~m):
                    assert ref.conditional(before,c,s)>cap,(c,s,cap,'not a strict removal')
                    removed+=1
                b[c]=m
            rejected+=vol(before)-vol(b);steps+=1
        kind=node['end']
        if kind=='empty':assert vol(b)==0;prunes+=1;continue
        if kind=='split':
            c=node['cell'];ss=node['order'];assert sorted(ss)==vals(b[c]) and len(ss)>1
            st.extend(b[:c]+[1<<s]+b[c+1:] for s in reversed(ss));continue
        l,u=ref.raw(EXT[b],upper=True)
        if kind=='prune':
            if l<node['lo']:l=max(l,max(min(ref.conditional(b,c,s) for s in vals(m)) for c,m in enumerate(b)))
            assert l>=node['lo']>node['cutoff']>=opt;prunes+=1;rejected+=vol(b);continue
        assert kind=='uniform' and l==u==node['value'] and l>=opt,(kind,l,u,node)
        closed+=vol(b)
        if l==opt:win.append(b)
    assert not st and len(trace)==result['nodes'] and prunes==result['pruned_nodes'] and removed==result['strictly_removed_values']
    assert closed+rejected==vol(result['initial_domains'])==int(result['initial_worlds'])
    assert win==result['boxes'] and sum(vol(b) for b in win)==int(result['optimal_scene_count'])
    marg=[0]*ref.n
    for b in win:
        for c,m in enumerate(b):marg[c]|=m
    assert marg==result['supported_masks'] and result['root_lower']<=opt<=result['root_search_upper']
    return dict(visited_nodes=len(trace),strict_domain_values_verified=removed,reduction_rounds=steps,strict_node_prunes=prunes,
                partition_worlds=str(closed+rejected),rejected_worlds=str(rejected),closed_worlds=str(closed),optimum_boxes=len(win),certificate_seconds=time.perf_counter()-start)
def audit(assets,fixture,run,out):
    out.mkdir(parents=True,exist_ok=False);t=time.perf_counter();r=read(run/'result.json');trace=read(run/'trace.json')
    inp=fixture/'input';cfg=read(inp/'board.json');bg=image(inp/'empty.png');obs=image(inp/'target.png')
    ref=Ref(assets,cfg,read(inp/'gains.json'),r['method'],bg,obs)
    assert np.array_equal(np.array(Image.open(run/'mask.png'))>0,ref.mask)
    assert r['max_owners']==ref.maxpath and r['active_pixels']==ref.active and r['groups']==len(ref.P)
    val,vs,wp,wo,wf=ref.draw(r['witness']);assert val==r['best_cost'] and vs==r['variants']
    assert np.array_equal(wp[ref.mask],image(run/'witness.png')[ref.mask]) and np.array_equal(wo+1,np.array(Image.open(run/'owners.png')))
    pp=replay(ref,r,trace)
    truth=read(fixture/'truth.json')['states'];tv,tvs,tp,to,tf=ref.draw(truth)
    in_set=any(all(m>>s&1 for m,s in zip(b,truth)) for b in r['boxes'])
    assert in_set==(tv==val);marg=r['supported_masks'];counts=[m.bit_count() for m in marg]
    same=[s==t for s,t in zip(r['witness'],truth)];rows=[]
    for i,(xyz,m,s,ww) in enumerate(zip(cfg['cells'],marg,truth,r['witness'])):
        rows.append([i,*xyz,NAMES[s],NAMES[ww],int((to==i).sum()),int((wo==i).sum()),m,m.bit_count(),'|'.join(NAMES[q] for q in vals(m))])
    with (out/'cells.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['cell','x','y','z','generating_state','witness_state','generating_scored_first_hit_pixels','witness_scored_first_hit_pixels','supported_bitmask','number_of_states','exact_supported_states']);w.writerows(rows)
    seen=set(map(int,np.unique(to)))-{-1};uni={i for i,v in enumerate(counts) if v==1}
    fr=(to>=0);hit=ref.mask.copy();hit[ref.crop]&=fr;hit[:ref.crop[0].start]=False;hit[ref.crop[0].stop:]=False;hit[:,:ref.crop[1].start]=False;hit[:,ref.crop[1].stop:]=False
    pp.update(ref.owner_ambiguity(r['boxes']));pp.update(generating_cost=tv,witness_cost=val,truth_is_optimal=in_set,unique_cells=len(uni),partial_cells=sum(1<k<13 for k in counts),unrestricted_cells=counts.count(13),
              unique_states_correct=sum(same[i] for i in uni),representative_matches_all_cells=sum(same),scored_visible_generating_blocks=len(seen),
              scored_visible_generating_blocks_unique=len(uni&seen),representative_matches_visible=sum(same[i] for i in seen),
              generating_foreground_pixels=int(fr.sum()),first_hit_owner_mismatch_pixels=int((wo!=to).sum()),first_hit_face_mismatch_pixels=int((wf!=tf).sum()),
              scored_rgb_mismatch_pixels=int((np.any(wp!=obs,axis=2)&ref.mask).sum()),foreground_rgb_mae=float(np.abs(wp[hit].astype(float)-obs[hit]).mean()) if hit.any() else None,
              marginal_product=str(math.prod(counts)),audit_seconds=time.perf_counter()-t)
    put(out/'audit.json',pp);print(out,pp['unique_cells'],pp['truth_is_optimal'],round(pp['audit_seconds'],2),flush=True)
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser()
    for k in ('assets','fixture','run','out'):a.add_argument('--'+k,type=Path,required=True)
    v=a.parse_args();audit(v.assets,v.fixture,v.run,v.out)
