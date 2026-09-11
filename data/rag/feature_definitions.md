# Noroon Feature Definitions

## 1. Feature 기본 원칙

Noroon은 공공데이터를 지역 단위 Feature로 정제하여
지역의 특성을 표현한다.

지역 데이터의 기본 기준 단위는 법정동이며,
지역 간 데이터 연결에는 `region_code`를 사용한다.

Feature는 원천 데이터 또는 전처리된 지역 지표를 의미하며,
Score는 Feature를 정규화하여 0~100 범위로 표현한 값이다.


## 2. Noise

### Category

`Noise`

### 의미

지역의 소음 관련 특성을 나타내는 Category이다.

### 현재 Basic Score에 사용하는 Metric

- `noise_complaint_count`
- `noise_construction_site_count`

각 Metric의 Score를 계산한 뒤,
사용 가능한 Metric Score의 평균으로 Noise Category Score를 계산한다.


## 3. Safety

### Category

`Safety`

### 의미

지역의 안전 관련 특성을 나타내는 Category이다.

### 현재 Basic Score에 사용하는 Metric

- `flood_event_count`
- `cctv_count_per_area`

각 Metric의 Score를 계산한 뒤,
사용 가능한 Metric Score의 평균으로 Safety Category Score를 계산한다.


## 4. Commercial

### Category

`Commercial`

### 의미

지역의 상업 및 생활 관련 시설 특성을 나타내는 Category이다.

### 현재 Basic Score에 사용하는 Metric

- `restaurant_count_per_area`
- `convenience_facility_count_per_area`
- `medical_facility_count_per_area`
- `education_leisure_facility_count_per_area`

각 Metric의 Score를 계산한 뒤,
사용 가능한 Metric Score의 평균으로 Commercial Category Score를 계산한다.


## 5. Living

### Category

`Living`

### 의미

지역의 교육 및 대중교통 관련 생활 특성을 나타내는 Category이다.

### 현재 Basic Score에 사용하는 Metric

- `elementary_school_count`
- `middle_school_count`
- `high_school_count`
- `bus_morning_passenger`
- `bus_evening_passenger`

각 Metric의 Score를 계산한 뒤,
사용 가능한 Metric Score의 평균으로 Living Category Score를 계산한다.


## 6. Housing

### Category

`Housing`

### 현재 Score 정책

주거비 데이터는 지역의 주거비 특성을 나타내는 Feature 데이터로 관리한다.

현재 `FeatureBuilder`의 Basic Score 계산에서는 Housing을 제외한다.

주거비 데이터는 별도의 주거비 집계 및 시각화 로직에서 사용한다.

주거비 데이터에는 다음 주거 유형이 포함된다.

- `officetel`
- `rowhouse`
- `apartment`

주거비 시각화에서는 2024-08부터 2025-07까지의 거래 데이터를 사용한다.


## 7. Population

### Category

`Population`

### 현재 Score 정책

Population은 현재 `FeatureBuilder`의 Basic Score 계산에서 제외한다.

Population 데이터는 지역의 인구 구성 특성을 나타내는 데이터로 관리한다.

### 주요 데이터

인구 특성은 성별 및 연령별 인구 데이터를 사용한다.

예:

- 총인구
- 남자인구
- 여자인구
- 연령별 인구
- 성별·연령별 인구 비율

Population 데이터는 특정 지역이 좋거나 나쁘다는 것을 판단하기 위한 점수로 사용하지 않는다.

대신 다음 용도로 사용한다.

- 인구 특성 시각화
- 지역 간 인구 구성 특성 비교
- 지역 유사도 계산을 위한 Feature 데이터

예를 들어 특정 연령대의 인구 비율이 높은 지역과
다른 지역의 연령대별 인구 비율이 유사한지를 비교할 수 있다.

따라서 Population의 특정 연령대가 많거나 적다는 사실 자체를
긍정적 또는 부정적인 지역 특성으로 해석하지 않는다.


## 8. Base Score

### Category

`Base Score`

### 의미

Basic Score 대상 Category의 평균으로 계산되는 기본 지역 점수이다.

현재 Base Score 계산 대상은 다음 네 가지이다.

- Noise
- Safety
- Commercial
- Living

계산 방식:

```text
Base Score
=
(Noise Score
+ Safety Score
+ Commercial Score
+ Living Score)
÷ 4

## 9. Basic Score 계산 원칙

Basic Score는 각 Category에 포함된 Metric을 기반으로 계산한다.

현재 Basic Score 대상 Category는 다음 네 가지이다.

- Noise
- Safety
- Commercial
- Living

각 Category의 Basic Score 계산 과정은 다음과 같다.

1. 해당 Category에 포함된 Metric을 조회한다.
2. 해당 지역의 Metric 값을 조회한다.
3. 동일한 Metric의 전체 지역 최소값과 최대값을 조회한다.
4. 최소값과 최대값을 기준으로 Metric 값을 정규화하여 0~100 범위의 Metric Score를 계산한다.
5. 해당 Category에서 값이 존재하는 Metric의 Metric Score 평균을 계산한다.
6. 계산된 평균값을 해당 Category의 Basic Score로 사용한다.

### Metric Score

Metric Score는 개별 Metric을 0~100 범위로 변환한 값이다.

정규화는 `FeatureNormalizer`를 통해 수행한다.

### Category Basic Score

Category에 포함된 Metric 중 실제 값이 존재하는 Metric의 Score만 사용하여 평균을 계산한다.

예를 들어 특정 Category에 4개의 Metric이 정의되어 있고
그중 3개의 Metric 데이터만 존재한다면,
3개의 Metric Score를 평균하여 Category Basic Score를 계산한다.

```text
Category Basic Score
=
사용 가능한 Metric Score의 합
÷
사용 가능한 Metric 개수