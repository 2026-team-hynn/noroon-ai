# Noroon Scoring Rules

## 1. Score 기본 원칙

Noroon의 Score는 지역별 Metric 값을 비교 가능한 점수로 변환한 값이다.

현재 Basic Score의 대상 Category는 다음 네 가지이다.

- Noise
- Safety
- Commercial
- Living

Housing과 Population은 현재 Basic Score 계산에서 제외한다.


## 2. Metric Score

Metric Score는 개별 Metric의 지역별 값을 0~100 범위의 점수로 변환한 값이다.

각 Metric은 동일한 `metric_key`와 `data_version`을 기준으로
전체 지역의 최소값과 최대값을 구한 후 정규화한다.

```text
Metric Score
=
FeatureNormalizer를 통한 정규화 결과

## 3. Category Basic Score

Category Basic Score는 해당 Category에 포함된
Metric Score의 평균으로 계산한다.

계산 대상 Metric은 다음과 같다.

Category Basic Score는 해당 Category에 포함된
Metric Score의 평균으로 계산한다.

계산 대상 Metric은 다음과 같다.

### 3-1. Noise

사용 Metric:

noise_complaint_count
noise_construction_site_count
Noise Basic Score
=
사용 가능한 Noise Metric Score의 평균

### 3-2. Safety

사용 Metric:

flood_event_count
cctv_count_per_area
Safety Basic Score
=
사용 가능한 Safety Metric Score의 평균
3-3. Commercial

사용 Metric:

restaurant_count_per_area
convenience_facility_count_per_area
medical_facility_count_per_area
education_leisure_facility_count_per_area
Commercial Basic Score
=
사용 가능한 Commercial Metric Score의 평균

### 3-4. Living

사용 Metric:

elementary_school_count
middle_school_count
high_school_count
bus_morning_passenger
bus_evening_passenger
Living Basic Score
=
사용 가능한 Living Metric Score의 평균

## 4. 결측 Metric 처리

Category에 포함된 Metric의 데이터가 없는 경우
해당 Metric은 Category Basic Score 계산에서 제외한다.

예를 들어 Category에 4개의 Metric이 존재하지만
그중 3개의 Metric에만 데이터가 있는 경우:

Category Basic Score
=
3개 Metric Score의 합
÷
3

즉, 데이터가 없는 Metric을 임의로 0점으로 변환하여
평균에 포함하지 않는다.

## 5. Category 전체 데이터가 없는 경우

Category에 사용할 수 있는 Metric이 하나도 없는 경우
현재 구현에서는 해당 Category Basic Score를 0.00으로 처리한다.

사용 가능한 Metric Score = 0개
→ Category Basic Score = 0.00

## 6. Base Score

Base Score는 네 개의 Category Basic Score를 평균하여 계산한다.

대상 Category:

Noise
Safety
Commercial
Living

계산 방식:

Base Score
=
(Noise Basic Score
+ Safety Basic Score
+ Commercial Basic Score
+ Living Basic Score)
÷ 4

현재 구현에서는 네 Category의 Basic Score를 모두 평균한다.

Category에 사용할 수 있는 Metric이 없어
Basic Score가 0.00으로 처리된 경우에도
Base Score 계산에는 해당 값이 포함된다.

## 7. Score 계산 대상에서 제외되는 데이터
Housing

Housing은 현재 Basic Score 계산에서 제외한다.

주거비 데이터는 별도의 주거비 Metric 및 시각화 로직에서 관리한다.

Population

Population은 현재 Basic Score 계산에서 제외한다.

Population은 성별·연령별 인구 구성 데이터를 기반으로
지역 특성을 표현하며 다음 용도로 사용한다.

인구 특성 시각화
지역 유사도 계산을 위한 Feature 데이터

Population의 특정 연령대가 많거나 적다는 사실을
0~100의 좋고 나쁜 점수로 변환하지 않는다.

## 8. Score 계산 구조

전체 Score 계산 구조는 다음과 같다.

원천/정제 Metric
        │
        ▼
Metric Score
        │
        │ 0~100 정규화
        ▼
Category Basic Score
        │
        │ 사용 가능한 Metric Score 평균
        ▼
Base Score
        │
        │ Noise / Safety / Commercial / Living 평균
        ▼
지역 기본 종합 점수

## 9. 현재 Basic Score 구성

현재 구현된 Basic Score 구성은 다음과 같다.

Noise Basic Score
├── noise_complaint_count
└── noise_construction_site_count


Safety Basic Score
├── flood_event_count
└── cctv_count_per_area


Commercial Basic Score
├── restaurant_count_per_area
├── convenience_facility_count_per_area
├── medical_facility_count_per_area
└── education_leisure_facility_count_per_area


Living Basic Score
├── elementary_school_count
├── middle_school_count
├── high_school_count
├── bus_morning_passenger
└── bus_evening_passenger


Base Score
├── Noise Basic Score
├── Safety Basic Score
├── Commercial Basic Score
└── Living Basic Score

## 10. 사용자 맞춤 점수와의 구분

Base Score는 사용자별 선호도를 반영하지 않은
기본 지역 점수이다.

사용자별 가중치를 적용하는 맞춤 점수는
Base Score와 별도의 계산 과정으로 구분한다.

현재 FeatureBuilder에서 계산하는 Base Score는
Noise, Safety, Commercial, Living의 Basic Score 평균이다.