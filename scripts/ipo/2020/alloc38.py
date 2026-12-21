import re,sys
sys.path.insert(0,'/tmp/w/s')
from detail38 import parse
def n(s): return float(s.replace(',','')) if s else None
def alloc38(no):
    """38 상세페이지 공모사항: 총공모주식수, 신주/구주, 그룹별 배정(주·%), 원문"""
    _,x=parse(no)
    g=lambda p,t=x:(re.search(p,t).group(1) if re.search(p,t) else None)
    i=x.find('그 룹 별 배 정'); j=x.find('IR일정',i); seg=x[i:j] if i>=0 else ''
    def grp(k):
        m=re.search(k+r'\s+([\d,]+)\s*주\s*\(([\d.]+)\s*%\)',seg)
        return (n(m.group(1)),float(m.group(2))) if m else (None,None)
    o={'total_offer_shares':n(g(r'총공모주식수\s+([\d,]+)\s*주')),
       'new_shares':n(g(r'신주모집\s*:\s*(-?[\d,]+)\s*주')),'old_shares':n(g(r'구주매출\s*:\s*([\d,]+)\s*주')),
       'alloc_text_38':' / '.join(re.findall(r'(?:우리사주조합|기관투자자등|일반청약자)\s+[\d,]+\s*주\s*\([\d.]+\s*%\)',seg)) or None}
    for k,key in (('우리사주조합','esop'),('기관투자자등','inst'),('일반청약자','retail')):
        o[key+'_alloc_shares'],o[key+'_alloc_pct']=grp(k)
    return o
if __name__=='__main__':
    print(alloc38(int(sys.argv[1])))
