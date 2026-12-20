#!/usr/bin/env python3
"""ドコモ・ファイナンスのフラット50の金利（融資率90%以下・36〜50年）を取得して rates.json を更新する。"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

URL = "https://finance.docomo.ne.jp/flat35/product/flat50/"
OUT = Path(__file__).resolve().parent.parent / "rates.json"
MIN_RATE, MAX_RATE = 1.0, 8.0  # この範囲外なら誤取得とみなして更新しない


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (loan-simulator rate updater)"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode("utf-8", errors="replace")


def to_text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text)


def parse_rate(text: str) -> float:
    # 表の「融資率 90%以下 / 返済期間 36年～50年 / 金利 4.18%」の行を探す
    m = re.search(
        r"融資率\s*90\s*[%％]\s*以下\s*返済期間\s*36年\s*[～〜~]\s*50年\s*([0-9]+(?:\.[0-9]+)?)\s*[%％]",
        text,
    )
    if not m:
        raise ValueError("金利の表が見つかりませんでした（ページの構成が変わった可能性があります）")
    return float(m.group(1))


def main() -> int:
    rate = parse_rate(to_text(fetch(URL)))
    if not (MIN_RATE <= rate <= MAX_RATE):
        print(f"取得した金利 {rate}% が想定範囲外のため更新しません", file=sys.stderr)
        return 1

    jst = timezone(timedelta(hours=9))
    data = {
        "flat50": {
            "rate": rate,
            "checkedAt": datetime.now(jst).strftime("%Y-%m-%d"),
            "source": URL,
        }
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"フラット50の金利: {rate}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
