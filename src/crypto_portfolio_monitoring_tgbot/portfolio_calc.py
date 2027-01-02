

def calculate_pnls(positions, prices_now):
    res_pnls = []
    total_cost = 0
    total_value = 0

    for _, coin_id, ticker, amount, price_bought in positions:
        price_now = prices_now.get(coin_id)

        if price_now is None:
            res_pnls.append((coin_id, ticker, amount, price_bought, None, None, None))
            continue

        cost = amount * price_bought
        value = amount * price_now
        pnl = value - cost
        total_cost += cost
        total_value += value

        res_pnls.append((coin_id, ticker, amount, price_bought, price_now, pnl, pnl / cost * 100))

    total_pnl = total_value - total_cost
    total_pct = total_pnl / total_cost * 100 if total_cost else None  # none: no prices at all

    return res_pnls, total_cost, total_value, total_pnl, total_pct


def calculate_day_change(positions, prices_now, prices_open):
    day_pcts = {}
    change = 0
    start_value = 0
    print('day_change ppp', positions, prices_now, prices_open)
    for _, coin_id, _, amount, _ in positions:
        now = prices_now.get(coin_id)
        start = prices_open.get(coin_id)
        if now is None or not start:
            continue

        day_pcts[coin_id] = (now - start) / start * 100
        change += amount * (now - start)
        start_value += amount * start

    total_pct = change / start_value * 100 if start_value else None
    return day_pcts, change, total_pct