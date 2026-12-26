import csv
import json
from pathlib import Path
from ranking_engine_v2 import run_engine


def ensure_input_ticks(input_path: Path) -> None:
    if input_path.exists() and input_path.read_text(encoding="utf-8").strip():
        return
    input_path.parent.mkdir(parents=True, exist_ok=True)
    default_ticks = [
        {
            "ticker": "SAMPLE",
            "gap_pct": 0.0,
            "rvol": 1.0,
            "option_spread": 0.05,
            "has_active_chain": True,
            "has_dilution_f1": False,
            "is_reverse_split": False,
            "contract_price": 1.5,
        }
    ]
    input_path.write_text(json.dumps(default_ticks, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    input_path = Path("data/open_market_ticks.json")
    ensure_input_ticks(input_path)

    ranked = run_engine(str(input_path), "out/rank_live.json")

    out_csv = Path("out/rank_live.csv")
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cols = ["ticker", "rank_1_4", "route", "score", "reason"]

    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for row in ranked:
            writer.writerow({k: row.get(k) for k in cols})


if __name__ == "__main__":
    main()
