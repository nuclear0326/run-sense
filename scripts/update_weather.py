import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from weather_core import KST, fetch, settings, transform

ROOT = Path(__file__).resolve().parents[1]

def latest_issue(now):
    # 발표 직후 자료 준비 시간을 40분으로 설정한다.
    cutoff = now.astimezone(KST) - timedelta(minutes=40)
    hour = cutoff.replace(minute=0, second=0, microsecond=0)
    return hour - timedelta(hours=(hour.hour - 2) % 3)

def update():
    key = os.environ.get("KMA_SERVICE_KEY", "").strip()
    if not key:
        raise ValueError("KMA_SERVICE_KEY secret을 등록하세요.")
    issue = latest_issue(datetime.now(KST))
    coords = json.loads((ROOT / "config/grids.json").read_text(encoding="utf-8-sig"))
    if not coords:
        raise ValueError("공원과 연결한 격자 좌표를 한 개 이상 등록하세요.")
    graph = []
    context = None
    for x, y in sorted({tuple(pair) for pair in coords}):
        params = settings(issue.strftime("%Y%m%d"), issue.strftime("%H%M"), x, y)
        doc, stats = transform(fetch(params, key), params)
        graph.extend(doc["@graph"])
        context = doc["@context"]
        print(issue.isoformat(), (x,y), dict(stats))
    target = ROOT / "site/data/weather.jsonld"
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps({"@context":context,"@graph":graph}, ensure_ascii=False),encoding="utf-8")
    temp.replace(target)

if __name__ == "__main__":
    update()

