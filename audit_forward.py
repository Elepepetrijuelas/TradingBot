"""Reproduce la estrategia fija sobre las velas guardadas sin escribir el estado."""
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import backtest_engine as engine
import forward_validation_adx30 as feed
import paper_trader as paper


def main():
    candles = feed.verify_contiguous(engine.load_candles(paper.DATA_FILE),
                                    list(feed.read_forward_candles().values()))
    starts = engine._build_segment_starts(candles)
    adx = engine.calculate_adx(candles, 14)
    closes = [c["close"] for c in candles]
    state = paper.new_state()
    counts = {"candles": 0, "up": 0, "down": 0, "eligible": 0, "adx_rejected": 0,
              "opens": 0, "stops": 0, "risk_rejected": 0}
    signals = []
    for i, candle in enumerate(candles):
        if candle["time"] < paper.PAPER_START:
            continue
        up, down, value = paper.signal_at(closes, i, starts, adx)
        pending = state["pending_entry"]
        events = paper.process_candle(state, candles, closes, i, starts, adx)
        counts["candles"] += 1
        counts["up"] += int(up)
        counts["down"] += int(down)
        counts["eligible"] += int(up and value is not None and value >= paper.ADX_THRESHOLD)
        counts["adx_rejected"] += int(up and (value is None or value < paper.ADX_THRESHOLD))
        opens = sum(e.startswith("entrada simulada") for e in events)
        counts["opens"] += opens
        counts["stops"] += sum(e.startswith("stop") for e in events)
        counts["risk_rejected"] += int(pending and not opens and not state["in_position"])
        if up or down:
            signals.append({"time": candle["time"].isoformat(), "up": up, "down": down,
                            "adx": str(value), "events": events})
    saved = paper.load_state()
    same = all(state[k] == saved[k] for k in (
        "capital", "position_size", "entry_price", "stop_price", "in_position",
        "pending_entry", "pending_exit", "last_processed_time", "trades"))
    trades = state["trades"]
    report = {"scope": "Reproducción de estrategia fija sobre velas guardadas, sin modificar estado.",
              "last_candle": candles[-1]["time"].isoformat(), **counts,
              "closed": len(trades), "capital": str(state["capital"]),
              "return_pct": str((state["capital"] / paper.CFG.initial_capital - 1) * 100),
              "max_drawdown_pct": str(state["max_drawdown"] * 100),
              "wins": sum(Decimal(t["net"]) > 0 for t in trades),
              "losses": sum(Decimal(t["net"]) < 0 for t in trades),
              "matches_saved_state": same, "signals": signals}
    out = Path(__file__).parent / "reports/forward_replay.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "signals"}, indent=2))


if __name__ == "__main__":
    main()
