"""Looks in the bank (Grana Smart) for the payment of the bills and the salary. A hint: only the tax office settles them."""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta

import common as C
import build

ROUTER = os.environ.get("ROUTER_PUB", "https://in.bot.grana.capital").rstrip("/")
MACHINE_TOKEN = os.environ.get("GRANA_MAQUINA_TOKEN_FILE", "/grana/maquina_token")
DAYS = 75


def _post(url, body, token):
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def access() -> tuple:
    """Grana Smart address and the person's current token: the router knows both."""
    with open(MACHINE_TOKEN) as f:
        d = _post(ROUTER + "/m/gstoken", {}, f.read().strip())
    if not d.get("base"):
        raise urllib.error.URLError("o roteador não informou o endereço do Grana Smart")
    return d["base"].rstrip("/"), d.get("token") or ""


def outflows() -> list:
    today = C.now().date()
    base, token = access()
    out, page, renewed = [], 1, False
    while page <= 15:
        try:
            d = _post(base + "/categories/transactions", {"filter": {
                "datetime": {"from": (today - timedelta(days=DAYS)).isoformat(), "to": today.isoformat()},
                "direction": "DEBIT", "visibility": "all"}, "page": page, "resultsPerPage": 200}, token)
        except urllib.error.HTTPError as e:
            if e.code != 401 or renewed:
                raise
            renewed = True   # the token may have been replaced midway
            base, token = access()
            continue
        for t in d.get("transactions") or []:
            if t.get("direction") == "DEBIT":
                when = datetime.fromisoformat(str(t["datetime"]).replace("Z", "+00:00")).astimezone(C.TZ).date()
                out.append({"id": t.get("_id") or t.get("id"), "amount": round(abs(float(t.get("amount") or 0)), 2),
                            "day": when, "text": f"{t.get('description') or ''} {t.get('counterpartyName') or ''}".upper()})
        if page >= ((d.get("pagination") or {}).get("totalPages") or 1):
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
