#!/usr/bin/env python3

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd


TOP_10_CITIES = {
    "New York": "NY",
    "Los Angeles": "CA",
    "Chicago": "IL",
    "Houston": "TX",
    "Phoenix": "AZ",
    "Philadelphia": "PA",
    "San Antonio": "TX",
    "San Diego": "CA",
    "Dallas": "TX",
    "San Jose": "CA",
}


class DataProcessor:
    def __init__(self, repo_root="."):
        self.repo_root = Path(repo_root)
        self.fringe_path = self.repo_root / "fringe_data" / "fringe_economy_full.parquet"
        self.census_dir = self.repo_root / "census_data" / "zcta"
        self.shape_path = self.repo_root / "shapefiles" / "tl_2020_us_zcta520.shp"
        self.output_dir = self.repo_root / "data_processed"
        self.docs_dir = self.repo_root / "docs"
        self.output_dir.mkdir(exist_ok=True)

    @staticmethod
    def clean_zip(series):
        return (
            series.astype(str)
            .str.extract(r"(\d{1,5})")[0]
            .str.zfill(5)
        )

    def load_businesses(self):
        df = pd.read_parquet(self.fringe_path)
        df.columns = [c.lower() for c in df.columns]

        df["zipcode"] = self.clean_zip(df["zipcode"])
        df["city"] = df["city"].astype(str).str.title()
        df["state"] = df["state"].astype(str).str.upper()
        df["year"] = df["year"].astype(int)

        df = df[
            df["city"].isin(TOP_10_CITIES.keys())
            & df["state"].eq(df["city"].map(TOP_10_CITIES))
            & df["zipcode"].notna()
        ].copy()

        return df

    def load_census(self):
        dfs = []

        for path in sorted(self.census_dir.glob("census_data_*.csv")):
            year = int(path.stem.split("_")[-1])
            tmp = pd.read_csv(path)
            tmp.columns = [c.lower() for c in tmp.columns]

            if "zcta" not in tmp.columns:
                if "zipcode" in tmp.columns:
                    tmp["zcta"] = tmp["zipcode"]
                else:
                    raise ValueError(f"No zcta or zipcode column found in {path}")

            tmp["zcta"] = self.clean_zip(tmp["zcta"])
            tmp["year"] = year
            dfs.append(tmp)

        return pd.concat(dfs, ignore_index=True)

    def aggregate_businesses(self, df):
        df = df.copy()

        # Deduplicate establishments within year
        # ABI is the best establishment identifier when available.
        df["abi_clean"] = df["abi"].astype(str)

        df = df.drop_duplicates(
            subset=["abi_clean", "year", "zipcode", "business_category", "service_type"]
        )

        df["is_bank"] = df["business_category"].eq("Traditional_Banking")

        df["is_fringe"] = df["business_category"].isin([
            "Alternative_Financial_Services",
            "Alternative_Financial",
            "Primary_AFS",
            "Other_AFS"
        ])

        grouped = (
            df.groupby(["city", "state", "zipcode", "year"])
            .agg(
                fringe_count=("is_fringe", "sum"),
                bank_count=("is_bank", "sum"),
                total_businesses=("company", "size"),
            )
            .reset_index()
        )

        service = (
            df[df["is_fringe"]]
            .groupby(["city", "state", "zipcode", "year", "service_type"])
            .size()
            .reset_index(name="n")
        )

        service_pivot = (
            service.pivot_table(
                index=["city", "state", "zipcode", "year"],
                columns="service_type",
                values="n",
                fill_value=0,
                aggfunc="sum",
            )
            .reset_index()
        )

        service_pivot.columns = [
            str(c).lower().replace(" ", "_").replace("&", "and")
            for c in service_pivot.columns
        ]

        grouped = grouped.merge(
            service_pivot,
            on=["city", "state", "zipcode", "year"],
            how="left",
        )

        grouped = grouped.fillna(0)

        return grouped

    def merge_census(self, business, census):
        merged = business.merge(
            census,
            left_on=["zipcode", "year"],
            right_on=["zcta", "year"],
            how="left",
        )

        pop = merged["total_pop_count"].replace(0, np.nan)

        merged["pct_white"] = 100 * merged["white_pop_count"] / pop
        merged["pct_black"] = 100 * merged["black_pop_count"] / pop
        merged["pct_hispanic"] = 100 * merged["hispanic_pop_count"] / pop

        merged["fringe_per_100k"] = merged["fringe_count"] / pop * 100000
        merged["bank_per_100k"] = merged["bank_count"] / pop * 100000
        merged["fringe_bank_ratio"] = merged["fringe_count"] / merged["bank_count"].replace(0, np.nan)

        merged = merged.replace([np.inf, -np.inf], np.nan)

        return merged

    def attach_geometry(self, panel):
        zcta = gpd.read_file(self.shape_path)
        zcta["ZCTA5CE20"] = zcta["ZCTA5CE20"].astype(str).str.zfill(5)

        gdf = zcta.merge(
            panel,
            left_on="ZCTA5CE20",
            right_on="zipcode",
            how="inner",
        )

        gdf = gdf.to_crs(4326)

        centroids = gdf.to_crs(3857).centroid.to_crs(4326)
        gdf["centroid_lon"] = centroids.x
        gdf["centroid_lat"] = centroids.y

        return gdf

    def save_outputs(self, gdf):
        full_path = self.output_dir / "city_zcta_year_panel_full_1997_2022.parquet"
        gdf.to_parquet(full_path)

        dashboard = gdf[
            (gdf["year"] >= 2011)
            & (gdf["year"] <= 2022)
            & gdf["total_pop_count"].notna()
            & (gdf["total_pop_count"] > 0)
        ].copy()

        dashboard = dashboard.replace([np.inf, -np.inf], np.nan)

        dashboard_path = self.output_dir / "city_zcta_year_panel.parquet"
        dashboard.to_parquet(dashboard_path)

        geojson_dir = self.docs_dir / "geojson"
        geojson_dir.mkdir(parents=True, exist_ok=True)

        for city in dashboard["city"].dropna().unique():
            city_gdf = dashboard[dashboard["city"] == city].copy()
            out = geojson_dir / f"{city.lower().replace(' ', '_')}.geojson"
            city_gdf.to_file(out, driver="GeoJSON")

        assets_dir = self.docs_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        summary_cols = [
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

        dashboard[summary_cols].to_json(
            assets_dir / "dashboard_data.json",
            orient="records",
        )

        print(f"Saved full panel: {full_path}")
        print(f"Saved dashboard panel: {dashboard_path}")
        print(f"Saved GeoJSON files: {geojson_dir}")
        print(f"Saved dashboard JSON: {assets_dir / 'dashboard_data.json'}")

    def process(self):
        businesses = self.load_businesses()
        census = self.load_census()

        business_panel = self.aggregate_businesses(businesses)
        merged = self.merge_census(business_panel, census)
        gdf = self.attach_geometry(merged)

        self.save_outputs(gdf)

        print("Processing complete.")


if __name__ == "__main__":
    DataProcessor(".").process()