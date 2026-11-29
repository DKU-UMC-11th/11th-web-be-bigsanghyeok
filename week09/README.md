# Week 09 — Swagger와 자동 테스트

8주차 기능을 바탕으로 실습 1~6과 필수 미션을 구현했다.

- Swagger: 전체 API 설명, 요청 DTO 예시, 인증 필요 여부, 실패 HTTP 상태와 code
- 즐겨찾기: 단위 테스트 2개, H2 통합 테스트 5개(공개 문서 경로 포함)
- 평점: 단위 테스트 2개(중복·타인 수정), 통합 테스트 2개(토큰 없는 401·정상 201)
- 중복 검사 제거 시 단위·통합 테스트 실패를 확인하고 원본 복구

```powershell
.\gradlew.bat --no-daemon build
# 개발 DB 없이 Swagger 확인: 테스트용 메모리 H2로 실행
.\gradlew.bat writeDemoClasspath
python validation\serve_demo.py
# Swagger: http://localhost:18089/swagger-ui.html
# 다른 터미널에서 종료
Set-Content .validation-runtime\stop stop
```

일반 MySQL 실행은 `.env.example` 항목을 실제 환경변수에 설정한 뒤 `gradlew.bat bootRun`을 사용한다. `.env`는 자동 로딩하지 않는다. JWT 비밀키와 DB 비밀번호를 커밋하지 않는다.

`src/test/resources/application.yml`의 H2 설정은 테스트 전용이며, 실제 개발 DB를 건드리지 않는다. Swagger 인증 캡처용 서버 역시 별도의 메모리 DB·무작위 JWT 키를 사용한다.

실습 6 재현: `python validation\check_regression.py` (일시적으로 중복 검사 제거 → 실패 보고서 보관 → finally에서 소스 복구). 이후 `gradlew.bat test`로 다시 통과시킨다.

인증 PNG와 실제 Gradle 테스트 보고서는 `results`, 복사할 핵심 코드는 `docs/core-code.md` 및 `.txt`에 있다. 선택 미션과 CodeRabbit 리뷰는 제외했다.
