# RUN SENSE

길·도시공원·자전거도로·기상청 단기예보 데이터를 JSON-LD로 정제하고 서로 연결한 뒤, 웹에서 데이터별로 보고 연결을 따라가 볼 수 있게 만든 과제 저장소입니다.

- 웹: https://nuclear0326.github.io/run-sense/ (API 없이 여는 판: https://nuclear0326.github.io/run-sense/offline.html)
- 기상 예보는 GitHub Actions가 3시간마다 기상청 API에서 받아 JSON-LD로 바꿔 배포합니다.
- 같은 때에 코스별·예보 시각별 러닝 점수도 계산해 JSON-LD(`site/data/score.jsonld`)로 함께 배포합니다.
- 공식 라이브러리 검사(rdflib·pyshacl·pyoxigraph, Google Colab)를 길정보 v8·연결·러닝 점수로 돌려 모두 통과했습니다([data/RUN_SENSE_공식검증결과.json](data/RUN_SENSE_공식검증결과.json)).
- '통합 검색' 탭에서 길 코스·공원·자전거도로·기상 격자를 한 번에 찾고, 결과를 누르면 해당 데이터 탭에서 엽니다.

## 폴더 구조

| 경로 | 내용 |
|---|---|
| `src/template.html` | 화면 코드 하나. git 배포판과 테스트판이 같이 쓴다 |
| `site/` | GitHub Pages로 배포되는 폴더 (`index.html`, `data/`) |
| `site/data/index.json` | JSON-LD에서 화면에 필요한 값만 뽑은 인덱스 |
| `site/offline.html` | API 없는 판: 데이터를 내장한 HTML 한 파일(카카오맵·실시간 예보를 부르지 않음, 기상은 팀 샘플). 내려받아 인터넷 없이도 열림 |
| `site/data/weather.jsonld` | 기상 예보 JSON-LD. 저장소에는 팀 샘플이 들어 있고, 배포할 때 Actions가 최신 예보로 바꾼다 |
| `site/data/score.jsonld` | 러닝 점수 JSON-LD(`ko:RunScore` = 길 코스 × 예보 시각). 저장소에는 팀 샘플로 계산한 값이 있고, 배포할 때 Actions가 최신 예보로 다시 계산한다 |
| `site/data/weather_status.json` | 예보 갱신 결과(화면의 '자동 갱신 / 갱신 실패 / 샘플' 표시) |
| `config/grids.json` | 예보를 미리 받을 격자 목록. 근거는 `config/grids_reason.csv` |
| `scripts/weather_core.py`, `scripts/update_weather.py` | 기상청 단기예보 API → JSON-LD (팀 기상 코드 그대로) |
| `scripts/weather_status.py` | 예보 갱신 결과 기록 |
| `scripts/score_jsonld.py` | 예보 + 화면 인덱스 → 러닝 점수 JSON-LD (웹 화면과 같은 식) |
| `scripts/select_grids.py` | 예보 격자 고르기 (시도마다 공원+자전거 끝점이 많은 격자 2개 + 직접 추가) |
| `scripts/build_index.py` | JSON-LD → 화면 인덱스 |
| `scripts/build_site.py` | `src/template.html` → `site/index.html` |
| `scripts/build_test.py` | 테스트판(데이터를 넣은 HTML 한 파일) 만들기. 결과는 `test/`에 생기고 올리지 않는다 |
| `data/` | 공개하는 JSON-LD 결과물과 어휘·검사 파일 ([data/README.md](data/README.md)) |
| `.github/workflows/pages.yml` | 예보 갱신과 Pages 배포 |

## 공개 범위와 좌표 출처

- 길정보(전국길정보) 지점 좌표는 국토교통부 브이월드 지오코더(공공 출처)로 도로명 → 지번 주소 순서로 조회한 값입니다(길정보 JSON-LD v8). 2,706지점 중 2,652지점을 찾았고, 찾지 못한 54지점은 좌표 없음으로 둡니다(`schema:geo` 없음, K-2 연결 없음).
- 이전 판(v7)의 좌표는 카카오 로컬 API 응답이라 저장·재배포가 허용되지 않아 이 저장소에 싣지 않습니다.
- `build_index.py`에 `--public`을 붙이면 길정보를 뺀 인덱스를 만들 수 있습니다.
- API 키는 저장소에 넣지 않습니다. 기상청 서비스키는 Actions Secret `KMA_SERVICE_KEY`로만 씁니다.

## 기상 예보 자동 갱신

1. 기상청 단기예보 발표(KST 02·05·08·11·14·17·20·23시) 45분 뒤 Actions가 실행됩니다. `main`에 올릴 때와 수동 실행(Run workflow) 때도 실행됩니다.
2. `scripts/update_weather.py`가 가장 최근 발표본을 `config/grids.json`의 격자마다 받아 `site/data/weather.jsonld`로 저장합니다.
   - 격자는 100개입니다. 시도마다 공원·자전거 끝점이 많은 격자 2개와 직접 넣은 격자 2개(34개)에, 길 코스 출발 지점이 많은 격자를 더해 채웠습니다(`python scripts/select_grids.py --add 60-127 55-91 --fill 100`). 러닝 점수를 낼 수 있는 코스가 111개에서 481개로 늘었습니다.
   - 하루 호출 수는 대략 격자 수 × 24(하루 8회 × 격자당 2~3번)로 약 2,400건이며, 공공데이터포털 개발계정 한도(하루 10,000건) 안입니다.
3. 갱신에 실패해도 배포는 계속되고, 저장소의 예보가 그대로 나가며 화면에 '최근 갱신 실패'가 표시됩니다(Actions 기록에서 원인 확인).
4. 받지 않은 격자는 화면에서 '미리 받은 예보 없음'으로 표시하고 가장 가까운 예보 격자를 알려 줍니다.

격자를 바꾸려면 `python scripts/select_grids.py --per 2 --add 60-127 55-91`처럼 다시 만들고 올립니다. 격자 하나당 발표마다 API를 1~2번 부르므로, 늘리기 전에 공공데이터포털의 일일 호출 한도를 확인합니다.

## 러닝 점수 JSON-LD

- 점수 = 관문 × 시간계수 × 거리계수 × (Σ wᵢ·sᵢ / Σ wᵢ) × 100. 변수 점수는 로지스틱(시그모이드) 함수이고, 가중치(기온 .25 · 강수확률 .2 · 풍속 .1 · 습도 .3 · 하늘상태 .15)는 시나리오 테스트로 정한 값입니다. 학습한 값이 아닙니다.
- 대상은 출발 지점의 기상 격자에 예보가 있는 길 코스이고, 격자마다 가장 최근 발표본을 씁니다. 저장값의 기준은 권장 가중치과 목표 거리 5km입니다.
- 점수 노드마다 코스(`ko:scoreOf`), 근거 예보(`ko:basedOnForecast`), 격자(`dcterms:spatial`), 예보 시각, 기상 가중합·관문·시간·거리 계수를 함께 적어, 점수가 어떻게 나왔는지 따라갈 수 있습니다. 규칙은 `id:score-profile/run-v1` 노드에 있습니다.
- 웹의 '러닝 점수' 탭은 이 파일을 읽어 화면 계산과 하나하나 비교하고, 일치한 개수를 보여 줍니다.

## 카카오맵 배경 지도

git 배포판의 지도는 카카오맵 위에 점·연결선·격자 칸을 겹쳐 그립니다. 카카오맵을 불러오지 못하면(키 없음, 도메인 미등록, 인터넷 문제) 배경 없는 점 지도로 그리고, 지도 아래에 그 이유를 표시합니다. 테스트판은 항상 점 지도입니다.

1. [Kakao Developers](https://developers.kakao.com)에서 앱의 JavaScript 키를 확인하고, 그 앱의 카카오맵 사용 설정을 켭니다.
2. JavaScript 키의 'JavaScript SDK 도메인'에 `https://nuclear0326.github.io`를 등록합니다.
3. 저장소 Settings → Secrets and variables → Actions → Variables에 `KAKAO_JS_KEY`로 JavaScript 키를 넣습니다. JavaScript 키는 웹페이지에 보이는 키라 Secret이 아니라 Variable로 둡니다(등록한 도메인에서만 동작).
4. Actions에서 다시 실행하면 배포본에 `site/kakao_key.js`가 만들어집니다. 저장소에는 키를 넣지 않습니다.

## 화면 다시 만들기

JSON-LD를 다시 만들었을 때만 필요합니다. `<연결_v1>`은 연결 작업 폴더(`RUN_SENSE_연결_v1`, `code/rdfio.py`를 씀)입니다.

```
python scripts/build_index.py <연결_v1> site/data/index.json            # 웹 인덱스
python scripts/score_jsonld.py                                           # 러닝 점수 JSON-LD
python scripts/build_site.py                                             # site/index.html
python scripts/build_test.py site/data/index.json data/기상예보_샘플.jsonld   # 테스트판(인터넷 없이 여는 파일)
```

## 출처

- 공공데이터포털: 전국도시공원정보표준데이터, 전국자전거도로표준데이터, 전국길정보
- 기상청 단기예보 조회서비스(VilageFcstInfoService_2.0)
