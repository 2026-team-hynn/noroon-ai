# Noroon AI Server API 명세서

기준 경로: `http://{AI_SERVER_HOST}`  
지역 기능 API 기준 경로: `http://{AI_SERVER_HOST}/api/v1`

> `region_code`는 10자리 법정동 코드입니다. 예: `1111010100`

---

## 1. 서버 정보

### `GET /`

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "service": "Noroon AI Server",
  "version": "v1"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `service` | string | AI 서버 이름 |
| `version` | string | API 버전 |

---

### Error
서버가 기동되지 않았거나 네트워크 연결이 불가하면 HTTP 응답을 받지 못합니다.

---

## 2. 서버 생존 확인

### `GET /health`

서버 프로세스가 요청을 처리할 수 있는지 확인합니다. 로드밸런서·배포 환경의 liveness check 용도입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "status": "ok",
  "service": "Noroon AI Server",
  "version": "v1"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `status` | string | 항상 `ok` |
| `service` | string | AI 서버 이름 |
| `version` | string | API 버전 |

---

### Error
서버가 기동되지 않았거나 네트워크 연결이 불가하면 HTTP 응답을 받지 못합니다.

---

## 3. 서버 준비 상태 확인

### `GET /health/ready`

서버와 DB의 실제 연결 가능 여부를 확인합니다. 배포 환경의 readiness check 용도입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "status": "ready",
  "database": "connected"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `status` | string | DB까지 정상 연결되면 `ready` |
| `database` | string | DB 연결 상태. 정상 시 `connected` |

---

### Error

#### 503 Service Unavailable
```json
{
  "detail": {
    "status": "unavailable",
    "database": "disconnected"
  }
}
```

---

## 4. 지역 비교 요약

### `POST /api/v1/regions/comparison-summary`

최신 metric percentile 데이터로 법정동별 단일 요약을 메모리에서 조합한 뒤
2~3개 지역에 서버 비교 규칙을 적용합니다. AI 서버에 요약 문장을 저장하지
않습니다.
`summary`는 핵심 비교, 공통 특성, 빈 줄, 입력 순서대로 정렬한 동별 종합 문단으로
구성됩니다. 실시간 Gemini 호출과 주거비 비교는 사용하지 않습니다. 기존
`POST /api/v1/regions/ai-summary`는 하위 호환을 위해 유지하지만 deprecated
상태입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{
  "region_codes": ["1111010100", "1111010200"]
}
```

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| region_codes | string[] | Y | 비교할 법정동 코드 2~3개 |

---

## Responses

### 200 OK
```json
{
  "summary_type": "comparison",
  "region_codes": ["1111010100", "1111010200", "1111011500"],
  "summary_version": "summary-rules-v1",
  "data_version": "2026.10-percentile-v3",
  "summary": "사직동은 청운동과 신교동에 비해 출퇴근 시간대 버스 이용이 활발한 편이고 생활 편의시설 접근성도 좋은 편이에요.\n세 동 모두 대규모 공사의 영향을 덜 받고 소음과 관련된 불편이 적은 편이에요.\n\n청운동은 생활 편의시설과 여가·교육시설이 다소 부족한 편이에요.\n신교동은 생활 편의시설과 의료시설이 다소 부족한 편이에요.\n사직동은 생활 편의시설과 여가·교육시설이 보통 수준이에요.",
  "mentioned_metrics": ["commute_bus_passenger_density", "subway_accessibility_score", "convenience_facility_count"],
  "data_warning": false
}
```

| 이름 | 타입 | 설명 |
| --- | --- | --- |
| summary_type | string | 항상 `comparison` |
| region_codes | string[] | 비교한 법정동 코드 |
| summary_version | string | 문장 조합 규칙 버전 |
| data_version | string | 문장 생성에 사용한 percentile 데이터 버전 |
| summary | string | 핵심 비교와 공통 특성은 `\n`, 공통 특성과 동별 문단은 `\n\n`, 동별 문단 사이는 `\n`으로 구분한 종합 비교 문장 |
| mentioned_metrics | string[] | 요약에 활용된 지표 키 |
| data_warning | boolean | 일부 데이터가 없거나 주의가 필요한 경우 `true` |

---

### Error

#### 422 Unprocessable Entity — 선택 개수 오류
```json
{
  "detail": [
    {
      "type": "too_long",
      "loc": ["body", "region_codes"],
      "msg": "List should have at most 3 items after validation, not 4"
    }
  ]
}
```

#### 400 Bad Request — 중복 지역
```json
{
  "detail": "같은 지역을 중복 선택할 수 없습니다."
}
```

#### 503 Service Unavailable — 요약 입력 데이터 누락
```json
{
  "detail": "1111010200의 traffic metric 정보를 찾을 수 없습니다."
}
```

---

## 5. 단일 동 카테고리별 AI 분석 요약

### `POST /api/v1/regions/{region_code}/analysis-summaries`

동 1개의 최신 metric percentile 데이터로 소음·안전·생활편의·교통·인구
문장을 요청 시 규칙 기반으로 조합해 반환합니다. AI 서버에 요약 문장을 저장하지
않고, 실시간 Gemini 호출과 주거비 문장 생성도 사용하지 않습니다. `traffic`은
출퇴근 시간대 버스 이용 밀도와 지하철 접근성을 각각 독립 metric으로 사용합니다.
기존 `POST /api/v1/regions/ai-summary/categories`는 하위 호환을 위해 유지하지만
deprecated 상태입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | path | string | Y | 10자리 법정동 코드 |

### Body
```json
{
  "categories": ["noise", "safety", "convenience", "traffic", "demographics"]
}
```

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `categories` | string[] | N | 필요한 카테고리. 생략 시 전체 5개 반환 |

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010200",
  "region_name": "신교동",
  "summary_version": "summary-rules-v1",
  "data_version": "2026.10-percentile-v3",
  "summaries": {
    "traffic": {
      "summary": "출퇴근 시간대 버스 이용이 활발하고 지하철 접근성이 좋은 편입니다.",
      "mentioned_metrics": ["commute_bus_passenger_density", "subway_accessibility_score"],
      "data_warning": false
    }
  },
  "data_warning": false
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `summaries` | object | 카테고리 키로 바로 접근할 수 있는 요약 객체 |
| `summary_version` | string | 문장 조합 규칙 버전 |
| `data_version` | string | 문장 생성에 사용한 percentile 데이터 버전 |
| `summaries.{category}.summary` | string | 카테고리 요약 문장 |
| `summaries.{category}.mentioned_metrics` | string[] | 요약에 사용한 지표 키 |
| `summaries.{category}.data_warning` | boolean | 해당 카테고리 데이터 주의 여부 |
| `data_warning` | boolean | 카테고리 중 하나라도 주의가 필요한 경우 `true` |

---

### Error

#### 400 Bad Request
```json
{"detail":"같은 카테고리를 중복 선택할 수 없습니다."}
```

#### 503 Service Unavailable — 요약 입력 데이터 누락
```json
{"detail":"1111010200의 traffic metric 정보를 찾을 수 없습니다."}
```

---

## 6. 전체 지역 카테고리 요약 내보내기

### `GET /api/v1/regions/analysis-summaries/export`

BE 초기 적재 또는 일괄 갱신을 위해 서울시 전체 법정동의 카테고리 요약을 한 번에
반환합니다. 응답 문장은 요청 시 생성되며 AI 서버 DB에 따로 저장되지 않습니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "summary_version": "summary-rules-v1",
  "data_version": "2026.10-percentile-v3",
  "total_count": 467,
  "regions": [
    {
      "region_code": "1111010200",
      "region_name": "신교동",
      "summaries": {
        "noise": {
          "summary": "대규모 공사의 영향을 덜 받는 지역이고 소음과 관련된 불편이 적은 편이에요.",
          "mentioned_metrics": [
            "noise_construction_site_count",
            "noise_complaint_count"
          ],
          "data_warning": false
        }
      },
      "data_warning": false
    }
  ]
}
```

---

## 7. 전체 법정동 코드 조회

### `GET /api/v1/regions`

프론트·BE 테스트용으로 전체 법정동 코드와 이름을 반환합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| - | - | - | - | - |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "regions": [
    {
      "region_code": "1111010100",
      "region_name": "청운효자동",
      "sigungu_code": "11110",
      "sigungu_name": "종로구"
    }
  ]
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `regions` | object[] | 전체 법정동 목록. 현재 467개 |
| `regions[].region_code` | string | 10자리 법정동 코드 |
| `regions[].region_name` | string | 법정동 이름 |
| `regions[].sigungu_code` | string | 자치구 코드 |
| `regions[].sigungu_name` | string \| null | 자치구 이름 |

---

### Error
DB 연결 실패 시 서버 공통 오류가 반환됩니다.

---

## 7. 지역 피처 점수

### `GET /api/v1/regions/{region_code}/features`

최신 지역 피처 점수와 노른점수를 반환합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010200",
  "region_name": "신교동",
  "data_version": "2026.08",
  "noise_score": 84.96,
  "safety_score": 59.78,
  "convenience_score": 31.33,
  "traffic_score": 90.01,
  "base_score": 56.6
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `data_version` | string | 최신 Feature 데이터 버전 |
| `noise_score` | number | 소음 점수 |
| `safety_score` | number | 안전 점수 |
| `convenience_score` | number | 생활편의 점수 |
| `traffic_score` | number | 출퇴근 버스 이용 밀도와 지하철 접근성 기반 교통 점수 |
| `base_score` | number | 노른 종합 점수 |

---

### Error

#### 404 Not Found
```json
{
  "detail": {
    "error": {
      "code": "REGION_NOT_FOUND",
      "message": "해당 법정동을 찾을 수 없습니다."
    }
  }
}
```

#### 404 Not Found — Feature 없음
```json
{
  "detail": {
    "error": {
      "code": "FEATURE_NOT_FOUND",
      "message": "해당 지역의 Feature를 찾을 수 없습니다."
    }
  }
}
```

---

## 8. 지역 점수 스냅샷

### `GET /api/v1/regions/{region_code}/scores`

모델 버전이 포함된 최신 지역 점수 스냅샷을 반환합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "feature_version": "2026.10",
  "model_version": "basic-v1",
  "noise_score": 61.2,
  "safety_score": 72.5,
  "convenience_score": 58.4,
  "traffic_score": 57.12,
  "base_score": 64.0
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `feature_version` | string | 피처 데이터 버전 |
| `model_version` | string | 점수 모델 버전 |
| `noise_score` | number | 소음 점수 |
| `safety_score` | number | 안전 점수 |
| `convenience_score` | number | 생활편의 점수 |
| `traffic_score` | number | 출퇴근 버스 이용 밀도와 지하철 접근성 기반 교통 점수 |
| `base_score` | number | 노른 종합 점수 |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — 점수 없음
```json
{"detail":{"error":{"code":"SCORE_NOT_FOUND","message":"해당 지역의 점수 데이터를 찾을 수 없습니다."}}}
```

---

## 9. 동별 백분위

### `GET /api/v1/regions/{region_code}/percentiles`

생활편의·안전·소음·인구·교통 metric의 상위 백분위와 카테고리 백분위를 반환합니다. 교통은 출퇴근 시간대 버스 이용 밀도와 지하철 접근성을 기준으로 합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "calculation_version": "2026.10-percentile-v3",
  "metrics": [
    {
      "category_key": "safety",
      "metric_key": "cctv_count",
      "display_name": "CCTV 수",
      "unit": "개",
      "display_value": 42.0,
      "comparison_value": 31.2,
      "direction": "higher_is_better",
      "rank_order": 12,
      "cohort_size": 467,
      "top_percent": 2.57,
      "percentile_label": "상위",
      "display_percent": 3,
      "data_version": "2026"
    }
  ],
  "categories": [
    {
      "category_key": "safety",
      "category_score": 72.5,
      "rank_order": 20,
      "cohort_size": 467,
      "top_percent": 4.28,
      "percentile_label": "상위",
      "display_percent": 4,
      "feature_version": "2026.10"
    }
  ],
  "traffic": {
    "available": true,
    "message": "출퇴근 시간대 버스 이용 밀도와 지하철 접근성 데이터를 제공합니다."
  }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `calculation_version` | string | 백분위 계산 버전 |
| `metrics` | object[] | 개별 지표의 값·순위·상위 백분위 목록 |
| `metrics[].category_key` | string | `convenience`, `safety`, `noise`, `population`, `traffic` |
| `metrics[].metric_key` | string | 지표 키 |
| `metrics[].display_name` | string | 화면 표시용 지표 이름 |
| `metrics[].unit` | string | 표시 단위 |
| `metrics[].display_value` | number | 원래 값 |
| `metrics[].comparison_value` | number | 비교·순위 산정에 사용한 값 |
| `metrics[].direction` | string | `higher_is_better` 또는 `lower_is_better` |
| `metrics[].rank_order` | integer | 서울 467개 동 내 순위 |
| `metrics[].cohort_size` | integer | 비교 모집단 수 |
| `metrics[].top_percent` | number | 상위 백분율 |
| `metrics[].percentile_label` | string | 상세페이지 표시 구분: `상위` 또는 `하위` |
| `metrics[].display_percent` | integer | 상세페이지 태그에 표시할 1~50 정수 백분율 |
| `metrics[].data_version` | string | 원천 지표 데이터 버전 |
| `categories` | object[] | 카테고리 점수 백분위 목록 |
| `categories[].category_score` | number | 카테고리 점수 |
| `categories[].top_percent` | number | 카테고리 상위 백분율 |
| `categories[].percentile_label` | string | 상세페이지 표시 구분: `상위` 또는 `하위` |
| `categories[].display_percent` | integer | 상세페이지 태그에 표시할 1~50 정수 백분율 |
| `traffic` | object | 교통 지표 제공 상태 |
| `traffic.available` | boolean | 버스 이용 밀도와 지하철 접근성 데이터 제공 여부 |
| `traffic.message` | string | 교통 지표 안내 문구 |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — 백분위 없음
```json
{"detail":{"error":{"code":"PERCENTILE_NOT_FOUND","message":"해당 지역의 백분위 데이터가 없습니다."}}}
```

---

## 10. 지역·자치구·서울 점수 비교

### `GET /api/v1/regions/{region_code}/detail`

생활편의·안전·소음·교통의 해당 동 점수와 자치구·서울시 평균 점수를 반환합니다. 백분위와 인구 데이터는 포함하지 않습니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| `region_code` | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1130510300",
  "region_name": "수유동",
  "sigungu_code": "11305",
  "sigungu_name": "강북구",
  "feature_version": "2026.08",
  "scores": {
    "convenience": {
      "region_score": 51.12,
      "sigungu_average_score": 50.41,
      "seoul_average_score": 56.61
    },
    "safety": {
      "region_score": 78.16,
      "sigungu_average_score": 78.16,
      "seoul_average_score": 75.93
    },
    "noise": {
      "region_score": 82.78,
      "sigungu_average_score": 81.48,
      "seoul_average_score": 62.43
    },
    "traffic": {
      "region_score": 11.95,
      "sigungu_average_score": 23.04,
      "seoul_average_score": 56.58
    }
  }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `scores.convenience` | object | 생활편의 점수 비교 |
| `scores.safety` | object | 안전 점수 비교 |
| `scores.noise` | object | 소음 점수 비교 |
| `scores.traffic` | object | 버스 이용 밀도와 지하철 접근성 기반 교통 점수 비교 |
| `scores.*.region_score` | number | 해당 법정동 점수 |
| `scores.*.sigungu_average_score` | number | 소속 자치구 법정동 평균 점수 |
| `scores.*.seoul_average_score` | number | 서울시 법정동 평균 점수 |

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — Feature 없음
```json
{"detail":{"error":{"code":"FEATURE_NOT_FOUND","message":"해당 지역의 Feature를 찾을 수 없습니다."}}}
```

---

### `GET /api/v1/regions/{region_code}/comparison`

선택 동, 소속 자치구 평균, 서울 평균의 점수를 비교합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "sigungu_code": "11110",
  "sigungu_name": "종로구",
  "feature_version": "2026.08",
  "region": {
    "noise_score": 61.2,
    "safety_score": 72.5,
    "convenience_score": 58.4,
    "traffic_score": 57.12,
    "base_score": 64.0
  },
  "sigungu_average": {
    "noise_score": 59.8,
    "safety_score": 68.3,
    "convenience_score": 60.1,
    "traffic_score": 62.4,
    "base_score": 62.7
  },
  "seoul_average": {
    "noise_score": 55.4,
    "safety_score": 63.2,
    "convenience_score": 57.6,
    "traffic_score": 56.58,
    "base_score": 58.7
  }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `sigungu_code` | string | 자치구 코드 |
| `sigungu_name` | string \| null | 자치구 이름 |
| `feature_version` | string | 비교에 사용한 피처 버전 |
| `region` | object | 선택 동 점수 |
| `sigungu_average` | object | 소속 자치구 평균 점수 |
| `seoul_average` | object | 서울 평균 점수 |
| `*.noise_score` | number | 소음 점수 |
| `*.safety_score` | number | 안전 점수 |
| `*.convenience_score` | number | 생활편의 점수 |
| `*.traffic_score` | number | 버스 이용 밀도와 지하철 접근성 기반 교통 점수 |
| `*.base_score` | number | 노른 종합 점수 |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — Feature 없음
```json
{"detail":{"error":{"code":"FEATURE_NOT_FOUND","message":"해당 지역의 Feature를 찾을 수 없습니다."}}}
```

---

## 11. 기존 유사지역 10개

### `GET /api/v1/regions/{region_code}/similar`

온보딩에서 선택한 계약 유형에 맞춰 전세금 또는 월세액 하나만 반영한
유사도 모델(`similarity-v3`)의 유사지역 최대 10개를 반환합니다.

`similarity-v3`는 소음·안전·생활편의·교통·인구와 선택한 주거비를
각각 하나의 그룹으로 보고 동일한 비중으로 비교합니다. 인구의 여러 연령대 값은
인구 그룹 내부에서 평균하므로, 세부 항목 수가 많다는 이유로 다른 카테고리보다
과도하게 반영되지 않습니다. 유사도는 그룹별 정규화 거리로 계산합니다.

선택한 거주비 metric이 조회 동에 없으면 거주비 차원을 제외한 공통 피처로
계산하며, 이 경우 `housing_metric_applied=false`, `data_warning=true`입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |
| contract_type | Query | string | Y | `jeonse`(전세금) 또는 `monthly`(월세액) |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "contract_type": "jeonse",
  "feature_version": "2026.10",
  "model_version": "similarity-v3",
  "housing_metric_applied": true,
  "data_warning": false,
  "similar_regions": [
    {
      "region_code": "1144011200",
      "region_name": "대치동",
      "sigungu_code": "11680",
      "sigungu_name": "강남구",
      "rank": 1,
      "similarity_score": 0.93
    }
  ]
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 조회한 법정동 코드 |
| `region_name` | string | 조회한 법정동 이름 |
| `contract_type` | string | 유사도 계산에 적용한 계약 유형 |
| `feature_version` | string | 유사도 계산에 사용한 피처 버전 |
| `model_version` | string | 유사도 모델 버전 |
| `housing_metric_applied` | boolean | 선택한 거주비 metric 반영 여부 |
| `data_warning` | boolean | 거주비 결측으로 공통 피처 fallback을 사용했는지 여부 |
| `similar_regions` | object[] | 유사지역 목록. 현재 최대 10개 |
| `similar_regions[].region_code` | string | 유사 법정동 코드 |
| `similar_regions[].region_name` | string | 유사 법정동 이름 |
| `similar_regions[].sigungu_code` | string | 유사 동의 자치구 코드 |
| `similar_regions[].sigungu_name` | string \| null | 유사 동의 자치구 이름 |
| `similar_regions[].rank` | integer | 유사도 순위 |
| `similar_regions[].similarity_score` | number | 0~1 범위 유사도 점수 |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — Feature 없음
```json
{"detail":{"error":{"code":"FEATURE_NOT_FOUND","message":"해당 지역의 Feature를 찾을 수 없습니다."}}}
```

#### 404 Not Found — 유사도 없음
```json
{"detail":{"error":{"code":"SIMILARITY_NOT_FOUND","message":"해당 지역의 유사도 데이터를 찾을 수 없습니다."}}}
```

---

## 12. 동 기준 추천 목록

### `GET /api/v1/regions/{region_code}/recommendations`

카테고리별 5개 추천 동을 반환합니다.

- `score`: 기존 유사지역 10개 중 노른점수 높은 순 5개
- `housing`: 선택한 계약 유형의 대표 전세금 또는 대표 월세가 가까운 5개
- `traffic`: 버스 이용 점수와 지하철 접근성이 함께 가까운 교통 유사지역 5개

주거비 차이와 교통 거리는 소수점 첫째 자리까지 표시하며, 동률은 노른점수 내림차순입니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |
| contract_type | Query | string | Y | `jeonse`(전세금) 또는 `monthly`(월세액) |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "contract_type": "monthly",
  "feature_version": "2026.10",
  "recommendations": {
    "score": [
      {
        "region_code": "1144011200",
        "region_name": "대치동",
        "rank": 1,
        "base_score": 72.5,
        "comparison_value": null,
        "difference": null
      }
    ],
    "housing": [
      {
        "region_code": "1171010200",
        "region_name": "천호동",
        "rank": 1,
        "base_score": 67.01,
        "comparison_value": 70.0,
        "difference": 0.0
      }
    ],
    "traffic": [
      {
        "region_code": "1111010800",
        "region_name": "교남동",
        "rank": 1,
        "base_score": 64.86,
        "comparison_value": 69.1,
        "difference": 0.7
      }
    ]
  }
}
```

`comparison_value`는 `housing`에서 선택한 계약 유형의 대표 금액, `traffic`에서 버스와 지하철을 합산한 교통 점수입니다. `traffic`의 `difference`는 버스 점수와 지하철 접근성 점수의 2차원 가중 거리입니다. `score`에서는 사용하지 않아 `null`입니다. 전세금 단위는 억 원이고 월세 단위는 만 원/월입니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 조회한 법정동 코드 |
| `region_name` | string | 조회한 법정동 이름 |
| `contract_type` | string | 주거비 추천에 적용한 계약 유형 |
| `feature_version` | string | 노른점수 피처 버전 |
| `recommendations` | object | `score`, `housing`, `traffic` 카테고리별 목록 |
| `recommendations.score` | object[] | 기존 유사지역 10개 중 노른점수 상위 5개 |
| `recommendations.housing` | object[] | 대표 전세금 또는 대표 월세 차이가 가까운 5개 |
| `recommendations.traffic` | object[] | 버스 점수와 지하철 접근성을 함께 비교한 교통 유사지역 5개 |
| `recommendations.*[].region_code` | string | 추천 법정동 코드 |
| `recommendations.*[].region_name` | string | 추천 법정동 이름 |
| `recommendations.*[].rank` | integer | 카테고리 내 순위 |
| `recommendations.*[].base_score` | number | 추천 동의 노른점수 |
| `recommendations.*[].comparison_value` | number \| null | 선택한 주거 금액 또는 통합 교통 점수. `score`는 `null` |
| `recommendations.*[].difference` | number \| null | 선택 동과의 주거비 차이 또는 교통 2차원 거리. `score`는 `null` |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

#### 404 Not Found — Feature 없음
```json
{"detail":{"error":{"code":"FEATURE_NOT_FOUND","message":"해당 지역의 노른점수를 찾을 수 없습니다."}}}
```

---

## 13. 주거비 시각화

### `GET /api/v1/regions/{region_code}/housing/visualization`

계약 유형에 따라 주택 유형별 대표 전세금 또는 대표 월세와 서울 평균을 반환합니다. 전세는 보증금만, 월세는 보증금을 제외한 월세액만 사용합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |
| contract_type | Query | string | Y | `jeonse`(전세금) 또는 `monthly`(월세액) |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "contract_type": "monthly",
  "data_period_start": "2020-08",
  "data_period_end": "2025-07",
  "housing": {
    "officetel": { "count": 4, "value": 70.0 },
    "rowhouse": { "count": 8, "value": 55.0 },
    "apartment": { "count": 12, "value": 100.0 }
  },
  "seoul_average": {
    "officetel": 66.75,
    "rowhouse": 55.15,
    "apartment": 101.29
  }
}
```

`value`는 해당 유형의 거래가 없으면 `null`이며, `count`는 사용된 거래 수입니다. `contract_type=jeonse`의 금액 단위는 억 원, `contract_type=monthly`의 금액 단위는 만 원/월입니다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `contract_type` | string | 조회에 적용한 계약 유형 |
| `data_period_start` | string | 거래 데이터 시작 월 (`YYYY-MM`) |
| `data_period_end` | string | 거래 데이터 종료 월 (`YYYY-MM`) |
| `housing` | object | 동의 주택 유형별 대표 주거비 |
| `housing.officetel` | object | 오피스텔 거래 통계 |
| `housing.rowhouse` | object | 다세대·연립 거래 통계 |
| `housing.apartment` | object | 아파트 거래 통계 |
| `housing.*.count` | integer | 해당 유형 거래 수 |
| `housing.*.value` | number \| null | 대표 전세금(억 원) 또는 대표 월세(만 원/월) |
| `seoul_average` | object | 서울 전체 유형별 평균 주거비 |
| `seoul_average.*` | number \| null | 계약 유형에 따른 서울 평균 금액 |

---

### Error

#### 404 Not Found — 지역 없음
```json
{"detail":{"error":{"code":"REGION_NOT_FOUND","message":"해당 법정동을 찾을 수 없습니다."}}}
```

---

## 14. 내·외국인 인구 시각화

### `GET /api/v1/regions/{region_code}/population/visualization`

내국인은 `거주자 + 재외국민`, 외국인은 `전체 인구 - 내국인`으로 계산합니다.

## Request

### Headers
```yaml
Content-Type: application/json
```

### Parameters

### Query / Path

| 이름 | 위치 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- | --- |
| region_code | Path | string | Y | 10자리 법정동 코드 |

### Body
```json
{}
```

---

## Responses

### 200 OK
```json
{
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "data_version": "202607",
  "total": 12345.0,
  "domestic": 11980.0,
  "foreign": 365.0,
  "domestic_ratio": 97.04,
  "foreign_ratio": 2.96
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `region_code` | string | 법정동 코드 |
| `region_name` | string | 법정동 이름 |
| `data_version` | string | 인구 데이터 기준 월 (`YYYYMM`) |
| `total` | number | 전체 인구 |
| `domestic` | number | 거주자와 재외국민의 합 |
| `foreign` | number | 전체 인구에서 내국인을 뺀 인구 |
| `domestic_ratio` | number | 전체 인구 대비 내국인 비율(%) |
| `foreign_ratio` | number | 전체 인구 대비 외국인 비율(%) |

---

### Error

#### 404 Not Found
```json
{
  "detail": {
    "error": {
      "code": "POPULATION_DATA_NOT_FOUND",
      "message": "내·외국인 인구 데이터가 아직 준비되지 않았습니다."
    }
  }
}
```

#### 404 Not Found — 지역 없음
```json
{
  "detail": {
    "error": {
      "code": "REGION_NOT_FOUND",
      "message": "해당 법정동을 찾을 수 없습니다."
    }
  }
}
```

---

## 미등록·미구현 API

`POST /recommend`는 코드에만 존재하며 `main.py`에 라우터가 등록되어 있지 않습니다. 따라서 현재 서버에서는 호출할 수 없고, 호출 가능 API 명세에 포함하지 않았습니다.
