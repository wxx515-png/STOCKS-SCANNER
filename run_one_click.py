import csv
import json
from pathlib import Path
from ranking_engine_v2 import run_engine


def load_input_ticks(input_path: Path) -> list[dict]:
    if not input_path.exists():
        raise FileNotFoundError(
            f"Missing input file: {input_path}. Populate real market ticks before running."
        )

    raw_text = input_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        raise ValueError(f"Input file is empty: {input_path}")

    data = json.loads(raw_text)
    if not isinstance(data, list) or not data:
        raise ValueError(f"Input file must contain a non-empty JSON list: {input_path}")

    return data


def main() -> None:
    input_path = Path("data/open_market_ticks.json")
    load_input_ticks(input_path)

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
