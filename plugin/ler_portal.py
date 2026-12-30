"""Lê folha, guias, 13º e férias no eSocial aberto no Chrome do usuário. Só leitura: nenhum ato é enviado.

Uso: python ler_portal.py [--tudo]
Saída: uma linha JSON com "estado":
  sem_navegador  o Chrome dele não está ligado (conectar_navegador)
  login          a aba está aberta; ele precisa entrar com o gov.br. Rode de novo depois
  lendo          ainda não terminou; rode de novo para continuar de onde está
  pronto         leu e atualizou a página ("faltas" diz o que não veio)
  falhou         nada foi trocado; os dados anteriores continuam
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

import comum as C
import montar

ROUTER = os.environ.get("ROUTER_PUB", "https://in.bot.grana.capital").rstrip("/")
HUB = os.environ.get("GRANA_HUB_MCP") or ROUTER + "/browser/mcp"
PORTAL = os.environ.get("ESOCIAL_PORTAL", "https://www.esocial.gov.br").rstrip("/")
INICIO = PORTAL + "/portal/Home/Inicial?tipoEmpregador=EMPREGADOR_DOMESTICO"
ESPERA_S = int(os.environ.get("ESOCIAL_ESPERA_S", "480"))
PEDACO = 45000


class Falha(Exception):
    pass


def chave() -> str:
    """A mesma chave do navegador que a maquina.py monta; aqui pelo token, porque rotina não recebe o ambiente."""
    k = os.environ.get("GRANA_BROWSER_KEY")
    if k:
        return k
    t = open("/grana/maquina_token").read().strip()
    return f"gbb-{t[4:-49]}-" + hmac.new(t.encode(), b"browser-mcp", hashlib.sha256).hexdigest()[:48]


class Navegador:
    def __init__(self):
        self.sid, self.n = "", 0
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "esocial-domestico", "version": "1"}})
        self._rpc("notifications/initialized", None)

    def _rpc(self, metodo, params):
        self.n += 1
        corpo = {"jsonrpc": "2.0", "method": metodo}
        if params is not None:
            corpo.update(id=self.n, params=params)
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "Authorization": "Bearer " + chave(), **({"Mcp-Session-Id": self.sid} if self.sid else {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(HUB, json.dumps(corpo).encode(), h), timeout=90) as r:
                self.sid = r.headers.get("Mcp-Session-Id") or self.sid
                txt = r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as e:
            raise Falha(f"navegador: {type(e).__name__}") from e
        for p in [ln[5:] for ln in txt.splitlines() if ln.startswith("data:")] or [txt]:
            try:
                d = json.loads(p)
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("id") == self.n:
                if d.get("error"):
                    raise Falha("navegador recusou o pedido")
                return d.get("result") or {}
        return {}

    def rodar(self, *comandos) -> tuple[bool, str]:
        r = self._rpc("tools/call", {"name": "browser", "arguments": {"commands": "\n".join(comandos)}})
        t = "\n".join(c.get("text", "") for c in r.get("content") or [])
        return not r.get("isError") and "✗ step" not in t, t

    def js(self, codigo: str) -> str:
        """Roda uma função na aba e devolve o texto dela inteiro (em base64, para não depender do formato da saída)."""
        f = "async () => { const v = await (" + " ".join(x.strip() for x in codigo.splitlines()) + ")(); "
        f += "const b = new TextEncoder().encode(String(v)); let s = ''; for (const x of b) s += String.fromCharCode(x); "
        f += "return 'GS[' + btoa(s) + ']GS'; }"
        ok, t = self.rodar('eval "' + f.replace('"', '\\"') + '" --max all')
        m = re.search(r"GS\[([A-Za-z0-9+/=]*)\]GS", t)
        if not ok or not m:
            raise Falha("a aba não respondeu")
        return base64.b64decode(m[1]).decode("utf-8", "replace")


def abrir_aba(nav: Navegador):
    host = re.escape(PORTAL.split("://", 1)[1])
    _, lista = nav.rodar("tab list")
    for ln in lista.splitlines():
        m = re.match(r"\W*(\d+)\b", ln)
        if m and re.search(host + "/portal", ln) and nav.rodar(f"tab select {m[1]}")[0]:
            return
    ok, t = nav.rodar("tab new " + INICIO)
    if not ok:
        raise Falha("não abriu o eSocial")


def logado(nav: Navegador) -> bool:
    # o portal sem sessão vai para login.esocial.gov.br ou mostra o botão "Entrar com gov.br"
    return nav.js("() => (location.href.startsWith('" + PORTAL + "/portal') && "
                  "!/entrar com\\s*gov/i.test(document.body.innerText)) ? '1' : '0'") == "1"


def pedido(tudo: bool) -> dict:
    h = C.agora().date()
    meses, a, m = [], h.year, h.month
    for _ in range(3):
        meses.append(f"{a}{m:02d}")
        a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    antigo = C.ler(C.DADOS / "portal.json", {}).get("guias") or {}
    anos = [h.year, h.year - 1]
    if tudo or not antigo:
        anos = list(range(h.year, 2014, -1))   # o eSocial doméstico começou em 2015
    return {"meses": meses, "anos": [str(x) for x in anos], "anos13": [str(h.year), str(h.year - 1)]}


def juntar(novo: dict, velho: dict) -> dict:
    """Leitura nova por cima da anterior, parte por parte: o que não veio agora continua como estava."""
    d = {k: dict(velho.get(k) or {}) for k in ("folha", "guias", "decimo", "ferias")}
    for x in novo["folha"]:
        d["folha"][x["comp"]] = {"situacao": x["situacao"], "linhas": x["linhas"]}
    for x in novo["guias"]:
        d["guias"][x["ano"]] = x["linhas"]
    for x in novo["decimo"]:
        d["decimo"][x["ano"]] = x["linhas"]
    nomes = [ln["nome"] for c in sorted(d["folha"], reverse=True) for ln in d["folha"][c]["linhas"]]
    nomes = list(dict.fromkeys(nomes))
    for x in novo["ferias"]:
        dono = [n for n in nomes if n and n.lower() in x["texto"].lower()]
        d["ferias"][x["contrato"]] = {"nome": dono[0] if len(dono) == 1 else (nomes[0] if len(nomes) == 1 else ""),
                                      "linhas": x["linhas"]}
    d["empregados"] = novo["empregados"] or velho.get("empregados") or []
    d["lido_em"] = C.agora().isoformat(timespec="seconds")
    return d


def main() -> dict:
    try:
        nav = Navegador()
        ok, t = nav.rodar("tab list")
        if not ok and "conectar_navegador" in t:
            return {"estado": "sem_navegador"}
        abrir_aba(nav)
        if not logado(nav):
            return {"estado": "login"}
        codigo = open(C.AQUI / "portal.js", encoding="utf-8").read().replace(
            "__PEDIDO__", json.dumps(pedido("--tudo" in sys.argv)))
        nav.js("() => { if (window.__gs && window.__gs.fim) delete window.__gs; return '' }")
        nav.js(codigo)
        fim, visto = time.time() + ESPERA_S, -1
        while True:
            s = json.loads(nav.js("() => JSON.stringify(window.__gs ? {f: __gs.feitos, t: __gs.total, fim: __gs.fim, "
                                  "erro: __gs.erro, faltas: __gs.faltas, n: JSON.stringify(__gs.dados).length} : {sumiu: 1})"))
            if s.get("sumiu"):
                raise Falha("a aba foi recarregada durante a leitura")
            if s["f"] != visto:
                visto = s["f"]
                print(f"lendo {s['f']} de {s['t']}", file=sys.stderr, flush=True)
            if s["fim"]:
                break
            if time.time() > fim:
                return {"estado": "lendo", "feitos": s["f"], "total": s["t"]}
            time.sleep(3)
        if s["erro"] == "SESSAO":
            return {"estado": "login"}
        if s["erro"]:
            raise Falha("a leitura parou no meio")
        bruto = "".join(nav.js(f"() => JSON.stringify(__gs.dados).slice({i}, {i + PEDACO})")
                        for i in range(0, s["n"], PEDACO))
        novo = json.loads(bruto)
    except Falha as e:
        return {"estado": "falhou", "motivo": str(e)}
    # sem guia e sem folha não é conta vazia, é tela que mudou ou sessão que caiu: não troca o que já existe
    if not any(x["linhas"] for x in novo["guias"]) or not any(x["linhas"] for x in novo["folha"]):
        return {"estado": "falhou", "motivo": "o eSocial não mostrou guias ou folha", "faltas": s["faltas"]}
    C.gravar(C.DADOS / "portal.json", juntar(novo, C.ler(C.DADOS / "portal.json", {})))
    try:
        import atualizar
        atualizar.procurar()
    except Exception as e:   # sem banco a página ainda vale; a rotina das 7h tenta de novo
        s["faltas"].append(f"banco: {type(e).__name__}")
    d = montar.montar()
    return {"estado": "pronto", "guias": len(d["guias"]), "empregados": [e["nome"] for e in d["empregados"]],
            "faltas": s["faltas"]}


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
