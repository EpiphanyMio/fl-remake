"""Inspect and slice only supplied, synchronized local audio (Python 3.11+).
No network, source edits, or inferred musical material.
"""
import argparse, contextlib, hashlib, json, math, os, subprocess, tempfile, unicodedata
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

R=44100
CHUNK=65536
COLORS="e48556 f7af62 56c6b5 52a7be e88baa 49bbeb".split()
DEMUXERS={'.wav':'wav','.flac':'flac','.mp3':'mp3','.m4a':'mov','.aif':'aiff','.aiff':'aiff','.ogg':'ogg','.opus':'ogg'}
EXTS=set(DEMUXERS)

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def dump(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def db(x):return round(20*math.log10(max(1e-9,float(x))),3)

def stats(a):
    energy=peak=0.
    for start in range(0,len(a),CHUNK):
        x=a[start:start+CHUNK].astype(np.float64)
        if not np.isfinite(x).all():raise ValueError('Nonfinite samples in decoded audio or reference')
        energy+=float(np.sum(x*x));peak=max(peak,float(np.max(np.abs(x))))
    return db(math.sqrt(energy/a.size)),db(peak)

def mapped(stack,p,mode,frames):
    a=np.memmap(p,dtype='<f4',mode=mode,shape=(frames,2))
    stack.callback(a._mmap.close)
    return a

def decode(p,dest,stack):
    if not p.is_file() or p.suffix.lower() not in EXTS:raise ValueError("Select a local audio file, not a URL or playlist")
    # Disk-backed scratch: six long 44.1k stereo tracks should not require six arrays in RAM.
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file','-f',DEMUXERS[p.suffix.lower()],'-i',str(p),
                    '-t','1801','-map','0:a:0','-vn','-ac','2','-ar',str(R),'-c:a','pcm_f32le',
                    '-f','f32le','-n',str(dest)],check=True,timeout=600)
    size=dest.stat().st_size
    if size%8 or not 0<size//8<=R*1800:raise ValueError('Invalid, empty, or >30 minute audio')
    return mapped(stack,dest,'r',size//8)

def inspect(a):
    hop=round(R/200);count=len(a)//hop
    if count<100:return []
    flux=np.zeros(count,np.float64);window=np.hanning(hop)[None,:,None];prev=None
    # Work in windows; use per-channel magnitude so anti-phase stereo doesn't cancel.
    for i in range(0,count,512):
        end=min(count,i+512)
        frames=a[i*hop:end*hop].reshape(-1,hop,2)
        spec=np.log(.01+np.abs(np.fft.rfft(frames*window,axis=1))).mean(axis=2)
        if prev is not None:flux[i]=np.maximum(spec[0]-prev,0).sum()
        flux[i+1:end]=np.maximum(np.diff(spec,axis=0),0).sum(axis=1)
        prev=spec[-1].copy()
    flux-=flux.mean()
    if np.max(np.abs(flux))<1e-9:return []
    ac=signal.correlate(flux,flux,mode='full',method='fft')[len(flux)-1:]
    low,hi=round(60*R/hop/240),min(len(ac)-1,round(60*R/hop/40))
    if hi-low<2:return []
    peaks=signal.find_peaks(ac[low:hi+1])[0]+low
    return [dict(bpm=round(60*R/hop/int(k),2),score=round(float(ac[k]/ac[0]),3)) for k in
            sorted((k for k in peaks if ac[k]>0),key=lambda k:ac[k],reverse=True)[:6]]

def parse_stems(items):
    if len(items)>6:raise ValueError('Use at most six stems')
    result=[]
    for value in items:
        if '=' not in value:raise ValueError('Use --stem Label=local_path')
        label,path=value.split('=',1);label=unicodedata.normalize('NFC',label.strip())
        if not label or len(label)>60 or not label.isprintable():raise ValueError('Invalid stem label')
        p=Path(path).resolve(strict=True)
        if any(label.casefold()==x.casefold() or p.samefile(t) for x,t in result):
            raise ValueError('Each stem needs a distinct label and source file')
        result.append((label,p))
    return result

def block(a,l,r):
    if r<=len(a):return a[l:r]
    # At most one frame of end padding; no trimming. Original frame counts are recorded.
    x=np.zeros((r-l,2),np.float32);count=max(0,len(a)-l)
    x[:count]=a[l:l+count];return x

def layers(ref,stack,scratch):
    # Continuous stereo one-pole crossover. Never restart the filter at cuts.
    low=mapped(stack,scratch/'low.raw','w+',len(ref))
    rest=mapped(stack,scratch/'rest.raw','w+',len(ref))
    pole=math.exp(-2*math.pi*220/R)
    state=np.zeros((1,2))
    for l in range(0,len(ref),CHUNK):
        r=l+CHUNK
        x,state=signal.lfilter([1-pole],[1,-pole],ref[l:r],axis=0,zi=state)
        # Align to the PCM24 lattice for exact subtraction of common PCM inputs.
        low[l:r]=np.rint(x*8388608)/8388608
        rest[l:r]=ref[l:r]-low[l:r]
    return [('Low',None,low),('Residual',None,rest)]

def hpss(ref,stack,scratch):
    """Shared stereo median mask, overlap-add before cutting any regions."""
    import time
    from scipy.ndimage import median_filter
    width,hop,halo,batch=2048,512,8,96
    n=len(ref)
    if n<width:raise ValueError('HPSS needs at least 2048 decoded frames. Use --layers raw')
    if not any(np.any(ref[i:i+CHUNK]) for i in range(0,n,CHUNK)):
        raise ValueError('Silent input has no HPSS detail. Use --layers raw')
    tonal=mapped(stack,scratch/'tonal.raw','w+',n)
    transient=mapped(stack,scratch/'transient.raw','w+',n)
    window=signal.windows.hann(width,sym=False)[:,None]
    # Every output hop receives four windows, including at the zero-padded ends.
    norm=(window**2).reshape(4,hop,1).sum(axis=0)
    deadline=time.monotonic()+600
    for start in range(0,n,batch*hop):
        if time.monotonic()>deadline:
            raise ValueError('HPSS exceeded ten minutes. Retry with --layers raw or split')
        stop=min(n,start+batch*hop)
        count=math.ceil((stop-start)/hop)
        # Include all overlapping synthesis frames and both temporal median halos.
        left=start-(3+halo)*hop
        buf=np.zeros(((count+2+2*halo)*hop+width,2))
        lo,hi=max(left,0),min(left+len(buf),n)
        buf[lo-left:hi-left]=ref[lo:hi]
        frames=np.lib.stride_tricks.sliding_window_view(buf,width,axis=0)[::hop]
        spec=np.fft.rfft(frames.transpose(0,2,1)*window,axis=1)
        mag=np.hypot(np.abs(spec[:,:,0]),np.abs(spec[:,:,1]))
        core=slice(halo,-halo)
        sustained=median_filter(mag,size=(2*halo+1,1))[core]**2
        attack=median_filter(mag[core],size=(1,17))**2
        total=sustained+attack
        mask=np.divide(sustained,total,out=np.zeros_like(total),where=total>0)
        waves=np.fft.irfft(spec[core]*mask[:,:,None],n=width,axis=1)*window
        acc=np.zeros((count,hop,2))
        for offset in range(4):
            acc+=waves[3-offset:3-offset+count,offset*hop:(offset+1)*hop]
        y=(acc/norm).reshape(-1,2)[:stop-start]
        x=ref[start:stop]
        # Keep PCM-grid samples complementary without quantizing arbitrary floats.
        grid=x.astype(float)*8388608
        y=np.where(grid==np.rint(grid),np.rint(y*8388608)/8388608,y)
        if np.max(np.abs(y))>np.finfo(np.float32).max or np.max(np.abs(x-y))>np.finfo(np.float32).max:
            raise ValueError('HPSS exceeds float32 range. Use --layers raw')
        tonal[start:stop]=y
        transient[start:stop]=x-tonal[start:stop]
    return [('Tonal',None,tonal),('Transient',None,transient)]

def grid_frame(tick,bpm):
    # Exact nearest-even sample boundary; an accepted FL tempo is an integer milli-BPM.
    q,r=divmod(tick*60*44100*1000,96*round(bpm*1000))
    den=96*round(bpm*1000)
    return q+int(2*r>den or (2*r==den and q%2==1))

def cover(n,bpm,unit=1):
    # Smallest count of 'unit'-tick steps whose rounded boundary covers all n frames.
    num=unit*60*44100*1000;den=96*round(bpm*1000)
    k=(n*den+num-1)//num
    if k>1 and grid_frame((k-1)*unit,bpm)>=n:k-=1
    return k

def regions(tracks,n,bpm,bars,mode):
    step=60*R/(96*bpm)
    def frame(t):return min(n,grid_frame(t,bpm))
    end=cover(n,bpm)
    cuts=[]
    for bar in range(bars):
        start=384*bar
        stop=min(start+384,end)
        cuts.append(start)
        if mode=='bar':continue
        # Scan stereo power in 10 ms windows. Snap the strongest rise to a
        # sixteenth subdivision and leave at least one beat on either side.
        if stop-start<192:continue
        l=frame(start);w=441
        count=(frame(stop)-l)//w
        power=np.zeros(count)
        for _,_,a in tracks:
            windows=block(a,l,l+count*w).reshape(count,-1)
            power+=np.mean(np.square(windows,dtype=np.float64),axis=1)
        before=power[:-1];after=power[1:]
        ticks=start+24*np.rint(np.arange(1,count)*w/(step*24)).astype(int)
        valid=(ticks>=start+96)&(ticks<=stop-96)&(after>4*before)
        scores=np.where(valid,after-before,0.)
        if scores.max()>1e-7:cuts.append(int(ticks[scores.argmax()]))
    if len(cuts)*len(tracks)>4094:raise ValueError('Too many slices. Try bar mode or fewer lanes')
    return [(t,u-t,frame(t),frame(u)) for t,u in zip(cuts,cuts[1:]+[end])]

def save_job(out,ref,tracks,n,bpm,bars,source,inventory,mode,kind,analysis):
    spans=regions(tracks,n,bpm,bars,mode)
    work=out/'work';work.mkdir();(out/'publish'/'Sounds').mkdir(parents=True)
    wavfile.write(work/'ref.wav',R,ref)
    cfg=dict(version='1.2.0',title=source.stem if source else 'Sample session',bpm=bpm,bars=bars,
      marks={'0':'Start'},copies=[],segmentation=mode,lanes=kind,meter='4/4',ppq=96,
      labels=[label for label,p,a in tracks],colors=COLORS[:len(tracks)],source_kind='supplied_audio_only',source_frames=n,sample_rate=R)
    if not cfg['title'].isprintable() or not cfg['title'].strip() or len(cfg['title'])>240:raise ValueError('Invalid title')
    events=[];mapping=[]
    for j,(label,p,a) in enumerate(tracks):
        for i,(t,d,l,r) in enumerate(spans,1):
            clip=block(a,l,r)
            rel=f'publish/Sounds/{j+1:02d}_{i:04d}.wav'
            wavfile.write(out/rel,R,clip)
            events.append(dict(j=j,name=f'{label} {i:03d}',color=COLORS[j],root=60,vol=12800,path=rel,notes=[[t,d,60,100]]))
            mapping.append(dict(file=rel,track=label,bar=t//384+1,start_frame=l,end_frame=r,sha256=sha(out/rel),peak_dbfs=db(np.max(np.abs(clip)))))
    # B is reconstructed from the written WAVs, with no playback of the reference.
    dry_path=work/'dry.wav'
    error=peak=0.
    with contextlib.ExitStack() as stack:
        scratch=work/'sum.raw'
        dry=mapped(stack,scratch,'w+',n)
        for i,(_,_,l,r) in enumerate(spans):
            acc=np.zeros((r-l,2),np.float64)
            for j,(_,_,a) in enumerate(tracks):
                rate,x=wavfile.read(out/mapping[j*len(spans)+i]['file'])
                if rate!=R or not np.array_equal(x,block(a,l,r)):raise ValueError('Slice readback differs')
                acc+=x
            dry[l:r]=acc
            error=max(error,float(np.max(np.abs(dry[l:r].astype(float)-ref[l:r]))))
        _,peak=stats(dry)
        if kind in ('split','hpss') and error>2e-6:raise ValueError('Complementary sum failed')
        wavfile.write(dry_path,R,dry)
    scratch.unlink()
    dump(out/'song.json',cfg);dump(out/'events.json',events)
    dump(work/'input.json',dict(sources=inventory,analysis=analysis,reference_sha256=sha(source) if source else None,
        reference_wav_sha256=sha(work/'ref.wav'),mapping=mapping,dry_sha256=sha(dry_path),
        comparison=dict(max_abs_delta=error,dry_peak_dbfs=peak,method='offline slice sum, no DAW')))
    dump(work/'prepared.json',dict(status='native-build-pending',native_open=False,native_render=False,
         hashes={f:sha(out/f) for f in ('song.json','events.json','work/input.json','work/ref.wav','work/dry.wav')}))
    return len(events)

def prepare(args):
    if not args.rights_confirmed:raise ValueError('Confirm permission to process the supplied audio first')
    source=Path(args.source).resolve(strict=True) if args.source else None
    stems=parse_stems(args.stem)
    if not source and not stems:raise ValueError('Supply a local audio file or aligned stems')
    if source and any(source.samefile(p) for _,p in stems):raise ValueError('Reference duplicated as a stem')
    out=None
    if args.action=='prepare':
        bpm=args.bpm
        if bpm is None or not math.isfinite(bpm) or not 40<=bpm<=300:raise ValueError('Confirm fixed 4/4 tempo and pass --bpm 40..300')
        if round(bpm,3)!=bpm:raise ValueError('FL tempo supports up to three decimal places')
        if not args.grid_confirmed:raise ValueError('Confirm downbeat at frame zero and a fixed 4/4 grid using --grid-confirmed')
        out=Path(args.output).absolute()
        if os.path.lexists(out):raise FileExistsError('Output must be a new folder')
    inputs=([source] if source else [])+[p for _,p in stems]
    if any(not p.is_file() or p.suffix.lower() not in EXTS for p in inputs):raise ValueError('Select local audio files')
    fingerprints={p:sha(p) for p in inputs}
    if len(set(fingerprints.values()))!=len(inputs):
        raise ValueError('Duplicate input content: the same file bytes were supplied under different names. Select each source once')
    kind='stems' if stems else args.layers
    with tempfile.TemporaryDirectory(prefix='fl-decode-') as td, contextlib.ExitStack() as stack:
        scratch=Path(td)
        tracks=[]
        for i,(label,p) in enumerate(stems or [('Source',source)]):
            a=decode(p,scratch/f't{i}.raw',stack)
            tracks.append((label,p,a))
            if out is not None:
                lanes=len(stems) or (2 if kind in ('split','hpss') else 1)
                if len(a)>grid_frame((4094//lanes)*384,bpm):
                    raise ValueError('Project exceeds sampler channel budget. Use fewer lanes')
        ref=decode(source,scratch/'source.raw',stack) if source and stems else (tracks[0][2] if len(tracks)==1 else None)
        lengths=[len(a) for label,p,a in tracks]+([len(ref)] if ref is not None else [])
        n=max(lengths)
        if n-min(lengths)>1:raise ValueError('Stems and reference must have the same start and duration (one-frame rounding tolerance); realign explicitly')
        reference_frames=len(ref) if ref is not None else None
        if ref is None or len(ref)!=n:
            ref_orig=ref;ref=mapped(stack,scratch/'ref.raw','w+',n)
            for l in range(0,n,CHUNK):
                r=min(n,l+CHUNK)
                if ref_orig is not None:ref[l:r]=block(ref_orig,l,r)
                else:
                    acc=np.zeros((r-l,2),np.float64)
                    for _,_,a in tracks:acc+=block(a,l,r)
                    ref[l:r]=acc
        stats(ref)
        info=[]
        for name,_,a in tracks:
            rms_dbfs,peak_dbfs=stats(a);info.append(dict(label=name,seconds=len(a)/R,rms_dbfs=rms_dbfs,peak_dbfs=peak_dbfs,tail_pad_frames=n-len(a)))
        candidates=inspect(ref)
        analysis=dict(seconds=n/R,reference_frames=reference_frames,bpm_candidates=candidates,tracks=info,
            confidence='undetermined' if not candidates else 'unverified periodicity only',
            lane_mode=kind,
            grid='Confirm fixed BPM, 4/4 and downbeat at frame zero')
        print(json.dumps(analysis,ensure_ascii=False,indent=2))
        if out is None:return
        # Count the rounded frame boundaries strictly before EOF (including frame 0).
        bars=cover(n,bpm,384)
        inventory=[dict(label=label,sha256=fingerprints[p],decoded_frames=len(a),tail_pad_frames=n-len(a)) for label,p,a in tracks]
        if kind=='split':tracks=layers(ref,stack,scratch)
        elif kind=='hpss':tracks=hpss(ref,stack,scratch)
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent,prefix='.fl-prepare-') as build:
            stage=Path(build)
            count=save_job(stage,ref,tracks,n,bpm,bars,source,inventory,args.segments,kind,analysis)
            if any(sha(p)!=digest for p,digest in fingerprints.items()):raise ValueError('Input changed during preparation')
            out.mkdir(exist_ok=False)  # reserve after successful preparation; never replace earlier output
            moved=[]
            try:
                for child in stage.iterdir():
                    dst=out/child.name;child.rename(dst);moved.append(dst)
            except BaseException:
                for child in reversed(moved):child.rename(stage/child.name)
                out.rmdir();raise
    print('Prepared',count,'supplied-audio slices. Native build pending. Run build_flp.py with an installed FL20 Basic.flp.')

def main():
    p=argparse.ArgumentParser(allow_abbrev=False,description=__doc__);p.add_argument('action',choices=['inspect','prepare']);p.add_argument('--source');p.add_argument('--stem',action='append',default=[]);p.add_argument('--bpm',type=float);p.add_argument('--output');p.add_argument('--rights-confirmed',action='store_true');p.add_argument('--grid-confirmed',action='store_true')
    p.add_argument('--layers',choices=['raw','split','hpss'],default='raw',
                   help='Single mix only: raw (default), split (Low/Residual crossover), hpss (Tonal/Transient)')
    p.add_argument('--segments',choices=['bar','transient'],default='bar',help='Shared cuts independent of layer choice')
    a=p.parse_args()
    if a.action=='prepare' and not a.output:p.error('--output required')
    try:prepare(a)
    except (ValueError,OSError,subprocess.SubprocessError) as e:p.exit(2,f'Error: {e}\n')
if __name__=='__main__':main()
