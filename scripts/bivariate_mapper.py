#!/usr/bin/env python3
"""
Bivariate Choropleth Mapping Engine
Generates interactive bivariate maps showing relationships between
fringe economy services and demographic variables
"""

import pandas as pd
import numpy as np
import folium
from folium import plugins
import json
from typing import Dict, Tuple, List
import warnings
warnings.filterwarnings('ignore')

class BivariateMapper:
    """Generate beautiful bivariate choropleth maps"""
    
    # Bivariate color palettes (3x3 matrix)
    PALETTES = {
        'alt_income': {
            'Low_Low': '#e8e8e8',      # Low alt%, low income
            'Low_Mid': '#b3cde3',
            'Low_High': '#8c96c6',
            'Mid_Low': '#fbb4ae',
            'Mid_Mid': '#fc9272',
            'Mid_High': '#de2d26',
            'High_Low': '#fed98e',
            'High_Mid': '#fe9929',
            'High_High': '#cc4c02'     # High alt%, high income
        },
        'alt_white': {
            'Low_Low': '#e8e8e8',      # Low alt%, low white%
            'Low_Mid': '#b3cde3',
            'Low_High': '#8c96c6',
            'Mid_Low': '#fbb4ae',
            'Mid_Mid': '#fc9272',
            'Mid_High': '#de2d26',
            'High_Low': '#fed98e',
            'High_Mid': '#fe9929',
            'High_High': '#cc4c02'     # High alt%, high white%
        },
        'alt_poverty': {
            'Low_Low': '#e8e8e8',      # Low alt%, low poverty
            'Low_Mid': '#b3cde3',
            'Low_High': '#8c96c6',
            'Mid_Low': '#fbb4ae',
            'Mid_Mid': '#fc9272',
            'Mid_High': '#de2d26',
            'High_Low': '#fed98e',
            'High_Mid': '#fe9929',
            'High_High': '#cc4c02'     # High alt%, high poverty
        }
    }
    
    def __init__(self, data: pd.DataFrame):
        """
        Initialize mapper with merged fringe + demographic data
        
        Args:
            data: DataFrame with fringe economy and demographic variables
        """
        self.data = data.copy()
        self._prepare_data()
    
    def _prepare_data(self):
        """Prepare data for mapping"""
        # Calculate percentages if not already done
        if 'pct_alternative' not in self.data.columns:
            self.data['pct_alternative'] = 100 * self.data['Alternative_Financial'] / \
                (self.data['Alternative_Financial'] + self.data['Traditional_Banking'])
        
        if 'pct_white' not in self.data.columns and 'white_pop_count' in self.data.columns:
            self.data['pct_white'] = 100 * self.data['white_pop_count'] / self.data['total_pop_count']
        
        if 'pct_poverty' not in self.data.columns and 'poverty_all_percent' in self.data.columns:
            self.data['pct_poverty'] = self.data['poverty_all_percent']
    
    def categorize_bivariate(self, var1: pd.Series, var2: pd.Series, 
                            var1_name: str = 'Var1', var2_name: str = 'Var2') -> pd.Series:
        """
        Categorize two variables into 3x3 matrix (Low/Mid/High × Low/Mid/High)
        
        Args:
            var1: First variable (e.g., % alternative services)
            var2: Second variable (e.g., median income)
            var1_name: Label for var1
            var2_name: Label for var2
            
        Returns:
            Series with bivariate categories (e.g., 'Low_High', 'Mid_Mid', etc.)
        """
        # Clean data
        v1 = pd.Series(var1).fillna(pd.Series(var1).median())
        v2 = pd.Series(var2).fillna(pd.Series(var2).median())
        
        # Create tertiles
        v1_cat = pd.qcut(v1, q=3, labels=['Low', 'Mid', 'High'], duplicates='drop')
        v2_cat = pd.qcut(v2, q=3, labels=['Low', 'Mid', 'High'], duplicates='drop')
        
        return v1_cat.astype(str) + '_' + v2_cat.astype(str)
    
    def create_bivariate_map(self, city: str, year: int, 
                            var1: str = 'pct_alternative',
                            var2: str = 'all_median_income',
                            palette_name: str = 'alt_income',
                            zoom_start: int = 11) -> folium.Map:
        """
        Create interactive bivariate choropleth map for a city
        
        Args:
            city: City name
            year: Year to visualize
            var1: First variable
            var2: Second variable
            palette_name: Color palette name
            zoom_start: Initial zoom level
            
        Returns:
            Folium map object
        """
        # Filter data
        map_data = self.data[
            (self.data['city'] == city) & 
            (self.data['year'] == year)
        ].copy()
        
        if map_data.empty:
            print(f"No data for {city} in {year}")
            return None
        
        # Remove missing coordinates
        map_data = map_data.dropna(subset=['avg_lat', 'avg_lon'])
        
        # Create bivariate categories
        bivar_cat = self.categorize_bivariate(map_data[var1], map_data[var2])
        map_data['bivar_color'] = bivar_cat.map(self.PALETTES[palette_name])
        
        # Get palette
        palette = self.PALETTES[palette_name]
        
        # Create base map
        center_lat = map_data['avg_lat'].mean()
        center_lon = map_data['avg_lon'].mean()
        
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom_start,
            tiles='OpenStreetMap'
        )
        
        # Add circles for each zipcode
        for idx, row in map_data.iterrows():
            radius = np.sqrt(row.get('total_establishments', 10)) / 2
            radius = max(radius, 5)  # Minimum radius
            
            # Create popup HTML
            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px; width: 250px;">
                <h4 style="margin: 0 0 10px 0;">{row['zipcode']}, {row['city']}</h4>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td><b>Alternative Services:</b></td>
                        <td>{row.get('Alternative_Financial', 0):.0f}</td>
                    </tr>
                    <tr>
                        <td><b>Traditional Banks:</b></td>
                        <td>{row.get('Traditional_Banking', 0):.0f}</td>
                    </tr>
                    <tr>
                        <td><b>% Alternative:</b></td>
                        <td>{row.get('pct_alternative', 0):.1f}%</td>
                    </tr>
                    <tr style="background: #f0f0f0;">
                        <td><b>Median Income:</b></td>
                        <td>${row.get('all_median_income', 0):,.0f}</td>
                    </tr>
                    <tr style="background: #f0f0f0;">
                        <td><b>% White:</b></td>
                        <td>{row.get('pct_white', 0):.1f}%</td>
                    </tr>
                    <tr style="background: #f0f0f0;">
                        <td><b>% Poverty:</b></td>
                        <td>{row.get('pct_poverty', 0):.1f}%</td>
                    </tr>
                </table>
            </div>
            """
            
            folium.CircleMarker(
                location=[row['avg_lat'], row['avg_lon']],
                radius=radius,
                popup=folium.Popup(popup_html, max_width=300),
                color=row.get('bivar_color', '#cccccc'),
                fill=True,
                fillOpacity=0.8,
                weight=2,
                fillColor=row.get('bivar_color', '#cccccc'),
                tooltip=f"Zipcode {row['zipcode']}: {row.get('pct_alternative', 0):.1f}% alt"
            ).add_to(m)
        
        # Add legend
        legend_html = self._create_legend_html(var1, var2, palette_name)
        m.get_root().html.add_child(folium.Element(legend_html))
        
        # Add title
        title_html = f"""
        <div style="position: fixed; 
                    top: 10px; left: 50px; width: 350px; height: auto;
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:14px; padding: 10px;
                    border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
            <b>{city}, {year}</b><br>
            Bivariate Map: {var1.replace('pct_', '').replace('all_median_', '')} vs {var2.replace('pct_', '').replace('all_median_', '')}
        </div>
        """
        m.get_root().html.add_child(folium.Element(title_html))
        
        return m
    
    def _create_legend_html(self, var1: str, var2: str, palette_name: str) -> str:
        """Create HTML legend for bivariate map"""
        var1_label = var1.replace('pct_', '').replace('all_median_', '').title()
        var2_label = var2.replace('pct_', '').replace('all_median_', '').title()
        
        palette = self.PALETTES[palette_name]
        
        legend_html = f"""
        <div style="position: fixed; 
                    bottom: 50px; right: 10px; width: 280px; height: auto;
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:12px; padding: 10px;
                    border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
            <p style="margin: 0 0 10px 0;"><b>Bivariate Legend</b></p>
            <p style="margin: 0; font-size: 11px; color: #666;">
                <b>{var1_label}</b> (rows)<br>
                <b>{var2_label}</b> (columns)
            </p>
            <table style="width: 100%; border-collapse: collapse; margin-top: 5px;">
                <tr>
                    <td style="width: 25%; text-align: center; font-size: 11px;">Low</td>
                    <td style="width: 25%; text-align: center; font-size: 11px;">Mid</td>
                    <td style="width: 25%; text-align: center; font-size: 11px;">High</td>
                    <td style="width: 25%; text-align: center; font-size: 11px; color: #999;">→ {var2_label}</td>
                </tr>
        """
        
        categories = [
            ('Low', 'Low'), ('Low', 'Mid'), ('Low', 'High'),
            ('Mid', 'Low'), ('Mid', 'Mid'), ('Mid', 'High'),
            ('High', 'Low'), ('High', 'Mid'), ('High', 'High')
        ]
        
        for i, (cat1, cat2) in enumerate(categories):
            if i % 3 == 0 and i > 0:
                legend_html += '<tr>'
            
            color_key = f'{cat1}_{cat2}'
            color = palette.get(color_key, '#cccccc')
            
            legend_html += f"""
                <td style="background: {color}; border: 1px solid #ccc; height: 25px;"></td>
            """
            
            if (i + 1) % 3 == 0:
                if i < 8:
                    legend_html += f'<td style="font-size: 10px; color: #999;">{cat1}</td></tr>'
        
        legend_html += f"""
            <tr>
                <td colspan="3"></td>
                <td style="font-size: 10px; color: #999;">↑ {var1_label}</td>
            </tr>
            </table>
            <p style="margin: 5px 0 0 0; font-size: 10px; color: #999;">
                Darker colors = Higher values on both dimensions
            </p>
        </div>
        """
        
        return legend_html


class MapGenerator:
    """Generate multiple maps for all cities and years"""
    
    def __init__(self, data: pd.DataFrame):
        self.data = data
        self.mapper = BivariateMapper(data)
        self.cities = data['city'].unique()
        self.years = sorted(data['year'].unique())
    
    def generate_all_maps(self, output_dir: str = 'docs'):
        """Generate maps for all cities and analysis types"""
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        print("🗺️  Generating bivariate maps...")
        
        # Map 1: Alt Services vs. Median Income
        for city in self.cities:
            year = max(self.years)  # Latest year
            m = self.mapper.create_bivariate_map(
                city=city,
                year=year,
                var1='pct_alternative',
                var2='all_median_income',
                palette_name='alt_income'
            )
            if m:
                filename = f'{output_dir}/map_alt_income_{city.replace(" ", "_").lower()}.html'
                m.save(filename)
                print(f"  ✓ {filename}")
        
        # Map 2: Alt Services vs. White Population %
        for city in self.cities:
            year = max(self.years)
            m = self.mapper.create_bivariate_map(
                city=city,
                year=year,
                var1='pct_alternative',
                var2='pct_white',
                palette_name='alt_white'
            )
            if m:
                filename = f'{output_dir}/map_alt_white_{city.replace(" ", "_").lower()}.html'
                m.save(filename)
                print(f"  ✓ {filename}")
        
        # Map 3: Alt Services vs. Poverty %
        for city in self.cities:
            year = max(self.years)
            m = self.mapper.create_bivariate_map(
                city=city,
                year=year,
                var1='pct_alternative',
                var2='pct_poverty',
                palette_name='alt_poverty'
            )
            if m:
                filename = f'{output_dir}/map_alt_poverty_{city.replace(" ", "_").lower()}.html'
                m.save(filename)
                print(f"  ✓ {filename}")
        
        print(f"\n✅ Generated {len(self.cities) * 3} bivariate maps!")


if __name__ == '__main__':
    # Example usage
    print("Bivariate Choropleth Mapping Engine")
    print("=" * 50)
    print("\nUsage:")
    print("  mapper = BivariateMapper(merged_dataframe)")
    print("  m = mapper.create_bivariate_map('New York', 2022)")
    print("  m.save('output.html')")
    print("\nOr generate all maps:")
    print("  gen = MapGenerator(merged_dataframe)")
    print("  gen.generate_all_maps()")
