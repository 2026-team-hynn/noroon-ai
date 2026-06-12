# Noroon AI 서버 API 명세 초안

## Dataset Code

| dataset_code | category_key | 수집방식 | 갱신주기 |
|-------------|-------------|----------|----------|
| housing_officetel_rent | housing | API | 수동 실행 |
| housing_rowhouse_rent | housing | API | 수동 실행 |
| housing_apartment_rent | housing | API | 수동 실행 |
| noise_complaint | noise | CSV | 연 1회 |
| commercial_store | commercial | API | 수동 실행 |
| safety_crime | safety | CSV | 연 1회 |
| population_characteristic | population | API | 월 1회 |

---

## Data Source

### housing_officetel_rent

출처

- 국토교통부 오피스텔 전월세 실거래가 API

수집방식

- Open API

---

### housing_rowhouse_rent

출처

- 국토교통부 연립다세대 전월세 실거래가 API

수집방식

- Open API

---

### housing_apartment_rent

출처

- 국토교통부 아파트 전월세 실거래가 API

수집방식

- Open API

---

### noise_complaint

출처

- 소음진동민원현황 CSV

수집방식

- 수동 CSV 적재

갱신주기

- 연 1회

---

### commercial_store

출처

- 소상공인시장진흥공단 상가(상권)정보 API

수집방식

- Open API

---

### safety_crime

출처

- 5대범죄발생현황 CSV

수집방식

- 수동 CSV 적재

갱신주기

- 연 1회

---

### population_characteristic

출처

- 행정안전부 행정동별(통반단위) 성/연령별 주민등록 인구수 API

수집방식

- Open API

갱신주기

- 월 1회

---

## Open API Environment Variables

```env
MOLIT_API_KEY=
SEMAS_API_KEY=
MOIS_API_KEY=
```

설명

- MOLIT_API_KEY : 국토교통부 API
- SEMAS_API_KEY : 소상공인시장진흥공단 API
- MOIS_API_KEY : 행정안전부 API

---

## API Collection Endpoint

### POST /api/v1/pipelines/collect/api

기능

- Open API 데이터 수집

Request

```json
{
  "dataset_code": "housing_officetel_rent",
  "year": 2025
}
```

허용 dataset_code

```text
housing_officetel_rent
housing_rowhouse_rent
housing_apartment_rent
commercial_store
population_characteristic
```

Response

```json
{
  "success": true,
  "dataset_code": "housing_officetel_rent",
  "collected_count": 12345
}
```

---

### POST /api/v1/pipelines/collect/csv

기능

- CSV 데이터 적재

Request

```json
{
  "dataset_code": "noise_complaint",
  "data_version": "2025"
}
```

허용 dataset_code

```text
noise_complaint
safety_crime
```

Response

```json
{
  "success": true,
  "dataset_code": "noise_complaint",
  "loaded_count": 450
}
```

---

## CSV Manual Load Rule

CSV 파일 위치

```text
data/raw/noise_complaint/
data/raw/safety_crime/
```

파일명 규칙

```text
noise_complaint_2025.csv

safety_crime_2025.csv
```

수동 적재 순서

```text
1. CSV 업로드
2. data/raw 하위 저장
3. collect/csv 실행
4. raw_dataset_value 적재
5. preprocess 실행
```

---

## Common Rule

- 모든 계산 기준 키는 region_code 사용
- 행정동 데이터는 region_mapping 기준 법정동 변환
- raw_dataset_value 저장 후 cleaned_dataset_value 생성
- 점수 계산은 cleaned_dataset_value 기준 수행
- 인구 데이터는 점수화하지 않는다