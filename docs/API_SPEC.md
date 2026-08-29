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

## 4. Gemini AI 지역 요약

### `POST /api/v1/regions/ai-summary`

동 1개는 단일 요약, 동 2~3개는 비교 요약을 생성합니다.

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
| region_codes | string[] | Y | 법정동 코드 1~3개 |

---

## Responses

### 200 OK
```json
{
  "summary_type": "comparison",
  "summary": "두 지역 모두 생활편의 수준은 평균 이상입니다.",
  "mentioned_metrics": ["cctv_count", "medical_facility_count"],
  "data_warning": false
}
```

| 이름 | 타입 | 설명 |
| --- | --- | --- |
| summary_type | string | `single` 또는 `comparison` |
| summary | string | Gemini가 생성한 요약 문장 |
| mentioned_metrics | string[] | 요약에 활용된 지표 키 |
| data_warning | boolean | 일부 데이터가 없거나 주의가 필요한 경우 `true` |

---

### Error

#### 400 Bad Request
```json
{
  "detail": "region_codes must contain between 1 and 3 region codes"
}
```

#### 502 Bad Gateway
```json
{
  "detail": "Gemini summary generation failed"
}
```

---

## 5. 지역 피처 점수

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
  "region_code": "1111010100",
  "region_name": "청운효자동",
  "data_version": "2026.08",
  "noise_score": 61.2,
  "safety_score": 72.5,
  "convenience_score": 58.4,
  "education_score": null,
  "traffic_score": null,
  "base_score": 64.0
}
```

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

`FEATURE_NOT_FOUND`도 같은 형식으로 반환될 수 있습니다.

---

## 6. 지역 점수 스냅샷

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
  "feature_version": "2026.08",
  "model_version": "basic-v1",
  "noise_score": 61.2,
  "safety_score": 72.5,
  "convenience_score": 58.4,
  "education_score": null,
  "traffic_score": null,
  "base_score": 64.0
}
```

---

### Error
`404 REGION_NOT_FOUND` 또는 `404 SCORE_NOT_FOUND`를 반환합니다.

---

## 7. 동별 백분위

### `GET /api/v1/regions/{region_code}/percentiles`

생활편의·안전·소음 지표의 상위 백분위와 카테고리 백분위를 반환합니다. 교통 호선 수는 원천 데이터가 없어 항상 `available: false`입니다.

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
  "calculation_version": "2026.08",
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
      "feature_version": "2026.08"
    }
  ],
  "traffic": {
    "available": false,
    "message": "데이터가 없습니다."
  }
}
```

---

### Error
`404 REGION_NOT_FOUND` 또는 `404 PERCENTILE_NOT_FOUND`를 반환합니다.

---

## 8. 지역·자치구·서울 점수 비교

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
    "education_score": null,
    "traffic_score": null,
    "base_score": 64.0
  },
  "sigungu_average": {
    "noise_score": 59.8,
    "safety_score": 68.3,
    "convenience_score": 60.1,
    "education_score": null,
    "traffic_score": null,
    "base_score": 62.7
  },
  "seoul_average": {
    "noise_score": 55.4,
    "safety_score": 63.2,
    "convenience_score": 57.6,
    "education_score": null,
    "traffic_score": null,
    "base_score": 58.7
  }
}
```

---

### Error
`404 REGION_NOT_FOUND` 또는 `404 FEATURE_NOT_FOUND`를 반환합니다.

---

## 9. 기존 유사지역 10개

### `GET /api/v1/regions/{region_code}/similar`

기존 혼합 피처 유사도 모델(`basic-v1`)로 계산된 유사지역 최대 10개를 반환합니다.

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
  "feature_version": "2026.08",
  "model_version": "basic-v1",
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

---

### Error
`404 REGION_NOT_FOUND`, `404 FEATURE_NOT_FOUND` 또는 `404 SIMILARITY_NOT_FOUND`를 반환합니다.

---

## 10. 동 기준 추천 목록

### `GET /api/v1/regions/{region_code}/recommendations`

카테고리별 5개 추천 동을 반환합니다.

- `score`: 기존 유사지역 10개 중 노른점수 높은 순 5개
- `housing`: 오피스텔·다세대·아파트 값 중 0을 제외한 평균 주거비가 가까운 5개
- `commute_bus`: 오전·오후 버스 이용객을 동 면적으로 보정한 평균 밀도가 가까운 5개

주거비·버스 밀도 차이는 소수점 첫째 자리까지 비교하며, 동률은 노른점수 내림차순입니다.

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
  "feature_version": "2026.08",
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
        "comparison_value": 2812.5,
        "difference": 0.0
      }
    ],
    "commute_bus": [
      {
        "region_code": "1111010800",
        "region_name": "교남동",
        "rank": 1,
        "base_score": 64.86,
        "comparison_value": 2065.7,
        "difference": 0.0
      }
    ]
  }
}
```

`comparison_value`는 `housing`에서 평균 주거비, `commute_bus`에서 출퇴근 버스 밀도입니다. `score`에서는 사용하지 않아 `null`입니다.

---

### Error
`404 REGION_NOT_FOUND` 또는 `404 FEATURE_NOT_FOUND`를 반환합니다.

---

## 11. 주거비 시각화

### `GET /api/v1/regions/{region_code}/housing/visualization`

주택 유형별 대표 주거비와 서울 평균을 반환합니다.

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
  "data_period_start": "2024-08",
  "data_period_end": "2025-07",
  "housing": {
    "officetel": { "count": 4, "value": 3200.0 },
    "rowhouse": { "count": 8, "value": 2100.0 },
    "apartment": { "count": 12, "value": 5400.0 }
  },
  "seoul_average": {
    "officetel": 2800.0,
    "rowhouse": 1900.0,
    "apartment": 5100.0
  }
}
```

`value`는 해당 유형의 거래가 없으면 `null`이며, `count`는 사용된 거래 수입니다.

---

### Error
`404 REGION_NOT_FOUND`를 반환합니다.

---

## 12. 내·외국인 인구 시각화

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

`REGION_NOT_FOUND`도 같은 형식으로 반환될 수 있습니다.

---

## 미등록·미구현 API

`POST /recommend`는 코드에만 존재하며 `main.py`에 라우터가 등록되어 있지 않습니다. 따라서 현재 서버에서는 호출할 수 없고, 호출 가능 API 명세에 포함하지 않았습니다.
