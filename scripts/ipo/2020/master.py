import sys,json,re,collections; sys.path.insert(0,'/tmp/w'); from dl import doc
L=json.load(open('/tmp/w/c001.json')); R=json.load(open('/tmp/w/scan2.json'))
cands={x['corp_code']:x for x,r in R if isinstance(r,dict) and r['희망공모가액']>0}
for x,r in R:
    if x['corp_name'] in('위세아이텍','모트렉스'): cands[x['corp_code']]=x
def txt(s): t=re.sub(r'<[^>]+>',' ',s); t=t.replace('&cr;',' '); return re.sub(r'\s+',' ',t)
out=[]
for cc,x in cands.items():
    rs=sorted([y for y in L if y['corp_code']==cc and '증권발행실적보고서' in y['report_nm'] and y['rcept_no']>=x['rcept_no'][:8]],key=lambda y:y['rcept_no'])
    rec=dict(corp_code=cc,corp_name=x['corp_name'],stock_code=x['stock_code'],prospectus=x['rcept_no'],prospectus_nm=x['report_nm'])
    if not rs: rec['err']='발행실적보고서 없음'; out.append(rec); continue
    y=rs[-1]; rec['result_rpt']=y['rcept_no']
    try: t=txt(doc(y['rcept_no']))
    except Exception as e:
        rec['err']='발행실적 원문없음'; 
        if len(rs)>1:
            y=rs[0]; rec['result_rpt']=y['rcept_no']; t=txt(doc(y['rcept_no'])); rec.pop('err')
        else: out.append(rec); continue
    m=re.search(r'상장일\s*\(?매매개시일\)?\s*:?\s*(\d{4})\s*[년.\-]\s*(\d{1,2})\s*[월.\-]\s*(\d{1,2})',t)
    rec['listing_date']=f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}' if m else None
    m=re.search(r'상장구분 기업규모 업종구분 (\S+)',t); rec['market']=m.group(1) if m else None
    try: s=txt(doc(x['rcept_no']))
    except Exception: s=''; rec['err']='최종 투자설명서 원문 API 미제공'
    rec['konex']=('코넥스시장에서 매매거래가 가능' in s) or ('이전상장 및 매매개시일' in s)
    out.append(rec)
json.dump(out,open('/tmp/w/master.json','w'),ensure_ascii=False,indent=0)
for r in sorted(out,key=lambda r:r.get('listing_date') or ''): print(r.get('listing_date'),r.get('market'),r['corp_name'],r['prospectus'],r.get('result_rpt'),r['konex'] if 'konex' in r else '',r.get('err',''))
