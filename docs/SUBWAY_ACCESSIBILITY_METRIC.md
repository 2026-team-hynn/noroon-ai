# 지하철 접근성 metric

`subway_accessibility_score`는 교통 카테고리의 독립 metric이다. 기존
`commute_bus_passenger_density`를 대체하거나 원천값 단계에서 합치지 않는다.
교통 점수에서는 두 metric을 각각 50% 반영하며, 지하철 접근성은 높을수록,
버스 승차 이용객 밀도는 낮을수록 높은 점수로 평가한다.

## 버스 승차 이용객 밀도

버스 원천값은 행정동 단위이므로 연결된 법정동 수로 출근·퇴근 시간대 승객 수를
동일 배분한다. 행정동 면적도 같은 법정동 수로 배분하며, 하나의 법정동이 여러
행정동과 연결되면 각 행정동에서 배분받은 승객 수와 면적을 각각 합산한다.

```text
법정동 배분 승객 수 = 행정동 승객 수 / 연결 법정동 수
버스 이용객 밀도 = 평균(배분 출근 승객 수, 배분 퇴근 승객 수) / 배분 면적
```

승객 수와 면적을 같은 기준으로 배분해 행정동 승객 전체가 각 법정동에 중복
적용되지 않도록 한다.

## 입력 snapshot

각 `nearby_stations` 항목은 `mapping_type`을 포함해야 한다.

```json
{
  "station_id": "station_0317",
  "station_name": "경복궁역",
  "lines": ["3"],
  "mapping_type": "inside"
}
```

허용값과 역별 가중치는 다음과 같다.

- `inside`: `1.0`
- `boundary_buffer`: `0.7`
- `fallback`: `0.3`

같은 역은 한 지역 안에서 한 번만 포함하며 `inside > boundary_buffer > fallback`
우선순위를 적용한다. `fallback`은 해당 지역에 `inside`와 `boundary_buffer` 역이
모두 없을 때만 사용할 수 있고 snapshot의 `empty_region_max_stations`를 넘을 수
없다.

## 계산

호선은 중복을 제거한다. 전체 서울 법정동의 호선 수와 가중 역 개수 P95를 각각
만점 기준으로 사용한다.

```text
line_score = min(available_line_count / line_count_p95, 1) × 50
station_score = min(weighted_station_count / weighted_station_count_p95, 1) × 50
subway_accessibility_score = line_score + station_score
```

최종 metric은 `0.00~100.00`의 사전 계산 점수이므로 Feature 단계에서 다시
Min-Max 정규화하지 않는다. 교통 카테고리 점수에서는 버스와 지하철 metric을
각각 `0.50` 가중치로 사용한다.

## 적재

```bash
python -m app.batch.ingest.load_subway_data \
  --snapshot-path data/subway/station-region-snapshot.json
```

적재 전 서울 법정동 전체 포함 여부, 지역 중복, `mapping_type`, fallback 혼용,
역 중복, 역·호선 선언 개수를 검증한다. 하나라도 맞지 않으면 DB에 저장하지
않는다.
