from dataclasses import dataclass
import json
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


def score_tick(t: Tick) -> dict:
    if t.has_dilution_f1 or t.is_reverse_split:
        return {
            "ticker": t.ticker,
            "rank_1_4": 2,
            "route": "OUT",
            "score": -999,
            "reason": "F-1/RS",
        }
    if not t.has_active_chain or t.option_spread > 0.15:
        return {
            "ticker": t.ticker,
            "rank_1_4": 3,
            "route": "ISOLATE_OPTIONS",
            "score": -100,
            "reason": "SPREAD",
        }

    route = "UP" if t.gap_pct >= 0 else "DOWN"
    rank_1_4 = 4 if (t.rvol >= 2.0 and abs(t.gap_pct) >= 3.0) else (1 if t.rvol >= 1.0 else 2)
    bonus = 5.0 if (t.contract_price is not None and t.contract_price <= 3.0) else 0.0
    score = round((abs(t.gap_pct) * 2.0) + (t.rvol * 10.0) - (t.option_spread * 50.0) + bonus, 2)

    return {
        "ticker": t.ticker,
        "rank_1_4": rank_1_4,
        "route": route,
        "score": score,
        "reason": "OK",
    }


def run_engine(
    input_json: str = "data/open_market_ticks.json",
    out_json: str = "out/rank_live.json",
) -> list[dict]:
    raw = json.loads(Path(input_json).read_text(encoding="utf-8"))
    rows = raw.get("ticks", raw) if isinstance(raw, dict) else raw

    ranked = sorted(
        [score_tick(Tick(**r)) for r in rows],
        key=lambda x: x["score"],
        reverse=True,
    )

    out_path = Path(out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ranked, ensure_ascii=False, indent=2), encoding="utf-8")
    return ranked


if __name__ == "__main__":
    run_engine()
