---
name: asset-analysis
description: 도시 하나의 시설 유형별(학교·병원·공원·모스크) 건수를 자산 분석 통계 API에서 집계해 표와 차트용 데이터로 돌려준다.
---

# asset-analysis

- 입력: 도시 한 곳(메카·메디나)과 "시설 유형별 집계/통계" 요청. 도시가 없거나 둘 이상이면 도시를 먼저 묻는다.
- 처리: 결정론적 Workflow. 사용자 JWT로 기존 `GET /api/asset/statistics`를 호출하고(`aggregate_assets`), 유형별 `cnt` 합계를 표로 만든다. 모델은 쓰지 않으며 숫자는 API 응답에서만 나온다.
- 권한: 도시는 세션 검증의 `allowed_cities` 안이어야 한다. 밖이면 `forbidden`.
- 결과: `resultId`로 메모리 저장소(TTL, 사용자 바인딩)에 보관한다.
- 승인된 템플릿 조회: `query_assets`의 `by_municipality`(도시·시설 유형 하나·상위 N≤20, 지자체별 건수). 템플릿 밖 조회·쓰기·다른 테이블 접근은 구조적으로 불가능하다(자유 형식 SQL 없음).
- 후속 질문: "그중 학교만 표시"는 `mapContext.previousResultId`의 저장 결과(도시)를 읽어 `service.open → asset.selectCity → asset.setFacilityType` 단계를 `actions`로 돌려준다. 지도 revision이 저장 시점과 다르면 통계를 다시 조회한다. 서버는 실행 완료를 주장하지 않고 `/agent/ack`로 브라우저 결과(ok/failed/cancelled)를 기록한다. 기록은 아직 다른 응답에 쓰이지 않는다.
- 안내 문구: 통계 행의 합계이며 계획 공원을 포함할 수 있고 고유 시설 수와 다를 수 있다.
- 공원 주변 영역: "<도시> <아랍어 공원 이름> 주변 영역 보여줘". `search_parks`가 `POST /api/asset/list`에서 도시의 공원 이름을 찾고(도시별 목록은 `unqId`·이름·분류만 30분 메모리 캐시), 정확히 한 곳이면 `park_buffer`(`GET /api/asset/buffer`)의 GeoJSON을 `map.showGeoJson` 단계로 돌려준다. 반경은 자산 서비스가 공원 분류별로 고정(800m, 분류 4는 300m)하며 사용자가 바꿀 수 없다. 이름이 없거나 여러 곳이면 되묻는다.
- 범위 밖: 임의 반경·시설 수 질의(자산 서비스에 해당 API 없음), 한국어·영어 공원 이름 검색(대부분 아랍어로만 등록). 사용자 문장·결과는 로그에 남기지 않는다(D6).
