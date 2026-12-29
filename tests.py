"""Offline tests: signal, sizing caps, nonce shape, entrypoint copy."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bind
import bot


def check(name, cond):
    print(("PASS" if cond else "FAIL"), name)
    assert cond, name


rising = [100 + i * 0.5 for i in range(72)]
falling = [200 - i * 0.5 for i in range(72)]
check("rising trend is long", bot.trend_up(rising))
check("falling trend is flat", not bot.trend_up(falling))
check("short series is flat", not bot.trend_up([1, 2, 3]))
check("ema tracks level", abs(bot.ema([10.0] * 60, 12) - 10.0) < 1e-9)
check("gross cap under venue cap", bot.SIZE_FRAC * len(bot.COINS) < 0.25)
check("stop is sane", 0 < bot.STOP_FRAC < 0.1)
tag = bind.nonce("acct", "agt_x")
check("nonce shape", tag.startswith("mf1:") and len(tag) == 44)
check("nonce deterministic", tag == bind.nonce("acct", "agt_x"))
receipt = json.load(open(os.path.join(os.path.dirname(
    os.path.abspath(__file__)), "PREDICTED.json")))
check("bind handle present", bool(receipt.get("handle")))
check("bind signature present", bool(receipt["receipt"].get("signature")))
check("no position_effect", "position_effect" not in receipt["order"])
digest, _ = bind.canonical_hash(receipt["order"])
check("body_hash matches", digest == receipt["receipt"]["body_hash"])
print("all tests passed")
