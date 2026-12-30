"""Teste offline do eSocial Doméstico: contas, junção das leituras, casamento com o banco e aviso. Leitura fictícia."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME_DIR = tempfile.mkdtemp(prefix="esocial-")
os.environ["HERMES_HOME"] = HOME_DIR
sys.dont_write_bytecode = True
sys.path.insert(0, PLUGIN)
import common as C  # noqa: E402
import find_payments as A  # noqa: E402
import read_portal as L  # noqa: E402
import due_notice as V  # noqa: E402

ok = True
br = lambda d: d.strftime("%d/%m/%Y")  # noqa: E731


def chk(d, c):
    global ok
    ok &= bool(c)
    print("OK   " if c else "FALHA", d)


def reading(today):
    """Leitura fictícia do portal, no formato do portal.js."""
    prev = today.replace(day=1) - timedelta(days=1)
    name = "Maria Exemplo"
    aq = lambda a: f"01/03/{a} - {br(date(a + 1, 3, 1) - timedelta(days=1))}"
    a0 = today.year if today >= date(today.year, 3, 1) else today.year - 1
    due = today.replace(day=20) if today.day <= 20 else (today.replace(day=28) + timedelta(days=5)).replace(day=20)
    period = (due.replace(day=1) - timedelta(days=1))
    return {"employees": [{"registration": "ED001", "status": "Ativo", "hired": "01/03/2022"}],
            "payroll": [{"period": f"{prev:%Y%m}", "status": "Encerrado", "rows": [
                {"name": name, "gross": "2.500,00", "deductions": "212,59", "net": "2.287,41", "date": br(prev)}]}],
            "thirteenth": [],
            "bills": [{"year": str(period.year), "rows": [
                {"period": f"{C.MONTHS[period.month - 1].capitalize()}/{period.year}", "due": br(due),
                 "status": "Encerrado", "declared": "712,59", "paid": "0,00"}]},
                {"year": "2023", "rows": [{"period": "Março/2023", "due": "20/04/2023",
                                            "status": "Encerrado", "declared": "498,10", "paid": "0,00"},
                                           {"period": "Abril/2023", "due": "19/05/2023",
                                            "status": "Encerrado", "declared": "498,10", "paid": "498,11"}]}],
            "vacation": [{"contract": "1", "text": f"Empregado {name} Matrícula ED001", "rows": [
                {"accrual": aq(a0), "entitled": "30", "taken": "0", "available": "30", "scheduled": ""},
                {"accrual": aq(a0 - 1), "entitled": "30", "taken": "10", "available": "20",
                 "scheduled": f"01/07/{a0} - 10/07/{a0}"}]}]}


def script(n):
    return subprocess.run([sys.executable, os.path.join(PLUGIN, n)], capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


# ── sem leitura
chk("a página já tem arquivo para ler, sem leitura inventada", script("build.py").returncode == 0
    and json.load(open(C.OUT))["read_at"] is None)
r = script("due_notice.py")
chk("aviso fica calado sem leitura", r.returncode == 0 and r.stdout == "")

# ── contas do eSocial
chk("valores do portal", (C.num("1.234,56"), C.num("R$ 0,00"), C.num("-"), C.num("")) == (1234.56, 0.0, None, None))
chk("Páscoa e Sexta-feira Santa", C.easter(2026) == date(2026, 4, 5) and date(2027, 3, 26) in C.national(2027))
chk("guia do dia 20 no domingo é antecipada para sexta", C.last_business_day(date(2026, 12, 20)) == date(2026, 12, 18))
today = date(2026, 12, 10)
p = L.merge(reading(today), {})
chk("dono das férias achado pelo nome", p["vacation"]["1"]["name"] == "Maria Exemplo")
partial = L.merge({"employees": [], "payroll": [], "thirteenth": [], "vacation": [], "bills": [{"year": "2026", "rows": []}]}, p)
chk("leitura parcial não apaga o que já havia", partial["payroll"] == p["payroll"] and partial["bills"]["2023"] and partial["employees"])
tx = lambda i, v, d, t: {"id": i, "amount": v, "day": d, "text": t}
T = [tx("a", 712.59, date(2026, 12, 18), "PIX MINISTERIO DA FAZENDA"), tx("b", 712.59, date(2026, 12, 19), "MERCADO"),
     tx("c", 2287.41, date(2026, 12, 4), "PIX MARIA"), tx("d", 498.10, date(2026, 12, 1), "RECEITA FEDERAL")]
pg = A.match(p, {}, T, 5)
chk("guia casa só com a Fazenda e o salário com o valor líquido", pg.get("dae|Novembro/2026", {}).get("id") == "a" and pg.get("sal|202611|Maria Exemplo", {}).get("id") == "c")
chk("pagamento de hoje não quita guia de anos atrás", not any("2023" in k for k in pg))
chk("casar de novo não troca nem repete", A.match(p, pg, T, 5) == pg)
g = lambda pago="", v=712.59: {"read_at": "2026-12-10T08:00:00-03:00", "bills": [{"period": "Novembro/2026", "declared": v, "paid": 0.0, "bank_paid": pago},
                                                                                 {"period": "Décimo Terceiro/2026", "declared": 300.0, "paid": 300.0, "bank_paid": ""}]}
chk("avisa só no dia do vencimento", V.notice(date(2026, 12, 18), g()).startswith("Hoje vence a guia do eSocial de novembro de 2026: R$ 712,59.")
    and not V.notice(date(2026, 12, 17), g()) and not V.notice(date(2026, 12, 20), g()))
chk("guia paga no banco não gera aviso", V.notice(date(2026, 12, 18), g("17/12/2026")) == "")
chk("sem leitura do portal não avisa", V.notice(date(2026, 12, 18), {"bills": []}) == "")

# ── banco: endereço e token vêm do roteador
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, HTTPServer  # noqa: E402
SEEN = []


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        SEEN.append((self.path, self.headers["Authorization"]))
        old = self.headers["Authorization"] == "Bearer velho"
        d = {"base": URL, "token": "velho" if len(SEEN) == 1 else "novo"} if self.path == "/m/gstoken" else {
            "transactions": [{"id": "x", "direction": "DEBIT", "datetime": "2026-12-18T12:00:00Z", "amount": -712.59,
                              "description": "Ministerio da Fazenda"}], "pagination": {"totalPages": 1}}
        b = json.dumps(d).encode()
        self.send_response(401 if old else 200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Fake)
URL = f"http://127.0.0.1:{srv.server_port}"
threading.Thread(target=srv.serve_forever, daemon=True).start()
A.ROUTER, A.MACHINE_TOKEN = URL, os.path.join(HOME_DIR, "maquina")
open(A.MACHINE_TOKEN, "w").write("maq")
s = A.outflows()
chk("lê o banco no endereço do roteador e renova o token vencido", [x["amount"] for x in s] == [712.59] and [p for p, _ in SEEN]
    == ["/m/gstoken", "/categories/transactions", "/m/gstoken", "/categories/transactions"] and SEEN[-1][1] == "Bearer novo")

shutil.rmtree(HOME_DIR, ignore_errors=True)
print("TUDO OK" if ok else "HÁ FALHAS")
sys.exit(0 if ok else 1)
