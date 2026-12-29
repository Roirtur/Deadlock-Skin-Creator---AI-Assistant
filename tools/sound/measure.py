"""Loudness and peak measurement through ffmpeg/ffprobe: load(), ebur() (LUFS), tpeak() (true peak), measure() (all checks)."""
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
