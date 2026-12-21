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
# ---- 38커뮤니케이션 + 할인율 + 외국기업
from augment import attach38,num
extra=attach38(ipo)
for d in extra:
    ipo.append(dict(corp_code=None,corp_name=d['list_name'],stock_code=d['stock_code'],market=d['market'],listing_date=d['listing'].replace('.','-'),
        listing_type='외국기업 신규상장(DART 표 미추출)',include_default=1,offer_price=num(d['offer']),
        band_low=num(d['band'].split('~')[0]) if d['band'] else None,band_high=num(d['band'].split('~')[1]) if d['band'] else None))
    issues.append((d['list_name'],None,'전체(DART)','외국기업: OpenDART 지분증권 신고서 목록에 나오지 않아 투자설명서 표 미추출. 38커뮤니케이션 항목만 있음'))
attach38([x for x in ipo if x.get('corp_code') is None])
for x in ipo:
    if x.get('listing_type','').startswith('외국'): x['lockup_parse_check']=None
out='/tmp/w/out/IPO_2020_통합'; os.makedirs('/tmp/w/out',exist_ok=True)
if os.path.exists(out+'.sqlite'): os.remove(out+'.sqlite')
db=sqlite3.connect(out+'.sqlite'); cu=db.cursor()
cols=['corp_code','corp_name','stock_code','market','listing_date','listing_type','include_default','prospectus_rcept_no','result_rcept_no','offer_price','band_low','band_high','inst_competition','post_ipo_shares_text','lockup_parse_check','per_share_value','disc_low_band','disc_high_band','disc_offer','disc_src','s38_name','demand_start','demand_end','sub_start','sub_end','sub_comp','sub_comp_text','inst_comp_38','part_cnt','apply_shares','simple_comp','lockup_pct_38','lock_detail_38','total_offer_shares','new_shares','old_shares','inst_alloc_shares','inst_alloc_pct','esop_alloc_shares','esop_alloc_pct','retail_alloc_shares','retail_alloc_pct','alloc_text_38','listing_date_src','s38_note']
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
from discount import get as getdisc
DS=getdisc(out+'.sqlite')
for x in ipo:
    d=DS.get(x.get('corp_code'))
    if d: x.update(d)
cu.execute('DELETE FROM ipo_list')
cu.executemany(f"INSERT INTO ipo_list VALUES ({','.join('?'*len(cols))})",[tuple(x.get(c) for c in cols) for x in ipo])
# 기관 확약기간별 배정 + 투자설명서 확약 신청 건수
def per(lbl):
    l=lbl.replace(' ','')
    for k in ['6개월','3개월','2개월','1개월','15일']:
        if k in l: return k
    if '미확약' in l: return '미확약'
    if '합계' in l or l=='계': return '합계'
    return None
ALLOC=[]
codes={x['corp_code']:x['corp_name'] for x in ipo if x.get('corp_code')}
for cc,nm in codes.items():
    A={}
    for rl,cl_,vn,rc in cu.execute("select row_label,col_label,value_num,rcept_no from table_long where corp_code=? and item like '기관 의무%'",(cc,)):
        k=per(rl)
        if not k: continue
        a=A.setdefault(k,{})
        if '비중' in cl_ or '%' in cl_: a['비중']=vn
        else: a['배정수량']=vn
        a['rc']=rc
    for rl,cl_,vn,rc in cu.execute("select row_label,col_label,value_num,rcept_no from table_long where corp_code=? and item='의무보유확약 신청내역'",(cc,)):
        k=per(rl+' '+cl_) if per(rl) is None else per(rl)
        if not k or vn is None: continue
        a=A.setdefault(k,{})
        if '건' in cl_: a['신청건수']=a.get('신청건수') or vn
        elif '수량' in cl_ or '주' in cl_: a['신청수량']=a.get('신청수량') or vn
    for k in ['6개월','3개월','2개월','1개월','15일','미확약','합계']:
        if k in A: a=A[k]; ALLOC.append((cc,nm,k,a.get('배정수량'),a.get('비중'),a.get('신청건수'),a.get('신청수량')))
cu.execute('CREATE TABLE alloc_by_lockup (corp_code,corp_name,확약기간,배정수량_발행실적,배정비중_pct_발행실적,확약신청건수_투자설명서,확약신청수량_투자설명서)')
cu.executemany('INSERT INTO alloc_by_lockup VALUES (?,?,?,?,?,?,?)',ALLOC)
db.commit()
# Excel
wb=openpyxl.Workbook(); wb.remove(wb.active)
def sheet(title,hdr,rows):
    ws=wb.create_sheet(title); ws.append(hdr)
    for c in ws[1]: c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='DDEBF7')
    for x in rows: ws.append(list(x))
    ws.freeze_panes='A2'; return ws
KH=['corp_code','기업명(DART 현재)','종목코드','시장','상장일','상장유형','기본분석포함(1=예)','최종투자설명서_접수번호','증권발행실적보고서_접수번호','확정공모가(원)','희망공모가_하단','희망공모가_상단','기관경쟁률(:1)','상장예정주식수(본문)','락업표_검증','주당평가가액(원)','할인율_희망하단(%)','할인율_희망상단(%)','할인율_확정공모가(%)','할인율_출처','기업명(38, 상장 당시)','수요예측_시작','수요예측_종료','청약_시작','청약_종료','청약경쟁률(:1, 38)','청약경쟁률_원문(38)','기관경쟁률(38)','수요예측_참여건수(38)','수요예측_신청주식수(38)','단순경쟁률(:1, 38)','의무보유확약비율(%, 38)','확약 신청수량 내역(38)','총공모주식수(주, 38)','신주모집(주, 38)','구주매출(주, 38)','기관투자자등 배정(주, 38)','기관투자자등 배정(%, 38)','우리사주조합 배정(주, 38)','우리사주조합 배정(%, 38)','일반청약자 배정(주, 38)','일반청약자 배정(%, 38)','그룹별배정 원문(38)','상장일_출처','38 비고']
sheet('기업목록',KH,[tuple(x.get(c) for c in cols) for x in ipo])
names={'수요예측 참여내역':'수요예측 참여내역','수요예측 신청가격 분포':'신청가격 분포','의무보유확약 신청내역':'의무보유확약 신청','기관 의무보유확약기간별 배정현황(증권발행실적보고서)':'기관 확약기간별 배정','희망공모가액 산출내역':'희망공모가액 산출','희망공모가액 제시(구분·내용)':'희망공모가액 제시','공모 후 지분율 변동현황':'지분율 변동현황(원문명)'}
LH=['corp_code','기업명','항목','접수번호','행번호','행구분','열구분','값(원문)','값(숫자)']
for it,tt in names.items(): sheet(tt,LH,[x for x in long if x[2]==it])
from sheet38 import rows38,H as H38
S38,R38=rows38()
ws38=sheet('38커뮤니케이션 원문',H38,S38)
for r in range(2,ws38.max_row+1): ws38.cell(r,ws38.max_column).hyperlink=ws38.cell(r,ws38.max_column).value
cu.execute('CREATE TABLE site38_raw (기업명,종목코드,구분,시장,상장일,수요예측일,공모청약일,희망공모가,확정공모가,청약경쟁률,기관경쟁률,참여건수,신청주식수,단순경쟁률,의무보유확약,총공모주식수,신주모집,구주매출,기관투자자등_배정주식수,기관투자자등_배정비율,우리사주조합_배정주식수,일반청약자_배정주식수,그룹별배정_원문,url)')
cu.executemany('INSERT INTO site38_raw VALUES ('+','.join('?'*24)+')',S38)
cu.execute('CREATE TABLE site38_demand_text (기업명,종목코드,수요예측결과_원문)'); cu.executemany('INSERT INTO site38_demand_text VALUES (?,?,?)',R38); db.commit()
sheet('38 수요예측결과 원문(텍스트)',['기업명(38)','종목코드','수요예측결과 블록(기관경쟁률·확약 신청수량·참여건수·가격별 분포, 사이트 표 그대로 이어붙인 텍스트)'],R38)
sheet('기관 확약기간별 배정+건수',['corp_code','기업명','확약기간','배정수량(발행실적보고서)','배정비중%(발행실적보고서)','확약 신청건수(투자설명서)','확약 신청수량(투자설명서)'],ALLOC)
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
 ['38커뮤니케이션','기업목록 시트 오른쪽: 수요예측 기간, 청약 기간, 청약경쟁률, 기관경쟁률, 수요예측 참여건수·신청주식수·단순경쟁률, 의무보유확약 비율, 총공모주식수·신주/구주, 그룹별 배정(기관투자자등·우리사주·일반청약자 주식수와 %) (www.38.co.kr 기업 상세 페이지, 2026-12-21 수집). 종목코드로 맞췄고, 사명이 바뀐 회사는 "기업명(38, 상장 당시)"에 당시 이름.'],
 ['공모가 할인율','주당 평가가액 대비 할인율(%) = 1 − 공모가/주당평가가액. 희망밴드 하단·상단과 확정공모가 각각 계산. 평가가액이 투자설명서에서 확인되면 그 값으로 계산·검증, 못 찾으면 본문 "할인율 x%~y%" 문구 사용(출처 열에 표시).'],
 ['확약기간별 배정 건수','증권발행실적보고서의 확약기간별 배정현황 표에는 건수 열이 없음(전 기업 확인). 대신 투자설명서 "의무보유확약 신청내역"의 기간별 신청건수·신청수량을 같은 시트에 나란히 붙임.'],
 ['외국기업','미투젠·소마젠은 OpenDART 지분증권 신고서 목록에 나오지 않아 38커뮤니케이션 항목만 있음.'],
 ['검증','락업표_검증 = 주주별 행 합계가 표의 합계(또는 본문 상장예정주식수)와 일치하는지. "확인필요"는 원문표 시트로 확인 권장.'],
]: ws.append(line)
ws['A1'].font=Font(bold=True,size=13); ws.column_dimensions['A'].width=16; ws.column_dimensions['B'].width=120
wb.save(out+'.xlsx')
print('ipo',len(ipo),'excl',len(excl),'long',len(long),'raw',len(raw),'holders',len(holders),'summ',len(summ),'issues',len(issues))
