"""테스트판 만들기: 화면 인덱스와 기상 JSON-LD를 HTML 한 파일에 넣는다(fetch 없음, 인터넷 없이 더블클릭으로 열림).
테스트판은 길정보까지 넣은 전체 인덱스를 쓰므로 저장소에 올리지 않는다(.gitignore의 test/).
사용: python scripts/build_test.py <전체 index.json> <기상 JSON-LD> [출력 html]
  예) python scripts/build_index.py <RUN_SENSE_연결_v1> test/index_full.json
      python scripts/build_test.py test/index_full.json data/기상예보_샘플.jsonld"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
idx, wx = Path(sys.argv[1]), Path(sys.argv[2])
out = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / 'test/RUN_SENSE_시각화_테스트판.html'
tpl = (ROOT / 'src/template.html').read_text(encoding='utf-8')
safe = lambda s: s.replace('</', '<\\/')          # </script> 조기 종료 방지(JSON 안에서는 같은 문자열)
html = tpl.replace('__INDEX__', safe(idx.read_text(encoding='utf-8'))).replace('__WEATHER__', safe(wx.read_text(encoding='utf-8-sig')))
html = html.replace('<script type="application/json" id="rs-index">', '<script>window.RS_NO_API=true;</script>\n<script type="application/json" id="rs-index">', 1)   # API 없는 판: 카카오맵·실시간 예보를 부르지 않음
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(html, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB')
