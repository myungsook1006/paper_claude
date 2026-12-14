import json,re,pickle,sys
sys.path.insert(0,'/tmp/w/s')
NUMRE=re.compile(r'^[\(\-]?[\d,]+(\.\d+)?\)?\s*(%|주|건|원|배|:1|: 1)?$')
def isnum(x):
    x=x.strip().replace('&cr;','').replace(' ','')
    return bool(NUMRE.match(x)) or x in('-','－')
def tonum(x):
    x=x.strip().replace('&cr;','').replace(' ','').replace(',','').rstrip('%주건원배')
    x=re.sub(r':1$','',x)
    if x.startswith('(') and x.endswith(')'): x='-'+x[1:-1]
    try: return float(x)
    except: return None
def cl(x): return re.sub(r'\s+',' ',x.replace('&cr;',' ')).strip()
def melt(g):
    g=[[cl(c) for c in r] for r in g if r]
    if not g: return []
    W=max(len(r) for r in g); g=[r+['']*(W-len(r)) for r in g]
    h=1
    for i in range(1,len(g)):
        vals=g[i][1:]; n=sum(isnum(v) for v in vals if v)
        if vals and n>=max(1,0.5*len([v for v in vals if v])): h=i; break
    else: h=1 if len(g)>1 else 0
    data=g[h:]
    labcols=[j for j in range(W) if data and sum(1 for r in data if r[j] and not isnum(r[j]))>=0.5*max(1,sum(1 for r in data if r[j]))]
    if 0 not in labcols: labcols=[0]+labcols
    valcols=[j for j in range(W) if j not in labcols]
    out=[]
    for ri,r in enumerate(data):
        rl=[]; [rl.append(r[j]) for j in labcols if r[j] and r[j] not in rl]
        for j in valcols:
            hl=[]; [hl.append(g[k][j]) for k in range(h) if g[k][j] and g[k][j] not in hl]
            out.append((ri+1,' / '.join(rl),' / '.join(hl),r[j],tonum(r[j]) if isnum(r[j]) else None))
    return out
def find_last(T,pat,tail=160,lo=0,hi=None,need_num=True):
    hi=len(T) if hi is None else hi; res=None
    for i in range(lo,hi):
        t=T[i]
        if re.search(pat,t['before'][-tail:]) and len(t['grid'])>=2:
            if need_num and not any(isnum(c) for r in t['grid'][1:] for c in r[1:]): continue
            res=i
    return res
def find_first(T,pat,lo,hi,tail=160):
    for i in range(lo,min(hi,len(T))):
        if re.search(pat,T[i]['before'][-tail:]) and len(T[i]['grid'])>=2: return i
    return None
def head(g,n=2): return ' '.join(' '.join(r) for r in g[:n])
def lock_candidates(T):
    C=[]; N=len(T)
    for i,t in enumerate(T):
        g=t['grid']
        if len(g)<4 or not g[0] or re.match(r'^\s*(\(?주\s*\d|\(\*|※|\*)',g[0][0]): continue
        h=head(g,2)
        if len(h)>700 or re.search('가중|일자|보유예탁종료일',h): continue
        ctx=h+' '+t['before'][-200:]
        has_per=bool(re.search(r'기간',h)); has_post=bool(re.search(r'공모 ?후|상장예정주식',h)); has_flow=bool(re.search('유통|매도금지|매도제한|매각제한',h+' '+' '.join(r[0] for r in g)))
        if not (has_per or (has_post and has_flow)): continue
        if not re.search(r'매각제한|매도제한|보호예수|의무보유|매도금지|락업|유통',ctx): continue
        if not re.search(r'주식수|주식 수|공모 ?후|지분율|비중|소유주식',h): continue
        sc=0
        if has_post: sc+=4
        if has_flow: sc+=2
        if has_per: sc+=2
        if re.search('관계',h): sc+=2
        if re.search('주주명|성명|회사명',h): sc+=2
        if i>0.6*N: sc-=4
        if len(g)<7: sc-=2
        sc+=min(len(g),60)/30
        C.append((sc,-i))
    return [(a,-b) for a,b in C]
