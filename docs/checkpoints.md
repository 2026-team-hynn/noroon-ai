# Issue #3 보류 항목

## DB 연결 테스트

현재 개발 환경에 실제 MySQL(RDS 포함)이 존재하지 않음.

보류 대상

- tests/test_region_repository.py
- 실제 Session 연결 테스트

재개 조건

- 로컬 MySQL 구축
또는
- AWS RDS 생성 완료

검증 항목

- region 조회
- admin_code -> region_code 조회
- FK 정상 동작 확인