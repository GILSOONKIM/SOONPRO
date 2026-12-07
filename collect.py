"""출근길 뉴스 후보 수집.

KBS/MBC/SBS 유튜브에서 최근 24시간 안에 올라온 45초~3분 20초 뉴스 리포트를 모아
candidates.json 에 저장하고, 'id | 방송사 | 길이 | 업로드 | 제목' 목록을 출력한다.
표준 라이브러리만 사용한다.
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OK_CHANNELS = {"KBS News": "KBS", "MBCNEWS": "MBC", "SBS 뉴스": "SBS"}
QUERIES = [
    "KBS 9시 뉴스", "MBC 뉴스데스크", "SBS 8뉴스",
    "KBS 뉴스광장", "MBC 뉴스투데이", "SBS 모닝와이드",
    "KBS 뉴스 정치", "KBS 뉴스 경제", "KBS 뉴스 증시", "KBS 뉴스 연예", "KBS 뉴스 스포츠", "KBS 날씨",
    "MBC 뉴스 정치", "MBC 뉴스 경제", "MBC 뉴스 증시", "MBC 뉴스 연예", "MBC 뉴스 스포츠", "MBC 날씨",
    "SBS 뉴스 정치", "SBS 뉴스 경제", "SBS 뉴스 증시", "SBS 연예뉴스", "SBS 뉴스 스포츠", "SBS 날씨",
    "코스피 마감 뉴스", "뉴욕증시 뉴스", "예능 뉴스",
    "비트코인 뉴스", "가상자산 뉴스", "코인 시세 뉴스",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/130.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
    # 유럽 등에서 동의 화면 대신 결과를 받기 위한 쿠키
    "Cookie": "CONSENT=YES+cb; SOCS=CAI",
}
SKIP_TITLE = re.compile(r"\[LIVE\]|LIVE|풀영상|다시보기")

RE_TITLE = re.compile(r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"')
RE_CHANNEL = re.compile(r'"(?:ownerText|longBylineText|shortBylineText)":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"')
RE_LENGTH = re.compile(r'"lengthText":\{.{0,300}?"simpleText":"([0-9:]+)"', re.S)
RE_AGO = re.compile(r'"publishedTimeText":\{"simpleText":"([^"]*)"')


def unescape(s: str) -> str:
    try:
        return json.loads('"' + s + '"')
    except ValueError:
        return s


def get_videos(query: str):
    # sp=EgQIAhAB : 업로드 날짜 '오늘(24시간)' + 동영상만
    url = ("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
           + "&sp=EgQIAhAB&hl=ko&gl=KR")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    out = []
    parts = html.split('"videoRenderer":{"videoId":"')
    for p in parts[1:]:
        vid = p[:11]
        chunk = p[:6000]
        t, c, l, a = (RE_TITLE.search(chunk), RE_CHANNEL.search(chunk),
                      RE_LENGTH.search(chunk), RE_AGO.search(chunk))
        if not t or not l:
            continue
        seg = [int(x) for x in l.group(1).split(":")]
        sec = seg[0] * 60 + seg[1] if len(seg) == 2 else 9999
        out.append({
            "id": vid,
            "title": unescape(t.group(1)),
            "channel": unescape(c.group(1)) if c else "",
            "length": l.group(1),
            "sec": sec,
            "ago": a.group(1) if a else "",
        })
    return out


def main():
    seen, found, failed = set(), [], 0
    for q in QUERIES:
        try:
            vids = get_videos(q)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"검색 실패: {q} ({e})", file=sys.stderr)
            continue
        for v in vids:
            if v["id"] in seen or v["channel"] not in OK_CHANNELS:
                continue
            if v["sec"] < 45 or v["sec"] > 200 or SKIP_TITLE.search(v["title"]):
                continue
            seen.add(v["id"])
            found.append(v)
    (HERE / "candidates.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"후보 {len(found)}개 -> candidates.json (검색 실패 {failed}/{len(QUERIES)})")
    for v in found:
        print(f'{v["id"]} | {OK_CHANNELS[v["channel"]]} | {v["length"]} | {v["ago"]} | {v["title"]}')


if __name__ == "__main__":
    main()
