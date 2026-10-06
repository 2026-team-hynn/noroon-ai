# 생활 언어 해석 안내

서버가 제공하는 `level`은 `very_high`, `high`, `average`, `low`, `very_low`다.
`average`는 항상 "평범한 수준입니다"로 풀어 쓴다.

- `cctv_count`: CCTV가 잘 갖춰졌는지 또는 부족한지 설명한다.
- `flood_event_count`: 침수 피해가 드문지 또는 주의가 필요한지 설명한다.
- `noise_complaint_count`: 소음과 관련된 불편이 적은지 또는 잦은지 설명한다.
- `noise_construction_site_count`: 대규모 공사의 영향을 덜 받는지 또는 받기
  쉬운지 설명한다.
- 생활 편의 metric: 식당, 의료, 여가·교육, 생활 편의시설이 잘 갖춰졌는지
  또는 부족한지 설명한다.
- `commute_bus_passenger_density`: 출퇴근 시간대 버스 이용이 활발한지,
  평범한지, 적은지만 설명한다.
- `subway_accessibility_score`: 지하철 접근성이 좋은지, 평범한지, 이용이 다소
  제한적인지만 설명한다. 호선 수, 역 개수, 가중치나 점수는 노출하지 않는다.
- `housing_jeonse_deposit`: 전세금 부담으로 설명한다.
- `housing_monthly_rent`: 월세 부담으로 설명한다.
- 인구 metric: 해당 연령층 또는 내·외국인이 많이 거주하는지 설명한다.

소음민원은 자치구 단위 집계가 법정동에 반영된 자료다. 대규모 공사는 원천
API 등록 내용을 집계한 것으로 현재 진행 여부를 뜻하지 않는다. 교통 정보는
출퇴근 시간대 버스 이용과 지하철 접근성을 독립적으로 포함한다. 주거비는 거래 자료를 바탕으로 한 대표
금액이며 현재 매물이나 계약 가능 여부를 뜻하지 않는다.
