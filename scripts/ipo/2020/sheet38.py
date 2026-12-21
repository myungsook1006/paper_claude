import json,re,sys,sqlite3
sys.path.insert(0,'/tmp/w/s'); from detail38 import parse; from alloc38 import alloc38
def rows38():
    D=json.load(open('/tmp/w/det38.json')); S=[];R=[]
    for d in D:
        _,x=parse(d['no']); a=alloc38(d['no'])
        g=lambda p:(re.search(p,x).group(1).strip() if re.search(p,x) else '')
        kind='SPAC' if '스팩' in d['list_name'] else ('리츠' if '리츠' in d['list_name'] else '일반')
        S.append([d['list_name'],d['stock_code'],kind,d['market'],d['list_listing'],g(r'수요예측일\s+(.+?)\s+공모청약일'),g(r'공모청약일\s+(.+?)\s+배정공고일'),
                  g(r'희망공모가액\s+([\d,]+\s*~\s*[\d,]+\s*원)'),g(r'확정공모가\s+([\d,]+\s*원)'),g(r'청약경쟁률\s+(.+?)\s+확정공모가'),
                  g(r'기관경쟁률\s+([\d,.]+\s*:\s*1)'),d['part_cnt'] or '',d['apply_shares'] or '',d['simple_comp'] or '',g(r'의무보유확약\s+([\d.]+\s*%)'),
                  *[a[k] for k in ('total_offer_shares','new_shares','old_shares','inst_alloc_shares','inst_alloc_pct','esop_alloc_shares','retail_alloc_shares','alloc_text_38')],
                  f"https://www.38.co.kr/html/fund/?o=v&no={d['no']}"])
        i=x.find('수요예측결과'); ends=[k for k in (x.find(m,i) for m in ('1.사업현황','IPO 공모주 정보','※')) if k>i]
        blk=x[i:min(ends) if ends else i+1500] if i>=0 else ''
        R.append([d['list_name'],d['stock_code'],blk])
    return S,R
H=['기업명(38)','종목코드','구분','시장','상장일','수요예측일(원문)','공모청약일(원문)','희망공모가(원문)','확정공모가(원문)','청약경쟁률(원문)','기관경쟁률(원문)','참여건수(건)','신청주식수(주)','단순경쟁률(원문)','의무보유확약(원문)','총공모주식수(주)','신주모집(주)','구주매출(주)','기관투자자등 배정(주)','기관투자자등 배정(%)','우리사주조합 배정(주)','일반청약자 배정(주)','그룹별배정(원문)','38 상세페이지']
