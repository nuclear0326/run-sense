# 공개 JSON-LD 결과물

연결 작업 결과를 최종 이름으로 옮긴 파일입니다(`RELEASE_MANIFEST.json`에 작업 판 이름과 SHA-256 대응).

| 파일 | 내용 |
|---|---|
| `roadtour_all_v8.jsonld` | 전국길정보 JSON-LD v8 (지점 좌표: 국토교통부 브이월드 지오코더, 2,652지점 · 좌표 없음 54지점) |
| `park_link.jsonld` | 전국도시공원 JSON-LD (연결용 정규화본) |
| `bike_link.jsonld` | 전국자전거도로 JSON-LD (연결용 정규화본, 기점·종점 포함) |
| `split/links_road_park_*.jsonld` | K-1 길 지점 → 공원 (direct: 관계만, evidence: 근거 포함) |
| `split/links_road_grid_*.jsonld` | K-2 길 지점 → 기상 격자 (2,652) |
| `split/links_park_grid_*.jsonld` | K-3 공원 → 기상 격자 |
| `split/links_bicycle_grid_*.jsonld` | K-4 자전거 끝점 → 기상 격자 |
| `split/links_bicycle_park_*.jsonld` | K-5 자전거 끝점 → 공원 (250m 이내, 거리 기록) |
| `split/links_index.jsonld` | 분할 파일 색인 |
| `기상예보_샘플.jsonld` | 팀 기상 JSON-LD 샘플 |
| `vocab/` | 어휘(ttl), SHACL 규칙, SPARQL 검사 질의 |

- 통합본 `links.jsonld`(44 MB)는 분할 파일 11개의 합집합과 같아서(검사 통과) 저장소에는 넣지 않았습니다.
- 검사: 자체 파서·형태 검사 위반 0, 오류 탐지 시험 통과. rdflib·pyshacl·pyoxigraph 공식 검사(`RUN_SENSE_공식검증결과.json`, Google Colab, 2026-12-06)도 v8 판으로 다시 돌려 모두 통과했습니다: 길정보 v8·links·공원·자전거의 Turtle과 JSON-LD가 같은 그래프, SHACL 3종 통과, 전역 SPARQL 5개 0행, 러닝 점수(`site/data/score.jsonld`) 참조·범위·재계산 일치.
