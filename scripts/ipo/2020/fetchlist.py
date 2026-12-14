import json,sys; sys.path.insert(0,'/tmp/w'); from dart import api
out=[]
for b,e in [("20191001","20191231"),("20200101","20200331"),("20200401","20200630"),("20200701","20200930"),("20201001","20201231"),("20210101","20210131")]:
    p=1
    while True:
        d=json.loads(api('list.json',bgn_de=b,end_de=e,pblntf_detail_ty='C001',page_count=100,page_no=p))
        if d['status']!='000': print(b,d); break
        out+=d['list']
        if p>=d['total_page']: break
        p+=1
    print(b,len(out))
json.dump(out,open('/tmp/w/c001.json','w'),ensure_ascii=False)
