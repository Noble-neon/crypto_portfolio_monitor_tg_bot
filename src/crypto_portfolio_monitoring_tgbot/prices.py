import os
import requests
from datetime import datetime, timezone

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


_open_cache = {}  # {(coin_id, date): price} i decided to not use database for this

def get_open_price(coin_id):
    """USD price at 00:00 UTC today, or None if unavailable."""
    date = datetime.now(timezone.utc).strftime("%d-%m-%Y")
    if (coin_id, date) in _open_cache:
        return _open_cache[(coin_id, date)]

    try:
        r = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/history",
            params={"date": date, "localization": "false"},
            headers={"x-cg-demo-api-key": os.environ["CG_API"]},
            timeout=10,
        )
        r.raise_for_status()
        price = r.json()["market_data"]["current_price"]["usd"]
    except (requests.RequestException, KeyError, ValueError):
        return None  # not cached, so the next /now retries

    _open_cache[(coin_id, date)] = price
    return price