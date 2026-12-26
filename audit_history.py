"""Comparación descriptiva en el contexto anterior a la validación prospectiva."""
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import backtest_engine as engine
from config import CFG
from paper_trader import signal_at


def main():
    candles = engine.load_candles(Path(__file__).parent / "data/BTCUSDT_1h_3y.csv")
    starts = engine._build_segment_starts(candles)
    adx = engine.calculate_adx(candles, 14)
    closes = [c["close"] for c in candles]
    signals = []
    for i in range(1, len(candles)):
        up, down, value = signal_at(closes, i, starts, adx)
        if up or down:
            signals.append({"time": candles[i]["time"].isoformat(), "up": up,
                            "down": down, "adx": str(value) if value is not None else None})
    results = []
    for threshold in (None, 20, 25, 30, 35):
        capital, trades, drawdown = engine.run_backtest(
            candles, start_index=engine.SLOW_PERIOD, adx_period=14 if threshold else None,
            adx_threshold=Decimal(threshold or 0))
        wins = sum(t["net"] > 0 for t in trades)
        losses = sum(t["net"] < 0 for t in trades)
        profits = sum((t["net"] for t in trades if t["net"] > 0), Decimal(0))
        losses_sum = -sum((t["net"] for t in trades if t["net"] < 0), Decimal(0))
        durations = [(t["time"] - t["entry_time"]).total_seconds() / 3600 for t in trades
                     if t["entry_time"] is not None]
        results.append({
            "adx_min": threshold, "up_eligible": sum(
                s["up"] and s["adx"] is not None and (threshold is None or Decimal(s["adx"]) >= threshold)
                for s in signals),
            "closed": len(trades), "wins": wins, "losses": losses,
            "win_rate_pct": 100 * wins / len(trades) if trades else None,
            "loss_rate_pct": 100 * losses / len(trades) if trades else None,
            "net": str(capital - CFG.initial_capital), "capital": str(capital),
            "gross_profit_net_trades": str(profits), "gross_loss_net_trades": str(losses_sum),
            "costs": str(sum((t["costs"] for t in trades), Decimal(0))),
            "profit_factor": str(profits / losses_sum) if losses_sum else None,
            "max_drawdown_pct": str(drawdown * 100),
            "mean_hours": sum(durations) / len(durations) if durations else None,
        })
    report = {
        "scope": "Contexto histórico anterior al período prospectivo; no selecciona parámetros.",
        "first": candles[0]["time"].isoformat(), "last": candles[-1]["time"].isoformat(),
        "candles": len(candles),
        "hourly_gaps": sum(b["time"] - a["time"] != timedelta(hours=1) for a,b in zip(candles,candles[1:])),
        "up": sum(s["up"] for s in signals), "down": sum(s["down"] for s in signals),
        "up_adx30": sum(s["up"] and s["adx"] is not None and Decimal(s["adx"]) >= 30 for s in signals),
        "signals": signals, "scenarios": results,
        "notes": "Mismas reglas del motor para todos. Incluye cierre final del backtest. "
                 "El orden intravela se aproxima con OHLC; no representa ejecuciones reales.",
    }
    output = Path(__file__).parent / "reports/historical_comparison.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "signals"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
