"""Teste offline do eSocial Doméstico: contas, junção das leituras, casamento com o banco e aviso. Leitura fictícia."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin")
CASA = tempfile.mkdtemp(prefix="esocial-")
os.environ["HERMES_HOME"] = CASA
sys.dont_write_bytecode = True
sys.path.insert(0, PLUGIN)
import comum as C  # noqa: E402
import atualizar as A  # noqa: E402
import ler_portal as L  # noqa: E402
import vencimento as V  # noqa: E402

ok = True
br = lambda d: d.strftime("%d/%m/%Y")  # noqa: E731


def chk(d, c):
    global ok
    ok &= bool(c)
    print("OK   " if c else "FALHA", d)


def leitura(hoje):
    """Leitura fictícia do portal, no formato do portal.js."""
    ant = hoje.replace(day=1) - timedelta(days=1)
    nome = "Maria Exemplo"
    aq = lambda a: f"01/03/{a} - {br(date(a + 1, 3, 1) - timedelta(days=1))}"
    a0 = hoje.year if hoje >= date(hoje.year, 3, 1) else hoje.year - 1
    venc = hoje.replace(day=20) if hoje.day <= 20 else (hoje.replace(day=28) + timedelta(days=5)).replace(day=20)
    comp = (venc.replace(day=1) - timedelta(days=1))
    return {"empregados": [{"matricula": "ED001", "situacao": "Ativo", "admissao": "01/03/2022"}],
            "folha": [{"comp": f"{ant:%Y%m}", "situacao": "Encerrado", "linhas": [
                {"nome": nome, "venc": "2.500,00", "desc": "212,59", "liq": "2.287,41", "data": br(ant)}]}],
            "decimo": [],
            "guias": [{"ano": str(comp.year), "linhas": [
                {"competencia": f"{C.MESES[comp.month - 1].capitalize()}/{comp.year}", "vencimento": br(venc),
                 "situacao": "Encerrado", "declarado": "712,59", "pago": "0,00"}]},
                {"ano": "2023", "linhas": [{"competencia": "Março/2023", "vencimento": "20/04/2023",
                                            "situacao": "Encerrado", "declarado": "498,10", "pago": "0,00"},
                                           {"competencia": "Abril/2023", "vencimento": "19/05/2023",
                                            "situacao": "Encerrado", "declarado": "498,10", "pago": "498,11"}]}],
            "ferias": [{"contrato": "1", "texto": f"Empregado {nome} Matrícula ED001", "linhas": [
                {"aquisitivo": aq(a0), "direito": "30", "concedidos": "0", "disponiveis": "30", "programados": ""},
                {"aquisitivo": aq(a0 - 1), "direito": "30", "concedidos": "10", "disponiveis": "20",
                 "programados": f"01/07/{a0} - 10/07/{a0}"}]}]}


def script(n):
    return subprocess.run([sys.executable, os.path.join(PLUGIN, n)], capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


# ── sem leitura
chk("a página já tem arquivo para ler, sem leitura inventada", script("montar.py").returncode == 0
    and json.load(open(C.SAIDA))["lido_em"] is None)
r = script("vencimento.py")
chk("aviso fica calado sem leitura", r.returncode == 0 and r.stdout == "")

# ── contas do eSocial
chk("valores do portal", (C.num("1.234,56"), C.num("R$ 0,00"), C.num("-"), C.num("")) == (1234.56, 0.0, None, None))
chk("Páscoa e Sexta-feira Santa", C.pascoa(2026) == date(2026, 4, 5) and date(2027, 3, 26) in C.nacionais(2027))
chk("guia do dia 20 no domingo é antecipada para sexta", C.dia_util_ate(date(2026, 12, 20)) == date(2026, 12, 18))
hoje = date(2026, 12, 10)
p = L.juntar(leitura(hoje), {})
chk("dono das férias achado pelo nome", p["ferias"]["1"]["nome"] == "Maria Exemplo")
parcial = L.juntar({"empregados": [], "folha": [], "decimo": [], "ferias": [], "guias": [{"ano": "2026", "linhas": []}]}, p)
chk("leitura parcial não apaga o que já havia", parcial["folha"] == p["folha"] and parcial["guias"]["2023"] and parcial["empregados"])
tx = lambda i, v, d, t: {"id": i, "valor": v, "dia": d, "texto": t}
T = [tx("a", 712.59, date(2026, 12, 18), "PIX MINISTERIO DA FAZENDA"), tx("b", 712.59, date(2026, 12, 19), "MERCADO"),
     tx("c", 2287.41, date(2026, 12, 4), "PIX MARIA"), tx("d", 498.10, date(2026, 12, 1), "RECEITA FEDERAL")]
pg = A.casar(p, {}, T, 5)
chk("guia casa só com a Fazenda e o salário com o valor líquido", pg.get("dae|Novembro/2026", {}).get("id") == "a" and pg.get("sal|202611|Maria Exemplo", {}).get("id") == "c")
chk("pagamento de hoje não quita guia de anos atrás", not any("2023" in k for k in pg))
chk("casar de novo não troca nem repete", A.casar(p, pg, T, 5) == pg)
g = lambda pago="", v=712.59: {"lido_em": "2026-12-10T08:00:00-03:00", "guias": [{"competencia": "Novembro/2026", "declarado": v, "pago": 0.0, "pago_banco": pago},
                                                                                 {"competencia": "Décimo Terceiro/2026", "declarado": 300.0, "pago": 300.0, "pago_banco": ""}]}
chk("avisa só no dia do vencimento", V.aviso(date(2026, 12, 18), g()).startswith("Hoje vence a guia do eSocial de novembro de 2026: R$ 712,59.")
    and not V.aviso(date(2026, 12, 17), g()) and not V.aviso(date(2026, 12, 20), g()))
chk("guia paga no banco não gera aviso", V.aviso(date(2026, 12, 18), g("17/12/2026")) == "")
chk("sem leitura do portal não avisa", V.aviso(date(2026, 12, 18), {"guias": []}) == "")

# ── banco: endereço e token vêm do roteador
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, HTTPServer  # noqa: E402
VISTO = []


class Falso(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        VISTO.append((self.path, self.headers["Authorization"]))
        velho = self.headers["Authorization"] == "Bearer velho"
        d = {"base": URL, "token": "velho" if len(VISTO) == 1 else "novo"} if self.path == "/m/gstoken" else {
            "transactions": [{"id": "x", "direction": "DEBIT", "datetime": "2026-12-18T12:00:00Z", "amount": -712.59,
                              "description": "Ministerio da Fazenda"}], "pagination": {"totalPages": 1}}
        b = json.dumps(d).encode()
        self.send_response(401 if velho else 200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Falso)
URL = f"http://127.0.0.1:{srv.server_port}"
threading.Thread(target=srv.serve_forever, daemon=True).start()
A.ROUTER, A.TOKEN_MAQUINA = URL, os.path.join(CASA, "maquina")
open(A.TOKEN_MAQUINA, "w").write("maq")
s = A.saidas()
chk("lê o banco no endereço do roteador e renova o token vencido", [x["valor"] for x in s] == [712.59] and [p for p, _ in VISTO]
    == ["/m/gstoken", "/categories/transactions", "/m/gstoken", "/categories/transactions"] and VISTO[-1][1] == "Bearer novo")

shutil.rmtree(CASA, ignore_errors=True)
print("TUDO OK" if ok else "HÁ FALHAS")
sys.exit(0 if ok else 1)
