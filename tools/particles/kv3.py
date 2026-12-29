"""Small KV3 text reader/printer: drops default-looking noise so a .vpcf can be read and diffed by structure."""
import re
TOK=re.compile(r'\s+|//[^\n]*|<!--.*?-->|(?P<s>(?:[a-z_]+:)?"(?:[^"\\]|\\.)*")|(?P<p>[\[\]{}=,])|(?P<w>[^\s\[\]{}=,]+)',re.S)
def parse(t):
    T=[m.group() for m in TOK.finditer(t) if m.lastgroup]; i=0
    def val():
        nonlocal i
        x=T[i]; i+=1
        if x=='{':
            d={}
            while T[i]!='}':
                k=T[i].strip('"'); assert T[i+1]=='=',T[i-3:i+3]; i+=2; d[k]=val()
                if T[i]==',': i+=1
            i+=1; return d
        if x=='[':
            l=[]
            while T[i]!=']':
                l.append(val())
                if T[i]==',': i+=1
            i+=1; return l
        if x[-1]=='"': return x if ':"' in x[:12] and x[0]!='"' else x[1:-1]
        if x in('true','false','null'): return {'true':True,'false':False,'null':None}[x]
        try: return int(x)
        except ValueError:
            try: return float(x)
            except ValueError: return x
    return val()
def short(v):
    if isinstance(v,dict):
        t=v.get('m_nType')
        if t in('PF_TYPE_LITERAL','PVEC_TYPE_LITERAL'): return v.get('m_flLiteralValue',v.get('m_vLiteralValue'))
        if t=='PVEC_TYPE_LITERAL_COLOR': return 'rgb'+str(v.get('m_LiteralColor'))
        if t in('PF_TYPE_RANDOM_UNIFORM','PF_TYPE_RANDOM_BIASED'): return f"rand({v.get('m_flRandomMin')}..{v.get('m_flRandomMax')})"
        keep={}
        mt=v.get('m_nMapType')
        for k,x in v.items():
            if k=='_class': continue
            if t and t[:2] in('PF','PV'):
                if k.startswith(('m_flNoise','m_nNoise','m_vecNoise','m_bNoise','m_flLOD','m_flNotched','m_flRandom','m_bHasRandom','m_nRandom','m_flNoCam','m_bUseB','m_NamedValue','m_bFollow','m_FloatComp','m_FloatInterp','m_flBias','m_nBias','m_nInputMode','m_vInterp','m_Gradient','m_LiteralColor','m_vLiteral','m_flLiteral','m_vCPR','m_vCPV','m_vRandom')) and not(k=='m_Gradient' and 'GRAD' in t): continue
                if k=='m_Curve':
                    if mt=='PF_MAP_TYPE_CURVE': keep['curve']=[(round(p['x'],3),round(p['y'],3)) for p in x['m_spline']]
                    continue
                if k in('m_flInput0','m_flInput1','m_flOutput0','m_flOutput1') and mt!='PF_MAP_TYPE_REMAP': continue
                if k in('m_flMultFactor',) and mt!='PF_MAP_TYPE_MULT': continue
                if k in('m_nControlPoint','m_nScalarAttribute','m_nVectorAttribute','m_nVectorComponent','m_nDeltaControlPoint','m_vVectorAttributeScale') and ('CP' not in t and 'ATTR' not in t and 'CONTROL' not in t): continue
            keep[k.replace('m_fl','').replace('m_n','').replace('m_v','').replace('m_','')]=short(x)
        return keep
    if isinstance(v,list): return [short(x) for x in v]
    return v.replace('PF_TYPE_','').replace('PF_MAP_TYPE_','') if isinstance(v,str) else v
def dump(d):
    for k,v in d.items():
        if isinstance(v,list) and v and isinstance(v[0],dict):
            print(k)
            for x in v: print('   ',x.get('_class','').replace('C_OP_','').replace('C_INIT_','I:'),str(short(x)).replace("'",''))
        else: print(k,short(v))
