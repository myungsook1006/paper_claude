import json,re,sqlite3,sys
sys.path.insert(0,'/tmp/w/s')
def txt(rc):
    s=open(f'/tmp/w/docs/{rc}/u.xml',encoding='utf-8').read()
    t=re.sub(r'<[^>]+>',' ',s).replace('&cr;',' '); return re.sub(r'\s+',' ',t)
P=r'(\d{1,2}(?:\.\d+)?)\s*%'
def get(db):
    c=sqlite3.connect(db); out={}
    for cc,name,rp,price,lo,hi in c.execute("select corp_code,corp_name,prospectus_rcept_no,offer_price,band_low,band_high from ipo_list"):
        rec=dict(per_share_value=None,disc_low_band=None,disc_high_band=None,disc_src=None)
        rows=c.execute("select row_label,col_label,value_text from table_long where corp_code=? and item='희망공모가액 산출내역'",(cc,)).fetchall()
        for rl,cl,v in rows:
            s=rl+' '+cl
            if rec['per_share_value'] is None and re.search('평가가액|평가 가액|기준가격|평가가치',s) and not re.search('할인|희망|확정',rl):
                m=re.search(r'([\d,]{4,})',v)
                if m: rec['per_share_value']=float(m.group(1).replace(',',''))
            m=re.search(P+r'\s*[~∼\-]\s*'+P,s+' '+v)
            if m and '할인' in (s+v) and rec['disc_low_band'] is None:
                a,b=float(m.group(1)),float(m.group(2)); rec['disc_low_band'],rec['disc_high_band']=max(a,b),min(a,b); rec['disc_src']='희망공모가액 산출 표'
        try: t=txt(rp)
        except Exception: t=''
        if rec['disc_low_band'] is None and t:
            for m in re.finditer(r'할인율[^%]{0,60}?'+P+r'\s*[~∼\-]\s*'+P,t):
                a,b=float(m.group(1)),float(m.group(2))
                if 3<=min(a,b) and max(a,b)<=70: rec['disc_low_band'],rec['disc_high_band']=max(a,b),min(a,b); rec['disc_src']='본문 할인율 문구'
        if rec['per_share_value'] is None and t:
            m=re.search(r'주당\s*평가\s*가액[^0-9]{0,30}([\d,]{4,})\s*원',t)
            if m: rec['per_share_value']=float(m.group(1).replace(',',''))
        v=rec['per_share_value']
        if v and lo and hi:
            cl_,ch_=round((1-lo/v)*100,2),round((1-hi/v)*100,2)
            if rec['disc_low_band'] is None or abs(rec['disc_low_band']-cl_)>2 or abs(rec['disc_high_band']-ch_)>2:
                rec['disc_low_band'],rec['disc_high_band']=cl_,ch_; rec['disc_src']='주당 평가가액·희망밴드로 계산'
            else: rec['disc_src']=(rec['disc_src'] or '')+' (평가가액으로 검증)'
        elif rec['disc_src']=='본문 할인율 문구': rec['disc_src']='본문 할인율 문구(평가가액 미확인 → 확인 권장)'
        if v:
            rec['disc_offer']=round((1-price/v)*100,2) if price else None
        else: rec['disc_offer']=None
        out[cc]=rec
    return out
if __name__=='__main__':
    D=get('/tmp/w/out/IPO_2020_통합.sqlite'); c=sqlite3.connect('/tmp/w/out/IPO_2020_통합.sqlite')
    names=dict(c.execute('select corp_code,corp_name from ipo_list'))
    for k,v in D.items(): print(names[k],v)
