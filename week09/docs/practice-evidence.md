# 실습 인증

실습 1: springdoc 2.8.9를 추가하고 Swagger UI와 OpenAPI 경로를 인증 인터셉터 예외로 열었다. 공개 API에는 자물쇠가 없고, 인증 API에는 bearerAuth를 명시했다.

![Swagger 전체 API 목록](../results/practice/01-swagger-api-list.png)

실습 2: 회원가입·로그인의 설명과 DTO 예시를 추가했다. 문서는 총 15개 API를 표시한다.

실습 3: 즐겨찾기 등록의 설명·인증·실패 HTTP 상태와 code를 문서화했다. Authorize에 임시 서버에서 발급한 토큰을 넣고 movieId 550으로 실제 요청했다.

![즐겨찾기 등록 문서](../results/practice/02-favorite-api-documentation.png)

![Swagger 실제 등록 성공 201](../results/practice/03-swagger-favorite-201.png)

![동일 요청 중복 409 FAVORITE409_1](../results/practice/04-swagger-duplicate-409.png)

실습 4: 가짜 Repository를 사용해 즐겨찾기 정상 저장과 중복 예외·미저장을 검증하는 단위 테스트 2개를 작성했다.

실습 5: H2와 MockMvc로 토큰 없는 401, 정상 등록 201, 중복 409, 즐겨찾기하지 않은 영화의 isFavorite=false를 검증했다. 공개 /v3/api-docs 경로 테스트도 추가했다.

![즐겨찾기와 평점 단위·통합 테스트 11개 전체 통과](../results/practice/05-all-tests-passed.png)

실습 6: FavoriteService의 중복 검사를 잠시 제거해 즐겨찾기 단위·통합 테스트 2개의 실패를 확인했다. 원본을 복구한 후 전체 11개가 다시 통과했다.

![중복 검사 제거 시 양쪽 테스트 실패](../results/practice/06-regression-two-tests-failed.png)

![실패한 통합 테스트의 오류 메시지](../results/practice/08-regression-error-message.png)

실패 이유: 중복 검사 제거로 단위 테스트는 ApiException을 받지 못했고, 통합 테스트는 DB UNIQUE 제약의 COMMON4091을 받아 기대한 FAVORITE409_1과 달라졌다.

캡처는 실제 Swagger UI와 Gradle이 생성한 HTML 테스트 보고서 화면이며, PNG 변환 외에 응답이나 결과를 수정하지 않았다. 실습 서버는 기존 DB 대신 분리된 메모리 H2와 무작위 JWT 키로 실행하고 캡처 후 종료했다.
