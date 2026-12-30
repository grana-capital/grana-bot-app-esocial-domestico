"""Joins the portal reading, the payments found in the bank and the user's answers into the file the page reads."""
import common as C


def build() -> dict:
    p, cfg = C.load(C.DATA / "portal.json", {}), C.config()
    payments = C.load(C.DATA / "payments.json", {})
    year = C.now().year
    payroll = []
    for period, f in sorted((p.get("payroll") or {}).items()):
        payroll.append({"period": period, "status": f["status"], "rows": [
            {"name": x["name"], "net": C.num(x["net"]), "bank_paid": (payments.get(f"sal|{period}|{x['name']}") or {}).get("date", "")}
            for x in f["rows"]]})
    bills = []
    for a, rows in sorted((p.get("bills") or {}).items()):
        for x in rows:
            bills.append({"period": x["period"], "due": x["due"], "status": x["status"],
                          "declared": C.num(x["declared"]), "paid": C.num(x["paid"]),
                          "bank_paid": (payments.get("dae|" + x["period"]) or {}).get("date", "")})
    to_int = lambda s: int(C.num(s) or 0)
    emp = [{"name": f["name"], "vacation": [
        {"accrual": x["accrual"], "days_entitled": to_int(x["entitled"]), "days_taken": to_int(x["taken"]),
         "days_available": to_int(x["available"]), "scheduled": C.re.findall(
             r"\d{2}/\d{2}/\d{4}\s*(?:-|a|até)\s*\d{2}/\d{2}/\d{4}", x["scheduled"])}
        for x in f["rows"] if C.parse_date(x["accrual"])]} for f in (p.get("vacation") or {}).values()]
    holidays = sorted(d.isoformat() for a in range(year, year + 3) for d in C.national(a) | C.local_holidays(a, cfg.get("holidays")))
    d = {"built_at": C.now().isoformat(timespec="seconds"), "read_at": p.get("read_at"),
         "config": {"salary_day": int(cfg.get("salary_day") or 5), "day_off": str(cfg.get("day_off") or "0")},
         "holidays": holidays, "payroll": payroll, "bills": bills, "employees": emp}
    C.save(C.OUT, d)
    return d


if __name__ == "__main__":
    build()
