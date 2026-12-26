import asyncio
import json
import websockets


async def main():
    url = "wss://stream.binance.com:9443/ws/btcusdt@trade"
    async with websockets.connect(url) as ws:   # connect once
        async for message in ws:                # runs on each new trade
            trade = json.loads(message)
            print("BTC/USDT:", float(trade["p"]))


asyncio.run(main())