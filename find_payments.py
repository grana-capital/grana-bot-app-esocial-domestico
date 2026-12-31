"""Looks in the bank (Grana Smart) for the payment of the bills and the salary. A hint: only the tax office settles them."""
import os
import sys
from datetime import datetime, timedelta

import common as C
import build

sys.path.append(os.environ.get("GRANA_LIB", "/grana/lib"))   # read_portal.py runs from the terminal, without the machine's path
import grana_kit  # noqa: E402

DAYS = 75


def outflows() -> list:
    today = C.now().date()
    out, page = [], 1
    while page <= 30:
        d = grana_kit.account("conta.transacoes", {"de": (today - timedelta(days=DAYS)).isoformat(), "ate": today.isoformat(),
                                                   "direcao": "DEBIT", "pagina": page, "por_pagina": 100})
        for t in d.get("itens") or []:
            when = datetime.fromisoformat(str(t["data"]).replace("Z", "+00:00")).astimezone(C.TZ).date()
            out.append({"id": t["id"], "amount": round(abs(float(t.get("valor") or 0)), 2), "day": when,
                        "text": f"{t.get('descricao') or ''} {t.get('contraparte') or ''}".upper()})
        if page >= (d.get("paginas") or 1):
            break
        page += 1
    return out


def match(portal: dict, payments: dict, txs: list, salary_day: int) -> dict:
    """A transaction pays one thing: same amount, date near the due date. Bills must go to the tax office."""
    payments = dict(payments)
    used = {v["id"] for v in payments.values()}

    def try_match(key, amount, due, serve):
        if key in payments or not amount or not due:
            return
        c = [t for t in txs if t["id"] not in used and abs(t["amount"] - amount) < 0.005 and serve(t)
             and -40 <= (t["day"] - due).days <= 60]
        if c:
            t = min(c, key=lambda x: abs((x["day"] - due).days))
            used.add(t["id"])
            payments[key] = {"id": t["id"], "date": t["day"].strftime("%d/%m/%Y")}
    tax_office = lambda t: "FAZENDA" in t["text"] or "RECEITA FEDERAL" in t["text"] or "ESOCIAL" in t["text"]
    for rows in (portal.get("bills") or {}).values():
        for g in rows:
            try_match("dae|" + g["period"], C.num(g["declared"]), C.parse_date(g["due"]), tax_office)
    for period, f in (portal.get("payroll") or {}).items():
        a, m = int(period[:4]), int(period[4:6])
        due = C.date(a + m // 12, m % 12 + 1, salary_day)
        for x in f["rows"]:
            try_match(f"sal|{period}|{x['name']}", C.num(x["net"]), due, lambda t: not tax_office(t))
    return payments


def search():
    portal = C.load(C.DATA / "portal.json", {})
    if not portal:
        return
    payments = C.load(C.DATA / "payments.json", {})
    C.save(C.DATA / "payments.json",
             match(portal, payments, outflows(), int(C.config().get("salary_day") or 5)))


if __name__ == "__main__":
    try:
        search()
    finally:
        build.build()
