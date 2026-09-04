# Noroon AI Server

AI 서버는 다음 역할을 담당합니다.

- 원본 데이터 적재
- 데이터 전처리
- 지역 Feature 생성
- 점수 계산
- 유사 지역 계산
- 추천 점수 계산

AI 서버는 LLM 문장을 생성하지 않습니다.

BE 서버가 최종 문장을 생성합니다.

---

## 실행

### 가상환경

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

Linux / WSL / macOS에서는 다음 명령으로 가상환경을 활성화합니다.

```bash
source .venv/bin/activate
```

### 로컬 DB 초기화

먼저 MySQL에 빈 데이터베이스를 생성하고 `.env`의 DB 접속 정보를 설정합니다.

```sql
CREATE DATABASE noroon_ai
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

프로젝트 루트에서 아래 명령을 실행하면 Alembic 마이그레이션을 적용하고
데이터셋 카탈로그, 법정동 및 행정동 매핑 데이터를 적재합니다.

```bash
python -m app.batch.init
```

이 명령은 기존 테이블과 데이터를 삭제하지 않으며 반복 실행할 수 있습니다.
원천 지표 데이터 수집과 Feature/점수/유사도 계산은 외부 API 키와 데이터 버전이
필요하므로 로컬 DB 초기화에 포함하지 않습니다.

스키마만 적용하거나 배포 파이프라인에서 마이그레이션을 실행할 때는 다음 명령을
사용합니다.

```bash
python -m alembic upgrade head
```

새로운 스키마 변경은 기존 SQL 파일을 수정하지 않고 새 revision으로 추가합니다.

```bash
python -m alembic revision --autogenerate -m "변경 내용"
python -m alembic upgrade head
```

`migrations/001~012.sql`은 Alembic 도입 전의 레거시 이력으로 보존하며, 신규 환경과
배포에서는 직접 순차 실행하지 않습니다.

### 데이터 파이프라인 일괄 실행

로컬 API 연동 테스트는 저장소에 포함된 면적 CSV를 이용합니다. 외부 API를
호출하지 않으며, 나머지 점수는 데이터가 없으므로 0으로 생성될 수 있습니다.

```bash
python -m app.batch.bootstrap --profile test
```

이 명령은 DB 초기화, 로컬 면적 데이터 적재·정제, Feature 생성을 순서대로 실행합니다.
실행할 작업만 미리 확인하려면 `--dry-run`을 사용합니다.

```bash
python -m app.batch.bootstrap --profile test --dry-run
```

모든 외부 데이터 수집과 Feature, 점수, 백분위, 유사도 계산은 다음 명령으로 실행합니다.

```bash
python -m app.batch.bootstrap --profile full
```

`full` 프로필은 `.env`에 모든 외부 API 키가 설정되어 있어야 하며 실행 시간이
길 수 있습니다. 이미 DB 초기화가 끝난 정기 데이터 갱신에서는 다음과 같이
초기화 단계를 생략할 수 있습니다.

```bash
python -m app.batch.bootstrap --profile full --skip-init
```

유사도 데이터만 다시 계산할 때는 다음 명령을 실행합니다.

    python -m app.batch.calculate_similarity

백분위 스냅샷만 다시 계산할 때는 다음 명령을 실행합니다.

    python -m app.batch.build_percentile_snapshots

기존 데이터가 있는 팀원·배포 환경에서 percentile 기능을 처음 적용할 때는
스키마를 먼저 올린 다음 스냅샷을 생성합니다.

    python -m alembic upgrade head
    python -m app.batch.build_percentile_snapshots

전체 배치는 FEATURE_VERSION, DATA_VERSION, POPULATION_DATA_VERSION,
MODEL_VERSION, SIMILARITY_TOP_N 설정을 사용합니다. 동일한 버전으로
재실행하면 기존 파생 데이터를 교체합니다.

운영 배포 시에는 서버 시작 명령에 전체 수집 배치를 결합하지 않습니다. 스키마 및
기준 데이터 초기화는 배포당 한 번 실행하고, 전체 수집은 별도 작업이나 스케줄러에서
필요한 주기로 실행합니다.

### 서버 실행

```bash
python -m uvicorn app.main:app --reload
```

서버 확인 주소:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs`
