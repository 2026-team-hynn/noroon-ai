# Gemini 입출력 계약

입력의 `task_type`은 `single_summary` 또는 `comparison_summary`다.
각 지역에는 카테고리 백분위, 세부 지표 값과 백분위, 인구 구성, 교통
데이터 없음 상태가 들어온다.

출력은 JSON 객체 하나만 반환한다.

```json
{
  "summary": "사용자에게 보여줄 한국어 요약",
  "mentioned_metrics": ["medical_facility_count"],
  "data_warning": false
}
```

- `summary` 외의 설명이나 Markdown을 출력하지 않는다.
- `mentioned_metrics`에는 summary의 근거로 실제 언급한 metric_key만 넣는다.
- 데이터 한계가 문장에 영향을 주었으면 `data_warning`을 true로 한다.

카테고리별 분석 요청에서는 요청받은 `category_key`마다 결과를 하나씩 반환한다.

```json
{
  "summaries": [
    {
      "category_key": "traffic",
      "summary": "출퇴근 시간대 버스 이용이 활발한 편입니다.",
      "mentioned_metrics": ["commute_bus_passenger_density"],
      "data_warning": false
    }
  ]
}
```

- 요청받지 않은 카테고리를 추가하지 않는다.
- `traffic`은 버스 이용 밀도만 근거로 작성하며 지하철 정보를 언급하지 않는다.
- `housing`은 주택 유형별 대표 월세만 근거로 작성한다.
- `demographics`는 연령대와 내·외국인 구성 비율만 근거로 작성한다.
