"""Loudness and peak measurement through ffmpeg/ffprobe: load(), ebur() (LUFS), tpeak() (true peak), measure() (all checks).

  measure.py FILE_OR_FOLDER ... [--skin H/S] [--json]     one line per sound: length, rate, channels, LUFS, true peak, start, last sample

--skin adds whether the original in the game loops (for files that lie at their game path, .../sounds/...)."""
import subprocess,json,re,sys,os,numpy as np
from concurrent.futures import ThreadPoolExecutor
def run(a): return subprocess.run(a,capture_output=True)
def load(p):
    """float64 [n,ch] + rate"""
    i=json.loads(run(['ffprobe','-v','error','-show_streams','-of','json',p]).stdout)['streams'][0]
    ch=i['channels'];sr=int(i['sample_rate'])
    d=run(['ffmpeg','-v','error','-i',p,'-f','f64le','-c:a','pcm_f64le','-']).stdout
    return np.frombuffer(d,'<f8').reshape(-1,ch).copy(),sr,i
def ebur(p,pad=None):
    f=(f'apad=whole_dur={pad},' if pad else '')+'ebur128=metadata=1:peak=true,ametadata=print:key=lavfi.r128.I:file=-'
    r=run(['ffmpeg','-hide_banner','-nostats','-i',p,'-af',f,'-f','null','-'])
    v=re.findall(r'lavfi\.r128\.I=(\S+)',r.stdout.decode()); t=re.findall(r'Peak:\s+(\S+) dBFS',r.stderr.decode())
    I=float(v[-1]) if v else -70.0
    return I,(float(t[-1]) if t and t[-1]!='-inf' else -np.inf)
def tpeak(p):
    r=run(['ffmpeg','-hide_banner','-nostats','-i',p,'-af','aresample=192000:osf=dbl,astats=measure_perchannel=none','-f','null','-']).stderr.decode()
    v=re.findall(r'Peak level dB: (\S+)',r)[-1]; return -np.inf if v=='-inf' else float(v)
PAD=0.4
def measure(p,cmp_pad=None):
    x,sr,i=load(p); I,tp1=ebur(p); n=len(x)
    a=np.abs(x).max(1); k=np.nonzero(a>0.01)[0]
    sp=a.max() if n else 0
    return dict(dur=float(i['duration']),n=n,sr=sr,ch=i['channels'],codec=i['codec_name'],I=I,Ipad=ebur(p,PAD)[0],tp=max(tpeak(p),20*np.log10(sp) if sp else -np.inf),tp_ebur=tp1,
        sp=20*np.log10(sp) if sp else -np.inf, start_ms=(k[0]/sr*1e3 if len(k) else None),last=float(a[-1]))
def many(ps,w=6):
    with ThreadPoolExecutor(w) as e: return dict(zip(ps,e.map(measure,ps)))
def main():
    import argparse,glob
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('files',nargs='+'); ap.add_argument('--skin'); ap.add_argument('--json',action='store_true'); a=ap.parse_args()
    sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import skinlib as L
    skin=L.load(a.skin) if a.skin else None; ps=[]
    for f in a.files:
        f=f if os.path.exists(f) or not skin else skin.rel(f)
        if not os.path.exists(f): L.die(f'not found: {f}')
        ps+=sorted(p for e in ('wav','mp3') for p in glob.glob(glob.escape(f)+'/**/*.'+e,recursive=True)) if os.path.isdir(f) else [f]
    if not ps: L.die('no .wav or .mp3 files there')
    r=many(ps); stem={p:'sounds/'+os.path.splitext(L.norm(p))[0].rsplit('/sounds/',1)[1] for p in ps if '/sounds/' in L.norm(p)}
    lo=L.loops(skin,sorted(set(stem.values()))) if skin and stem else {}
    for p in ps: r[p]['loops']=lo.get(stem.get(p))
    if a.json: print(json.dumps({L.norm(p):{k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in r[p].items()} for p in ps},indent=1)); return
    for p in ps:
        m=r[p]; print(f"{m['dur']:7.3f} s  {m['sr']} Hz  {m['ch']} ch  {m['Ipad' if m['dur']<PAD else 'I']:6.1f} LUFS  {m['tp']:6.1f} dBTP  start {m['start_ms'] or 0:4.0f} ms  last {m['last']:.3f}  {'loops  ' if m['loops'] else ''}{L.norm(p)}")
if __name__=='__main__': main()
