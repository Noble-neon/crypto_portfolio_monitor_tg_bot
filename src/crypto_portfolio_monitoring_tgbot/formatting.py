import html

def fmt_price(x):
    if x >= 1:
        return f"${x:,.2f}"
    return "$" + f"{x:.10f}".rstrip("0")  # keeps small coins from showing as 0.00

def fmt_amount(x):
    return f"{x:,.8f}".rstrip("0").rstrip(".")

def fmt_signed(x):
    sign = "-" if x < 0 else "+"
    return f"{sign}${abs(x):,.2f}"

def dot(x):
    x = round(x, 2)
    return "🟢" if x > 0 else "🔴" if x < 0 else "⚪"

def format_portfolio(rows, total_cost, total_value, total_pnl, total_pct,
                     day_pcts, day_change, day_total_pct):
    lines = ["  <b>Portfolio</b>"]
    missing = False

    for coin_id, ticker, amount, bought, now, pnl, pct in rows:
        name = html.escape(str(ticker))
        lines.append("")

        if now is None:
            missing = True
            lines.append(f"⚠️ <b>{name}</b>  price unavailable")
            lines.append(f"{fmt_amount(amount)} × {fmt_price(bought)}")
            continue

        lines.append(f"{dot(pnl)} <b>{name}</b>  {pct:+.2f}%")
        lines.append(f"{fmt_amount(amount)} × {fmt_price(bought)} → {fmt_price(now)}")
        lines.append(f"P&amp;L: {fmt_signed(pnl)}")

        day = day_pcts.get(coin_id)
        print('day', day)
        lines.append(f"Daily change: {day:+.2f}%" if day is not None else "Today: n/a")

    if total_pct is not None:
        lines += [
            "",
            "<b>TOTAL:</b>",
            f"Invested: {fmt_price(total_cost)}",
            f"Value: {fmt_price(total_value)}",
            f"{dot(total_pnl)} P&L: {fmt_signed(total_pnl)} ({total_pct:+.2f}%)",
        ]

        if day_total_pct is not None:
            lines.append(f"{dot(day_change)} Today: {fmt_signed(day_change)} ({day_total_pct:+.2f}%)")
            priced = {row[0] for row in rows if row[4] is not None}
            if len(day_pcts) < len(priced):
                lines.append("<i>Today's total excludes coins without a 00:00 price</i>")

        if missing:
            lines.append("<i>Excludes coins with unavailable prices</i>")

    return "\n".join(lines)