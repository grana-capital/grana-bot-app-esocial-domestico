"""Folders, files and dates of the eSocial Doméstico app."""
import json
import os
import re
from datetime import date, datetime, timedelta
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.append(os.environ.get("GRANA_LIB", "/grana/lib"))   # read_portal.py runs from the terminal, without the machine's path
import grana_kit  # noqa: E402

APP = grana_kit.app(__file__)
DATA, OUT = APP.data, APP.shared / "data.json"
TZ = ZoneInfo("America/Sao_Paulo")
MONTHS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro")


def load(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    new = p.with_name("." + p.name + ".new")
    new.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(new, p)


def config():
    return APP.config()


def now():
    return datetime.now(TZ)


def num(s):
    """'1.234,56' -> 1234.56; empty, '-' or text -> None."""
    s = re.sub(r"[R$\s\xa0]", "", str(s if s is not None else ""))
    return float(s.replace(".", "").replace(",", ".")) if re.fullmatch(r"-?[\d.]+(,\d+)?", s) else None


def parse_date(s):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", str(s or ""))
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError:
        return None


def easter(a):
    g, c = a % 19, a // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - (h // 28) * (1 - (29 // (h + 1)) * ((21 - g) // 11))
    j = (a + a // 4 + i + 2 - c + c // 4) % 7
    f = i - j
    month = 3 + (f + 40) // 44
    return date(a, month, f + 28 - 31 * (month // 4))


def national(a):
    return {date(a, m, d) for m, d in ((1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25))
            } | {easter(a) - timedelta(days=2)}


def local_holidays(a, given):
    text = given if isinstance(given, str) else ", ".join(given or [])      # text: answers from up to 1.1.x
    out = set()
    for d, m in re.findall(r"(\d{1,2})/(\d{1,2})", text):
        try:
            out.add(date(a, int(m), int(d)))
        except ValueError:
            pass
    return out


def last_business_day(d):
    """That day, or the last business day before it (the bill due on the 20th moves earlier; bank holiday = national)."""
    while d.weekday() >= 5 or d in national(d.year):
        d -= timedelta(days=1)
    return d
