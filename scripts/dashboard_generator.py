#!/usr/bin/env python3

import geopandas as gpd
from pathlib import Path


class DashboardGenerator:
    def __init__(self, parquet_path):
        self.df = gpd.read_parquet(parquet_path)
        self.docs_dir = Path("docs")
        self.assets_dir = self.docs_dir / "assets"
        self.geojson_dir = self.docs_dir / "geojson"

        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.geojson_dir.mkdir(parents=True, exist_ok=True)

    def export_dashboard_json(self):
        cols = [
            "city",
            "state",
            "zipcode",
            "year",
            "fringe_count",
            "bank_count",
            "fringe_per_100k",
            "bank_per_100k",
            "fringe_bank_ratio",
            "total_pop_count",
            "all_median_income",
            "pct_white",
            "pct_black",
            "pct_hispanic",
            "centroid_lat",
            "centroid_lon",
        ]

        available_cols = [c for c in cols if c in self.df.columns]

        self.df[available_cols].to_json(
            self.assets_dir / "dashboard_data.json",
            orient="records",
        )

    def export_geojson(self):
        for city in self.df["city"].dropna().unique():
            city_gdf = self.df[self.df["city"] == city].copy()
            out = self.geojson_dir / f"{city.lower().replace(' ', '_')}.geojson"
            city_gdf.to_file(out, driver="GeoJSON")

    def generate(self):
        self.export_dashboard_json()
        self.export_geojson()
        print("Dashboard assets generated.")


if __name__ == "__main__":
    generator = DashboardGenerator(
        "data_processed/city_zcta_year_panel.parquet"
    )
    generator.generate()