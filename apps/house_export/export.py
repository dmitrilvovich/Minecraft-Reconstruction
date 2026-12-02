"""Export a single certified observation. Inputs are the sealed solver output and a truth-free proof."""
import argparse,gzip,hashlib,json,math,struct
from pathlib import Path

SEAL='eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'
PROOFS='22fb3e6b3028279de1ddd75090605989d7c159a5134ae7843d7cd31d478afe9b'
BOARD='b2ccb2f0fdafceaa33aa3449d38e4dce50d51f4ded456b0e3dcee69796a5e64a'
DATA_VERSION=5023  # locked Java 26.3 version.json
M=(1<<13)-1
ROLES={'a':'open','b':'filled'}
PREFIX='four/footprint/'
def must(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def read_checked(path,digest):
    data=path.read_bytes();must(sha(data)==digest,str(path)+' hash mismatch');return json.loads(data)
def put(path,obj):path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def nbtstr(s):
    # Names, keys and enumerated properties are ASCII: UTF-8 and Java modified UTF-8 coincide.
    b=s.encode('ascii');return struct.pack('>H',len(b))+b
def tag(k,name,payload):return bytes([k])+nbtstr(name)+payload
def integer(n):return struct.pack('>i',n)
def listof(k,items):return bytes([k])+integer(len(items))+b''.join(items)
def ints(points):return listof(3,[integer(i) for i in points])
def compound(*tags):return b''.join(tags)+b'\0'
def state_tag(state):
    name,sep,tail=state.partition('[')
    tags=[tag(8,'Name',nbtstr('minecraft:'+name))]
    if sep:
        must(tail.endswith(']'),'bad state');props=dict(x.split('=',1) for x in tail[:-1].split(','))
        must(name.endswith('_slab') and props.get('type') in ('top','bottom') and props.get('waterlogged')=='false','bad slab')
        tags.append(tag(10,'Properties',compound(*(tag(8,k,nbtstr(v)) for k,v in sorted(props.items())))))
    return compound(*tags)
def template(size,ledger,records):
    # Use only states actually present. Explicit air clears; omitted positions are not blocks in the template.
    ids=sorted({s for pos,s in records});pid={s:i for i,s in enumerate(ids)}
    blocks=[compound(tag(9,'pos',ints(pos)),tag(3,'state',integer(pid[s]))) for pos,s in records]
    root=compound(tag(3,'DataVersion',integer(DATA_VERSION)),tag(9,'size',ints(size)),
                  tag(9,'palette',listof(10,[state_tag(ledger[s]) for s in ids])),
                  tag(9,'blocks',listof(10,blocks)),tag(9,'entities',listof(10,[])))
    return gzip.compress(tag(10,'',root),mtime=0)
def export(board,manifest,proofs,blind,target,out):
    m=read_checked(manifest,SEAL);cfg=read_checked(board,BOARD);proof=read_checked(proofs,PROOFS)
    key=PREFIX+target;rpath=key+'/results.json'
    ledger=read_checked(blind/'run.json',m['run.json'])['ledger']
    q=read_checked(blind/rpath,m[rpath])['all'];p=proof[key]['all']
    must(len(ledger)==len(set(ledger))==13 and ledger[0]=='air','palette')
    cells=cfg['cells'];n=len(cells)
    must(n==150 and len({tuple(c) for c in cells})==n,'board')
    must(q['initial_domains']==[M]*n and int(q['initial_worlds'])==13**n,'non-free initial board')
    must(q['status']==p['status']=='CERTIFIED' and q['complete_optimum_set'] and q['global_lower']==q['best_cost']==p['witness_upper'],'uncertified')
    must(not q['frontier'] and q['open_boxes']==p['open_boxes']==0 and int(p['frontier_worlds'])==0 and int(p['checked_worlds'])==13**n and int(p['closed_worlds'])+int(p['rejected_worlds'])==13**n,'proof coverage')
    w=q['witness'];boxes=q['boxes'];support=q['supported_masks']
    must(len(support)==len(w)==n and all(0<=v<13 for v in w),'witness')
    must(boxes and all(len(b)==n and all(0<x<=M for x in b) for b in boxes),'boxes')
    must(any(all(mask&(1<<s) for mask,s in zip(box,w)) for box in boxes),'witness is not a joint optimum')
    must(sum(math.prod(m.bit_count() for m in b) for b in boxes)==int(q['optimal_scene_count']),'count')
    must(all(any(not x&y for x,y in zip(b,c)) for j,b in enumerate(boxes) for c in boxes[:j]),'overlapping boxes')
    for i,s in enumerate(support):
        u=0
        for b in boxes:u|=b[i]
        must(s==u,'incorrect marginal')
    origin=[min(c[j] for c in cells) for j in range(3)];size=[max(c[j] for c in cells)-origin[j]+1 for j in range(3)]
    must(math.prod(size)==n,'sparse board')
    loc=[[v-a for a,v in zip(origin,c)] for c in cells];data={}
    out.mkdir(parents=True,exist_ok=False);name=ROLES[target]
    for kind in ('supported','witness'):
        items=[(pos,s) for pos,s,mask in zip(loc,w,support) if kind=='witness' or mask.bit_count()==1]
        native=template(size,ledger,items);filename=name+'_'+kind+'.nbt';(out/filename).write_bytes(native)
        air=sum(s==0 for pos,s in items);data[kind]=dict(file=filename,sha256=sha(native),listed=len(items),nonair=len(items)-air,air=air,omitted=n-len(items))
    put(out/(name+'.json'),dict(target=target,profile='four',sampler='footprint',hypothesis='all',certificate=p['status'],
        best_cost=q['best_cost'],optimal_worlds=q['optimal_scene_count'],origin_xyz=origin,size_xyz=size,DataVersion=DATA_VERSION,
        seal=SEAL,proofs_sha256=PROOFS,board_sha256=BOARD,result_file=rpath,result_sha256=m[rpath],ledger_sha256=m['run.json'],
        templates=data,state_ledger=ledger,joint_boxes=boxes,semantics='Supported omits every ambiguous position; witness uses the complete pre-audit assignment, including air. Texture variants are scoring metadata, not Minecraft states.',
        cells=[dict(id=i,local_xyz=loc[i],original_xyz=cells[i],supported_mask=s,possible_states=[ledger[j] for j in range(13) if s&(1<<j)],witness=ledger[w[i]]) for i,s in enumerate(support)]))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('board','manifest','proofs','blind','out'):ap.add_argument('--'+k,required=True,type=Path)
    ap.add_argument('--target',choices=ROLES,required=True);a=ap.parse_args();export(a.board,a.manifest,a.proofs,a.blind,a.target,a.out)
