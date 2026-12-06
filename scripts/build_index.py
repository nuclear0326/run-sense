"""RUN SENSE 시각화용 화면 인덱스 만들기 (테스트판·git 배포판 공용).

AIRD 팩처럼 화면에는 JSON-LD를 그대로 읽지 않고, JSON-LD에서 화면에 필요한 값만 뽑은 일반 JSON 인덱스를 쓴다.
값은 JSON-LD의 글자를 그대로 옮기고(숫자는 float 변환만), 새로 만든 값은 직선거리처럼 '계산'이라고 표시한다.
시도 이름은 화면 필터용으로만 옛 이름을 현재 행정명으로 맞춘다(연결 규칙 K-1과 같은 표).
사용: python build_index.py <RUN_SENSE_연결_v1 폴더> <출력 json> [--public]
  --public: 공개 저장소·웹(git 배포판)용. 길정보(카카오 좌표 기반)와 길 연결(K-1·K-2)을 빼고 meta.excluded=['road']를 남긴다.
"""
import json, sys, math, hashlib
from collections import defaultdict, Counter
from pathlib import Path

LINK = Path(sys.argv[1]); OUTF = Path(sys.argv[2]); PUBLIC = '--public' in sys.argv[3:]
sys.path.insert(0, str(LINK / 'code'))
from rdfio import parse_jsonld, index, RDF_TYPE  # noqa: E402

S, KO, DC, DT, W, GEO = ('http://schema.org/', 'https://example.org/knowledgemap/vocab/', 'http://purl.org/dc/terms/',
                         'https://www.datatourisme.fr/ontology/core#', 'http://www.w3.org/2003/01/geo/wgs84_pos#', 'http://www.opengis.net/ont/geosparql#')
RDFS, LOCN, ID = 'http://www.w3.org/2000/01/rdf-schema#', 'http://www.w3.org/ns/locn#', 'https://example.org/knowledgemap/id/'
SIDO = {'전라남도': '전남광주통합특별시', '광주광역시': '전남광주통합특별시', '강원도': '강원특별자치도', '전라북도': '전북특별자치도'}
SIDO_OK = {'서울특별시', '부산광역시', '대구광역시', '인천광역시', '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
           '충청북도', '충청남도', '전북특별자치도', '전남광주통합특별시', '경상북도', '경상남도', '제주특별자치도'}


def sido_of(text):
    if not text: return ''
    t = text.split()[0]
    t = SIDO.get(t, t)
    return t if t in SIDO_OK else ''


def load(p): return parse_jsonld(json.loads(Path(p).read_text(encoding='utf-8')))
def one(ix, s, p):
    v = ix.get(s, {}).get(p)
    return next(iter(sorted(v)))[1] if v else None
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def r6(x): return None if x is None else round(x, 6)
def hav(a, b, c, d):
    R = 6371008.8; p1, p2 = math.radians(a), math.radians(c)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


# ---------- 연결: 격자 · 길→공원 · 자전거→공원
L = load(LINK / 'result/links_v1.jsonld')
grid_of, road_park, near = {}, defaultdict(list), defaultdict(list)
for s, p, o in L:
    if p == GEO + 'sfWithin': grid_of[s] = o[1].rsplit('/', 1)[1]
    elif p == S + 'containedInPlace': road_park[s].append(o[1])
LI = index(L)
for st in [s for s, p, o in L if p == KO + 'distanceMetres']:
    q = LI[st]; near[one(LI, st, 'http://www.w3.org/1999/02/22-rdf-syntax-ns#subject')].append(
        (one(LI, st, 'http://www.w3.org/1999/02/22-rdf-syntax-ns#object'), float(one(LI, st, KO + 'distanceMetres'))))
del L, LI
# K-1 근거 문구와 보류 후보(연결 결과 표)
import csv
def rows(name): return list(csv.DictReader(open(LINK / 'result/tables' / name, encoding='utf-8-sig')))
k1_basis = {r['place_id']: r['basis'] for r in rows('road_park.csv')}
k1_held = {r['place_id']: [c.replace(ID, 'id:') for c in r['candidates'].split()] for r in rows('road_park_held.csv')}

# ---------- 길정보
R = load(LINK / 'inp/road/roadtour_all_v8.jsonld'); RI = index(R)
ROAD_TRIPLES = len(R)
tours = sorted(s for s in RI if ('iri', DT + 'Tour') in RI[s].get(RDF_TYPE, set()))
rec_of = defaultdict(list)
for s in RI:
    for o in RI[s].get(S + 'about', ()): rec_of[o[1]].append(s)


def place(pid):
    if not pid: return None
    addrs = {}
    for o in RI.get(pid, {}).get(LOCN + 'address', ()):
        kind = one(RI, o[1], DC + 'type').rsplit('/', 1)[1]; addrs[kind] = one(RI, o[1], LOCN + 'fullAddress')
    g = one(RI, pid, S + 'geo')
    lat = num(one(RI, g, S + 'latitude')) if g else None; lon = num(one(RI, g, S + 'longitude')) if g else None
    st = one(RI, g, DC + 'type').rsplit('/', 1)[1] if g else ''
    alts = sorted(o[1] for o in RI.get(pid, {}).get(S + 'alternateName', ()))
    return {'id': pid.replace(ID, 'id:'), 'name': one(RI, pid, S + 'name') or '', 'alt': alts, 'road': addrs.get('road', ''), 'lot': addrs.get('lot', ''),
            'lat': r6(lat), 'lon': r6(lon), 'geo': st, 'grid': grid_of.get(pid, ''), 'parks': [x.replace(ID, 'id:') for x in road_park.get(pid, [])],
            'basis': k1_basis.get(pid.rsplit('/', 1)[1], ''), 'held': k1_held.get(pid.rsplit('/', 1)[1], [])}


roads = []
for t in tours:
    sp, ep = place(one(RI, t, DT + 'isLocatedAt')), place(one(RI, t, DT + 'arrivedAt'))
    il = one(RI, t, S + 'itinerary'); n_stop = len(RI.get(il, {}).get(S + 'itemListElement', ())) if il else 0
    mgr = one(RI, t, DT + 'hasManagementContact')
    recs = rec_of.get(t, []); prov = sorted({one(RI, one(RI, r, S + 'provider'), S + 'name') or '' for r in recs} - {''})
    dates = sorted({one(RI, r, KO + 'dataReferenceDate') or '' for r in recs} - {''})
    sido = ''
    for pl in (sp, ep):
        for a in (pl or {}).get('road', ''), (pl or {}).get('lot', ''):
            sido = sido or sido_of(a)
    dist = num(one(RI, t, DT + 'tourDistance')); dur = num(one(RI, t, DT + 'duration'))
    roads.append({'id': t.replace(ID, 'id:'), 'name': one(RI, t, RDFS + 'label') or '', 'desc': one(RI, t, RDFS + 'comment') or '',
                  'route': one(RI, t, KO + 'routeText') or '', 'km': None if dist is None else round(dist / 1000, 3), 'min': None if dur is None else int(dur),
                  'stops': n_stop, 'sido': sido, 'start': sp, 'end': ep,
                  'mgr': one(RI, mgr, S + 'name') or '' if mgr else '', 'tel': one(RI, mgr, S + 'telephone') or '' if mgr else '',
                  'prov': prov, 'date': dates})
del R, RI

# ---------- 공원
P = load(LINK / 'result/park_link_v1.jsonld'); PI = index(P)
parks = []
for s in sorted(x for x in PI if ('iri', S + 'Park') in PI[x].get(RDF_TYPE, set())):
    lot = one(PI, s, KO + 'lotAddress') or ''; road = one(PI, s, S + 'address') or ''
    sido = sido_of(lot) or sido_of(road) or sido_of(one(PI, s, DC + 'publisher'))
    fac = {k: one(PI, s, KO + k) or '' for k in ('sportFacilities', 'playFacilities', 'convenienceFacilities', 'culturalFacilities', 'otherFacilities')}
    parks.append([s.replace(ID + 'park/', ''), one(PI, s, S + 'name') or '', one(PI, s, S + 'additionalType') or '', sido,
                  r6(num(one(PI, s, S + 'latitude'))), r6(num(one(PI, s, S + 'longitude'))), num(one(PI, s, KO + 'area')),
                  grid_of.get(s, ''), lot or road, one(PI, s, KO + 'managedBy') or '', sum(1 for v in fac.values() if v)])
del P, PI

# ---------- 자전거도로
B = load(LINK / 'result/bike_link_v1.jsonld'); BI = index(B)
park_name = {('id:park/' + r[0]): r[1] for r in parks}
bikes = []
for s in sorted(x for x in BI if ('iri', S + 'Place') in BI[x].get(RDF_TYPE, set()) and not x.endswith(('/start', '/end'))):
    st, en = s + '/start', s + '/end'
    def pt(e): return (r6(num(one(BI, e, W + 'lat'))), r6(num(one(BI, e, W + 'long')))) if e in BI else (None, None)
    (a, b), (c, d) = pt(st), pt(en)
    straight = round(hav(a, b, c, d)) if None not in (a, b, c, d) else None
    def nb(e): return [[o.replace(ID + 'park/', ''), round(m, 1)] for o, m in sorted(near.get(e, []), key=lambda x: x[1])]   # K-5 전부, 거리(m) 링크 값 그대로
    reg = one(BI, s, S + 'addressRegion') or ''
    bikes.append([s.replace(ID + 'bicycle/', ''), one(BI, s, S + 'name') or '', SIDO.get(reg, reg), one(BI, s, S + 'addressLocality') or '',
                  a, b, c, d, straight, grid_of.get(st, ''), grid_of.get(en, ''), one(BI, s, KO + 'managingDepartment') or '',
                  one(BI, s, KO + 'startLotAddress') or one(BI, s, KO + 'startRoadAddress') or '', one(BI, s, KO + 'endLotAddress') or one(BI, s, KO + 'endRoadAddress') or '',
                  nb(st), nb(en)])
del B, BI

man = json.loads((LINK / 'result/output_manifest_v1.json').read_text(encoding='utf-8'))
off = json.loads((LINK / 'result_checks/RUN_SENSE_공식검증결과.json').read_text(encoding='utf-8'))
linfo = json.loads((LINK / 'result/links_info_v1.json').read_text(encoding='utf-8'))
idx = {
    'meta': {'built': '2026-12-06', 'source': 'RUN SENSE JSON-LD (길정보 v8 공공 좌표, 공원·자전거 연결용 정규화본 v1, links v1)',
             'sha256': {k: man[k]['sha256'][:12] for k in ('links_v1.jsonld', 'park_link_v1.jsonld', 'bike_link_v1.jsonld')},
             'triples': {'road': ROAD_TRIPLES, 'park': off['parse']['park_link_v1']['turtle_triples'],
                         'bike': off['parse']['bike_link_v1']['turtle_triples'], 'links': linfo['triples']},
             'official_check': off['all_passed'], 'official_version': 'v8' if 'roadtour_all_v8' in off['parse'] else 'v7', 'self_check': True, 'links': linfo,
             'park_cols': ['key', 'name', 'type', 'sido', 'lat', 'lon', 'area', 'grid', 'addr', 'mgr', 'facility_kinds'],
             'bike_cols': ['key', 'name', 'sido', 'sigungu', 'sLat', 'sLon', 'eLat', 'eLon', 'straight_m_calc', 'gridS', 'gridE', 'dept', 'sAddr', 'eAddr', 'nearS', 'nearE']},
    'roads': roads, 'parks': parks, 'bikes': bikes,
}
if PUBLIC:   # 길정보는 공개 보류: 코스·지점·좌표·K-1·K-2 모두 빼고, 연결 건수 표의 길 항목도 지운다
    idx['roads'] = []; idx['meta']['excluded'] = ['road']
    idx['meta']['source'] = 'RUN SENSE JSON-LD (공원·자전거 연결용 정규화본 v1, links v1 중 K-3·K-4·K-5) — 길정보 공개 보류'
    idx['meta']['triples'].pop('road'); idx['meta']['links'] = {k: v for k, v in linfo.items() if not k.startswith(('K1', 'K2'))}
    idx['meta']['links'].update({'K1_road_park': {'연결': 0}, 'K2_road_grid': 0})
OUTF.write_text(json.dumps(idx, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('index', OUTF, round(OUTF.stat().st_size / 1e6, 2), 'MB', len(roads), len(parks), len(bikes),
      'sido 미상: 길', sum(1 for r in roads if not r['sido']), '공원', sum(1 for r in parks if not r[3]), '자전거', sum(1 for r in bikes if r[2] not in SIDO_OK))
