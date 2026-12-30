"""Aviso da guia no dia do vencimento. Saída vazia = nenhuma mensagem."""
import comum as C


def aviso(hoje, dados: dict) -> str:
    if not dados.get("lido_em") or hoje != C.dia_util_ate(hoje.replace(day=20)):
        return ""
    a, m = (hoje.year - 1, 12) if hoje.month == 1 else (hoje.year, hoje.month - 1)
    comps = [f"{C.MESES[m - 1]}/{a}"] + ([f"décimo terceiro/{hoje.year}"] if hoje.month == 12 else [])
    por = {g["competencia"].lower(): g for g in dados.get("guias") or []}
    linhas = []
    for c in comps:
        g = por.get(c)
        nome = "do 13º" if c.startswith("d") and "terceiro" in c else f"de {c.replace('/', ' de ')}"
        if g and (g["pago_banco"] or (g["declarado"] is not None and (g["pago"] or 0) >= g["declarado"] - 0.005)):
            continue
        valor = f": R$ {g['declarado']:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".") \
            if g and g["declarado"] else ""
        linhas.append(f"Hoje vence a guia do eSocial {nome}{valor}.")
    if not linhas:
        return ""
    lido = C.datetime.fromisoformat(dados["lido_em"]).strftime("%d/%m")
    return "\n".join(linhas) + ("\n\nNão achei esse pagamento nas suas contas. Se você já pagou, pode ignorar. "
                                f"Li o seu eSocial pela última vez em {lido}.")


if __name__ == "__main__":
    t = aviso(C.agora().date(), C.ler(C.SAIDA, {}))
    if t:
        print(t)
