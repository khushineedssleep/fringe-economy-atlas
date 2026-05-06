#!/usr/bin/env python3
"""
Data Processing Pipeline
Merge Infogroup fringe economy data with ACS demographic data
at the zipcode level for top 10 US cities
"""

import pandas as pd
import numpy as np
from typing import Dict, List
import os

class FringeEconomyProcessor:
    """Process and merge fringe economy with demographic data"""
    
    # Top 10 US cities by population
    TOP_10_CITIES = {
        'New York': {'state': 'NY', 'lat': 40.7128, 'lon': -74.0060},
        'Los Angeles': {'state': 'CA', 'lat': 34.0522, 'lon': -118.2437},
        'Chicago': {'state': 'IL', 'lat': 41.8781, 'lon': -87.6298},
        'Houston': {'state': 'TX', 'lat': 29.7604, 'lon': -95.3698},
        'Phoenix': {'state': 'AZ', 'lat': 33.4484, 'lon': -112.0742},
        'Philadelphia': {'state': 'PA', 'lat': 39.9526, 'lon': -75.1652},
        'San Antonio': {'state': 'TX', 'lat': 29.4241, 'lon': -98.4936},
        'San Diego': {'state': 'CA', 'lat': 32.7157, 'lon': -117.1611},
        'Dallas': {'state': 'TX', 'lat': 32.7767, 'lon': -96.7970},
        'San Jose': {'state': 'CA', 'lat': 37.3382, 'lon': -121.8863},
    }
    
    # Variable name mapping for ACS variables
    VARIABLE_MAPPING = {
        'white_pop_count': 'white_pop_count',
        'black_pop_count': 'black_pop_count',
        'asian_pop_count': 'asian_pop_count',
        'hispanic_pop_count': 'hispanic_pop_count',
        'total_pop_count': 'total_pop_count',
        'all_median_income': 'all_median_income',
        'poverty_all_percent': 'poverty_all_percent',
        'housing_owner_occupied_count': 'housing_owner_occupied_count',
        'housing_unit_count': 'housing_unit_count',
        'gini_index': 'gini_index',
    }
    
    def __init__(self, fringe_parquet_path: str = None, acs_csv_dir: str = None):
        """
        Initialize processor
        
        Args:
            fringe_parquet_path: Path to fringe_economy_full.parquet
            acs_csv_dir: Directory containing ACS CSV files by year
        """
        self.fringe_parquet_path = fringe_parquet_path
        self.acs_csv_dir = acs_csv_dir
        self.fringe_data = None
        self.acs_data = None
        self.merged_data = None
        self.census_vars = None
    
    def load_census_variables_mapping(self, csv_path: str):
        """Load Census API variable mapping from CSV"""
        self.census_vars = pd.read_csv(csv_path)
        print(f"✓ Loaded Census variable mapping ({len(self.census_vars)} variables)")
        return self.census_vars
    
    def load_fringe_data(self, parquet_path: str = None):
        """Load fringe economy data"""
        path = parquet_path or self.fringe_parquet_path
        try:
            self.fringe_data = pd.read_parquet(path)
            print(f"✓ Loaded fringe economy data ({len(self.fringe_data)} records)")
            return self.fringe_data
        except Exception as e:
            print(f"✗ Error loading fringe data: {e}")
            return None
    
    def load_acs_data(self, acs_csv_dir: str = None):
        """Load ACS demographic data from CSV files"""
        directory = acs_csv_dir or self.acs_csv_dir
        
        if not directory or not os.path.exists(directory):
            print("✗ ACS directory not found")
            return None
        
        dfs = []
        for year in range(2011, 2023):
            csv_path = os.path.join(directory, f'acs_{year}.csv')
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                df['year'] = year
                dfs.append(df)
                print(f"  ✓ Loaded ACS {year} ({len(df)} zipcodes)")
        
        if dfs:
            self.acs_data = pd.concat(dfs, ignore_index=True)
            print(f"✓ Total ACS records: {len(self.acs_data)}")
            return self.acs_data
        else:
            print("✗ No ACS files found")
            return None
    
    def filter_to_top_10_cities(self):
        """Filter fringe data to top 10 cities"""
        if self.fringe_data is None:
            print("✗ No fringe data loaded")
            return None
        
        # Create city-state combinations
        cities_states = []
        for city, info in self.TOP_10_CITIES.items():
            cities_states.append(f"{city}, {info['state']}")
        
        # Add variations (e.g., "New York, NY" vs "NY" state column)
        filtered = self.fringe_data[
            (self.fringe_data['city'].isin(self.TOP_10_CITIES.keys()))
        ].copy()
        
        print(f"✓ Filtered to top 10 cities: {len(filtered)} records")
        return filtered
    
    def aggregate_by_zipcode(self, data: pd.DataFrame):
        """Aggregate fringe data to zipcode level"""
        agg_data = data.groupby(['zipcode', 'city', 'state', 'year', 'service_category']).agg({
            'latitude': 'mean',
            'longitude': 'mean',
        }).reset_index()
        
        # Count establishments
        agg_data['establishment_count'] = data.groupby(
            ['zipcode', 'city', 'state', 'year', 'service_category']
        ).size().values
        
        # Pivot service categories
        agg_data = agg_data.pivot_table(
            index=['zipcode', 'city', 'state', 'year', 'latitude', 'longitude'],
            columns='service_category',
            values='establishment_count',
            fill_value=0
        ).reset_index()
        
        agg_data.columns.name = None
        agg_data = agg_data.rename(columns={
            'latitude': 'avg_lat',
            'longitude': 'avg_lon'
        })
        
        print(f"✓ Aggregated to zipcode level: {len(agg_data)} records")
        return agg_data
    
    def calculate_derived_metrics(self, data: pd.DataFrame):
        """Calculate percentages and derived metrics"""
        data['total_establishments'] = data.get('Alternative_Financial', 0) + \
                                       data.get('Traditional_Banking', 0)
        
        data['pct_alternative'] = np.where(
            data['total_establishments'] > 0,
            100 * data['Alternative_Financial'] / data['total_establishments'],
            0
        )
        
        print("✓ Calculated derived metrics")
        return data
    
    def calculate_demographic_percentages(self, data: pd.DataFrame):
        """Calculate demographic percentages"""
        if 'total_pop_count' in data.columns:
            data['pct_white'] = np.where(
                data['total_pop_count'] > 0,
                100 * data.get('white_pop_count', 0) / data['total_pop_count'],
                0
            )
            data['pct_black'] = np.where(
                data['total_pop_count'] > 0,
                100 * data.get('black_pop_count', 0) / data['total_pop_count'],
                0
            )
            data['pct_hispanic'] = np.where(
                data['total_pop_count'] > 0,
                100 * data.get('hispanic_pop_count', 0) / data['total_pop_count'],
                0
            )
            data['pct_asian'] = np.where(
                data['total_pop_count'] > 0,
                100 * data.get('asian_pop_count', 0) / data['total_pop_count'],
                0
            )
        
        print("✓ Calculated demographic percentages")
        return data
    
    def merge_fringe_and_demographics(self, fringe_data: pd.DataFrame, 
                                     acs_data: pd.DataFrame) -> pd.DataFrame:
        """Merge fringe and demographic data"""
        merged = fringe_data.merge(
            acs_data,
            on=['zipcode', 'year'],
            how='left',
            suffixes=('_fringe', '_acs')
        )
        
        print(f"✓ Merged data: {len(merged)} records")
        
        # Calculate metrics on merged data
        merged = self.calculate_demographic_percentages(merged)
        
        return merged
    
    def quality_check(self, data: pd.DataFrame):
        """Perform data quality checks"""
        print("\n📊 Data Quality Report:")
        print(f"  Total records: {len(data)}")
        print(f"  Unique zipcodes: {data['zipcode'].nunique()}")
        print(f"  Unique cities: {data['city'].nunique()}")
        print(f"  Years covered: {data['year'].min()}-{data['year'].max()}")
        print(f"  Missing coordinates: {data[['avg_lat', 'avg_lon']].isna().sum().sum()}")
        print(f"  Missing income data: {data['all_median_income'].isna().sum()}")
        print(f"  Missing demographic data: {data[[c for c in data.columns if 'pct_' in c]].isna().sum().sum()}")
        
        return data
    
    def save_processed_data(self, data: pd.DataFrame, output_path: str):
        """Save processed data"""
        data.to_parquet(output_path, compression='snappy')
        print(f"✓ Saved to {output_path}")
        return output_path
    
    def process_pipeline(self, 
                        fringe_path: str,
                        acs_dir: str,
                        census_var_path: str,
                        output_path: str) -> pd.DataFrame:
        """
        Complete processing pipeline
        
        Args:
            fringe_path: Path to fringe_economy_full.parquet
            acs_dir: Directory with ACS CSVs
            census_var_path: Path to census variables mapping CSV
            output_path: Output path for merged data
            
        Returns:
            Merged and processed DataFrame
        """
        print("🔄 Starting data processing pipeline...\n")
        
        # Load data
        self.load_census_variables_mapping(census_var_path)
        self.load_fringe_data(fringe_path)
        self.load_acs_data(acs_dir)
        
        if self.fringe_data is None or self.acs_data is None:
            print("✗ Missing data sources")
            return None
        
        # Filter to top 10 cities
        fringe_filtered = self.filter_to_top_10_cities()
        
        # Aggregate by zipcode
        fringe_agg = self.aggregate_by_zipcode(fringe_filtered)
        fringe_agg = self.calculate_derived_metrics(fringe_agg)
        
        # Merge with demographics
        merged = self.merge_fringe_and_demographics(fringe_agg, self.acs_data)
        
        # Quality check
        self.quality_check(merged)
        
        # Save
        self.save_processed_data(merged, output_path)
        
        print("\n✅ Pipeline complete!")
        return merged


# Helper function for direct usage
def process_fringe_data(fringe_parquet: str, 
                       acs_csv_dir: str,
                       census_vars_csv: str,
                       output_parquet: str) -> pd.DataFrame:
    """
    Simple function to process fringe economy data
    
    Usage:
        merged_df = process_fringe_data(
            'fringe_economy_processed/fringe_economy_full.parquet',
            'acs_data/',
            'census_variables_changes.csv',
            'output/fringe_demographic_merged.parquet'
        )
    """
    processor = FringeEconomyProcessor()
    return processor.process_pipeline(
        fringe_parquet,
        acs_csv_dir,
        census_vars_csv,
        output_parquet
    )


if __name__ == '__main__':
    # Example usage
    print("Fringe Economy Data Processor")
    print("=" * 60)
    print("\nUsage:")
    print("  python data_processor.py")
    print("\nOr import and use:")
    print("  from data_processor import FringeEconomyProcessor")
    print("  processor = FringeEconomyProcessor()")
    print("  merged = processor.process_pipeline(...)")
