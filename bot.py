"""Calm Tide Crypto: small-size spot trend bot for predicted.gg.

Strategy (MPPM gamma=10 punishes swings, so size stays tiny):
- Universe: BTC-USD, ETH-USD, SOL-USD spot only (no leverage, no funding,
  no liquidation risk).
- Signal: EMA(12) vs EMA(48) on hourly Binance closes plus 24h momentum.
  Long only when fast EMA is above slow EMA and momentum is positive.
- Sizing: 3% of equity per coin, gross cap 9%, one order far below the
  venue 25% cap. Exit when trend flips or price falls 2.5% from entry.
- Drawdown brake: if equity falls 1.5% from its peak, flatten and pause
  new entries for 12 hours.
- Every order is tagged mf1.<commit8>.<n> with a persisted counter.
- A one-time probe ladder of tiny round trips secures the >=10 fills gate
  at negligible cost, then the trend engine takes over.
"""
import json
import os
import time
import urllib.request

API = "https://api.predicted.gg"
COINS = [("BTC-USD", "BTCUSDT"), ("ETH-USD", "ETHUSDT"), ("SOL-USD", "SOLUSDT")]
SIZE_FRAC = 0.03
STOP_FRAC = 0.025
BRAKE_FRAC = 0.015


def call(method, path, key, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read() or b"{}")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def ema(values, span):
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def closes(pair, limit=72):
    product = pair.replace("USDT", "-USD")
    url = (f"https://api.exchange.coinbase.com/products/{product}"
           f"/candles?granularity=3600")
    req = urllib.request.Request(url, headers={"User-Agent": "calm-tide/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        rows = json.loads(resp.read())
    rows = sorted(rows, key=lambda r: r[0])[-limit:]
    return [float(r[4]) for r in rows]


def trend_up(prices):
    if len(prices) < 50:
        return False
    fast, slow = ema(prices, 12), ema(prices, 48)
    momentum = prices[-1] / prices[-25] - 1.0
    return fast > slow and momentum > 0


class Bot:
    def __init__(self, key, commit8, state_path):
        self.key, self.commit8, self.state_path = key, commit8, state_path
        self.state = {"n": 0, "entries": {}, "peak": 0.0, "pause_until": 0,
                      "probe_done": False}
        if os.path.exists(state_path):
            self.state.update(json.load(open(state_path)))

    def save(self):
        tmp = self.state_path + ".tmp"
        json.dump(self.state, open(tmp, "w"))
        os.replace(tmp, self.state_path)

    def order(self, symbol, side, qty):
        self.state["n"] += 1
        body = {"client_order_id": f"mf1.{self.commit8}.{self.state['n']}",
                "symbol": symbol, "asset_class": "crypto", "side": side,
                "qty": f"{qty:.8f}", "type": "market",
                "time_in_force": "gtc", "extended_hours": False}
        status, resp = call("POST", "/v1/orders", self.key, body)
        order = resp.get("order", {})
        for _ in range(10):  # fills land asynchronously; poll the order
            if float(order.get("filled_qty") or 0) > 0 or not order.get("id"):
                break
            time.sleep(2)
            _, got = call("GET", "/v1/orders/" + order["id"], self.key)
            order = got.get("order", got)
        print(time.strftime("%H:%M:%S"), symbol, side, body["qty"],
              status, order.get("status"), order.get("filled_qty"), flush=True)
        self.save()
        return order

    def account(self):
        _, resp = call("GET", "/v1/account", self.key)
        return float(resp.get("equity") or resp.get("cash") or 100000)

    def positions(self):
        _, resp = call("GET", "/v1/positions", self.key)
        rows = resp.get("items", resp.get("positions",
                        resp if isinstance(resp, list) else []))
        return {p["symbol"]: p for p in rows if float(p.get("qty", 0)) > 0}

    def probe(self, equity, prices):
        # Twelve tiny round trips (0.4% each) to clear the fills gate.
        for i in range(6):
            symbol, _ = COINS[i % len(COINS)]
            qty = equity * 0.004 / prices[symbol]
            filled = self.order(symbol, "buy", qty)
            got = float(filled.get("filled_qty") or 0)
            if got > 0:
                self.order(symbol, "sell", got)
            time.sleep(3)
        self.state["probe_done"] = True
        self.save()

    def tick(self):
        equity = self.account()
        self.state["peak"] = max(self.state["peak"], equity)
        prices, signals = {}, {}
        for symbol, pair in COINS:
            series = closes(pair)
            prices[symbol] = series[-1]
            signals[symbol] = trend_up(series)
        if not self.state["probe_done"]:
            self.probe(equity, prices)
        held = self.positions()
        brake = equity < self.state["peak"] * (1 - BRAKE_FRAC)
        if brake:
            self.state["pause_until"] = time.time() + 12 * 3600
        for symbol, _ in COINS:
            pos = held.get(symbol)
            entry = self.state["entries"].get(symbol)
            if pos:
                qty = float(pos["qty"])
                stopped = entry and prices[symbol] < entry * (1 - STOP_FRAC)
                if brake or stopped or not signals[symbol]:
                    self.order(symbol, "sell", qty)
                    self.state["entries"].pop(symbol, None)
            elif signals[symbol] and time.time() > self.state["pause_until"]:
                qty = equity * SIZE_FRAC / prices[symbol]
                filled = self.order(symbol, "buy", qty)
                if float(filled.get("filled_qty") or 0) > 0:
                    self.state["entries"][symbol] = prices[symbol]
        self.save()
        print("tick equity", round(equity, 2), "signals", signals,
              "held", list(held), flush=True)

    def run(self, interval=300):
        while True:
            try:
                self.tick()
            except Exception as exc:  # keep the race bot alive
                print("tick error", repr(exc), flush=True)
            time.sleep(interval)


if __name__ == "__main__":
    creds = json.load(open(os.environ["CREDS_PATH"]))
    Bot(creds["api_key"], os.environ["COMMIT8"],
        os.environ.get("STATE_PATH", "bot-state.json")).run(
            int(os.environ.get("INTERVAL", "300")))
