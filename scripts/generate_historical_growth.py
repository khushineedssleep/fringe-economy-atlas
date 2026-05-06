#!/usr/bin/env python3

import pandas as pd
from pathlib import Path

df = pd.read_parquet("fringe_data/fringe_economy_full.parquet")
df.columns = [c.lower() for c in df.columns]

df["year"] = df["year"].astype(int)
df["is_bank"] = df["business_category"].eq("Traditional_Banking")
df["is_fringe"] = ~df["is_bank"]

# Deduplicate establishments within year
df["abi_clean"] = df["abi"].astype(str)
df = df.drop_duplicates(
    subset=["abi_clean", "year", "business_category", "service_type"]
)

growth = (
    df.groupby("year")
    .agg(
        fringe_count=("is_fringe", "sum"),
        bank_count=("is_bank", "sum")
    )
    .reset_index()
    .sort_values("year")
)

out = Path("docs/assets/historical_growth.json")
out.parent.mkdir(parents=True, exist_ok=True)

growth.to_json(out, orient="records")

print(f"Saved {out}")