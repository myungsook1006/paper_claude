import sys,re,sqlite3; sys.path.insert(0,'/tmp/scripts')
from grid import *
import openpyxl
from openpyxl.styles import Font
SRC='/tmp/docs/20191206000577/u.xml'
s=open(SRC,encoding='utf-8').read()
CORP=('01344336','신테카바이오','226330'); RCEPT='20191206000577'; RPT='[기재정정]투자설명서 (2019.12.06, 최종)'
def num(x):
    x=x.strip().replace(',','').replace('%','')
    if x in('','-'): return None
    try: return float(x) if '.' in x else int(x)
    except: return x
def last(key): return [m.start() for m in re.finditer(re.escape(key),s)][-1]
raw={}
t=tables_after(s,last('(가) 수요예측 참여내역'),1)[0][0]; raw['수요예측 참여내역']=t
part=[]
for c in range(1,8):
    grp=t[0][c]; typ=(t[1][c]+' '+t[2][c]).strip() if t[1][c]!=t[2][c] else t[1][c]
    typ=re.sub(r',\s+',', ',typ)
    part.append((grp,typ,num(t[3][c]),num(t[4][c]),num(t[5][c])))
t=tables_after(s,last('(나) 수요예측 신청가격 분포'),1)[0][0]; raw['수요예측 신청가격 분포']=t
price=[]
for r in t[4:]:
    for c in range(1,len(r),2):
        grp=t[0][c]; typ=t[1][c] if t[1][c]==t[2][c] else t[1][c]+' '+t[2][c]
        price.append((r[0],grp,typ,num(r[c]),num(r[c+1])))
t=tables_after(s,last('(다) 의무보유확약 신청내역'),1)[0][0]; raw['의무보유확약 신청내역']=t
lock=[(r[0],num(r[1]),num(r[2]),r[3]) for r in t[1:]]
t=tables_after(s,last('공모 후 지분율 변동현황'),1)[0][0]; raw['공모 후 지분율 변동현황']=t
own=[]
for r in t[2:]:
    for c,stage in [(2,'공모전'),(4,'공모후'),(6,'공모후(스톡옵션 행사 가정)')]:
        own.append([r[0],r[1],stage,num(r[c]),num(r[c+1])])

# --- 보호예수(락업) 내역
t=tables_after(s,last('보호예수 내역'),1)[0][0]; raw['보호예수 내역']=t
PRE=11506876
def months(x): 
    m=re.match(r'(\d+)\s*(년|개월)',x); return None if not m else int(m.group(1))*(12 if m.group(2)=='년' else 1)
def group_of(name,rel,sh):
    if rel in('최대주주','임원','특수관계자'): return '최대주주 등'
    if 'Altos' in name: return '5%이상'
    if rel=='상장주선인': return '상장주선인 의무인수'
    return '1%이상 소유주주' if sh/PRE>=0.01 else '소액주주'
lockd=[]
for r in t[1:]:
    if r[0]=='합계': continue
    sh=num(r[3]); g=group_of(r[0],r[1],sh)
    lockd.append((r[0],r[1],g,sh,num(r[4]),r[5],r[6],months(r[6])))
assert sum(x[3] for x in lockd)==num(t[-1][3])
from collections import defaultdict
agg=defaultdict(lambda: defaultdict(int))
for x in lockd: agg[x[2]][x[7]]+=x[3]
grp_total={r[0]:num(r[2]) if num(r[2]) else num(r[4]) for r in raw['공모 후 지분율 변동현황'][2:]}
def summ(g):
    if g=='IPO 공모': return ('미확약(기관 배정분 전량 미확약, 일반청약 락업 없음)', 0, 0)
    if g=='상장주선인 신주인수권': return ('상장 후 3개월 경과 후 18개월 내 행사 가능(신주인수권)', None, 0)
    if g=='주식매수선택권': return ('해당없음(행사기간 별도)', None, 0)
    if g.replace(' ','')=='합계':
        L=sum(x[3] for x in lockd); return (f'락업 합계 {L:,}주 (공모 후 주식수 기준 나머지는 미확약)', None, L)
    d=agg.get(g,{}); locked=sum(d.values()); rest=grp_total[g]-locked
    parts=[f'{m}개월 {v:,}주' for m,v in sorted(d.items())]
    if rest>0: parts.append(f'미확약 {rest:,}주')
    ms=sorted(d)
    mono = ms[0] if (len(ms)==1 and rest==0) else None
    return (' / '.join(parts) if parts else '미확약', mono, locked)

for o in own:
    lt,mo,lk=summ(o[0]); o+= [mo,lk,lt]
own=[tuple(o) for o in own]
# --- 발행실적보고서: 기관 의무보유확약기간별 배정현황
R2='20191212000362'
s2=open('/tmp/docs/20191212000362/u.xml',encoding='utf-8').read()
t=tables_after(s2,s2.find('의무보유확약기간별 배정현황'),1)[0][0]; raw['기관투자자 의무보유확약기간별 배정현황(증권발행실적보고서)']=t
alloc=[(r[0],num(r[1]),num(r[2])) for r in t[1:]]
# --- 세부구분 지분율·락업 표 (최대주주 본인 / 특수관계인 / VC / 전문투자자 / 기타)
POST=13274876; POSTOPT=13556016
def detail_cat(name,rel):
    if rel=='최대주주': return '최대주주(본인)'
    if rel in('임원','특수관계자'): return '최대주주 특수관계인(임원 포함)'
    if rel=='벤처금융': return 'VC(벤처금융)'
    if rel=='전문투자자': return '전문투자자(금융기관·전략투자자 등)'
    if rel=='상장주선인': return '상장주선인 의무인수'
    return '기타 락업 주주(사모펀드·일반법인)'
lockd=[x+(detail_cat(x[0],x[1]),) for x in lockd]
order=['최대주주(본인)','최대주주 특수관계인(임원 포함)','VC(벤처금융)','전문투자자(금융기관·전략투자자 등)','기타 락업 주주(사모펀드·일반법인)']
fine=[]
def pct(a,b): return round(a/b*100,2) if a is not None else None
for cat in order:
    xs=[x for x in lockd if x[8]==cat]; sh=sum(x[3] for x in xs)
    bym=defaultdict(int)
    for x in xs: bym[x[7]]+=x[3]
    names=', '.join(f'{x[0]}({x[6]})' for x in xs)
    lt=' / '.join(f'{m}개월 {v:,}주' for m,v in sorted(bym.items()))
    fine.append((cat,names,sh,pct(sh,PRE),sh,pct(sh,POST),pct(sh,POSTOPT),min(bym) if len(bym)==1 else None,sh,lt))
locked_pre=sum(x[3] for x in lockd if x[8]!='상장주선인 의무인수')
other=PRE-locked_pre
fine.append(('기타 주주(락업 없음)','보호예수 대상이 아닌 기존 주주',other,pct(other,PRE),other,pct(other,POST),pct(other,POSTOPT),0,0,'미확약'))
fine.append(('IPO 공모','일반·기관 공모 배정분',None,None,1600000,pct(1600000,POST),pct(1600000,POSTOPT),0,0,'미확약(기관 배정분 전량 미확약)'))
uw=[x for x in lockd if x[8]=='상장주선인 의무인수'][0]
fine.append(('상장주선인 의무인수',uw[0],None,None,uw[3],pct(uw[3],POST),pct(uw[3],POSTOPT),uw[7],uw[3],f'{uw[7]}개월 {uw[3]:,}주'))
fine.append(('상장주선인 신주인수권','KB증권㈜',None,None,120000,pct(120000,POST),pct(120000,POSTOPT),None,0,'상장 후 3개월 경과 후 18개월 내 행사 가능'))
fine.append(('주식매수선택권','임직원',None,None,None,None,pct(281140,POSTOPT),None,0,'행사기간 별도'))
L=sum(x[3] for x in lockd)
fine.append(('합계','',PRE,100.0,POST,100.0,None,None,L,f'락업 합계 {L:,}주 (공모 후 주식수의 {L/POST*100:.2f}%)'))
assert sum(r[4] for r in fine[:-1] if r[4] and r[0]!='주식매수선택권')==POST

i=last('희망공모가액 산출내역')
ts,_=tables_after(s,i,2); raw['희망공모가액 산출내역']=ts[0]+[[]]+ts[1]
hope=[(r[0],r[1]) for r in ts[0][1:]]
k=s.rfind('PER에 의한 평가가치',0,i)
per_t=tables_after(s,k,1)[0][0]
raw['PER 평가가치(참고)']=per_t
per=[(r[0],r[1],r[2]) for r in per_t[1:]]
out='/mnt/project-files/dart/신테카바이오_2019_IPO'
db=sqlite3.connect(out+'.sqlite'); cu=db.cursor()
common='corp_code TEXT, corp_name TEXT, stock_code TEXT, rcept_no TEXT'
specs={
 'demand_participation':('투자자구분 TEXT, 투자자유형 TEXT, 건수 INTEGER, 수량 INTEGER, 경쟁률 REAL',part),
 'demand_price_distribution':('가격구간 TEXT, 투자자구분 TEXT, 투자자유형 TEXT, 건수 INTEGER, 수량 INTEGER',price),
 'lockup_commitment':('확약기간 TEXT, 신청건수 INTEGER, 신청수량 INTEGER, 비고 TEXT',lock),
 'ownership_change':('구분 TEXT, 주주명 TEXT, 시점 TEXT, 주식수 INTEGER, 지분율_pct REAL, 락업_개월 INTEGER, 락업주식수 INTEGER, 락업기간 TEXT',own),
 'lockup_detail':('주주명 TEXT, 관계 TEXT, 지분율표_구분 TEXT, 주식수 INTEGER, 공모후지분율_pct REAL, 보호예수사유 TEXT, 보호예수기간 TEXT, 락업_개월 INTEGER, 세부구분 TEXT',lockd),
 'ownership_lockup_detail':('세부구분 TEXT, 해당주주 TEXT, 공모전_주식수 INTEGER, 공모전_지분율_pct REAL, 공모후_주식수 INTEGER, 공모후_지분율_pct REAL, 스톡옵션행사가정_지분율_pct REAL, 락업_개월 INTEGER, 락업주식수 INTEGER, 락업기간 TEXT',fine),
 'ipo_allocation_by_lockup':('확약기간 TEXT, 배정수량 INTEGER, 비중_pct REAL',alloc),
 'offering_price_calc':('구분 TEXT, 내용 TEXT',hope),
 'per_valuation':('구분 TEXT, 산출내역 TEXT, 비고 TEXT',per),
}
RC={'ipo_allocation_by_lockup':R2}
wb=openpyxl.Workbook(); wb.remove(wb.active)
names={'demand_participation':'수요예측 참여내역','demand_price_distribution':'신청가격 분포','lockup_commitment':'의무보유확약','ownership_lockup_detail':'지분율·락업(최대주주·VC 구분)','ownership_change':'지분율 변동(원문 구분)',
 'lockup_detail':'보호예수(락업) 내역','ipo_allocation_by_lockup':'기관 확약기간별 배정','offering_price_calc':'희망공모가액 산출','per_valuation':'PER 평가(참고)'}
for tb,(cols,rows) in specs.items():
    cu.execute(f'DROP TABLE IF EXISTS {tb}'); cu.execute(f'CREATE TABLE {tb} ({common}, {cols})')
    n=len(cols.split(','))
    cu.executemany(f'INSERT INTO {tb} VALUES ({",".join("?"*(4+n))})',[CORP+(RC.get(tb,RCEPT),)+tuple(r) for r in rows])
    ws=wb.create_sheet(names[tb]); hdr=['corp_code','corp_name','stock_code','rcept_no']+[c.strip().split(' ')[0] for c in cols.split(',')]
    ws.append(hdr); [setattr(c,'font',Font(bold=True)) for c in ws[1]]
    for r in rows: ws.append(list(CORP)+[RC.get(tb,RCEPT)]+list(r))
cu.execute('DROP TABLE IF EXISTS source'); cu.execute('CREATE TABLE source (rcept_no TEXT, report TEXT, url TEXT)')
cu.execute('INSERT INTO source VALUES (?,?,?)',(RCEPT,RPT,f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RCEPT}'))
cu.execute('INSERT INTO source VALUES (?,?,?)',(R2,'증권발행실적보고서 (2019.12.12)',f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={R2}'))
db.commit()
ws=wb.create_sheet('원문표(그대로)')
for k,t in raw.items():
    ws.append([f'■ {k}']); ws.cell(ws.max_row,1).font=Font(bold=True)
    for r in t: ws.append(r)
    ws.append([])
ws=wb.create_sheet('출처'); ws.append(['보고서',RPT]); ws.append(['접수번호',RCEPT]); ws.append(['링크',f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={RCEPT}']); ws.append([]); ws.append(['보고서','증권발행실적보고서 (2019.12.12)']); ws.append(['접수번호',R2]); ws.append(['링크',f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={R2}']); ws.append([]); ws.append(['VC 판별 기준','투자설명서 [보호예수 내역] 표의 관계가 "벤처금융"인 주주(Altos, 스마일게이트 3개 펀드, 요즈마, 바이오헬스케어펀드, 새한창업투자). 관계가 "전문투자자"인 KAI 신성장 Pre-IPO 조합 1호, 한국산업은행 등은 VC에 넣지 않고 전문투자자로 따로 구분.']); ws.append(['최대주주','공모 전 지분율이 가장 높은 정종선(관계: 최대주주)만 따로 행으로 분리, 나머지 최대주주 등(김태순·민윤희·정종철)은 특수관계인 행']); ws.append(['참고','지분율 변동 시트의 락업기간은 투자설명서 보호예수 내역을 주주별로 합산한 것. 1%이상/소액주주 구분은 공모 전 지분율 1% 기준으로 배정. IPO 공모분은 증권발행실적보고서상 기관 배정 전량 미확약.'])
wb.move_sheet('출처',-(len(wb.sheetnames)-1))
wb.save(out+'.xlsx')
for tb in specs: print(tb, cu.execute(f'select count(*) from {tb}').fetchone())
