# RUN SENSE

길·도시공원·자전거도로·기상청 단기예보 데이터를 JSON-LD로 정제하고 서로 연결한 뒤, 웹에서 데이터별로 보고 연결을 따라가 볼 수 있게 만든 과제 저장소입니다.

- 웹: GitHub Pages 주소(설정 후 `https://<계정>.github.io/run-sense/`)
- 기상 예보는 GitHub Actions가 3시간마다 기상청 API에서 받아 JSON-LD로 바꿔 배포합니다.

## 폴더 구조

| 경로 | 내용 |
|---|---|
| `src/template.html` | 화면 코드 하나. git 배포판과 테스트판이 같이 쓴다 |
| `site/` | GitHub Pages로 배포되는 폴더 (`index.html`, `data/`) |
| `site/data/index.json` | JSON-LD에서 화면에 필요한 값만 뽑은 인덱스(공개판: 길정보 제외) |
| `site/data/weather.jsonld` | 기상 예보 JSON-LD. 저장소에는 팀 샘플이 들어 있고, 배포할 때 Actions가 최신 예보로 바꾼다 |
| `site/data/weather_status.json` | 예보 갱신 결과(화면의 '자동 갱신 / 갱신 실패 / 샘플' 표시) |
| `config/grids.json` | 예보를 미리 받을 격자 목록. 근거는 `config/grids_reason.csv` |
| `scripts/weather_core.py`, `scripts/update_weather.py` | 기상청 단기예보 API → JSON-LD (팀 기상 코드 그대로) |
| `scripts/weather_status.py` | 예보 갱신 결과 기록 |
| `scripts/select_grids.py` | 예보 격자 고르기 (시도마다 공원+자전거 끝점이 많은 격자 2개 + 직접 추가) |
| `scripts/build_index.py` | JSON-LD → 화면 인덱스 |
| `scripts/build_site.py` | `src/template.html` → `site/index.html` |
| `scripts/build_test.py` | 테스트판(데이터를 넣은 HTML 한 파일) 만들기. 결과는 `test/`에 생기고 올리지 않는다 |
| `data/` | 공개하는 JSON-LD 결과물과 어휘·검사 파일 ([data/README.md](data/README.md)) |
| `.github/workflows/pages.yml` | 예보 갱신과 Pages 배포 |

## 공개 범위

- 길정보(전국길정보) 좌표는 카카오 응답 기반이라 과제용 내부 자료로 정했습니다. 그래서 이 공개 저장소와 웹에는 교수님 확인 전까지 길정보와 길이 들어간 연결(K-1 길 지점→공원, K-2 길 지점→격자)을 싣지 않습니다. 길정보까지 넣은 화면은 테스트판으로 따로 확인합니다.
- API 키는 저장소에 넣지 않습니다. 기상청 서비스키는 Actions Secret `KMA_SERVICE_KEY`로만 씁니다.

## 기상 예보 자동 갱신

1. 기상청 단기예보 발표(KST 02·05·08·11·14·17·20·23시) 45분 뒤 Actions가 실행됩니다. `main`에 올릴 때와 수동 실행(Run workflow) 때도 실행됩니다.
2. `scripts/update_weather.py`가 가장 최근 발표본을 `config/grids.json`의 격자마다 받아 `site/data/weather.jsonld`로 저장합니다.
3. 갱신에 실패해도 배포는 계속되고, 저장소의 예보가 그대로 나가며 화면에 '최근 갱신 실패'가 표시됩니다(Actions 기록에서 원인 확인).
4. 받지 않은 격자는 화면에서 '미리 받은 예보 없음'으로 표시하고 가장 가까운 예보 격자를 알려 줍니다.

격자를 바꾸려면 `python scripts/select_grids.py --per 2 --add 60-127 55-91`처럼 다시 만들고 올립니다. 격자 하나당 발표마다 API를 1~2번 부르므로, 늘리기 전에 공공데이터포털의 일일 호출 한도를 확인합니다.

## 카카오맵 배경 지도

git 배포판의 지도는 카카오맵 위에 점·연결선·격자 칸을 겹쳐 그립니다. 카카오맵을 불러오지 못하면(키 없음, 도메인 미등록, 인터넷 문제) 배경 없는 점 지도로 그리고, 지도 아래에 그 이유를 표시합니다. 테스트판은 항상 점 지도입니다.

1. [Kakao Developers](https://developers.kakao.com)에서 앱의 JavaScript 키를 확인하고, 그 앱의 카카오맵 사용 설정을 켭니다.
2. JavaScript 키의 'JavaScript SDK 도메인'에 `https://nuclear0326.github.io`를 등록합니다.
3. 저장소 Settings → Secrets and variables → Actions → Variables에 `KAKAO_JS_KEY`로 JavaScript 키를 넣습니다. JavaScript 키는 웹페이지에 보이는 키라 Secret이 아니라 Variable로 둡니다(등록한 도메인에서만 동작).
4. Actions에서 다시 실행하면 배포본에 `site/kakao_key.js`가 만들어집니다. 저장소에는 키를 넣지 않습니다.

## 화면 다시 만들기

JSON-LD를 다시 만들었을 때만 필요합니다. `<연결_v1>`은 연결 작업 폴더(`RUN_SENSE_연결_v1`, `code/rdfio.py`를 씀)입니다.

```
python scripts/build_index.py <연결_v1> site/data/index.json --public   # 공개판 인덱스(길정보 제외)
python scripts/build_site.py                                             # site/index.html
python scripts/build_index.py <연결_v1> test/index_full.json             # 테스트판용 전체 인덱스
python scripts/build_test.py test/index_full.json data/기상예보_샘플.jsonld
```

## 출처

- 공공데이터포털: 전국도시공원정보표준데이터, 전국자전거도로표준데이터, 전국길정보
- 기상청 단기예보 조회서비스(VilageFcstInfoService_2.0)
