"""예보 갱신 결과를 site/data/weather_status.json에 남긴다. 화면은 이 값으로 '자동 갱신 / 갱신 실패 / 샘플'을 표시한다.
사용(Actions): python3 scripts/weather_status.py <success|failure|...>"""
import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
outcome = sys.argv[1] if len(sys.argv) > 1 else 'unknown'
now = datetime.now(timezone(timedelta(hours=9))).replace(microsecond=0).isoformat()
(ROOT / 'site/data/weather_status.json').write_text(json.dumps({'outcome': outcome, 'at': now}, ensure_ascii=False), encoding='utf-8')
print('weather status', outcome, now)
