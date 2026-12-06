MAPPING = {
  "TMP": {
    "type": "https://example.org/knowledgemap/concept/weather/TMP",
    "unit": "http://qudt.org/vocab/unit/DEG_C",
    "cf": "http://vocab.nerc.ac.uk/standard_name/air_temperature/"
  },
  "TMX": {
    "type": "https://example.org/knowledgemap/concept/weather/TMX",
    "unit": "http://qudt.org/vocab/unit/DEG_C",
    "cf": "http://vocab.nerc.ac.uk/standard_name/air_temperature/"
  },
  "TMN": {
    "type": "https://example.org/knowledgemap/concept/weather/TMN",
    "unit": "http://qudt.org/vocab/unit/DEG_C",
    "cf": "http://vocab.nerc.ac.uk/standard_name/air_temperature/"
  },
  "REH": {
    "type": "https://example.org/knowledgemap/concept/weather/REH",
    "unit": "http://qudt.org/vocab/unit/PERCENT",
    "cf": "http://vocab.nerc.ac.uk/standard_name/relative_humidity/"
  },
  "POP": {
    "type": "https://example.org/knowledgemap/concept/weather/POP",
    "unit": "http://qudt.org/vocab/unit/PERCENT",
    "cf": "제품 개념 사용"
  },
  "PCP": {
    "type": "https://example.org/knowledgemap/concept/weather/PCP",
    "unit": "http://qudt.org/vocab/unit/MilliM",
    "cf": "http://vocab.nerc.ac.uk/standard_name/lwe_thickness_of_precipitation_amount/"
  },
  "SNO": {
    "type": "https://example.org/knowledgemap/concept/weather/SNO",
    "unit": "http://qudt.org/vocab/unit/CentiM",
    "cf": "http://vocab.nerc.ac.uk/standard_name/thickness_of_snowfall_amount/"
  },
  "WSD": {
    "type": "https://example.org/knowledgemap/concept/weather/WSD",
    "unit": "http://qudt.org/vocab/unit/M-PER-SEC",
    "cf": "http://vocab.nerc.ac.uk/standard_name/wind_speed/"
  },
  "VEC": {
    "type": "https://example.org/knowledgemap/concept/weather/VEC",
    "unit": "http://qudt.org/vocab/unit/DEG",
    "cf": "http://vocab.nerc.ac.uk/standard_name/wind_from_direction/"
  },
  "UUU": {
    "type": "https://example.org/knowledgemap/concept/weather/UUU",
    "unit": "http://qudt.org/vocab/unit/M-PER-SEC",
    "cf": "http://vocab.nerc.ac.uk/standard_name/eastward_wind/"
  },
  "VVV": {
    "type": "https://example.org/knowledgemap/concept/weather/VVV",
    "unit": "http://qudt.org/vocab/unit/M-PER-SEC",
    "cf": "http://vocab.nerc.ac.uk/standard_name/northward_wind/"
  },
  "WAV": {
    "type": "https://example.org/knowledgemap/concept/weather/WAV",
    "unit": "http://qudt.org/vocab/unit/M",
    "cf": "http://vocab.nerc.ac.uk/standard_name/sea_surface_wave_significant_height/"
  },
  "SKY": {
    "type": "https://example.org/knowledgemap/concept/weather/SKY",
    "unit": "해당 없음",
    "cf": "제품 개념 사용"
  },
  "PTY": {
    "type": "https://example.org/knowledgemap/concept/weather/PTY",
    "unit": "해당 없음",
    "cf": "제품 개념 사용"
  }
}

import json
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode
from urllib.request import urlopen

KST = timezone(timedelta(hours=9))
ENDPOINT = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
BASE = "https://example.org/knowledgemap/"
CONTEXT = {
    "id": BASE + "id/", "ko": BASE + "vocab/",
    "dcterms": "http://purl.org/dc/terms/",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "qudt": "http://qudt.org/schema/qudt/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
}

def stamp(day, clock):
    if not re.fullmatch(r"[0-9]{8}[0-9]{4}", day + clock):
        raise ValueError("날짜는 YYYYMMDD, 시각은 HHMM으로 입력하세요.")
    return datetime.strptime(day + clock, "%Y%m%d%H%M").replace(tzinfo=KST)

def settings(day, clock, x, y):
    issue = stamp(day, clock)
    if issue.hour not in range(2, 24, 3) or issue.minute or issue > datetime.now(KST):
        raise ValueError("이미 지난 발표 시각을 선택하세요. KST 02·05·08·11·14·17·20·23시 정각입니다.")
    if not (1 <= x <= 149 and 1 <= y <= 253):
        raise ValueError("DFS 격자 범위는 nx 1–149, ny 1–253입니다.")
    return dict(base_date=day, base_time=clock, nx=x, ny=y)

def read_page(key, params):
    query = urlencode({**params, "serviceKey": unquote(key.strip()), "dataType": "JSON"})
    for attempt in range(3):
        try:
            with urlopen(ENDPOINT + "?" + query, timeout=30) as response:
                data = response.read()
            break
        except HTTPError as exc:
            status = exc.code
            exc.close()
            if status not in (429, 500, 502, 503, 504) or attempt == 2:
                raise ValueError(f"기상청 HTTP {status}. 서비스 활용 승인·인증키·호출 한도를 확인하세요.") from None
        except (URLError, TimeoutError, OSError):
            if attempt == 2:
                raise ValueError("기상청 연결 시간이 초과되었거나 네트워크에 연결할 수 없습니다.") from None
        time.sleep(2 ** attempt)
    try:
        return json.loads(data)
    except (UnicodeError, ValueError):
        raise ValueError("JSON 응답을 받지 못했습니다. 공공데이터포털의 해당 서비스 키와 승인 상태를 확인하세요.") from None

def fetch(params, key, reader=read_page, size=500):
    if not key.strip():
        raise ValueError("서비스 인증키가 필요합니다.")
    page, total, rows = 1, None, []
    while True:
        payload = reader(key, {**params, "pageNo": page, "numOfRows": size})
        response = payload.get("response", {})
        code = str(response.get("header", {}).get("resultCode", ""))
        if code != "00":
            label = code if re.fullmatch(r"[0-9]{1,3}", code) else "확인 불가"
            raise ValueError(f"기상청 응답 코드 {label}. 발표 직후라면 이전 발표본을, 자료가 없으면 날짜·격자를 확인하세요.")
        body = response["body"]
        count = int(body["totalCount"])
        if total is None:
            total = count
        if count != total or int(body["pageNo"]) != page:
            raise ValueError("응답 페이지 번호 또는 전체 건수가 변경됐습니다. 다시 조회하세요.")
        if not count:
            raise ValueError("해당 발표 시각·격자에 제공되는 예보가 없습니다.")
        chunk = body["items"]["item"]
        if isinstance(chunk, dict):
            chunk = [chunk]
        if not isinstance(chunk, list) or len(chunk) != min(size, total - len(rows)):
            raise ValueError("페이지가 불완전합니다. 다시 조회하세요.")
        rows.extend(chunk)
        if len(rows) == total:
            return rows
        page += 1

def ref(iri):
    return {"@id": iri}

def literal(value, kind):
    return {"@type": kind, "@value": value}

def extended(issue, target):
    # 종전 시간별 구간은 14시 이전 발표 D+2, 17시 이후 D+3의 끝 자정까지.
    last_midnight = issue.replace(hour=0, minute=0) + timedelta(days=3 + (issue.hour >= 17))
    return issue >= stamp("20241128", "1400") and target > last_midnight

def parse_result(cat, raw, issue, target):
    info = MAPPING[cat]
    if raw in ("", "-", "null"):
        return None, "결측"
    try:
        num = Decimal(raw)
        if not num.is_finite() or num in (Decimal(-99), Decimal(-999)):
            return None, "결측"
    except InvalidOperation:
        num = None
    if cat in ("SKY", "PTY"):
        allowed = {"SKY": (1,3,4), "PTY": (0,1,2,3,4)}
        if num not in allowed[cat]:
            return None, "미등록 코드"
        return ref(info["type"] + "/" + str(int(num))), "코드 개념"
    if cat in ("PCP","SNO","WSD") and extended(issue,target):
        # 연장 구간의 공식 등급 IRI 대응표가 없어 원문 코드를 그대로 보관.
        return {"@value":raw}, "연장 구간 원문"
    if cat in ("PCP","SNO"):
        suffix = "mm" if cat == "PCP" else "cm"
        m = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*" + suffix, raw, re.I)
        if m:
            num = Decimal(m.group(1))
        elif num is None:
            return {"@value":raw, "@language":"ko"}, "강수·적설 원문"
    if num is None:
        return None, "수치 형식 오류"
    if ((cat in ("POP","REH") and not 0 <= num <= 100)
        or (cat == "VEC" and not 0 <= num <= 360)
        or (cat in ("WSD","PCP","SNO","WAV") and num < 0)):
        return None, "범위 오류"
    return {"@type":"qudt:QuantityValue", "qudt:numericValue":literal(format(num.normalize(),"f"),"xsd:decimal"),
            "qudt:unit":ref(info["unit"])}, "정량"

def transform(rows, params):
    issue = stamp(params["base_date"],params["base_time"])
    x,y = params["nx"],params["ny"]
    gid = f"id:grid/kma-dfs/{x}-{y}"
    values = defaultdict(set)
    for row in rows:
        if (str(row["baseDate"]),str(row["baseTime"]),int(row["nx"]),int(row["ny"])) != (params["base_date"],params["base_time"],x,y):
            raise ValueError("응답에 요청과 다른 발표본 또는 격자가 있습니다.")
        target = stamp(str(row["fcstDate"]),str(row["fcstTime"]))
        if target <= issue:
            raise ValueError("예보 대상 시각이 발표 시각보다 늦어야 합니다.")
        values[target,str(row["category"])].add(str(row["fcstValue"]).strip() if row["fcstValue"] is not None else "")
    forecasts = {}
    stats = Counter()
    for (target,cat), variants in sorted(values.items()):
        if cat not in MAPPING:
            stats["미등록 항목"] += 1
            continue
        results = {}
        for raw in variants:
            result, state = parse_result(cat,raw,issue,target)
            if result is not None:
                results[json.dumps(result,sort_keys=True)] = (result,state)
            else:
                stats[state] += 1
        if len(results) > 1:
            stats["충돌 보류"] += 1
            continue
        if not results:
            continue
        result,state = next(iter(results.values()))
        uid = f"id:forecast/kma-vilage/{issue:%Y%m%d%H}/{target:%Y%m%d%H}/{x}-{y}"
        if target.minute:
            raise ValueError("시간별 예보에 예외적인 분 값이 있습니다.")
        if target not in forecasts:
            forecasts[target] = {"@id":uid, "dcterms:type":ref(BASE+"concept/process/forecast"),
                "dcterms:issued":literal(issue.isoformat(),"xsd:dateTime"),
                "dcterms:valid":literal(target.isoformat(),"xsd:dateTime"),
                "dcterms:spatial":ref(gid),"dcterms:hasPart":[]}
        part = {"@id":uid+"/"+cat,"dcterms:type":ref(MAPPING[cat]["type"]),"rdf:value":result}
        # 기상청 유형 TMX/TMN과 발효 날짜가 일최고·일최저의 의미를 보존한다.
        if state=="정량" and cat in {"TMP","TMX","TMN","PCP","SNO","REH","WSD"}:
            part["dcterms:subject"] = ref(MAPPING[cat]["cf"])
        forecasts[target]["dcterms:hasPart"].append(part)
        stats[state] += 1
    if not forecasts:
        raise ValueError("출력 가능한 예보가 없습니다.")
    grid = {"@id":gid,"ko:gridX":x,"ko:gridY":y}
    return {"@context":CONTEXT,"@graph":[*forecasts.values(),grid]},stats
