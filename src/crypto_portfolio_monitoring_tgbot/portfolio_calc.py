

def calculate_pnls(positions, prices_now):
    total_pnl = 0
    res_pnls = []
    for _, coin_id, ticker, amount, price_bought  in positions:
        price_now = prices_now.get(coin_id)

        if price_now is None:
            res_pnls.append((coin_id, ticker, amount, price_bought, None, None))
            continue
        pnl = amount * (price_now - price_bought)
        total_pnl += pnl

        res_pnls.append( (coin_id, ticker, amount, price_bought, price_now, pnl))

    return res_pnls, total_pnl

