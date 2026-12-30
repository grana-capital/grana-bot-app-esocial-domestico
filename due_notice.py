"""Notice on the day the bill is due. Empty output = no message."""
import common as C


def notice(today, data: dict) -> str:
    if not data.get("read_at") or today != C.last_business_day(today.replace(day=20)):
        return ""
    a, m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    periods = [f"{C.MONTHS[m - 1]}/{a}"] + ([f"décimo terceiro/{today.year}"] if today.month == 12 else [])
    by = {g["period"].lower(): g for g in data.get("bills") or []}
    rows = []
    for c in periods:
        g = by.get(c)
        name = "do 13º" if c.startswith("d") and "terceiro" in c else f"de {c.replace('/', ' de ')}"
        if g and (g["bank_paid"] or (g["declared"] is not None and (g["paid"] or 0) >= g["declared"] - 0.005)):
            continue
        amount = f": R$ {g['declared']:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".") \
            if g and g["declared"] else ""
        rows.append(f"Hoje vence a guia do eSocial {name}{amount}.")
    if not rows:
        return ""
    read_on = C.datetime.fromisoformat(data["read_at"]).strftime("%d/%m")
    return "\n".join(rows) + ("\n\nNão achei esse pagamento nas suas contas. Se você já pagou, pode ignorar. "
                                f"Li o seu eSocial pela última vez em {read_on}.")


if __name__ == "__main__":
    t = notice(C.now().date(), C.load(C.OUT, {}))
    if t:
        print(t)
