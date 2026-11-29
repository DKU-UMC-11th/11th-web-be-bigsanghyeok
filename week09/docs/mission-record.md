# 필수 미션 기록

1. main을 최신화하고 week09 프로젝트와 week9/14-mission 브랜치를 만들었다.
2. 기존 8주차 기능을 유지하면서 Swagger를 추가하고 문서 경로를 공개했다.
3. 전체 15개 API에 설명과 인증 여부를 표시했다. 평점 등록·수정·삭제·유저별 목록, 내 정보 조회·수정, 즐겨찾기 목록·여부·해제의 실패 HTTP 상태와 code도 적었다.
4. 평점 단위 테스트에서 중복 등록 RATING409_1, 타인 평점 수정 RATING403_1과 미저장·값 유지까지 확인했다.
5. 평점 통합 테스트에서 토큰 없이 POST /ratings의 401 AUTH401_2, 정상 토큰의 201 COMMON201과 해당 회원의 DB 저장을 검증했다.
6. 즐겨찾기 중복 검사를 제거해 단위·통합 실패를 확인하고 소스를 복구했다. 최종 build와 전체 테스트가 통과했다.

| 테스트 클래스 | 개수 | 최종 결과 |
| --- | --- | --- |
| FavoriteServiceTest | 2 | 통과 |
| FavoriteApiTest | 5 | 통과 |
| RatingServiceTest | 2 | 통과 |
| RatingApiTest | 2 | 통과 |
| 합계 | 11 | 실패 0 |

![문서화한 전체 API](../results/required-mission/01-api-documentation.png)

![본인 평점 수정 문서와 RATING403_1 응답 설명](../results/required-mission/02-rating-documentation.png)

![평점 테스트를 포함한 전체 통과](../results/required-mission/03-all-tests-passed.png)

테스트 코드는 docs/core-code.md 및 .txt에 복사 가능한 텍스트로 제공했다. 실제 보고서는 results/test-report, 중복 검사를 제거했을 때의 보고서는 results/regression-failure-report에 구분했다. tests-passed.json, regression-failure.json, openapi.json도 함께 보관했다.

테스트는 H2 메모리 DB를 사용하고 @Transactional로 데이터를 롤백해 개발용 MySQL을 건드리지 않는다. 기존 Member에는 builder가 없어 워크북 예시의 Member.builder()를 현재 프로젝트의 new Member(...) 생성자로 맞췄다.

선택 미션과 CodeRabbit 리뷰는 제외했다.
