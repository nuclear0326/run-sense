# 공개 JSON-LD 결과물

`RUN_SENSE_최종` 묶음에서 공개해도 되는 파일만 옮겼습니다. 파일 내용은 묶음과 바이트 단위로 같습니다(`RELEASE_MANIFEST.json`의 SHA-256으로 확인).

| 파일 | 내용 |
|---|---|
| `park_link.jsonld` | 전국도시공원 JSON-LD (연결용 정규화본) |
| `bike_link.jsonld` | 전국자전거도로 JSON-LD (연결용 정규화본, 기점·종점 포함) |
| `split/links_park_grid_*.jsonld` | K-3 공원 → 기상 격자 (direct: 관계만, evidence: 근거 포함) |
| `split/links_bicycle_grid_*.jsonld` | K-4 자전거 끝점 → 기상 격자 |
| `split/links_bicycle_park_*.jsonld` | K-5 자전거 끝점 → 공원 (250m 이내, 거리 기록) |
| `기상예보_샘플.jsonld` | 팀 기상 JSON-LD 샘플 |
| `vocab/` | 어휘(ttl), SHACL 규칙, SPARQL 검사 질의 |
| `RUN_SENSE_공식검증결과.json` | rdflib·pyshacl·SPARQL 공식 검증 결과(전부 통과) |

뺀 것: 길정보 JSON-LD(`roadtour_all_v7.jsonld`), 길 연결(`links_road_*`), 통합본 `links.jsonld`(길 연결 포함, 52 MB). 교수님 확인 후 추가합니다.
