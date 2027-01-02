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

def format_portfolio(rows, total_cost, total_value, total_pnl, total_pct):
    lines = ["  <b>Portfolio</b>"]
    missing = False

    for _, ticker, amount, bought, now, pnl, pct in rows:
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

    if total_pct is not None:
        lines += [
            "",
            "<b>TOTAL:</b>",
            f"Invested: {fmt_price(total_cost)}",
            f"Value: {fmt_price(total_value)}",
            f"{dot(total_pnl)} P&L: {fmt_signed(total_pnl)} ({total_pct:+.2f}%)",
        ]
        if missing:
            lines.append("<i>Excludes coins with unavailable prices</i>")

    return "\n".join(lines)