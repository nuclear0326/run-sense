"""git 배포판 화면 만들기: src/template.html → site/index.html.
데이터는 넣지 않고(내장 블록을 비움) 웹이 ./data/index.json, ./data/weather.jsonld, ./data/weather_status.json, ./data/score.jsonld를 fetch로 읽는다.
사용: python scripts/build_site.py"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tpl = (ROOT / 'src/template.html').read_text(encoding='utf-8')
out = ROOT / 'site/index.html'
out.write_text(tpl.replace('__INDEX__', '').replace('__WEATHER__', '').replace('__SCORE__', ''), encoding='utf-8')
print(out, round(out.stat().st_size / 1e3, 1), 'KB')
