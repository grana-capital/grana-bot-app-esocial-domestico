"""Junta a leitura do portal, os pagamentos achados no banco e as respostas do usuário no arquivo que a página lê."""
import comum as C


def montar() -> dict:
    p, cfg = C.ler(C.DADOS / "portal.json", {}), C.config()
    pagos = C.ler(C.DADOS / "pagamentos.json", {})
    ano = C.agora().year
    folha = []
    for comp, f in sorted((p.get("folha") or {}).items()):
        folha.append({"comp": comp, "situacao": f["situacao"], "linhas": [
            {"nome": x["nome"], "liq": C.num(x["liq"]), "pago_banco": (pagos.get(f"sal|{comp}|{x['nome']}") or {}).get("data", "")}
            for x in f["linhas"]]})
    guias = []
    for a, linhas in sorted((p.get("guias") or {}).items()):
        for x in linhas:
            guias.append({"competencia": x["competencia"], "vencimento": x["vencimento"], "situacao": x["situacao"],
                          "declarado": C.num(x["declarado"]), "pago": C.num(x["pago"]),
                          "pago_banco": (pagos.get("dae|" + x["competencia"]) or {}).get("data", "")})
    inteiro = lambda s: int(C.num(s) or 0)
    emp = [{"nome": f["nome"], "ferias": [
        {"aquisitivo": x["aquisitivo"], "dias_direito": inteiro(x["direito"]), "dias_concedidos": inteiro(x["concedidos"]),
         "dias_disponiveis": inteiro(x["disponiveis"]), "programados": C.re.findall(
             r"\d{2}/\d{2}/\d{4}\s*(?:-|a|até)\s*\d{2}/\d{2}/\d{4}", x["programados"])}
        for x in f["linhas"] if C.data_br(x["aquisitivo"])]} for f in (p.get("ferias") or {}).values()]
    feriados = sorted(d.isoformat() for a in range(ano, ano + 3) for d in C.nacionais(a) | C.locais(a, cfg.get("feriados")))
    d = {"gerado_em": C.agora().isoformat(timespec="seconds"), "lido_em": p.get("lido_em"),
         "config": {"dia_salario": int(cfg.get("dia_salario") or 5), "folga": str(cfg.get("folga") or "0")},
         "feriados": feriados, "folha": folha, "guias": guias, "empregados": emp}
    C.gravar(C.SAIDA, d)
    return d


if __name__ == "__main__":
    montar()
