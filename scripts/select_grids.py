"""예보를 미리 받을 격자 고르기 → config/grids.json(+ 근거 config/grids_reason.csv).
기준: 시도마다 공원 수 + 자전거 끝점 수가 가장 많은 격자 N개(기본 2). 격자의 시도는 그 격자에 든 공원·자전거 끝점의 시도 중 가장 많은 것.
--add로 꼭 넣을 격자를 더할 수 있다(연결된 대상이 없는 격자는 넣지 않고 알린다).
사용: python scripts/select_grids.py [--per 2] [--add 60-127 55-91]"""
import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument('--per', type=int, default=2); ap.add_argument('--add', nargs='*', default=[])
a = ap.parse_args()
idx = json.loads((ROOT / 'site/data/index.json').read_text(encoding='utf-8'))
pc, bc = idx['meta']['park_cols'], idx['meta']['bike_cols']
cnt, sido = defaultdict(Counter), defaultdict(Counter)
for r in idx['parks']:
    p = dict(zip(pc, r))
    if p['grid']: cnt[p['grid']]['park'] += 1; sido[p['grid']][p['sido']] += 1
for r in idx['bikes']:
    b = dict(zip(bc, r))
    for g in (b['gridS'], b['gridE']):
        if g: cnt[g]['bike'] += 1; sido[g][b['sido']] += 1
by_sido = defaultdict(list)
for g, c in cnt.items(): by_sido[sido[g].most_common(1)[0][0]].append((c['park'] + c['bike'], g))
pick = {}
for s, lst in by_sido.items():
    for score, g in sorted(lst, key=lambda x: (-x[0], x[1]))[:a.per]: pick[g] = (s, f'{s} 상위 {a.per} (공원+자전거 끝점 {score})')
for g in a.add:
    if g in pick: continue
    if g in cnt: pick[g] = (sido[g].most_common(1)[0][0], f'직접 추가 (공원+자전거 끝점 {cnt[g]["park"] + cnt[g]["bike"]})')
    else: print('연결된 대상이 없어 넣지 않음:', g)
grids = sorted(pick, key=lambda g: tuple(map(int, g.split('-'))))
(ROOT / 'config/grids.json').write_text(json.dumps([list(map(int, g.split('-'))) for g in grids]), encoding='utf-8')
with open(ROOT / 'config/grids_reason.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['grid', 'sido', 'parks', 'bike_endpoints', 'reason'])
    for g in grids: w.writerow([g, pick[g][0], cnt[g]['park'], cnt[g]['bike'], pick[g][1]])
print('grids', len(grids), '→ config/grids.json · 근거 config/grids_reason.csv')
