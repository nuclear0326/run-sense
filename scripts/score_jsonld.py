"""러닝 점수를 JSON-LD로 저장: site/data/weather.jsonld + site/data/index.json → site/data/score.jsonld

웹 화면(src/template.html의 runScore)과 같은 식을 파이썬으로 옮겼다. 값은 가중치 처음값과 목표 거리 5km 기준이다.
화면은 이 파일을 읽어 자기 계산과 하나하나 비교하고, 일치한 개수를 '러닝 점수' 탭에 보여 준다.

  점수 = 관문 × 시간계수 × 거리계수 × (Σ wᵢ·sᵢ / Σ wᵢ) × 100
  sᵢ: 기온 sig(t,.8,3)·(1−sig(t,.8,26)) · 강수확률 1−sig(p,.1,50) · 풍속 1−sig(w,1.2,7)
      습도 1−sig(h,.25,82) · 하늘상태 {1:1, 3:.8, 4:.7}
  관문: 강수형태가 0이 아니면 ×0.25 · 기온 점수 0.2 미만 ×0.6 · 풍속 점수 0.2 미만 ×0.6
  시간: 06~19시 ×1, 05·20·21시 ×0.7, 그 밖 ×0.3 · 거리: 0.5+0.5·exp(−((km−목표)/(0.5·목표))²), 길이 없으면 0.75

대상: 출발 지점의 기상 격자에 예보가 있는 길 코스. 격자마다 가장 최근 발표본만 쓴다(화면과 같음).
사용: python scripts/score_jsonld.py [--weather 경로] [--index 경로] [--out 경로]
"""
import argparse, json, math
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'run-v1'
W0 = {'TMP': .25, 'POP': .2, 'WSD': .1, 'REH': .3, 'SKY': .15}
TARGET_KM = 5
KST = timezone(timedelta(hours=9))


def sgm(x, k, x0):
    return 1 / (1 + math.exp(-k * (x - x0)))


def run_score(v, W=W0, target=TARGET_KM):
    """화면의 runScore와 같은 계산. v: TMP, POP, WSD, REH, SKY(코드), PTY(코드), hour, km"""
    s = {
        'TMP': None if v['TMP'] is None else sgm(v['TMP'], .8, 3) * (1 - sgm(v['TMP'], .8, 26)),
        'POP': None if v['POP'] is None else 1 - sgm(v['POP'], .1, 50),
        'WSD': None if v['WSD'] is None else 1 - sgm(v['WSD'], 1.2, 7),
        'REH': None if v['REH'] is None else 1 - sgm(v['REH'], .25, 82),
        'SKY': {1: 1, 3: .8, 4: .7}.get(v['SKY']),
    }
    ks = [k for k in W if s[k] is not None and W[k] > 0]
    sw = sum(W[k] for k in ks)
    base = sum(W[k] * s[k] for k in ks) / sw if sw else 0
    rain = .25 if v['PTY'] else 1
    cold = .6 if s['TMP'] is not None and s['TMP'] < .2 else 1
    wind = .6 if s['WSD'] is not None and s['WSD'] < .2 else 1
    h = v['hour']
    hf = 1 if h is None else (1 if 6 <= h <= 19 else .7 if h in (5, 20, 21) else .3)
    km = v['km']
    df = .75 if km is None else .5 + .5 * math.exp(-(((km - target) / (.5 * target)) ** 2))
    g = rain * cold * wind * hf * df
    return {'score': g * base * 100, 'base': base, 'gate': rain * cold * wind, 'hf': hf, 'df': df, 's': s}


def parse_forecasts(doc):
    """화면의 parseWeather와 같은 규칙으로 예보 노드를 읽는다."""
    out = []
    for n in doc.get('@graph', []):
        fid = str(n.get('@id', ''))
        if not fid.startswith('id:forecast/'):
            continue
        parts = fid.split('/')
        product, grid = parts[1], parts[4]
        items = {}
        hp = n.get('dcterms:hasPart') or []
        for part in (hp if isinstance(hp, list) else [hp]):
            code = part['dcterms:type']['@id'].split('/')[-1]
            items[code] = part.get('rdf:value') or {}
        out.append({'id': fid, 'product': product, 'grid': grid, 'issued': n['dcterms:issued']['@value'],
                    'valid': n['dcterms:valid']['@value'], 'items': items})
    return out


def num(v):
    try:
        return float(v['qudt:numericValue']['@value'])
    except (KeyError, TypeError, ValueError):
        return None


def code(v):
    try:
        return int(v['@id'].split('/')[-1])
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def wx_vals(f):
    it = f['items']
    return {'TMP': num(it.get('TMP')), 'POP': num(it.get('POP')), 'WSD': num(it.get('WSD')), 'REH': num(it.get('REH')),
            'SKY': code(it.get('SKY')), 'PTY': code(it.get('PTY')), 'hour': int(f['valid'][11:13])}


def latest_runs(F):
    groups = {}
    for f in F:
        groups.setdefault(f['grid'], {}).setdefault(f['issued'] + '|' + f['product'], []).append(f)
    return {g: sorted(runs[max(runs)], key=lambda f: f['valid']) for g, runs in groups.items()}


def r6(x):
    return round(x, 6)


def build(weather, index):
    F = parse_forecasts(weather)
    runs = latest_runs(F)
    ctx = {k: v for k, v in weather.get('@context', {}).items()}
    ctx.update({
        'ko': 'https://example.org/knowledgemap/vocab/',
        'xsd': 'http://www.w3.org/2001/XMLSchema#',
        'dcterms': 'http://purl.org/dc/terms/',
        'RunScore': 'ko:RunScore', 'ScoreProfile': 'ko:ScoreProfile',
        'scoreOf': {'@id': 'ko:scoreOf', '@type': '@id'},
        'basedOnForecast': {'@id': 'ko:basedOnForecast', '@type': '@id'},
        'usesProfile': {'@id': 'ko:usesProfile', '@type': '@id'},
        'spatial': {'@id': 'dcterms:spatial', '@type': '@id'},
        'valid': {'@id': 'dcterms:valid', '@type': 'xsd:dateTime'},
        'issued': {'@id': 'dcterms:issued', '@type': 'xsd:dateTime'},
        'score': {'@id': 'ko:runScore', '@type': 'xsd:decimal'},
        'weatherScore': {'@id': 'ko:weatherScore', '@type': 'xsd:decimal'},
        'gateFactor': {'@id': 'ko:gateFactor', '@type': 'xsd:decimal'},
        'hourFactor': {'@id': 'ko:hourFactor', '@type': 'xsd:decimal'},
        'distanceFactor': {'@id': 'ko:distanceFactor', '@type': 'xsd:decimal'},
    })
    prof_id = f'id:score-profile/{PROFILE}'
    graph = [{
        '@id': prof_id, '@type': 'ScoreProfile',
        'dcterms:title': '러닝 점수 규칙 run-v1',
        'dcterms:description': '점수 = 관문 × 시간계수 × 거리계수 × (Σ wᵢ·sᵢ / Σ wᵢ) × 100. 변수 점수는 로지스틱(시그모이드) 함수, '
                               '가중치는 시나리오 테스트로 정한 값이며 학습한 값이 아니다. 날씨 값은 예보다.',
        **{f'ko:weight{k}': {'@value': str(w), '@type': 'xsd:decimal'} for k, w in W0.items()},
        'ko:targetDistanceKm': {'@value': str(TARGET_KM), '@type': 'xsd:decimal'},
    }]
    roads = index.get('roads', [])
    n_scores, issued_set = 0, set()
    for r in roads:
        st = r.get('start') or {}
        grid = st.get('grid')
        if not grid or grid not in runs:
            continue
        local = r['id'].split('/')[-1]
        for f in runs[grid]:
            v = {**wx_vals(f), 'km': r.get('km')}
            res = run_score(v)
            issued_set.add(f['issued'])
            vc = f['valid'][:13].replace('-', '').replace('T', '')
            graph.append({
                '@id': f'id:score/{PROFILE}/{local}/{vc}', '@type': 'RunScore',
                'scoreOf': r['id'], 'basedOnForecast': f['id'], 'spatial': f'id:grid/kma-dfs/{grid}',
                'usesProfile': prof_id, 'valid': f['valid'], 'issued': f['issued'],
                'score': str(round(res['score'], 2)), 'weatherScore': str(r6(res['base'] * 100)),
                'gateFactor': str(r6(res['gate'])), 'hourFactor': str(res['hf']), 'distanceFactor': str(r6(res['df'])),
            })
            n_scores += 1
    graph.insert(1, {
        '@id': f'id:dataset/run-score/{PROFILE}', '@type': 'dcterms:Dataset',
        'dcterms:title': 'RUN SENSE 러닝 점수 (길 코스 × 예보 시각)',
        'dcterms:created': {'@value': datetime.now(KST).isoformat(timespec='seconds'), '@type': 'xsd:dateTime'},
        'dcterms:source': ['weather.jsonld', 'index.json'],
        'ko:scoreCount': n_scores,
        'ko:courseCount': len({g['scoreOf'] for g in graph if g.get('@type') == 'RunScore'}),
        'ko:forecastIssued': sorted(issued_set),
    })
    return {'@context': ctx, '@graph': graph}, n_scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weather', default=str(ROOT / 'site/data/weather.jsonld'))
    ap.add_argument('--index', default=str(ROOT / 'site/data/index.json'))
    ap.add_argument('--out', default=str(ROOT / 'site/data/score.jsonld'))
    a = ap.parse_args()
    weather = json.loads(Path(a.weather).read_text(encoding='utf-8'))
    index = json.loads(Path(a.index).read_text(encoding='utf-8'))
    doc, n = build(weather, index)
    # 시나리오 확인: 화면의 '기준 시나리오'와 같은 네 입력이 기대 범위에 드는지
    scen = [({'TMP': 15, 'POP': 0, 'WSD': 2, 'REH': 50, 'SKY': 1, 'PTY': 0, 'hour': 12}, 85, 100),
            ({'TMP': 15, 'POP': 80, 'WSD': 3, 'REH': 90, 'SKY': 4, 'PTY': 1, 'hour': 12}, 0, 30),
            ({'TMP': -5, 'POP': 0, 'WSD': 12, 'REH': 40, 'SKY': 1, 'PTY': 0, 'hour': 12}, 0, 40),
            ({'TMP': 22, 'POP': 30, 'WSD': 2, 'REH': 90, 'SKY': 4, 'PTY': 0, 'hour': 12}, 50, 70)]
    for v, lo, hi in scen:
        sc = run_score({**v, 'km': TARGET_KM})['score']
        assert lo <= sc <= hi, (v, sc)
    # 자체 검사: @id가 겹치지 않고, 가리키는 코스·예보가 입력 안에 있는지
    g = doc['@graph']
    ids = [x['@id'] for x in g]
    assert len(ids) == len(set(ids)), '@id 중복'
    road_ids = {r['id'] for r in index.get('roads', [])}
    fc_ids = {f['id'] for f in parse_forecasts(weather)}
    sc = [x for x in g if x.get('@type') == 'RunScore']
    assert all(x['scoreOf'] in road_ids and x['basedOnForecast'] in fc_ids for x in sc), '없는 코스·예보를 가리킴'
    assert all(0 <= float(x['score']) <= 100 for x in sc), '점수 범위 밖'
    out = Path(a.out)
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    tmp.replace(out)
    print(f'{out} · 점수 {n:,}개 · {round(out.stat().st_size / 1e6, 2)} MB')


if __name__ == '__main__':
    main()
