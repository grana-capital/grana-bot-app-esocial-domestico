"""Reads payroll, bills, 13th salary and vacation from the eSocial open in the user's Chrome. Read only: nothing is submitted.

Usage: python read_portal.py [--all]
Output: one JSON line with "state":
  no_browser  their Chrome is not connected (conectar_navegador)
  login       the tab is open; they must sign in with gov.br. Run again afterwards
  reading     not finished; run again to continue from there
  ready       read and updated the page ("missing" lists what did not come)
  failed      nothing was replaced; the previous data stays
"""
import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

import common as C
import build

ROUTER = os.environ.get("ROUTER_PUB", "https://in.bot.grana.capital").rstrip("/")
HUB = os.environ.get("GRANA_HUB_MCP") or ROUTER + "/browser/mcp"
PORTAL = os.environ.get("ESOCIAL_PORTAL", "https://www.esocial.gov.br").rstrip("/")
START = PORTAL + "/portal/Home/Inicial?tipoEmpregador=EMPREGADOR_DOMESTICO"
WAIT_S = int(os.environ.get("ESOCIAL_WAIT_S", "480"))
CHUNK = 45000


class Failure(Exception):
    pass


def browser_key() -> str:
    """The browser key, derived from the machine token because routines do not get the environment."""
    k = os.environ.get("GRANA_BROWSER_KEY")
    if k:
        return k
    t = open("/grana/maquina_token").read().strip()
    return f"gbb-{t[4:-49]}-" + hmac.new(t.encode(), b"browser-mcp", hashlib.sha256).hexdigest()[:48]


class Browser:
    def __init__(self):
        self.sid, self.n = "", 0
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "esocial-domestico", "version": "1"}})
        self._rpc("notifications/initialized", None)

    def _rpc(self, method, params):
        self.n += 1
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body.update(id=self.n, params=params)
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "Authorization": "Bearer " + browser_key(), **({"Mcp-Session-Id": self.sid} if self.sid else {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(HUB, json.dumps(body).encode(), h), timeout=90) as r:
                self.sid = r.headers.get("Mcp-Session-Id") or self.sid
                txt = r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as e:
            raise Failure(f"navegador: {type(e).__name__}") from e
        for p in [ln[5:] for ln in txt.splitlines() if ln.startswith("data:")] or [txt]:
            try:
                d = json.loads(p)
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("id") == self.n:
                if d.get("error"):
                    raise Failure("navegador recusou o pedido")
                return d.get("result") or {}
        return {}

    def run(self, *commands) -> tuple[bool, str]:
        r = self._rpc("tools/call", {"name": "browser", "arguments": {"commands": "\n".join(commands)}})
        t = "\n".join(c.get("text", "") for c in r.get("content") or [])
        return not r.get("isError") and "✗ step" not in t, t

    def js(self, code: str) -> str:
        """Runs a function in the tab and returns its whole text (base64, so the output format does not matter)."""
        f = "async () => { const v = await (" + " ".join(x.strip() for x in code.splitlines()) + ")(); "
        f += "const b = new TextEncoder().encode(String(v)); let s = ''; for (const x of b) s += String.fromCharCode(x); "
        f += "return 'GS[' + btoa(s) + ']GS'; }"
        ok, t = self.run('eval "' + f.replace('"', '\\"') + '" --max all')
        m = re.search(r"GS\[([A-Za-z0-9+/=]*)\]GS", t)
        if not ok or not m:
            raise Failure("a aba não respondeu")
        return base64.b64decode(m[1]).decode("utf-8", "replace")


def open_tab(nav: Browser):
    host = re.escape(PORTAL.split("://", 1)[1])
    _, listing = nav.run("tab list")
    for ln in listing.splitlines():
        m = re.match(r"\W*(\d+)\b", ln)
        if m and re.search(host + "/portal", ln) and nav.run(f"tab select {m[1]}")[0]:
            return
    ok, t = nav.run("tab new " + START)
    if not ok:
        raise Failure("não abriu o eSocial")


def logged_in(nav: Browser) -> bool:
    # without a session the portal goes to login.esocial.gov.br or shows the "Entrar com gov.br" button
    return nav.js("() => (location.href.startsWith('" + PORTAL + "/portal') && "
                  "!/entrar com\\s*gov/i.test(document.body.innerText)) ? '1' : '0'") == "1"


def request(everything: bool) -> dict:
    h = C.now().date()
    months, a, m = [], h.year, h.month
    for _ in range(3):
        months.append(f"{a}{m:02d}")
        a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    previous = C.load(C.DATA / "portal.json", {}).get("bills") or {}
    years = [h.year, h.year - 1]
    if everything or not previous:
        years = list(range(h.year, 2014, -1))   # eSocial for households started in 2015
    return {"months": months, "years": [str(x) for x in years], "years13": [str(h.year), str(h.year - 1)]}


def merge(new: dict, old: dict) -> dict:
    """New reading over the previous one, part by part: what did not come now stays as it was."""
    d = {k: dict(old.get(k) or {}) for k in ("payroll", "bills", "thirteenth", "vacation")}
    for x in new["payroll"]:
        d["payroll"][x["period"]] = {"status": x["status"], "rows": x["rows"]}
    for x in new["bills"]:
        d["bills"][x["year"]] = x["rows"]
    for x in new["thirteenth"]:
        d["thirteenth"][x["year"]] = x["rows"]
    names = [ln["name"] for c in sorted(d["payroll"], reverse=True) for ln in d["payroll"][c]["rows"]]
    names = list(dict.fromkeys(names))
    for x in new["vacation"]:
        owner = [n for n in names if n and n.lower() in x["text"].lower()]
        d["vacation"][x["contract"]] = {"name": owner[0] if len(owner) == 1 else (names[0] if len(names) == 1 else ""),
                                      "rows": x["rows"]}
    d["employees"] = new["employees"] or old.get("employees") or []
    d["read_at"] = C.now().isoformat(timespec="seconds")
    return d


def main() -> dict:
    try:
        nav = Browser()
        ok, t = nav.run("tab list")
        if not ok and "conectar_navegador" in t:
            return {"state": "no_browser"}
        open_tab(nav)
        if not logged_in(nav):
            return {"state": "login"}
        code = open(C.HERE / "portal.js", encoding="utf-8").read().replace(
            "__REQUEST__", json.dumps(request("--all" in sys.argv)))
        nav.js("() => { if (window.__gs && window.__gs.finished) delete window.__gs; return '' }")
        nav.js(code)
        deadline, seen = time.time() + WAIT_S, -1
        while True:
            s = json.loads(nav.js("() => JSON.stringify(window.__gs ? {f: __gs.done, t: __gs.total, finished: __gs.finished, "
                                  "error: __gs.error, missing: __gs.missing, n: JSON.stringify(__gs.data).length} : {gone: 1})"))
            if s.get("gone"):
                raise Failure("a aba foi recarregada durante a leitura")
            if s["f"] != seen:
                seen = s["f"]
                print(f"lendo {s['f']} de {s['t']}", file=sys.stderr, flush=True)
            if s["finished"]:
                break
            if time.time() > deadline:
                return {"state": "reading", "done": s["f"], "total": s["t"]}
            time.sleep(3)
        if s["error"] == "SESSION":
            return {"state": "login"}
        if s["error"]:
            raise Failure("a leitura parou no meio")
        raw = "".join(nav.js(f"() => JSON.stringify(__gs.data).slice({i}, {i + CHUNK})")
                        for i in range(0, s["n"], CHUNK))
        new = json.loads(raw)
    except Failure as e:
        return {"state": "failed", "reason": str(e)}
    # no bills and no payroll is a changed screen or a lost session, not an empty account: keep what we have
    if not any(x["rows"] for x in new["bills"]) or not any(x["rows"] for x in new["payroll"]):
        return {"state": "failed", "reason": "o eSocial não mostrou guias ou folha", "missing": s["missing"]}
    C.save(C.DATA / "portal.json", merge(new, C.load(C.DATA / "portal.json", {})))
    try:
        import find_payments
        find_payments.search()
    except Exception as e:   # the page still works without the bank; the 7am routine tries again
        s["missing"].append(f"banco: {type(e).__name__}")
    d = build.build()
    return {"state": "ready", "bills": len(d["bills"]), "employees": [e["name"] for e in d["employees"]],
            "missing": s["missing"]}


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
