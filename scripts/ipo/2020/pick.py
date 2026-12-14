import json,re,pickle,sys
sys.path.insert(0,'/tmp/w/s'); from extract import *
def numeric(g): return any(isnum(c) for r in g[1:] for c in r[1:])
def is_price(t):
    g=t['grid']
    if len(g)<3 or not numeric(g): return False
    if re.search(r'신청 ?가격 ?분포|가격 ?분포|가격대별',t['before'][-120:]): return True
    h=head(g,2)
    if re.search('참여 ?건수',h) and re.search('신청 ?수량',h):
        fc=' '.join(r[0] for r in g[2:])
        return bool(re.search(r'\d+,?\d*\s*원|이상|미만|가격 ?미제시|미제시',fc))
    return False
def is_lock(t):
    g=t['grid']
    if len(g)<3 or not numeric(g) or len(head(g,1))>300: return False
    if re.search(r'의무 ?보유 ?확약|확약 ?기관|확약 ?내역|확약 ?현황',t['before'][-120:]): return True
    fc=' '.join(r[0] for r in g[1:])
    return bool(re.search('미확약',fc) and re.search('확약',fc))
def is_part(t):
    g=t['grid']
    if len(g)<2 or not numeric(g) or len(head(g,1))>400: return False
    if re.search(r'참여 ?내역|참여 ?현황',t['before'][-120:]): return True
    return bool(re.search('경쟁률|참여 ?건수|건수',head(g,3)))
def select(rp):
    T=pickle.load(open(f'/tmp/w/idx/{rp}.pkl','rb'))
    sel={}
    P=[i for i,t in enumerate(T) if is_price(t)]
    p=None
    if P:
        cl=[P[0]]
        for i in P[1:]:
            if i-cl[-1]>6: cl=[i]
            else: cl.append(i)
        p=cl[0]
    sel['수요예측 신청가격 분포']=p
    part=None; lock=None
    if p is not None:
        for i in range(p-1,max(-1,p-5),-1):
            if is_part(T[i]): part=i; break
        for i in range(p+1,min(len(T),p+8)):
            if is_lock(T[i]): lock=i; break
    else:
        part=find_last(T,r'참여 ?내역')
        lock=find_last(T,r'의무 ?보유 ?확약 ?(신청|기관)')
    sel['수요예측 참여내역']=part; sel['의무보유확약 신청내역']=lock
    sel['희망공모가액 산출내역']=find_last(T,r'(희망 ?공모 ?가액|공모 ?희망 ?가액)의? ?(산출|산정|결정)',tail=200)
    sel['희망공모가액 제시(구분·내용)']=find_last(T,r'(공모 ?희망 ?가액|희망 ?공모 ?가액)을 (다음|아래)과 같이 제시',tail=200,need_num=False)
    sel['공모 후 지분율 변동현황']=find_last(T,r'지분율 ?변동 ?현황|공모 ?전후 ?지분',tail=200)
    C=lock_candidates(T); sel['유통제한·보호예수(락업) 표']=max(C)[1] if C else None
    return T,sel
def select_result(rr):
    T=pickle.load(open(f'/tmp/w/idx/{rr}.pkl','rb'))
    i=find_last(T,r'확약 ?기간별|의무 ?보유 ?확약',tail=200)
    return T,i
if __name__=='__main__':
    M=json.load(open('/tmp/w/master.json'))
    for r in M:
        if not r.get('result_rpt') or not (r.get('listing_date') or '2020').startswith('2020'): continue
        try: T,sel=select(r['prospectus'])
        except FileNotFoundError: print(r['corp_name'],'NO DOC'); continue
        T2,j=select_result(r['result_rpt'])
        miss=[k for k,v in sel.items() if v is None]
        print(r['corp_name'],[sel[k] for k in sel],j,'MISSING:',miss)
