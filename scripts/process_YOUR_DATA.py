#!/usr/bin/env python3
"""
FINAL DATA PROCESSOR - Using Your Exact Repo Structure
Merges fringe_data/ + census_data/zcta/ for bivariate mapping
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys

class FringeEconomyProcessor:
    """Process YOUR data structure"""
    
    def __init__(self, repo_root='.'):
        """Initialize with repo root directory"""
        self.repo_root = Path(repo_root)
        self.fringe_dir = self.repo_root / 'fringe_data'
        self.census_dir = self.repo_root / 'census_data'
        self.output_dir = self.repo_root / 'data_processed'
        self.output_dir.mkdir(exist_ok=True)
        
        print(f"📁 Repository root: {self.repo_root}")
        print(f"📊 Fringe data dir: {self.fringe_dir}")
        print(f"📈 Census data dir: {self.census_dir}")
    
    def load_fringe_data(self):
        """Load your fringe economy parquet"""
        print("\n🔍 Loading fringe economy data...")
        
        path = self.fringe_dir / 'fringe_economy_full.parquet'
        if not path.exists():
            print(f"  ✗ NOT FOUND: {path}")
            return None
        
        self.fringe = pd.read_parquet(path)
        print(f"  ✓ Loaded {len(self.fringe)} records")
        print(f"  Columns: {', '.join(self.fringe.columns[:10])}")
        return self.fringe
    
    def load_census_zcta(self):
        """Load census data from your zcta/ folder"""
        print("\n📊 Loading census data from zcta/ folder...")
        
        zcta_dir = self.census_dir / 'zcta'
        if not zcta_dir.exists():
            print(f"  ✗ NOT FOUND: {zcta_dir}")
            return None
        
        csv_files = sorted(zcta_dir.glob('census_data_*.csv'))
        
        if not csv_files:
            print(f"  ✗ No census_data_*.csv files found in {zcta_dir}")
            return None
        
        dfs = []
        for csv_file in csv_files:
            year = int(csv_file.stem.split('_')[-1])
            try:
                df = pd.read_csv(csv_file)
                df['year'] = year
                dfs.append(df)
                print(f"  ✓ Loaded {year} ({len(df)} zipcodes)")
            except Exception as e:
                print(f"  ✗ Error loading {csv_file.name}: {e}")
        
        if dfs:
            self.census = pd.concat(dfs, ignore_index=True)
            print(f"\n✓ Total census records: {len(self.census)}")
            print(f"  Columns: {', '.join(self.census.columns[:10])}")
            return self.census
        else:
            print("  ✗ No files loaded")
            return None
    
    def inspect_data(self):
        """Inspect data to understand structure"""
        print("\n🔎 INSPECTING DATA STRUCTURE...")
        
        print("\n📍 FRINGE DATA:")
        if self.fringe is not None:
            print(f"  Shape: {self.fringe.shape}")
            print(f"  Columns: {self.fringe.columns.tolist()}")
            print(f"  Sample:")
            print(f"    City: {self.fringe['city'].iloc[0]}")
            print(f"    Zipcode: {self.fringe.get('zipcode', 'NOT FOUND').iloc[0] if 'zipcode' in self.fringe.columns else 'NOT FOUND'}")
            print(f"    Year range: {self.fringe['year'].min()}-{self.fringe['year'].max()}")
            print(f"    Service categories: {self.fringe['service_category'].unique()}")
        
        print("\n📊 CENSUS DATA:")
        if self.census is not None:
            print(f"  Shape: {self.census.shape}")
            print(f"  Columns: {self.census.columns.tolist()}")
            print(f"  Sample first row:")
            for col in self.census.columns[:5]:
                print(f"    {col}: {self.census[col].iloc[0]}")
            print(f"  Year range: {self.census['year'].min()}-{self.census['year'].max()}")
    
    def find_merge_key(self):
        """Find the correct merge key for zipcodes"""
        print("\n🔑 FINDING MERGE KEY...")
        
        # Check what zipcode column names exist
        fringe_zip_cols = [col for col in self.fringe.columns if 'zip' in col.lower()]
        census_zip_cols = [col for col in self.census.columns if 'zip' in col.lower()]
        
        print(f"  Fringe zipcode columns: {fringe_zip_cols}")
        print(f"  Census zipcode columns: {census_zip_cols}")
        
        # Suggest merge strategy
        if 'zipcode' in self.fringe.columns and 'zcta' in self.census.columns:
            print(f"  ✓ Can merge on: fringe['zipcode'] == census['zcta']")
            return 'zipcode', 'zcta'
        elif 'zipcode' in self.fringe.columns and 'zipcode' in self.census.columns:
            print(f"  ✓ Can merge on: fringe['zipcode'] == census['zipcode']")
            return 'zipcode', 'zipcode'
        else:
            print(f"  ⚠️  Unclear merge key. Check column names above.")
            return None, None
    
    def aggregate_fringe_by_zipcode(self, top_10_cities=None):
        """Aggregate fringe data to zipcode level"""
        print("\n📌 Aggregating fringe data by zipcode...")
        
        data = self.fringe.copy()
        
        # Filter to top 10 cities if provided
        if top_10_cities:
            data = data[data['city'].isin(top_10_cities)]
            print(f"  Filtered to {len(data)} records in top 10 cities")
        
        # Aggregate by zipcode, city, year, service type
        agg = data.groupby(['zipcode', 'city', 'year', 'service_category']).agg({
            'latitude': 'mean',
            'longitude': 'mean'
        }).reset_index()
        
        agg['count'] = data.groupby(['zipcode', 'city', 'year', 'service_category']).size().values
        
        # Pivot service categories
        pivot = agg.pivot_table(
            index=['zipcode', 'city', 'year', 'latitude', 'longitude'],
            columns='service_category',
            values='count',
            fill_value=0
        ).reset_index()
        
        pivot.columns.name = None
        pivot = pivot.rename(columns={
            'latitude': 'avg_lat',
            'longitude': 'avg_lon'
        })
        
        # Calculate metrics
        pivot['total_establishments'] = pivot.get('Alternative_Financial', 0) + pivot.get('Traditional_Banking', 0)
        pivot['pct_alternative'] = np.where(
            pivot['total_establishments'] > 0,
            100 * pivot.get('Alternative_Financial', 0) / pivot['total_establishments'],
            0
        )
        
        print(f"  ✓ Aggregated to {len(pivot)} zipcode-year-city combinations")
        return pivot
    
    def merge_fringe_census(self, fringe_agg, fringe_zip_col='zipcode', census_zip_col='zcta'):
        """Merge fringe and census data"""
        print(f"\n🔗 Merging on: fringe['{fringe_zip_col}'] == census['{census_zip_col}']")
        
        merged = fringe_agg.merge(
            self.census,
            left_on=[fringe_zip_col, 'year'],
            right_on=[census_zip_col, 'year'],
            how='left',
            suffixes=('_fringe', '_census')
        )
        
        print(f"  ✓ Merged dataset: {len(merged)} records")
        
        # Calculate demographic percentages
        if 'total_pop_count' in merged.columns:
            merged['pct_white'] = np.where(
                merged['total_pop_count'] > 0,
                100 * merged.get('white_pop_count', 0) / merged['total_pop_count'],
                0
            )
            merged['pct_black'] = np.where(
                merged['total_pop_count'] > 0,
                100 * merged.get('black_pop_count', 0) / merged['total_pop_count'],
                0
            )
            merged['pct_hispanic'] = np.where(
                merged['total_pop_count'] > 0,
                100 * merged.get('hispanic_pop_count', 0) / merged['total_pop_count'],
                0
            )
            merged['pct_asian'] = np.where(
                merged['total_pop_count'] > 0,
                100 * merged.get('asian_pop_count', 0) / merged['total_pop_count'],
                0
            )
            print(f"  ✓ Calculated demographic percentages")
        
        return merged
    
    def quality_check(self, merged):
        """Data quality report"""
        print("\n📊 DATA QUALITY REPORT:")
        print(f"  Total records: {len(merged)}")
        print(f"  Unique zipcodes: {merged['zipcode'].nunique()}")
        print(f"  Unique cities: {merged['city'].nunique()}")
        print(f"  Year range: {int(merged['year'].min())}-{int(merged['year'].max())}")
        print(f"  Records with coordinates: {(~merged[['avg_lat', 'avg_lon']].isna().any(axis=1)).sum()}")
        print(f"  Records with income data: {(~merged.get('all_median_income', pd.Series()).isna()).sum()}")
        print(f"  Records with demographic data: {(~merged.get('pct_white', pd.Series()).isna()).sum()}")
        
        return merged
    
    def save_merged_data(self, merged, filename='fringe_census_merged.parquet'):
        """Save merged dataset"""
        output_path = self.output_dir / filename
        merged.to_parquet(output_path, compression='snappy', index=False)
        print(f"\n✓ Saved to {output_path}")
        return output_path
    
    def process(self, top_10_cities=None):
        """Complete processing pipeline"""
        print("=" * 80)
        print("🚀 FRINGE ECONOMY + CENSUS DATA PROCESSING")
        print("=" * 80)
        
        # Load data
        if self.load_fringe_data() is None or self.load_census_zcta() is None:
            print("\n✗ Failed to load data")
            return None
        
        # Inspect
        self.inspect_data()
        
        # Find merge key
        fringe_key, census_key = self.find_merge_key()
        if fringe_key is None:
            print("\n✗ Could not determine merge key. Check column names above.")
            return None
        
        # Aggregate fringe by zipcode
        fringe_agg = self.aggregate_fringe_by_zipcode(top_10_cities)
        
        # Merge
        merged = self.merge_fringe_census(fringe_agg, fringe_key, census_key)
        
        # QA
        merged = self.quality_check(merged)
        
        # Save
        output_path = self.save_merged_data(merged)
        
        print("\n" + "=" * 80)
        print("✅ PROCESSING COMPLETE!")
        print("=" * 80)
        print(f"\nNext: Generate dashboards with:")
        print(f"  python scripts/dashboard_generator.py {output_path}")
        
        return merged


# TOP 10 CITIES
TOP_10_CITIES = {
    'New York': {'state': 'NY'},
    'Los Angeles': {'state': 'CA'},
    'Chicago': {'state': 'IL'},
    'Houston': {'state': 'TX'},
    'Phoenix': {'state': 'AZ'},
    'Philadelphia': {'state': 'PA'},
    'San Antonio': {'state': 'TX'},
    'San Diego': {'state': 'CA'},
    'Dallas': {'state': 'TX'},
    'San Jose': {'state': 'CA'},
}


if __name__ == '__main__':
    # Usage: python scripts/data_processor.py [repo_root]
    repo_root = sys.argv[1] if len(sys.argv) > 1 else '.'
    
    processor = FringeEconomyProcessor(repo_root)
    merged = processor.process(top_10_cities=list(TOP_10_CITIES.keys()))
