"""OpenDART 고유번호(corpCode.xml)를 내려받아 data/corp_codes/corp_codes.csv 로 저장.

사용법:  DART_API_KEY=... python scripts/download_corp_codes.py
(다운로드가 느려 2분 이상 걸릴 수 있음)
"""
import csv, io, os, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET

key = os.environ.get("DART_API_KEY")
if not key:
    sys.exit("환경변수 DART_API_KEY 를 설정하세요 (.env.example 참고).")

url = f"https://opendart.fss.or.kr/api/corpCode.xml?crtfc_key={key}"
with urllib.request.urlopen(url, timeout=600) as r:
    data = r.read()
with zipfile.ZipFile(io.BytesIO(data)) as z:
    root = ET.fromstring(z.read(z.namelist()[0]))

out = os.path.join(os.path.dirname(__file__), "..", "data", "corp_codes", "corp_codes.csv")
fields = ["corp_code", "corp_name", "corp_eng_name", "stock_code", "modify_date"]
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(fields)
    for item in root.iter("list"):
        w.writerow([(item.findtext(k) or "").strip() for k in fields])
print("저장 완료:", os.path.abspath(out))
