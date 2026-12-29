"""Voice effect, DSP only. render.py <in.wav> <preset.json> <out.wav>  -> prints measured layer levels as JSON.
Same input + same preset = same bytes (fixed noise seed, own WAV writer). All layer levels are dB relative to the voice RMS."""
import sys,os,json,subprocess,wave,numpy as np
from scipy.signal import stft,istft,lfilter,butter,sosfilt,sosfiltfilt,resample_poly,fftconvolve
from scipy.ndimage import uniform_filter1d
from scipy.ndimage import minimum_filter1d
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'../sound'))
sys.dont_write_bytecode=True
from measure import load,ebur,tpeak
SR=44100; NF=1024; HOP=256; db=lambda v:20*np.log10(max(float(v),1e-12)); lin=lambda d:10**(d/20)
rms=lambda x:np.sqrt(np.mean(x**2)+1e-20)
def S(x): return stft(x,SR,'hann',NF,NF-HOP)[2]
def IS(X,n): y=istft(X,SR,'hann',NF,NF-HOP)[1]; return np.pad(y,(0,max(0,n-len(y))))[:n]
def env(X,q=40):
    """smooth spectral envelope (formants) of each frame, by cepstral liftering"""
    c=np.fft.irfft(np.log(np.abs(X)+1e-7),axis=0); w=np.zeros(NF); w[:q]=1; w[-q+1:]=1
    return np.exp(np.fft.rfft(c*w[:,None],axis=0).real)
def hp(x,f,o=2): return sosfilt(butter(o,f,'hp',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'lp',fs=SR,output='sos'),x)
def shift(x,semi,crisp=False):
    """pitch shift that keeps the formants (Rubber Band, through ffmpeg), re-aligned to the input"""
    if not semi: return x.copy()
    n=len(x); P=SR//2; z=np.pad(x,(P,P)).astype('<f4').tobytes()
    r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'rubberband=pitch={2**(semi/12):.8f}:formant=preserved:pitchq=quality:'+('phase=independent:transients=crisp' if crisp else 'phase=laminar'),'-f','f32le','-'],input=z,capture_output=True,check=True).stdout
    y=np.frombuffer(r,'<f4').astype(float); y=np.pad(y,(0,max(0,n+2*P-len(y)+P)))
    e=lambda v:sosfiltfilt(butter(2,40,fs=SR,output='sos'),np.abs(v))[::44]; a=e(np.pad(x,(P,P))); m=len(a); b=e(y)[:m]
    L=range(-100,101); k=max(L,key=lambda l:float(np.dot(a[100:m-100],b[100+l:m-100+l]))); s=P+k*44
    return y[s:s+n]
def formant(x,semi):
    if not semi: return x
    X=S(x); E=env(X); r=2**(semi/12); b=np.arange(E.shape[0])
    W=np.stack([np.interp(b/r,b,E[:,i]) for i in range(E.shape[1])],1)/E
    return IS(X*np.clip(W,lin(-24),lin(18)),len(x))
def comb(x,ms,fb,damp):
    """ringing metal tube: feedback delay with a damping low-pass in the loop"""
    d=int(round(ms*SR/1000)); a=np.zeros(d+1); a[0]=1; a[1]-=damp; a[d]-=fb*(1-damp); b=np.zeros(d+2); b[d]=1; b[d+1]=-damp
    return lfilter(b,a,x)
def chorus(x,voices):
    t=np.arange(len(x)); y=np.zeros(len(x))
    for i,(ms,depth,rate) in enumerate(voices):
        p=t-(ms+depth*np.sin(2*np.pi*(rate*t/SR+i/len(voices))))*SR/1000; y+=np.interp(p,t,x,left=0,right=0)*(-1)**i
    return y
def whisper(x,p,seed):
    """breath: white noise given the voice's own formants and loudness curve, with a slow release"""
    X=S(x); E=env(X); f=np.fft.rfftfreq(NF,1/SR); n=len(x)
    N=S(np.random.Generator(np.random.PCG64(seed)).standard_normal(n)); N=N/np.sqrt(np.mean(np.abs(N)**2))
    E=E**p['formant_depth']; g=np.sqrt(np.mean(np.abs(X)**2,0)); g=g**p['follow']; k=np.exp(-HOP/SR/(p['release_ms']/1000)); o=g.copy()
    for i in range(1,len(o)): o[i]=max(g[i],o[i-1]*k)
    E=E/np.sqrt(np.mean(E**2,0)+1e-12)*o
    T=1/np.sqrt(1+(p['low_hz']/np.maximum(f,1))**4)/np.sqrt(1+(f/p['high_hz'])**4)
    return IS(N*E*T[:,None],n)
def limiter(x,ceil,rel=.06,A=44):
    n=len(x); pk=np.abs(resample_poly(x,4,1))[:4*n].reshape(n,4).max(1); need=np.minimum(0,20*np.log10(lin(ceil)/np.maximum(pk,1e-9)))
    m=minimum_filter1d(np.r_[need,np.zeros(A)],A+1,origin=-(A//2))[:n]; k=10**(-1/(rel*SR)); g=np.empty(n); s=0.
    for i,v in enumerate(m.tolist()): s=v if v<s*k else s*k; g[i]=s
    c=np.cumsum(np.r_[np.full(A+1,g[0]),g]); g=(c[A+1:]-c[:-A-1])/(A+1); return x*lin(g),g
def ir(rt,pre_ms,damp,seed):
    """synthetic room/sky: seeded noise with exponential decay; highs decay faster (damp = high/low decay ratio)"""
    L=int(rt*1.2*SR); t=np.arange(L)/SR; g=np.random.Generator(np.random.PCG64(seed)); a=g.standard_normal(L); b=g.standard_normal(L)
    h=lp(a,2500)*np.exp(-6.91*t/rt)+hp(b,2500)*np.exp(-6.91*t/(rt*damp)); h[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))
    return np.r_[np.zeros(int(pre_ms*SR/1000)),h/np.sqrt((h**2).sum())]
def space(x,p,seed): return hp(fftconvolve(x,ir(p['rt_s'],p['predelay_ms'],p['damping'],seed))[:len(x)],p['low_cut_hz'])
def ghost(x,p,seed):
    """reverse reverb: a swell that rises into each word before it is spoken"""
    h=ir(p['rt_s'],0,p['damping'],seed); n=len(x); L=len(h)-1; return hp(fftconvolve(x[::-1],h)[::-1][L:L+n],p['low_cut_hz'])
def haze(x,p,seed):
    """the voice's own spectrum smeared over time with random phase: a tonal breath around the words"""
    X=S(x); m=uniform_filter1d(np.abs(X),p['smear_frames'],axis=1)
    ph=np.exp(2j*np.pi*np.random.Generator(np.random.PCG64(seed)).random(X.shape)); return hp(IS(m*ph,len(x)),p['low_cut_hz'])
def duck(x,d):
    """gain curve: d dB down while the voice speaks, full in the gaps and after the last word"""
    e=np.sqrt(uniform_filter1d(x**2,int(.03*SR))+1e-12); e=np.clip(20*np.log10(e/np.percentile(e,90))/18+1,0,1); return lin(-d*uniform_filter1d(e,int(.05*SR)))
def echo(x,p):
    """distinct repeats of the voice, each one quieter and darker"""
    y=np.zeros(len(x)); r=hp(x,p['low_cut_hz'])
    for i in range(p['repeats']): r=lp(r,p['high_cut_hz'],1); y+=delay(r,p['ms']*(i+1))*lin(-p['drop_db']*i)
    return y
def delay(x,ms): d=min(int(ms*SR/1000),len(x)); return np.r_[np.zeros(d),x[:len(x)-d]]
def write(p,x):
    with wave.open(p,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.clip(np.round(x*32767),-32768,32767).astype('<i2').tobytes())
# what a layer uses for every value its preset leaves out: turning a layer on needs only its level (level_db, chorus_db, shimmer_db, comb_db, ring_db)
DEFAULTS=dict(voice=dict(pitch_semitones=0,formant_semitones=0,chorus_db=None,chorus_voices_ms_depth_hz=[[14,2.5,.6],[21,3,.4],[28,2,.8]],shimmer_db=None,shimmer_semitones=12),
    metal=dict(comb_db=None,comb_ms=[4.3,6.1,7.9],feedback=.7,damping=.3,shush_into_comb=0,low_cut_hz=200,high_cut_hz=7000,ring_db=None,ring_hz=60),
    shush=dict(level_db=None,formant_depth=1.,follow=1.,release_ms=60,low_hz=500,high_hz=9000),
    choir=dict(semitones=-12,formant_semitones=0,delay_ms=12,level_db=-9),haze=dict(smear_frames=24,low_cut_hz=200),ghost=dict(rt_s=.8,damping=.5,low_cut_hz=250),
    echo=dict(ms=140,repeats=3,drop_db=6,low_cut_hz=200,high_cut_hz=4000),space=dict(rt_s=1.2,predelay_ms=15,damping=.5,low_cut_hz=200))
def full(k,v):
    """a layer with its missing values filled in; None or {} stays off"""
    return {**DEFAULTS[k],**v} if v else v
def render(src,P,out):
    x=load(src)[0][:,0]; n0=len(x); n=n0+int(P['tail_ms']*SR/1000); x=np.pad(x,(0,n-n0)); info={}
    # every layer is optional; one that is missing is off (older presets call the first one "alien")
    al={**DEFAULTS['voice'],**(P.get('voice') or P.get('alien') or {})}; me={**DEFAULTS['metal'],**(P.get('metal') or {})}; sh={**DEFAULTS['shush'],**(P.get('shush') or {})}
    v=formant(shift(x,al['pitch_semitones'],al.get('crisp',False)),al['formant_semitones'])
    if P.get('keep_highs_hz'): k=butter(4,P['keep_highs_hz'],'lp',fs=SR,output='sos'); v=sosfiltfilt(k,v)+(x-sosfiltfilt(k,x))      # consonants from the untouched recording
    v=hp(v,70); v=v+lp(v,P['warmth']['below_hz'],1)*(lin(P['warmth']['db'])-1) if P.get('warmth') else v; v=v+hp(v,P['clarity']['above_hz'],1)*(lin(P['clarity']['db'])-1) if P.get('clarity') else v; ref=rms(v)
    dk=duck(v,P['duck_db']) if P.get('duck_db') else 1.; dv=P.get('voice_filter'); mix=(lp(hp(v,dv['low_cut_hz']),dv['high_cut_hz']) if dv else v)*lin(P['voice_db'])
    def add(name,y,level,gain=1.):
        nonlocal mix
        y=y*ref/rms(y)*lin(level)*gain; mix=mix+y; info[name+'_db']=round(db(rms(y)/(ref*lin(P['voice_db']))),1); return y
    w=None
    if sh['level_db'] is not None: w=add('shush',whisper(v,sh,P['seed']),sh['level_db'])
    if al['chorus_db'] is not None: add('chorus',chorus(v,al['chorus_voices_ms_depth_hz']),al['chorus_db'])
    if al['shimmer_db'] is not None: add('shimmer',hp(chorus(shift(v,al['shimmer_semitones']),[[9,1.5,.9],[17,2,.6]]),900),al['shimmer_db'])
    if me['comb_db'] is not None:
        z=v+(w*me['shush_into_comb'] if w is not None else 0)
        add('metal',lp(hp(sum(comb(z,d,me['feedback'],me['damping'])*(-1)**i for i,d in enumerate(me['comb_ms'])),me['low_cut_hz']),me['high_cut_hz']),me['comb_db'])
    if me['ring_db'] is not None: add('ring',hp(v*np.sin(2*np.pi*me['ring_hz']*np.arange(n)/SR),120),me['ring_db'])
    X={k:[full(k,c) for c in v] if k=='choir' else full(k,v) for k,v in (P.get('outer') or {}).items()}      # round 2 layers; absent in presets 01-08, so those render exactly as before
    for i,c in enumerate(X.get('choir',[])): add(f'choir{i+1}',(lambda z:lp(z,c['high_cut_hz'],4) if c.get('high_cut_hz') else z)(delay(formant(shift(v,c['semitones']),c['formant_semitones']),c['delay_ms'])),c['level_db'])
    if X.get('haze'): add('haze',haze(v,X['haze'],P['seed']+1),X['haze']['level_db'])
    if X.get('ghost'): add('ghost',ghost(v+(w if w is not None else 0),X['ghost'],P['seed']+2),X['ghost']['level_db'])
    if X.get('echo'): add('echo',echo(v,X['echo']),X['echo']['level_db'],dk)      # optional, like warmth, clarity and duck_db: presets without them render as before
    if X.get('space'): add('space',space(mix.copy(),X['space'],P['seed']+3),X['space']['level_db'],dk)
    f=int(P['fade_out_ms']*SR/1000); mix[-f:]*=np.cos(np.linspace(0,np.pi/2,f))**2; mix[:44]*=np.linspace(0,1,44)
    if P.get('pre_limiter_lowpass_hz'): mix=sosfilt(butter(8,P['pre_limiter_lowpass_hz'],'lp',fs=SR,output='sos'),mix)   # batch only: band the encoder keeps
    pad=P.get('lufs_pad_s'); I0=ebur(src,pad)[0]; g=0.   # pad: only set by batch.py, for lines under 0.4 s
    for _ in range(8):       # match the original's loudness after limiting
        y,gr=limiter(mix*lin(g),P['peak_ceiling_dbtp']); write(out,y); e=I0-ebur(out,pad)[0]
        if abs(e)<.05: break
        g+=e
    info.update(gain_db=round(g,2),limiter_max_db=round(float(-gr.min()),1),lufs_error=round(-e,2)); return info
if __name__=='__main__':
    if len(sys.argv)!=4: print(__doc__+'\nLayers and what they use when a value is left out:\n'+json.dumps(DEFAULTS,indent=1)); sys.exit(0 if '--help' in sys.argv or '-h' in sys.argv else 1)
    print(json.dumps(render(sys.argv[1],json.load(open(sys.argv[2])),sys.argv[3])))
