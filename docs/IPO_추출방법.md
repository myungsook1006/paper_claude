# IPO 투자설명서 표 추출 방법

## 추출 항목
1. 수요예측 참여내역 → `demand_participation`
2. 수요예측 신청가격 분포 → `demand_price_distribution`
3. 의무보유확약 신청내역 → `lockup_commitment`
4. 공모 후 지분율 변동현황(락업 개월수·락업주식수·락업기간 포함) → `ownership_change`
   - 주주별 보호예수 상세 → `lockup_detail`
   - 최대주주 본인 / 특수관계인 / VC 등 세부구분별 지분·락업물량 → `ownership_lockup_detail`
5. 희망공모가액 산출내역 → `offering_price_calc`, `per_valuation`
6. 기관투자자 의무보유확약기간별 배정현황 (**증권발행실적보고서**) → `ipo_allocation_by_lockup`
7. 출처(접수번호·URL) → `source`

모든 표에 `corp_code`, `corp_name`, `stock_code`, `rcept_no` 열이 있어 여러 기업을 한 DB에 쌓을 수 있습니다(long 형식).

## 주의할 점
- 수요예측 결과 표는 최초 투자설명서에는 없고, 발행조건 확정 후의 최종 **[기재정정]투자설명서**에만 있습니다. (예: 신테카바이오 `20191206000577`)
- `document.xml` 원문은 일부가 cp949 인코딩이고, `<주6>` 같은 이스케이프되지 않은 꺾쇠 때문에 XML 파서가 내용을 잃습니다. → `lxml.html`로 표 조각을 파싱하고 rowspan/colspan을 풀어 격자로 만듭니다.
- 같은 표 제목이 여러 번 나오면 **마지막** 등장 위치 다음의 TABLE을 씁니다(앞쪽은 정정 전·후 대비표).
- 지분율 변동표의 락업기간은 투자설명서의 보호예수 내역을 주주별로 합산한 것입니다.
