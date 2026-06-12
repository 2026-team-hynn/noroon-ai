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