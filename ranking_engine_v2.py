import csv
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Tick:
    ticker: str
    gap_pct: float = 0.0
    rvol: float = 0.0
    option_spread: float = 0.0
    has_active_chain: bool = True
    has_dilution_f1: bool = False
    is_reverse_split: bool = False
    contract_price: float | None = None
    side: str = ""
    expiry: str = ""
    volume: float = 0.0


def _to_float(val, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _to_bool(val, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("1", "true", "yes", "ok")
    return default


def load_ticks(path: Path) -> list[Tick]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw if isinstance(raw, list) else raw.get("data", [])
    ticks: list[Tick] = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        ticker = str(item.get("ticker") or item.get("symbol") or "").strip().upper()
        if not ticker:
            continue
        price_raw = item.get("contract_price", item.get("price", item.get("ask", item.get("last"))))
        contract_price = _to_float(price_raw) if price_raw is not None else None
        ticks.append(
            Tick(
                ticker=ticker,
                gap_pct=_to_float(item.get("gap_pct"), 0.0),
                rvol=_to_float(item.get("rvol"), 0.0),
                option_spread=_to_float(item.get("option_spread"), 0.0),
                has_active_chain=_to_bool(item.get("has_active_chain"), True),
                has_dilution_f1=_to_bool(item.get("has_dilution_f1"), False),
                is_reverse_split=_to_bool(item.get("is_reverse_split"), False),
                contract_price=contract_price,
                side=str(item.get("side") or item.get("type") or "").upper(),
                expiry=str(item.get("expiry") or item.get("expiration") or ""),
                volume=_to_float(item.get("volume"), 0.0),
            )
        )
    return ticks


def score_tick(t: Tick) -> tuple[int, str, float, str]:
    score = round(abs(t.gap_pct) * 2.0 + t.rvol * 5.0 + min(t.volume / 5000.0, 25.0), 1)
    side = t.side if t.side in ("CALL", "PUT") else ("UP" if t.gap_pct >= 0 else "DOWN")
    reason = "OK"
    if t.has_dilution_f1 or t.is_reverse_split:
        reason = "RISK_FLAG"
    elif not t.has_active_chain:
        reason = "NO_CHAIN"
    rank_1_4 = 4 if score >= 50 else 3 if score >= 35 else 2 if score >= 20 else 1
    return rank_1_4, side, score, reason


def run_engine(input_path: str | Path = "data/open_market_ticks.json") -> list[dict]:
    in_path = Path(input_path)
    out_dir = Path("out")
    out_dir.mkdir(parents=True, exist_ok=True)

    ticks = load_ticks(in_path)
    ranked = []
    for t in ticks:
        rank_1_4, route, score, reason = score_tick(t)
        ranked.append(
            {
                "ticker": t.ticker,
                "rank_1_4": rank_1_4,
                "route": route,
                "score": score,
                "reason": reason,
                "contract_price": t.contract_price,
                "expiry": t.expiry,
            }
        )

    ranked.sort(key=lambda r: r["score"], reverse=True)

    (out_dir / "rank_live.json").write_text(json.dumps(ranked, indent=2), encoding="utf-8")

    csv_path = out_dir / "rank_live.csv"
    fieldnames = ["ticker", "rank_1_4", "route", "score", "reason"]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in ranked:
            writer.writerow({k: row[k] for k in fieldnames})

    return ranked


def main() -> None:
    run_engine("data/open_market_ticks.json")


if __name__ == "__main__":
    main()
