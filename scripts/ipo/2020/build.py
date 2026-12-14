import json,re,pickle,sys,sqlite3,os
sys.path.insert(0,'/tmp/w/s')
from extract import *; from pick import select,select_result; from lockparse import parse,classify
from collections import defaultdict
import openpyxl; from openpyxl.styles import Font,PatternFill
M=json.load(open('/tmp/w/master.json'))
KONEX={'위더스제약','젠큐릭스','티에스아이','제놀루션','에코앤드림','롤링스톤','지놈앤컴퍼니','에프앤가이드'}
def txt(rc):
    s=open(f'/tmp/w/docs/{rc}/u.xml',encoding='utf-8').read()
    t=re.sub(r'<[^>]+>',' ',s).replace('&cr;',' '); return re.sub(r'\s+',' ',t)
def n(x): return float(x.replace(',','')) if x else None
ipo=[];excl=[];long=[];raw=[];holders=[];summ=[];issues=[]
ITEMS=['수요예측 참여내역','수요예측 신청가격 분포','의무보유확약 신청내역','희망공모가액 산출내역','희망공모가액 제시(구분·내용)','공모 후 지분율 변동현황','유통제한·보호예수(락업) 표']
for r in sorted(M,key=lambda r:(r.get('listing_date') or '9999',r['corp_name'])):
    name=r['corp_name']; ld=r.get('listing_date')
    if not r.get('result_rpt'):
        excl.append((name,r['corp_code'],r['prospectus'],'증권발행실적보고서 없음 → 공모 철회/미상장으로 판단')); continue
    if ld and not ld.startswith('2020'):
        excl.append((name,r['corp_code'],r['prospectus'],f'상장일 {ld} (2020년 아님)')); continue
    if not ld: ld=None
    typ='코넥스 이전상장(공모 동반)' if name in KONEX else '일반 신규상장(IPO)'
    base=dict(corp_code=r['corp_code'],corp_name=name,stock_code=r['stock_code'])
    have_doc=os.path.exists(f"/tmp/w/idx/{r['prospectus']}.pkl")
    rec=dict(base,market=r.get('market'),listing_date=ld,listing_type=typ,include_default=0 if name in KONEX else 1,
             prospectus_rcept_no=r['prospectus'],result_rcept_no=r['result_rpt'])
    if have_doc:
        t=txt(r['prospectus'])
        if t.count('기업인수목적')>10 and re.search(r'2,000\s*원',t):
            excl.append((name,r['corp_code'],r['prospectus'],'기업인수목적회사(SPAC) 공모 — 현재 사명은 이후 합병한 회사명')); continue
        m=re.findall(r'확정\s*공모\s*가액(?:을|은|는)?\s*(?:금\s*)?([\d,]{3,})\s*원',t); rec['offer_price']=n(m[-1]) if m else None
        m=re.search(r'(?:희망\s*공모\s*가액|공모\s*희망\s*가액|희망\s*공모\s*가격)[^0-9]{0,40}?([\d,]{3,})\s*원\s*[~∼\-]\s*([\d,]{3,})\s*원',t)
        rec['band_low'],rec['band_high']=(n(m.group(1)),n(m.group(2))) if m else (None,None)
        m=re.findall(r'상장\s*예정\s*주식\s*수(?:는|은)?\s*(?:총\s*)?([\d,]{5,})\s*주',t); rec['post_ipo_shares_text']=n(m[-1]) if m else None
        T,sel=select(r['prospectus'])
        for it in ITEMS:
            i=sel.get(it)
            if i is None:
                if it!='공모 후 지분율 변동현황': issues.append((name,r['corp_code'],it,'표를 찾지 못함(제목/형식 상이)'))
                continue
            g=T[i]['grid']
            for row_no,rl,cl_,v,vn in melt(g): long.append((r['corp_code'],name,it,r['prospectus'],row_no,rl,cl_,v,vn))
            for k,row in enumerate(g): raw.append((r['corp_code'],name,it,r['prospectus'],k,json.dumps([cl(c) for c in row],ensure_ascii=False)))
        # 경쟁률
        comp=None
        if sel.get('수요예측 참여내역') is not None:
            for row_no,rl,cl_,v,vn in melt(T[sel['수요예측 참여내역']]['grid']):
                if vn and '경쟁률' in (rl+cl_) and ('합계' in (rl+cl_).replace(' ','') or '총' in rl): comp=vn
        if comp is None:
            m=re.findall(r'(?:기관|수요예측)[^.]{0,40}경쟁률[^0-9]{0,15}([\d,]+\.?\d*)\s*(?::|대)\s*1',t)
            comp=n(m[-1]) if m else None
        rec['inst_competition']=comp
        # 락업 구조화
        i=sel.get('유통제한·보호예수(락업) 표')
        if i is not None:
            res,err=parse(T[i]['grid'],ld)
            if err: issues.append((name,r['corp_code'],'주주별 락업 구조화',err))
            else:
                rows=classify(res['rows']); tot=res['total'] or rec.get('post_ipo_shares_text')
                s=sum(x['shares'] for x in rows)
                ok=bool(tot) and abs(s-tot)/tot<0.01
                rec['lockup_parse_check']='OK(합계 일치)' if ok else f'확인필요(행합계 {int(s):,} vs 표합계 {int(tot) if tot else "?"})'
                if not ok: issues.append((name,r['corp_code'],'주주별 락업 구조화',rec['lockup_parse_check']+' → 원문표 시트 확인'))
                for x in rows:
                    pct=x['pct'] if x['pct'] is not None else (round(x['shares']/tot*100,2) if tot and x['shares'] else None)
                    holders.append((r['corp_code'],name,x['label'],x['name'],x['rel'],x['stype'],x['shares'],pct,x['period'],x['months'],x['locked'],x['cat'],x.get('note','')+(' 중복행(기간 분할)' if x['dup'] else '')))
                agg=defaultdict(lambda: dict(sh=0,pct=0,lk=defaultdict(float),names=[]))
                for x in rows:
                    a=agg[x['cat']]; a['sh']+=x['shares']; a['pct']+=(x['pct'] if x['pct'] is not None else (x['shares']/tot*100 if tot else 0))
                    if x['months'] and x['locked']: a['lk'][x['months']]+=x['locked']
                    if x['name'] and x['name'] not in a['names']: a['names'].append(x['name'])
                order=['최대주주(본인)','최대주주 특수관계인(임원 포함)','VC(벤처금융)','전문투자자','벤처금융·전문투자자(표에서 구분 안 됨)','기타 주주','우리사주조합','상장주선인 의무인수','IPO 공모주주']
                for c in order:
                    if c not in agg: continue
                    a=agg[c]; L=sum(a['lk'].values())
                    br=' / '.join(f"{(int(k) if float(k).is_integer() else k)}개월 {int(v):,}주" for k,v in sorted(a['lk'].items()))
                    rest=a['sh']-L
                    if rest>0.5: br=(br+' / ' if br else '')+f'미확약 {int(rest):,}주'
                    ms=sorted(a['lk'])
                    summ.append((r['corp_code'],name,c,', '.join(a['names'])[:300],a['sh'],round(a['pct'],2),L,min(ms) if ms else 0,max(ms) if ms else 0,br or '미확약'))
        else: issues.append((name,r['corp_code'],'주주별 락업 구조화','락업(유통제한) 표를 찾지 못함'))
    else:
        issues.append((name,r['corp_code'],'투자설명서 전체','최종 [기재정정]투자설명서 원문이 OpenDART API에서 제공되지 않음(014 파일 없음)'))
    # 발행실적보고서
    T2,j=select_result(r['result_rpt'])
    if j is None: issues.append((name,r['corp_code'],'기관 의무보유확약기간별 배정현황','증권발행실적보고서에서 표를 찾지 못함'))
    else:
        it='기관 의무보유확약기간별 배정현황(증권발행실적보고서)'
        for row_no,rl,cl_,v,vn in melt(T2[j]['grid']): long.append((r['corp_code'],name,it,r['result_rpt'],row_no,rl,cl_,v,vn))
        for k,row in enumerate(T2[j]['grid']): raw.append((r['corp_code'],name,it,r['result_rpt'],k,json.dumps([cl(c) for c in row],ensure_ascii=False)))
    ipo.append(rec)
# SPAC 등 제외 목록 (OpenDART 발행실적보고서 기준)
L=json.load(open('/tmp/w/c001.json'))
for x in L:
    if '증권발행실적보고서' in x['report_nm'] and '20191215'<=x['rcept_dt']<='20201231' and ('기업인수목적' in x['corp_name'] or '스팩' in x['corp_name']):
        excl.append((x['corp_name'],x['corp_code'],x['rcept_no'],'기업인수목적회사(SPAC)'))
out='/tmp/w/out/IPO_2020_통합'; os.makedirs('/tmp/w/out',exist_ok=True)
if os.path.exists(out+'.sqlite'): os.remove(out+'.sqlite')
db=sqlite3.connect(out+'.sqlite'); cu=db.cursor()
cols=['corp_code','corp_name','stock_code','market','listing_date','listing_type','include_default','prospectus_rcept_no','result_rcept_no','offer_price','band_low','band_high','inst_competition','post_ipo_shares_text','lockup_parse_check']
cu.execute(f"CREATE TABLE ipo_list ({','.join(cols)})")
cu.executemany(f"INSERT INTO ipo_list VALUES ({','.join('?'*len(cols))})",[tuple(x.get(c) for c in cols) for x in ipo])
cu.execute("CREATE TABLE table_long (corp_code,corp_name,item,rcept_no,row_no INTEGER,row_label,col_label,value_text,value_num REAL)")
cu.executemany("INSERT INTO table_long VALUES (?,?,?,?,?,?,?,?,?)",long)
cu.execute("CREATE TABLE table_raw (corp_code,corp_name,item,rcept_no,row_no INTEGER,cells_json)")
cu.executemany("INSERT INTO table_raw VALUES (?,?,?,?,?,?)",raw)
HC=['corp_code','corp_name','구분원문','주주명','관계','주식종류','공모후주식수','공모후지분율_pct','락업기간원문','락업_개월','락업주식수','세부구분','비고']
cu.execute(f"CREATE TABLE lockup_holders ({','.join(HC)})"); cu.executemany(f"INSERT INTO lockup_holders VALUES ({','.join('?'*len(HC))})",holders)
SC=['corp_code','corp_name','세부구분','해당주주','공모후주식수','공모후지분율_pct','락업주식수','최소락업_개월','최대락업_개월','락업기간별']
cu.execute(f"CREATE TABLE ownership_lockup_summary ({','.join(SC)})"); cu.executemany(f"INSERT INTO ownership_lockup_summary VALUES ({','.join('?'*len(SC))})",summ)
cu.execute("CREATE TABLE extraction_issues (corp_name,corp_code,item,issue)"); cu.executemany("INSERT INTO extraction_issues VALUES (?,?,?,?)",issues)
cu.execute("CREATE TABLE excluded (corp_name,corp_code,rcept_no,reason)"); cu.executemany("INSERT INTO excluded VALUES (?,?,?,?)",excl)
db.commit()
# Excel
wb=openpyxl.Workbook(); wb.remove(wb.active)
def sheet(title,hdr,rows):
    ws=wb.create_sheet(title); ws.append(hdr)
    for c in ws[1]: c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='DDEBF7')
    for x in rows: ws.append(list(x))
    ws.freeze_panes='A2'; return ws
KH=['corp_code','기업명','종목코드','시장','상장일','상장유형','기본분석포함(1=예)','최종투자설명서_접수번호','증권발행실적보고서_접수번호','확정공모가(원)','희망공모가_하단','희망공모가_상단','기관경쟁률(:1)','상장예정주식수(본문)','락업표_검증']
sheet('기업목록',KH,[tuple(x.get(c) for c in cols) for x in ipo])
names={'수요예측 참여내역':'수요예측 참여내역','수요예측 신청가격 분포':'신청가격 분포','의무보유확약 신청내역':'의무보유확약 신청','기관 의무보유확약기간별 배정현황(증권발행실적보고서)':'기관 확약기간별 배정','희망공모가액 산출내역':'희망공모가액 산출','희망공모가액 제시(구분·내용)':'희망공모가액 제시','공모 후 지분율 변동현황':'지분율 변동현황(원문명)'}
LH=['corp_code','기업명','항목','접수번호','행번호','행구분','열구분','값(원문)','값(숫자)']
for it,tt in names.items(): sheet(tt,LH,[x for x in long if x[2]==it])
sheet('지분율·락업 요약',['corp_code','기업명']+SC[2:],summ)
sheet('주주별 락업',['corp_code','기업명']+HC[2:],holders)
ws=wb.create_sheet('원문표(그대로)')
cur=None
for x in raw:
    k=(x[1],x[2])
    if k!=cur: ws.append([]); ws.append([f'■ {x[1]} — {x[2]} ({x[3]})']); ws.cell(ws.max_row,1).font=Font(bold=True); cur=k
    ws.append(json.loads(x[5]))
sheet('추출 실패·확인필요',['기업명','corp_code','항목','내용'],issues)
sheet('제외 목록',['기업명','corp_code','접수번호','제외 사유'],excl)
ws=wb.create_sheet('설명',0)
for line in [
 ['2020년 신규상장(코스피·코스닥) IPO 통합 데이터'],
 ['기업 선정','38커뮤니케이션 사이트는 작업 환경에서 접속이 차단되어, OpenDART 공시(증권신고서·투자설명서·증권발행실적보고서, 2019.10~2021.01)로 대체해 목록을 만들었습니다. 증권발행실적보고서의 "상장일(매매개시일)"이 2020년인 회사만 포함.'],
 ['자료 출처','각 회사의 최종 [기재정정]투자설명서(수요예측 결과 포함본)와 증권발행실적보고서. 접수번호로 https://dart.fss.or.kr/dsaf001/main.do?rcpNo=접수번호 에서 원문 확인 가능.'],
 ['표 형식','회사마다 표 모양이 달라 long 형식(행구분·열구분·값)으로 통일. 원문 그대로의 표는 "원문표(그대로)" 시트와 DB table_raw에 있음.'],
 ['지분율·락업','투자설명서의 "상장 후 유통가능/유통제한(매각제한) 물량" 표를 주주별로 읽어 세부구분(최대주주 본인/특수관계인/VC(벤처금융)/전문투자자 등)으로 합산. 표에 "벤처금융 및 전문투자자"처럼 묶여 있으면 별도 구분으로 남김. 최대주주 본인이 명시되지 않으면 최대주주 등 중 최다 보유자를 본인으로 추정(비고 표시).'],
 ['VC 기준','관계/구분에 "벤처금융"으로 적힌 주주만 VC. "전문투자자"는 VC가 아님(신테카바이오 때 정한 기준).'],
 ['기본분석포함','코넥스 → 코스닥 이전상장(공모 동반) 8개사는 0으로 표시해 두었지만 자료는 함께 추출함. 필터로 제외/포함 선택.'],
 ['검증','락업표_검증 = 주주별 행 합계가 표의 합계(또는 본문 상장예정주식수)와 일치하는지. "확인필요"는 원문표 시트로 확인 권장.'],
]: ws.append(line)
ws['A1'].font=Font(bold=True,size=13); ws.column_dimensions['A'].width=16; ws.column_dimensions['B'].width=120
wb.save(out+'.xlsx')
print('ipo',len(ipo),'excl',len(excl),'long',len(long),'raw',len(raw),'holders',len(holders),'summ',len(summ),'issues',len(issues))
