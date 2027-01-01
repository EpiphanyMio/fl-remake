"""Standalone FL Studio candidate writer, adapted from EpiphanyMio FL Sample Remake v1.
Only supplied slices and events. Requires a genuine user-installed FL Studio 20 Basic template.
Does not launch FL, fetch audio, download plugins, or overwrite projects.
"""
from pathlib import Path
import argparse, hashlib, json, math, os, re, shutil, struct, tempfile, zipfile
from collections import defaultdict

def read(f):
    if not f.is_file() or not 22<=f.stat().st_size<=64*1024*1024:raise ValueError("Missing, empty or oversized FLP")
    b=f.read_bytes()
    if len(b)<22 or b[:4]!=b"FLhd" or b[4:10]!=bytes([6,0,0,0,0,0]) or b[14:18]!=b"FLdt" or len(b)!=22+int.from_bytes(b[18:22],"little"):
        raise ValueError("Invalid FLP header/length")
    i=22;ev=[]
    while i<len(b):
        n=b[i];i+=1
        if n<192:l=1<<(n//64)
        else:
            l=j=0
            while True:
                if i>=len(b) or j>35:raise ValueError("Invalid FLP event size")
                c=b[i];i+=1;l|=(c&127)<<j;j+=7
                if c<128:break
        if i+l>len(b):raise ValueError("Truncated FLP event")
        ev.append((n,b[i:i+l]));i+=l
    return b[:18],ev

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

COLS={}
titles=[]

def enc(n, v):
    if isinstance(v, str):
        v = (v + "\0").encode("utf-16le")
    if isinstance(v, int):
        v = v.to_bytes(1 << (n // 64), "little")
    h = bytes([n])
    if n >= 192:
        l = len(v)
        while l > 127:
            h += bytes([(l & 127) + 128])
            l >>= 7
        h += bytes([l])
    return h + v

def u(n):
    return n.to_bytes(4, "little")

def color(x):
    return int.from_bytes(bytes.fromhex(x), "little")
def drive(path,tr,inline=False):
    head,e=base
    E=[(n,{156:round(bpm*1000),9:1,194:title,30:0,146:0}.get(n,v))
       for n,v in e[:25] if n!=231]
    E[-2:-2]=[(231,"%02d  %s"%(i+1,n)) for i,n in enumerate(titles)]
    blocks=defaultdict(list)
    chans=[];names=[];pats=[];clips=[]
    for j,t in enumerate(tr):
        lid=t['j']
        vals={64:j,21:0,203:t['name'],128:color(t['color']),22:lid+1,145:lid,143:3,
              196:Path(t['path']).name if inline else t['path']}
        for n,v in e[28:70]:
            if n==219:v=v[:4]+u(t['vol'])+v[8:]
            chans.append((n,vals.get(n,v)))
        chans.append((135,60))
        pos,d,k,vel=t['notes'][0]
        anchor=pos//1536*1536
        blocks[lid,anchor].append((pos-anchor,j,d,k,vel))
    for (lid,start),ns in sorted(blocks.items()):
        ind=len(pats)+1
        length=max(p+d for p,j,d,k,vel in ns)
        data=b''.join(struct.pack('<IHHIHH8B',p,0x4000,j,d,k,0,120,0,64,0,64,vel,128,128)
                      for p,j,d,k,vel in ns)
        pats.append([(65,ind),(224,data)])
        names.extend([(65,ind),(193,titles[lid]+"   %03d"%(1+start//384)),
                      (150,color(COLS[titles[lid]])),(157,4294967295),(158,4294967295)])
        clips.append((start,20480+ind,length,lid))
    E.extend(a for pair in pats for a in pair)
    E.extend(e[25:28])
    E.extend(chans)
    E.extend(names)
    E.extend(e[196:199])
    pl = b"".join(
        struct.pack(
            "<IHHIHHHH4Bii",
            p,
            20480,
            idx,
            d,
            499 - i,
            0,
            120,
            64,
            64,
            100,
            128,
            128,
            -1 if idx >= 20480 else -1082130432,
            -1 if idx >= 20480 else -1082130432,
        )
        for p, idx, d, i in sorted(clips)
    )
    E.append((233, pl))
    for bar, label in marks.items():
        E.extend([(148, bar * 384), (33, 4), (34, 4), (205, label)])
    for i, (n, v) in enumerate(e[200:700]):
        if i >= len(titles):
            E.append((n, v))
            continue
        enabled = True
        v = (
            v[:4]
            + u(color(list(COLS.values())[i]))
            + v[8:12]
            + bytes([int(enabled)])
            + struct.pack("<f", 0.71)
            + v[17:]
        )
        E.extend([(238, v), (239, titles[i])])
    ins = -1
    for n, v in e[700:]:
        if n == 236:
            ins += 1
            if 1 <= ins <= len(titles):
                E.extend(
                    [(149, color(list(COLS.values())[ins - 1])), (204, titles[ins - 1])]
                )
        E.append((n, v))
    data = b"".join(enc(*a) for a in E)
    path.write_bytes(
        head[:10] + len(tr).to_bytes(2, "little") + head[12:] + u(len(data)) + data
    )

def template():
    global base
    base=h,e=read(basic)
    ids=[n for n,v in e[28:70]]
    header=[n for n,v in e[:25]]
    if (
        len(e)<701 or not e[0][1].startswith(b'20.')
        or header.count(156)!=1 or header.count(9)!=1
        or any(ids.count(n)!=1 for n in (64,21,203,128,22,145,143,196,219))
        or any(len(v)<8 for n,v in e[28:70] if n==219)
        or sum(n==236 for n,v in e[700:])<7 or int.from_bytes(h[12:14], "little") != 96
        or any(
            e[i][0] != n
            for i, n in {
                0: 199,
                24: 216,
                25: 226,
                27: 226,
                28: 64,
                63: 218,
                69: 196,
                196: 99,
                198: 36,
                199: 233,
                700: 100,
            }.items()
        )
        or not all(n == 238 and len(v) == 66 for n, v in e[200:700])
    ):
        raise ValueError(
            "Unsupported Basic.flp event layout. Supply compatible FL20 Data folder."
        )
    print("Template structure:", basic.name, "(layout match; actual FL playback not checked)")


def local(job,rel):
    p=job/rel
    if p.resolve(strict=True)!=p:raise ValueError(f'Unexpected symlink: {rel}')
    return p

def checked_text(x,limit):
    return isinstance(x,str) and 0<len(x)<=limit and x.isprintable() and bool(x.strip())

def asint(x):return type(x) is int

def publish_file(source,target):
    # Never replace an earlier session, including a destination created during this build.
    with source.open('rb') as src:
        dst=target.open('xb')
        try:
            with dst:shutil.copyfileobj(src,dst,256*1024)
        except BaseException:
            target.unlink();raise

def write_project(args):
    global basic,COLS,titles,bpm,bars,title,marks
    if not args.rights_confirmed:raise ValueError("Confirm use of supplied/authorized material")
    job=Path(args.job).resolve(strict=True)
    if not job.is_dir():raise ValueError('Job must be a prepared directory')
    basic=discover(args)
    if not args.confirm_local_template:raise ValueError(f'Check installed FL20 template {basic} then pass --confirm-local-template')
    if not basic.is_file() or basic.stat().st_size>64*1024*1024:raise ValueError('Invalid template file or size')
    template_hash=sha(basic)
    if args.data and not Path(args.data).is_dir():raise ValueError('Supplied FL Data directory is unavailable')
    template()
    if sha(basic)!=template_hash:raise ValueError('Template changed during read')
    local(job,'publish');local(job,'work');local(job,'publish/Sounds')
    prepared=load(local(job,'work/prepared.json'))
    hashes={p:sha(local(job,p)) for p in ('song.json','events.json','work/input.json','work/ref.wav','work/dry.wav')}
    if prepared['hashes']!=hashes:raise ValueError('Prepared job changed. Prepare again in a new directory')
    c=load(local(job,'song.json'));tr=load(local(job,'events.json'));prov=load(local(job,'work/input.json'))
    if c.get('source_kind')!='supplied_audio_only':raise ValueError('Build only from a prepared Lite session')
    if not asint(c['bars']) or type(c['bpm']) not in (int,float):raise ValueError('Invalid grid')
    bpm=float(c['bpm']);bars=c['bars'];title=c['title']
    if not checked_text(title,240):raise ValueError('Invalid project title')
    title=title[:100]
    if not math.isfinite(bpm) or not 40<=bpm<=300 or not 1<=bars<=4094:raise ValueError("Invalid grid")
    marks={int(k):v for k,v in c["marks"].items()}
    if 0 not in marks or any(k<0 or k>=bars or not checked_text(v,80) for k,v in marks.items()):raise ValueError("Invalid markers")
    if c.get("copies"):raise ValueError("Do not fill or reconstruct missing sections")
    labels=c["labels"];colors=c["colors"]
    if not isinstance(labels,list) or not 1<=len(labels)<=6 or len(colors)!=len(labels) or any(not checked_text(x,60) for x in labels) or len({x.casefold() for x in labels})!=len(labels) or any(not isinstance(x,str) or not re.fullmatch("[0-9a-fA-F]{6}",x) for x in colors):raise ValueError("Invalid track labels/colors")
    COLS=dict(zip(labels,colors));titles=list(COLS)
    if not isinstance(tr,list) or not 1<=len(tr)<=4094:raise ValueError("Sampler channel budget exceeded")
    mapping=prov['mapping']
    if c['version']!='1.2.0' or c['sample_rate']!=44100 or round(bpm,3)!=bpm:raise ValueError('Reprepare using Lite 1.2')
    if not isinstance(mapping,list) or len(mapping)!=len(tr):raise ValueError('Incomplete prepared slice manifest')
    timeline(c,tr,mapping)
    expected={m['file']:m for m in mapping}
    if len(expected)!=len(mapping):raise ValueError('Duplicate prepared slice path')
    if hashes['work/ref.wav']!=prov['reference_wav_sha256'] or hashes['work/dry.wav']!=prov['dry_sha256']:
        raise ValueError('Comparison WAV differs from prepared version')
    bank=job/'publish'/'Sounds';files={};seen=set()
    for t in tr:
        rel=t["path"]
        # Only literal relative files in this job may be used. Do not follow moved/symlinked banks.
        if not isinstance(rel,str) or not re.fullmatch(r'publish/Sounds/[0-9]{2}_[0-9]{4}\.wav',rel) or rel not in expected or rel in seen:raise ValueError("Unexpected or duplicated prepared sample path")
        seen.add(rel);p=local(job,rel)
        if not p.is_file() or p.parent!=bank:raise ValueError("Sample outside prepared bank")
        digest=sha(p);m=expected[rel]
        if digest!=m['sha256']:raise ValueError(f'Prepared WAV changed: {p.name}; prepare a fresh session from your supplied source')
        t["path"]=str(p)
        if not checked_text(t['name'],120) or not isinstance(t['color'],str) or not re.fullmatch("[0-9a-fA-F]{6}",t['color']):raise ValueError("Invalid channel name/color")
        j=t['j']
        if not asint(j) or not 0<=j<len(titles) or m['track']!=titles[j] or not asint(t.get('root')) or not 0<=t['root']<=127 or not asint(t['vol']) or not 0<=t['vol']<=16000:raise ValueError("Invalid channel")
        if t.get('audio') or t.get('pitched'):raise ValueError("Unexpected advanced channel in Lite")
        if not isinstance(t["notes"],list) or len(t['notes'])!=1:raise ValueError("Expected one trigger per prepared slice")
        nt=t['notes'][0]
        if not isinstance(nt,list) or len(nt)!=4 or not all(asint(x) for x in nt):raise ValueError('Invalid note')
        pos,d,key,vel=nt
        if not (0<=pos<384*bars and 0<d<=384*bars-pos and 0<=key<=127 and 1<=vel<=127):raise ValueError("Invalid or out-of-range note")
        files[p.name]=digest
    if any(c.get(k) for k in ('curves','plugins','eq','levels')):raise ValueError("Mix automation is not part of this writer")
    dest=job/"publish"/"Remake.flp";portable=job/"work"/"Remake.flp";receipt=job/"work"/"build.json"
    package=job/'Remake.zip'
    if any(os.path.lexists(p) for p in [package,dest,portable,receipt,job/"publish"/"Remake.wav"]):raise FileExistsError("Build requires a new revision; preserve old projects")
    with tempfile.TemporaryDirectory(dir=job/'work',prefix='.candidate-') as td:
        stage=Path(td);main=stage/'local.flp';alt=stage/'portable.flp';report=stage/'build.json'
        for inline,path in [(False,main),(True,alt)]:
            drive(path,tr,inline);h,e=read(path)
            if int.from_bytes(h[10:12],'little')!=len(tr) or sum(n==64 for n,v in e)!=len(tr) or any(len(v)%24 for n,v in e if n==224) or sum(len(v)//24 for n,v in e if n==224)!=len(tr):raise ValueError("FLP event mismatch")
            verify(e,tr,inline)
        hashes['publish/Remake.flp']=sha(main);hashes['work/Remake.flp']=sha(alt)
        bundle=stage/'Remake.zip'
        archive_members=archive(job,bundle,alt,files)
        dump(report,dict(status='candidate-structure-verified-not-opened-or-rendered',
             files=files,hashes=hashes,template_sha256=template_hash,channels=len(tr),notes=len(tr),
             absolute_candidate='publish/Remake.flp',portable_source='work/Remake.flp',
             portable_open='Remake.zip',archive_members=archive_members,
             archive='Remake.zip',archive_sha256=sha(bundle),native_open=False,native_render=False))
        committed=[]
        try:
            for source,target in ((main,dest),(alt,portable),(bundle,package),(report,receipt)):
                publish_file(source,target);committed.append(target)
        except BaseException:
            for target in reversed(committed):target.unlink()
            raise
    print('Structural candidate:',package,'Receipt:',receipt,'Native open/render untested.')

def discover(args):
    if args.template:
        p=Path(args.template)
        if p.name.lower()!='basic.flp':raise ValueError('Select installed Basic.flp')
        return p.resolve(strict=True)
    roots=[Path(args.data)] if args.data else [
        Path('/Applications/FL Studio 20.app/Contents/Resources/FL/Data'),
        Path('/Applications/FL Studio 20.app/Contents/Resources/Data'),
        Path.home()/'Documents/Image-Line/FL Studio']
    if not args.data and os.name=='nt':
        roots.extend(Path(os.environ[k])/'Image-Line/FL Studio 20/Data'
                     for k in ('ProgramFiles','ProgramFiles(x86)') if k in os.environ)
    found={p.resolve() for root in roots for folder in ('Templates/Minimal','Templates','Projects/Templates/Minimal')
           if (p:=root/folder/'Basic.flp').is_file()}
    if len(found)!=1:raise ValueError('Specify --template PATH/Basic.flp from installed FL20. Found '+str(sorted(map(str,found))))
    return found.pop()

def grid_frame(tick,bpm):
    # Exact nearest-even sample boundary; an accepted FL tempo is an integer milli-BPM.
    q,r=divmod(tick*60*44100*1000,96*round(bpm*1000))
    den=96*round(bpm*1000)
    return q+int(2*r>den or (2*r==den and q%2==1))

def timeline(c,tr,mapping):
    n=c['source_frames']
    if c['ppq']!=96 or c['meter']!='4/4' or c['segmentation'] not in ('bar','transient'):raise ValueError('Invalid grid')
    if not asint(n) or not grid_frame((bars-1)*384,bpm)<n<=grid_frame(bars*384,bpm):raise ValueError('Wrong duration')
    size,extra=divmod(len(tr),len(titles))
    if extra or not bars<=size<=2*bars:raise ValueError('Wrong lane count')
    for lane,label in enumerate(titles):
        tick=0
        for i in range(size):
            idx=lane*size+i
            t=tr[idx];m=mapping[idx]
            pos,d,key,v=t['notes'][0]
            start=grid_frame(tick,bpm);end=min(n,grid_frame(tick+d,bpm))
            if tick%384 and (c['segmentation']=='bar' or tick%24 or not 96<=tick%384<=288):
                raise ValueError('Invalid subdivision')
            if end<n and (tick+d)%384 and tick%384:raise ValueError('Too many subdivisions')
            if end==n and grid_frame(tick+d-1,bpm)>=n:raise ValueError('Invalid final duration')
            if (t['j']!=lane or pos!=tick or d<=0 or (tick%384)+d>384 or start>=end
                or (key,v,t['root'],t['vol'])!=(60,100,60,12800)
                or t['path']!=f'publish/Sounds/{lane+1:02d}_{i+1:04d}.wav'
                or (m['file'],m['track'],m['bar'],m['start_frame'],m['end_frame'])!=(t['path'],label,tick//384+1,start,end)
                or (lane and tr[i]['notes']!=t['notes'])):raise ValueError('Misaligned timeline')
            tick+=d
        if end!=n:raise ValueError('Missing tail')

def verify(e,tr,inline):
    def values(tag):return [v for n,v in e if n==tag]
    def ints(tag):return [int.from_bytes(v,'little') for v in values(tag)]
    for tag in (239,204):
        if values(tag)[:len(titles)]!=[(s+chr(0)).encode('utf-16le') for s in titles]:
            raise ValueError('Playlist or mixer labels differ')
    if (ints(156)!=[round(bpm*1000)] or ints(9)!=[1] or ints(64)!=list(range(len(tr)))
        or ints(22)!=[t['j']+1 for t in tr] or len(values(238))!=500):
        raise ValueError('Tempo, transport, channel or mixer mismatch')
    paths=[Path(t['path']).name if inline else t['path'] for t in tr]
    if values(196)!=[(p+chr(0)).encode('utf-16le') for p in paths]:raise ValueError('Wrong sampler order')
    patterns={int.from_bytes(e[i-1][1],'little'):v for i,(tag,v) in enumerate(e) if tag==224 and e[i-1][0]==65}
    pl,=values(233)
    seen=set();used=set()
    for start,base_id,idx,length,row,*_ in struct.iter_unpack('<IHHIHHHH4Bii',pl):
        pid=idx-20480
        if base_id!=20480 or pid in used:raise ValueError('Duplicate or invalid playlist item')
        used.add(pid)
        for p,flags,j,d,k,_,a,b,c,f,g,vel,h,i in struct.iter_unpack('<IHHIHH8B',patterns[pid]):
            if j in seen or row!=499-tr[j]['j'] or p+d>length or [start+p,d,k,vel]!=tr[j]['notes'][0]:
                raise ValueError('Playlist playback mismatch')
            seen.add(j)
    if len(seen)!=len(tr) or used!=set(patterns):raise ValueError('Incomplete playlist')

def archive(job,bundle,alt,files):
    # Native FL project ZIP: project and uniquely named WAVs at the archive root.
    # Keep A/B and provenance in the local job; never package them as playback samples.
    members={'Remake.flp':sha(alt),**files}
    with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
        z.write(alt,'Remake.flp')
        for name in files:z.write(local(job,'publish/Sounds/'+name),name)
    with zipfile.ZipFile(bundle) as z:
        if z.namelist()!=list(members) or z.testzip() is not None:raise ValueError('Bad archive')
        for p,h in members.items():
            with z.open(p) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise ValueError('Bad archive member '+p)
    return members

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--job',required=True)
    p.add_argument('--template',help='Genuine Basic.flp from installed FL Studio 20')
    p.add_argument('--data',help='Installed FL Data folder')
    p.add_argument('--rights-confirmed',action='store_true')
    p.add_argument('--confirm-local-template',action='store_true')
    try:write_project(p.parse_args())
    except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError,OverflowError,struct.error,zipfile.BadZipFile) as e:
        p.exit(2,f'Native build pending for this attempt: {e}\n')
if __name__=='__main__':main()
