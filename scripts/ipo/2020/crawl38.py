"""38커뮤니케이션 신규상장 목록(o=nw)에서 2020년 상장 기업과 상세페이지 번호를 모음 → /tmp/w/nw38.json
페이지 번호는 시간이 지나면 밀리므로, 2019/12 이전이 나올 때까지 넘김. 사이트는 오래된 TLS(약한 DH)라 curl --ciphers DEFAULT@SECLEVEL=0 사용(get38.py)."""
import sys,re,json; sys.path.insert(0,'/tmp/w/s'); from get38 import get38
allr=[]
for p in range(int(sys.argv[1]) if len(sys.argv)>1 else 1,200):
    t=get38(f'https://www.38.co.kr/html/fund/index.htm?o=nw&page={p}',f'/tmp/38raw/nw_{p}.html')
    rows=[]
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',t,re.S):
        m=re.search(r'href="\./\?o=v&(?:amp;)?no=(\d+)[^"]*"[^>]*>(.*?)</a>',tr,re.S); d=re.search(r'(\d{4}/\d{2}/\d{2})',tr)
        if m and d:
            tds=[re.sub(r'<[^>]+>|&nbsp;','',x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)]
            rows.append(dict(no=m.group(1),name=re.sub(r'<[^>]+>|&nbsp;','',m.group(2)).strip(),listing=d.group(1),offer=tds[4] if len(tds)>4 else ''))
    if not rows: break
    allr+=rows
    if rows[-1]['listing']<'2019/12': break
json.dump(allr,open('/tmp/w/nw38.json','w'),ensure_ascii=False)
print(len([r for r in allr if r['listing'].startswith('2020')]))
