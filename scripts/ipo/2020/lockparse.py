import re,sys
sys.path.insert(0,'/tmp/w/s'); from extract import isnum,tonum,cl
from datetime import date
SUB=re.compile(r'소\s*계|합\s*계|^계$|총\s*계|합계')
def months_of(txt,listing=None):
    t=txt.replace(' ','')
    if not t or t in('-','－') : return 0.0
    m=re.search(r'(\d{4})년(\d{1,2})월(\d{1,2})일까지',t)
    if m and listing:
        y,mo,d=map(int,listing.split('-')); e=date(int(m.group(1)),int(m.group(2)),int(m.group(3)))
        return round(((e-date(y,mo,d)).days)/30.44,1)
    m=re.search(r'(\d+)년(\d+)개월',t)
    if m: return int(m.group(1))*12+int(m.group(2))
    m=re.search(r'(\d+(?:\.\d+)?)년',t)
    if m: return float(m.group(1))*12
    m=re.search(r'(\d+)개월',t)
    if m: return int(m.group(1))
    m=re.search(r'(\d+)일',t)
    if m: return round(int(m.group(1))/30.44,2)
    return None
def header_rows(g):
    for i in range(1,len(g)):
        vals=[v for v in g[i][1:] if v]
        if vals and sum(isnum(v) for v in vals)>=max(1,0.3*len(vals)): return i
    return 1
def parse(g,listing=None):
    g=[[cl(c) for c in r] for r in g]
    W=max(len(r) for r in g); g=[r+['']*(W-len(r)) for r in g]
    h=header_rows(g)
    H=[' '.join(dict.fromkeys(g[k][j] for k in range(h) if g[k][j])) for j in range(W)]
    def find(pred):
        return [j for j in range(W) if pred(H[j])]
    per=[j for j in find(lambda x:'기간' in x)]
    per=per[-1] if per else None
    sh=find(lambda x: re.search(r'공모 ?후|공모후',x) and re.search('주식',x) and not re.search('유통|매도|매각|보호|의무|제한|미반영',x))
    if not sh: sh=find(lambda x: re.search('주식 ?수|주식수',x) and not re.search('공모 ?전|유통|매도|매각|보호|의무|제한|현재|청구|신청',x))
    if not sh: sh=find(lambda x: re.search('주식',x) and not re.search('유통|매도|매각|보호|의무|제한|종류',x))
    if not sh:
        # first numeric column
        data=g[h:]; sh=[j for j in range(W) if sum(1 for r in data if isnum(r[j]) and r[j] not in('-',))>=max(1,len(data)*0.5)][:1]
    sh=sh[0] if sh else None
    pct=None
    if sh is not None and sh+1<W and re.search('지분|비중|비율',H[sh+1]): pct=sh+1
    lk=find(lambda x: re.search('매도금지|매각제한|보호예수|의무보유|유통제한|매도제한',x) and re.search('주식|물량',x) and '기간' not in x)
    lk=lk[0] if lk else None
    rel=find(lambda x: '관계' in x); rel=rel[0] if rel else None
    namec=find(lambda x: re.search('주주명|성명|회사명|주주',x) and '관계' not in x and '주식' not in x)
    namec=namec[0] if namec else None
    if sh is None: return None,'주식수 열을 찾지 못함'
    labcols=[j for j in range(sh) if not re.search('종류',H[j])]
    rows=[]; seen={}
    for r in g[h:]:
        labs=list(dict.fromkeys(r[j] for j in labcols if r[j] and not isnum(r[j])))
        lab=' / '.join(labs)
        allleft=' '.join(r[j] for j in range(sh))
        if not lab or SUB.search(allleft) or any(re.fullmatch(r'\s*(계|소\s*계|합\s*계)\s*',r[j]) for j in range(sh)): continue
        if re.search(r'상장 ?예정 ?주식 ?수|^보호예수물량$|^의무보유물량$|총 ?발행 ?주식',lab): continue
        if re.search(r'^\s*(유통제한 ?물량|상장 ?직후 ?유통 ?가능 ?물량|유통 ?가능 ?물량|매도금지 ?물량|유통제한 ?주식수|유통 ?가능 ?주식수)\s*$',lab) or re.search(r'\(\d\)\s*$|\(\d\s*\+\s*\d\)',lab): continue
        if r[sh].strip() in('','-') and (pct is None or r[pct] in('','-')): 
            if not re.search('공모',lab): continue
        shares=tonum(r[sh]) if isnum(r[sh]) else None
        if shares is None: continue
        ptxt=r[per] if per is not None else ''
        mo=months_of(ptxt,listing)
        if re.search('유통가능|유통 가능',lab) and lk is None and (mo is None or mo==0): mo=0.0
        locked=None
        m=re.search(r'\(\s*([\d,]+)\s*주\s*\)',ptxt)
        if lk is not None and isnum(r[lk]): locked=tonum(r[lk]) or 0
        elif m: locked=float(m.group(1).replace(',',''))
        else: locked=shares if (mo and mo>0) else 0.0
        stype=' '.join(r[j] for j in range(sh) if re.search('종류',H[j]))
        key=(lab,shares,stype); dup=key in seen; seen[key]=1
        rows.append(dict(label=lab,name=r[namec] if namec is not None and namec<sh else (labs[-1] if labs else ''),
             rel=r[rel] if rel is not None else '',stype=stype,shares=0.0 if dup else shares,
             pct=(tonum(r[pct]) if pct is not None and isnum(r[pct]) else None) if not dup else None,
             period=ptxt,months=mo,locked=locked if not (dup and not m and lk is None) else (locked if m else 0.0),dup=dup))
    total=None
    for r in g[h:]:
        lab=' '.join(r[j] for j in range(sh))
        if (re.search(r'합\s*계|총\s*계|상장 ?후 ?총|총 ?발행|상장 ?예정 ?주식 ?수',lab) or any(re.fullmatch(r'\s*계\s*',r[j]) for j in range(sh))) and isnum(r[sh]): total=tonum(r[sh])
    return dict(rows=rows,total=total,hdr=H,cols=dict(shares=sh,pct=pct,period=per,locked=lk,rel=rel,name=namec)),None
def category(row):
    s=row['label']+' '+row['rel']
    if re.search('상장주선인|주관회사 ?의무|의무인수|의무취득',s): return '상장주선인 의무인수'
    if re.search('우리사주',s): return '우리사주조합'
    if re.search('공모',s) and not re.search('공모 ?전|최대주주',s): return 'IPO 공모주주'
    if re.search('최대주주 ?본인',s) or re.sub(r'\s','',row['rel'])=='최대주주': return '최대주주(본인)'
    if re.search('최대주주|특수관계|친인척|임원|대표이사|이사|계열|본인',s): return '최대주주 특수관계인(임원 포함)'
    vc='벤처금융' in s or '벤처캐피탈' in s; pro='전문투자자' in s
    if vc and pro:
        if '벤처금융' in row['rel'] and '전문' not in row['rel']: return 'VC(벤처금융)'
        if '전문투자자' in row['rel'] and '벤처' not in row['rel']: return '전문투자자'
        return '벤처금융·전문투자자(표에서 구분 안 됨)'
    if '벤처금융' in s: return 'VC(벤처금융)'
    if pro: return '전문투자자'
    return '기타 주주'
def classify(rows):
    for r in rows: r['cat']=category(r)
    if not any(r['cat']=='최대주주(본인)' for r in rows):
        grp=[r for r in rows if r['cat']=='최대주주 특수관계인(임원 포함)' and not re.search(r'외\s*\d+\s*인|소계',r['label'])]
        if grp:
            top=max(grp,key=lambda r:r['shares']); top['cat']='최대주주(본인)'; top['note']='최대주주 등 중 최다 보유자를 본인으로 추정'
    return rows
