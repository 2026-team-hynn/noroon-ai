# 지역 분석 요약 Snapshot

지역 분석 요약은 API 요청 시 Gemini를 호출하지 않는다. percentile snapshot을
기준으로 법정동별 문장을 미리 생성한 뒤, 검증을 통과한 활성 버전만 API에서
조회한다.

## 포함 카테고리

- `noise`
- `safety`
- `convenience`
- `traffic`
- `demographics`

주거비는 문장을 생성하거나 지역 비교에 사용하지 않는다. 전세·월세 값은
주거비 시각화, 유사 지역, 추천 API에서만 제공한다.

## DB migration

```bash
alembic upgrade head
```

## Snapshot 생성

전체 법정동을 생성하되 활성화하지 않는다.

```bash
python -m app.batch.build_analysis_summary_snapshots
```

특정 법정동만 생성해 문장을 확인한다.

```bash
python -m app.batch.build_analysis_summary_snapshots \
  --region-code 1111010200
```

전체 생성 및 검증 후 신규 버전을 활성화한다.

```bash
python -m app.batch.build_analysis_summary_snapshots --activate
```

단일 지역 생성과 `--activate`는 함께 사용할 수 없다. 일부 지역만 생성한 버전이
운영에 노출되는 것을 방지하기 위한 제한이다.

## 감사

```bash
python -m app.batch.audit_analysis_summary_snapshots
```

다음을 검사한다.

- percentile 대상 지역과 snapshot 지역 수 일치
- 지역별 5개 카테고리 존재
- 문장 누락과 금칙어 없음
- 비교 등급과 비교 백분위 범위 유효
- 주거비 카테고리 없음

## 버전 전환

생성 중인 행은 `building`, 검증을 통과한 행은 `validated` 상태다. 전체 지역이
정상 생성된 경우에만 기존 `active` 버전을 `inactive`로 바꾸고 신규 버전을
`active`로 전환한다. 생성 또는 검증에 실패하면 기존 활성 버전을 유지한다.

## API 처리

- 단일 요약 API는 활성 snapshot 한 건을 조회한다.
- 비교 API는 활성 snapshot 2~3건의 문장, 등급, 백분위, 근거 metric에 서버
  규칙을 적용한다.
- 두 API 모두 실시간 Gemini/File Search 호출을 수행하지 않는다.
