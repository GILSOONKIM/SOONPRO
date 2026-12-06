"""picks.json([{category,id}...], 재생 순서대로) + candidates.json -> index.html"""
import html
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OK_CHANNELS = {"KBS News": "KBS", "MBCNEWS": "MBC", "SBS 뉴스": "SBS"}
KST = timezone(timedelta(hours=9))
WEEKDAY = "월화수목금토일"


def main():
    cands = {c["id"]: c for c in json.loads((HERE / "candidates.json").read_text(encoding="utf-8"))}
    picks = [p for p in json.loads((HERE / "picks.json").read_text(encoding="utf-8-sig")) if p["id"] in cands]
    if not picks:
        raise SystemExit("picks.json 에 유효한 영상이 없습니다.")

    rows = []
    for p in picks:
        v = cands[p["id"]]
        rows.append(
            f'<li><span class="cat">{html.escape(p["category"])}</span>'
            f'<a href="https://www.youtube.com/watch?v={v["id"]}"><span class="t">{html.escape(v["title"])}</span>'
            f'<span class="m">{OK_CHANNELS.get(v["channel"], v["channel"])} · {v["length"]}</span></a></li>'
        )
    play_url = "https://www.youtube.com/watch_videos?video_ids=" + ",".join(p["id"] for p in picks)
    now = datetime.now(KST)
    stamp = f"{now.month}월 {now.day}일 ({WEEKDAY[now.weekday()]}) {now:%H:%M}"

    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    out = (tpl.replace("{{PLAY_URL}}", play_url).replace("{{STAMP}}", stamp)
              .replace("{{COUNT}}", str(len(picks))).replace("{{ROWS}}", "\n".join(rows)))
    (HERE / "index.html").write_text(out, encoding="utf-8")
    print(f"index.html 생성 완료 ({len(picks)}개)")
    print(f"PLAY_URL={play_url}")


if __name__ == "__main__":
    main()
