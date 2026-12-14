import sys, csv, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
rows=[]
for e in root.iter('list'):
    rows.append({k:(e.findtext(k) or '').strip() for k in ['corp_code','corp_name','corp_eng_name','stock_code','modify_date']})
with open(sys.argv[2],'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), sum(1 for r in rows if r['stock_code']))
