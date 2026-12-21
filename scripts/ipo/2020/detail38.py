import sys,re,json; sys.path.insert(0,'/tmp/w/s'); from get38 import get38
def clean(t): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t).replace('&nbsp;',' ')).strip()
def parse(no):
    t=get38(f'https://www.38.co.kr/html/fund/?o=v&no={no}',f'/tmp/38raw/v{no}.html'); x=clean(t)
    g=lambda p: (re.search(p,x).group(1).strip() if re.search(p,x) else None)
    d=dict(no=no,
      name=g(r'종목명\s+(\S+)'), stock_code=g(r'종목코드\s+(\w+)'), market=g(r'시장구분\s+(\S+)'),
      band=g(r'희망공모가액\s+([\d,]+\s*~\s*[\d,]+)\s*원'),
      sub_comp=g(r'청약경쟁률\s+([^확]*?)\s*확정공모가'),
      offer=g(r'확정공모가\s+([\d,]+)\s*원'),
      demand_dates=g(r'수요예측일\s+([\d.]+\s*~\s*[\d.]+|[\d.]+)'),
      sub_dates=g(r'공모청약일\s+([\d.]+\s*~\s*[\d.]+)'),
      listing=g(r'상장일\s+([\d.]+)'),
      inst_comp=g(r'기관경쟁률\s+([\d,.]+(?::1)?)'),
      lockup_pct=g(r'의무보유확약\s+([\d.]+%)'))
    m=re.search(r'참여건수\s*\(단위:건\)\s*신청주식수\s*\(단위:주\)\s*단순경쟁\s+([\d,]+)\s+([\d,]+)\s+([\d,.]+\s*:\s*1|[\d,.]+)',x)
    if m: d.update(part_cnt=m.group(1),apply_shares=m.group(2),simple_comp=m.group(3))
    else: d.update(part_cnt=None,apply_shares=None,simple_comp=None)
    m=re.search(r'구분 신청수량\(단위:주\)(.*?)총 수량 대비 비율\(%\)\s*([\d.]+%)',x)
    d['lock_detail']=m.group(1).strip() if m else None
    return d,x
if __name__=='__main__':
    N=[r for r in json.load(open('/tmp/w/nw38.json')) if r['listing'].startswith('2020')]
    out=[]
    for r in N:
        d,x=parse(r['no']); d['list_name']=r['name']; d['list_listing']=r['listing']; out.append(d)
        print(d['list_name'],d['stock_code'],d['demand_dates'],d['sub_comp'],d['inst_comp'],d['part_cnt'],d['simple_comp'],d['lockup_pct'])
    json.dump(out,open('/tmp/w/det38.json','w'),ensure_ascii=False)
