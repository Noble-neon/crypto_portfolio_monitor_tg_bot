import os
import requests

api_key = os.getenv('CG_API', '').strip()
header_name = "x-cg-demo-api-key"
headers = {header_name: api_key} if api_key else {}


def search_coins(text):
    # overall this function searches for the best matching coin symbols, through coingecko api
    query = text.strip()
    if not query:
        return []

    base_url = "https://api.coingecko.com/api/v3/search"

    try:
        response = requests.get(
            base_url,
            params={"query": query},
            headers=headers,
            timeout=10,
        )
        response.raise_for_status() # raises an exception if the request failed
        coins = response.json().get("coins", []) # native python dict from json, and gets only coins part which is
                                                # what we need


    except requests.RequestException as e:
        print("Coin search failed:", e)
        return None

    if not coins:
        return []

    normalized = query.lower()
    exact_matches = []

    for coin in coins:
        keys = (coin.get("symbol"), coin.get("name"), coin.get("id"))
        if normalized in (str(k).lower() for k in keys):
            exact_matches.append(coin)

    candidates = exact_matches if exact_matches else coins

    return [
        {
            "id": coin["id"],
            "name": coin["name"],
            "symbol": coin["symbol"],
        }
        for coin in candidates[:5]
        if all(k in coin for k in ("id", "name", "symbol"))
        ]

def get_prices(coin_ids):
    # returns  {coin_id: usd_price}, or None if fails
    if not coin_ids:
        return {}

    try:
        response = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": ",".join(set(coin_ids)), "vs_currencies": "usd"},
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        print("Price fetch failed:", e)
        return None
    print(data)
    prices = {}
    for coin_id, info in data.items():
        if "usd" in info:
            prices[coin_id] = info["usd"]
    return prices

get_prices(["bitcoin"])