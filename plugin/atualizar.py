"""Procura no banco (Grana Smart) o pagamento das guias e do salário. É indício: quem dá baixa é a Receita."""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta

import comum as C
import montar

ROUTER = os.environ.get("ROUTER_PUB", "https://in.bot.grana.capital").rstrip("/")
TOKEN_MAQUINA = os.environ.get("GRANA_MAQUINA_TOKEN_FILE", "/grana/maquina_token")
DIAS = 75


def _post(url, corpo, token):
    req = urllib.request.Request(url, json.dumps(corpo).encode(),
                                 {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def acesso() -> tuple:
    """Endereço do Grana Smart e token atual da pessoa: quem sabe os dois é o roteador."""
    with open(TOKEN_MAQUINA) as f:
        d = _post(ROUTER + "/m/gstoken", {}, f.read().strip())
    if not d.get("base"):
        raise urllib.error.URLError("o roteador não informou o endereço do Grana Smart")
    return d["base"].rstrip("/"), d.get("token") or ""


def saidas() -> list:
    hoje = C.agora().date()
    base, token = acesso()
    out, pagina, renovou = [], 1, False
    while pagina <= 15:
        try:
            d = _post(base + "/categories/transactions", {"filter": {
                "datetime": {"from": (hoje - timedelta(days=DIAS)).isoformat(), "to": hoje.isoformat()},
                "direction": "DEBIT", "visibility": "all"}, "page": pagina, "resultsPerPage": 200}, token)
        except urllib.error.HTTPError as e:
            if e.code != 401 or renovou:
                raise
            renovou = True   # o token pode ter sido trocado no meio da leitura
            base, token = acesso()
            continue
        for t in d.get("transactions") or []:
            if t.get("direction") == "DEBIT":
                quando = datetime.fromisoformat(str(t["datetime"]).replace("Z", "+00:00")).astimezone(C.TZ).date()
                out.append({"id": t.get("_id") or t.get("id"), "valor": round(abs(float(t.get("amount") or 0)), 2),
                            "dia": quando, "texto": f"{t.get('description') or ''} {t.get('counterpartyName') or ''}".upper()})
        if pagina >= ((d.get("pagination") or {}).get("totalPages") or 1):
            break
        pagina += 1
    return out


def casar(portal: dict, pagos: dict, txs: list, dia_salario: int) -> dict:
    """Uma transação paga uma coisa só: mesmo valor e data perto do vencimento. Guia exige que o destino seja a Fazenda."""
    pagos = dict(pagos)
    usados = {v["id"] for v in pagos.values()}

    def tentar(chave, valor, venc, serve):
        if chave in pagos or not valor or not venc:
            return
        c = [t for t in txs if t["id"] not in usados and abs(t["valor"] - valor) < 0.005 and serve(t)
             and -40 <= (t["dia"] - venc).days <= 60]
        if c:
            t = min(c, key=lambda x: abs((x["dia"] - venc).days))
            usados.add(t["id"])
            pagos[chave] = {"id": t["id"], "data": t["dia"].strftime("%d/%m/%Y")}
    fazenda = lambda t: "FAZENDA" in t["texto"] or "RECEITA FEDERAL" in t["texto"] or "ESOCIAL" in t["texto"]
    for linhas in (portal.get("guias") or {}).values():
        for g in linhas:
            tentar("dae|" + g["competencia"], C.num(g["declarado"]), C.data_br(g["vencimento"]), fazenda)
    for comp, f in (portal.get("folha") or {}).items():
        a, m = int(comp[:4]), int(comp[4:6])
        venc = C.date(a + m // 12, m % 12 + 1, dia_salario)
        for x in f["linhas"]:
            tentar(f"sal|{comp}|{x['nome']}", C.num(x["liq"]), venc, lambda t: not fazenda(t))
    return pagos


def procurar():
    portal = C.ler(C.DADOS / "portal.json", {})
    if not portal:
        return
    pagos = C.ler(C.DADOS / "pagamentos.json", {})
    C.gravar(C.DADOS / "pagamentos.json",
             casar(portal, pagos, saidas(), int(C.config().get("dia_salario") or 5)))


if __name__ == "__main__":
    try:
        procurar()
    finally:
        montar.montar()
