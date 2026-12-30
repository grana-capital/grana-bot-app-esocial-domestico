"""Pastas, arquivos e datas do app eSocial Doméstico."""
import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
HOME = Path(os.environ.get("HERMES_HOME") or AQUI.parent.parent)
DADOS = HOME / "apps-dados" / "esocial-domestico"
SAIDA = HOME / "exportar" / "apps" / "esocial-domestico" / "dados.json"
TZ = ZoneInfo("America/Sao_Paulo")
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro")


def ler(p, padrao):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return padrao


def gravar(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    novo = p.with_name("." + p.name + ".novo")
    novo.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(novo, p)


def config():
    return ler(AQUI / "config.json", {})


def agora():
    return datetime.now(TZ)


def num(s):
    """'1.234,56' -> 1234.56; vazio, '-' ou texto -> None."""
    s = re.sub(r"[R$\s\xa0]", "", str(s if s is not None else ""))
    return float(s.replace(".", "").replace(",", ".")) if re.fullmatch(r"-?[\d.]+(,\d+)?", s) else None


def data_br(s):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", str(s or ""))
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError:
        return None


def pascoa(a):
    g, c = a % 19, a // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - (h // 28) * (1 - (29 // (h + 1)) * ((21 - g) // 11))
    j = (a + a // 4 + i + 2 - c + c // 4) % 7
    f = i - j
    mes = 3 + (f + 40) // 44
    return date(a, mes, f + 28 - 31 * (mes // 4))


def nacionais(a):
    return {date(a, m, d) for m, d in ((1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25))
            } | {pascoa(a) - timedelta(days=2)}


def locais(a, texto):
    out = set()
    for d, m in re.findall(r"(\d{1,2})/(\d{1,2})", texto or ""):
        try:
            out.add(date(a, int(m), int(d)))
        except ValueError:
            pass
    return out


def dia_util_ate(d):
    """O próprio dia ou o último dia útil antes dele (a guia do dia 20 é antecipada; feriado bancário = nacional)."""
    while d.weekday() >= 5 or d in nacionais(d.year):
        d -= timedelta(days=1)
    return d
