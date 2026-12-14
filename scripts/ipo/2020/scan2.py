import sys,json,re,collections; sys.path.insert(0,'/tmp/w'); from dl import doc
from concurrent.futures import ThreadPoolExecutor
L=json.load(open('/tmp/w/c001.json'))
by=collections.defaultdict(list)
for x in L:
    if '투자설명서' in x['report_nm'] and '20191115'<=x['rcept_dt']<='20201231' and '기업인수목적' not in x['corp_name'] and '스팩' not in x['corp_name']:
        by[x['corp_code']].append(x)
last=[max(v,key=lambda x:x['rcept_no']) for v in by.values()]
print(len(last))
def f(x):
    try: s=doc(x['rcept_no'])
    except Exception as e: return (x,str(e))
    keys=['희망공모가액','수요예측 참여내역','상장예정','구주주','코넥스','이전상장','부동산투자회사','외국기업']
    return (x,{k:s.count(k) for k in keys})
res=list(ThreadPoolExecutor(4).map(f,last))
json.dump(res,open('/tmp/w/scan2.json','w'),ensure_ascii=False)
for x,r in sorted(res,key=lambda a:a[0]['rcept_dt']):
    if isinstance(r,dict) and r['희망공모가액']>0: print(x['corp_cls'],x['corp_name'],x['rcept_dt'],x['rcept_no'],x['report_nm'],r)
print('ERR',[ (x['corp_name'],r) for x,r in res if not isinstance(r,dict)])
