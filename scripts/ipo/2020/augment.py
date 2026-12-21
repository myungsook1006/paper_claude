import json,re,sys,sqlite3
sys.path.insert(0,'/tmp/w/s')
def num(x):
    if not x: return None
    m=re.search(r'([\d,]+(?:\.\d+)?)',x)
    return float(m.group(1).replace(',','')) if m else None
def norm(s): return re.sub(r'\(유가\)|\(구\..*?\)|\s','',s or '')
def pct(x):
    m=re.search(r'([\d.]+)\s*%',x or ''); return float(m.group(1)) if m else None
def load38():
    return json.load(open('/tmp/w/det38.json'))
def attach38(ipo):
    D=load38(); bysc={d['stock_code']:d for d in D}; byname={norm(d['list_name']):d for d in D}
    used=set()
    for r in ipo:
        d=bysc.get(r.get('stock_code')) or byname.get(norm(r['corp_name']))
        if not d: r['s38_note']='38커뮤니케이션 2020 신규상장 목록에 없음'; continue
        used.add(d['no'])
        dd=(d['demand_dates'] or '').replace('0020.','2020.').split('~')
        sd=(d['sub_dates'] or '').split('~')
        r.update({'s38_name':d['list_name'],'s38_no':d['no'],
          'demand_start':dd[0].strip() if dd and dd[0] else None,'demand_end':dd[-1].strip() if len(dd)>1 else None,
          'sub_start':sd[0].strip() if sd and sd[0] else None,'sub_end':sd[-1].strip() if len(sd)>1 else None,
          'sub_comp_text':d['sub_comp'],'sub_comp':num(d['sub_comp']),
          'inst_comp_38':num(d['inst_comp']),'part_cnt':num(d['part_cnt']),'apply_shares':num(d['apply_shares']),
          'simple_comp':num(d['simple_comp']),'lockup_pct_38':pct(d['lockup_pct']),'lock_detail_38':d['lock_detail']})
        from alloc38 import alloc38; r.update(alloc38(d['no']))
        if not r.get('listing_date') and d.get('listing'): r['listing_date']=d['listing'].replace('.','-'); r['listing_date_src']='38커뮤니케이션'
        if r.get('inst_competition') is None and r.get('inst_comp_38'): r['inst_competition']=r['inst_comp_38']
        if r.get('offer_price') is None: r['offer_price']=num(d['offer'])
        if r.get('band_low') is None and d['band']:
            a,b=d['band'].split('~'); r['band_low'],r['band_high']=num(a),num(b)
    extra=[d for d in D if d['no'] not in used and not re.search('스팩|리츠',d['list_name'])]
    return extra
