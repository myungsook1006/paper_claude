# 논문 자료: DART IPO 데이터

OpenDART(금융감독원 전자공시) API로 기업 공시에서 필요한 표를 뽑아 정리한 자료입니다.

## 폴더 구조
```
data/
  corp_codes/corp_codes.csv     DART 기업 고유번호 목록 (약 12만 개, 상장사 4,025개)
  ipo/
    신테카바이오_2019_IPO.sqlite   IPO 투자설명서 추출 결과 (DB)
    신테카바이오_2019_IPO.xlsx     같은 내용 엑셀
    IPO_2020_통합.sqlite / .xlsx    2020년 신규상장(코스피·코스닥) 69개사 통합 DB·엑셀
scripts/                        자료 수집·추출 코드
  ipo/build_신테카바이오_2019.py  신테카바이오 추출에 쓴 코드 (경로는 작업 당시 기준)
  ipo/2020/                     2020년 통합본 수집·추출 코드 (작업 폴더 /tmp/w 기준)
docs/IPO_추출방법.md             추출 항목과 주의사항 (2020 통합본 구조 포함)
```

## 기업을 추가할 때
`data/ipo/` 에 `기업명_연도_IPO.sqlite` / `.xlsx` 이름으로 넣습니다. 표 구조는 `docs/IPO_추출방법.md` 를 따릅니다.

## OpenDART 인증키 설정
인증키는 이 저장소에 **올리지 않습니다**.
1. `.env.example` 을 `.env` 로 복사
2. `DART_API_KEY=` 뒤에 본인 키 입력 (`.env` 는 `.gitignore` 에 있어 커밋되지 않음)
3. 예: `DART_API_KEY=... python scripts/download_corp_codes.py`
