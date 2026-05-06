#!/usr/bin/env python3
"""
Main Dashboard Generator
Creates all interactive visualizations for GitHub Pages deployment
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import json
import os
from pathlib import Path

class DashboardGenerator:
    """Generate all dashboard visualizations"""
    
    def __init__(self, merged_data_path: str):
        """Initialize with merged fringe + demographic data"""
        self.df = pd.read_parquet(merged_data_path)
        self.output_dir = Path('docs')
        self.output_dir.mkdir(exist_ok=True)
        print(f"✓ Loaded merged data: {len(self.df)} records")
    
    # ========== DASHBOARD 1: OVERVIEW ==========
    
    def create_overview_dashboard(self):
        """Create comprehensive overview dashboard"""
        print("\n📊 Creating overview dashboard...")
        
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                "Total Establishments by City (2022)",
                "Service Type Distribution",
                "Growth Trend (All Years)",
                "% Alternative Services by City",
                "Median Income Distribution",
                "Poverty Rate Distribution"
            ),
            specs=[
                [{"type": "bar"}, {"type": "bar"}],
                [{"type": "scatter"}, {"type": "bar"}],
                [{"type": "box"}, {"type": "box"}]
            ]
        )
        
        # Latest year data
        latest_data = self.df[self.df['year'] == self.df['year'].max()].drop_duplicates(subset=['zipcode'])
        
        # City totals
        city_totals = latest_data.groupby('city').agg({
            'Alternative_Financial': 'sum',
            'Traditional_Banking': 'sum'
        }).sort_values('Alternative_Financial', ascending=False)
        
        fig.add_trace(
            go.Bar(x=city_totals.index, y=city_totals['Alternative_Financial'],
                   name='Alternative Services', marker_color='#A23B72'),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Bar(x=city_totals.index, y=city_totals['Traditional_Banking'],
                   name='Traditional Banking', marker_color='#2E86AB'),
            row=1, col=2
        )
        
        # Service breakdown pie (2022)
        service_totals = latest_data[['Alternative_Financial', 'Traditional_Banking']].sum()
        fig.add_trace(
            go.Pie(labels=['Alternative', 'Traditional'],
                   values=[service_totals['Alternative_Financial'], 
                          service_totals['Traditional_Banking']],
                   marker_colors=['#A23B72', '#2E86AB']),
            row=1, col=2
        )
        
        # Growth over time
        yearly = self.df.drop_duplicates(subset=['year', 'zipcode']).groupby('year').agg({
            'Alternative_Financial': 'sum',
            'Traditional_Banking': 'sum'
        }).reset_index()
        
        fig.add_trace(
            go.Scatter(x=yearly['year'], y=yearly['Alternative_Financial'],
                      name='Alternative', mode='lines+markers',
                      line=dict(color='#A23B72', width=3)),
            row=2, col=1
        )
        fig.add_trace(
            go.Scatter(x=yearly['year'], y=yearly['Traditional_Banking'],
                      name='Traditional', mode='lines+markers',
                      line=dict(color='#2E86AB', width=3)),
            row=2, col=1
        )
        
        # % Alternative by city
        city_pct = latest_data.groupby('city').apply(
            lambda x: 100 * x['Alternative_Financial'].sum() / 
                     (x['Alternative_Financial'].sum() + x['Traditional_Banking'].sum())
        ).sort_values(ascending=False)
        
        fig.add_trace(
            go.Bar(x=city_pct.index, y=city_pct.values,
                   name='% Alternative', marker_color='#F18F01'),
            row=2, col=2
        )
        
        # Income distribution
        fig.add_trace(
            go.Box(y=latest_data['all_median_income'], name='Income',
                   marker_color='#F18F01'),
            row=3, col=1
        )
        
        # Poverty distribution
        fig.add_trace(
            go.Box(y=latest_data['pct_poverty'], name='Poverty %',
                   marker_color='#E74C3C'),
            row=3, col=2
        )
        
        fig.update_layout(
            height=1000,
            title_text="Fringe Economy Dashboard: Overview",
            showlegend=True,
            hovermode='closest'
        )
        
        fig.write_html(self.output_dir / '01_overview.html')
        print("  ✓ Saved 01_overview.html")
    
    # ========== DASHBOARD 2: CORRELATIONS ==========
    
    def create_correlation_dashboard(self):
        """Create correlation analysis"""
        print("\n📊 Creating correlation dashboard...")
        
        # Calculate correlations
        corr_cols = ['pct_alternative', 'all_median_income', 'pct_white', 
                     'pct_black', 'pct_poverty', 'gini_index']
        
        # Remove rows with too many NaNs
        corr_data = self.df[corr_cols].dropna(how='any')
        corr_matrix = corr_data.corr()
        
        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=['% Alternative', 'Median Income', '% White', 
               '% Black', '% Poverty', 'Gini Index'],
            y=['% Alternative', 'Median Income', '% White',
               '% Black', '% Poverty', 'Gini Index'],
            colorscale='RdBu',
            zmid=0,
            text=np.round(corr_matrix.values, 2),
            texttemplate='%{text:.2f}',
            textfont={"size": 11},
            colorbar=dict(title="Correlation")
        ))
        
        fig.update_layout(
            title="Correlation Matrix: Fringe Services & Demographic Variables",
            height=600,
            width=700,
            xaxis_title="",
            yaxis_title=""
        )
        
        fig.write_html(self.output_dir / '02_correlations.html')
        print("  ✓ Saved 02_correlations.html")
    
    # ========== DASHBOARD 3: BIVARIATE SCATTERPLOTS ==========
    
    def create_bivariate_scatter_dashboard(self):
        """Create bivariate scatter analysis"""
        print("\n📊 Creating bivariate scatter dashboard...")
        
        latest_data = self.df[self.df['year'] == self.df['year'].max()].drop_duplicates(subset=['zipcode'])
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "Fringe Services % vs. Median Income",
                "Fringe Services % vs. % White Population",
                "Fringe Services % vs. % Poverty",
                "Median Income vs. % White Population"
            ),
            specs=[[{"type": "scatter"}, {"type": "scatter"}],
                   [{"type": "scatter"}, {"type": "scatter"}]]
        )
        
        clean_data = latest_data.dropna(subset=['pct_alternative', 'all_median_income', 
                                                  'pct_white', 'pct_poverty'])
        
        # Plot 1: Alt vs Income
        fig.add_trace(
            go.Scatter(x=clean_data['all_median_income'], y=clean_data['pct_alternative'],
                      mode='markers',
                      marker=dict(size=8, color=clean_data['all_median_income'],
                                 colorscale='Viridis', showscale=False),
                      text=clean_data['zipcode'],
                      hovertemplate='<b>%{text}</b><br>Income: $%{x:,.0f}<br>% Alt: %{y:.1f}%<extra></extra>',
                      name=''),
            row=1, col=1
        )
        
        # Plot 2: Alt vs White %
        fig.add_trace(
            go.Scatter(x=clean_data['pct_white'], y=clean_data['pct_alternative'],
                      mode='markers',
                      marker=dict(size=8, color=clean_data['pct_white'],
                                 colorscale='Plasma', showscale=False),
                      text=clean_data['zipcode'],
                      hovertemplate='<b>%{text}</b><br>% White: %{x:.1f}%<br>% Alt: %{y:.1f}%<extra></extra>',
                      name=''),
            row=1, col=2
        )
        
        # Plot 3: Alt vs Poverty
        fig.add_trace(
            go.Scatter(x=clean_data['pct_poverty'], y=clean_data['pct_alternative'],
                      mode='markers',
                      marker=dict(size=8, color=clean_data['pct_poverty'],
                                 colorscale='Reds', showscale=False),
                      text=clean_data['zipcode'],
                      hovertemplate='<b>%{text}</b><br>% Poverty: %{x:.1f}%<br>% Alt: %{y:.1f}%<extra></extra>',
                      name=''),
            row=2, col=1
        )
        
        # Plot 4: Income vs White %
        fig.add_trace(
            go.Scatter(x=clean_data['pct_white'], y=clean_data['all_median_income'],
                      mode='markers',
                      marker=dict(size=8, color=clean_data['all_median_income'],
                                 colorscale='Viridis', showscale=False),
                      text=clean_data['zipcode'],
                      hovertemplate='<b>%{text}</b><br>% White: %{x:.1f}%<br>Income: $%{y:,.0f}<extra></extra>',
                      name=''),
            row=2, col=2
        )
        
        fig.update_xaxes(title_text="Median Income ($)", row=1, col=1)
        fig.update_yaxes(title_text="% Alternative Services", row=1, col=1)
        
        fig.update_xaxes(title_text="% White Population", row=1, col=2)
        fig.update_yaxes(title_text="% Alternative Services", row=1, col=2)
        
        fig.update_xaxes(title_text="% Poverty", row=2, col=1)
        fig.update_yaxes(title_text="% Alternative Services", row=2, col=1)
        
        fig.update_xaxes(title_text="% White Population", row=2, col=2)
        fig.update_yaxes(title_text="Median Income ($)", row=2, col=2)
        
        fig.update_layout(
            height=800,
            title_text="Bivariate Relationship Analysis",
            showlegend=False,
            hovermode='closest'
        )
        
        fig.write_html(self.output_dir / '03_bivariate_scatter.html')
        print("  ✓ Saved 03_bivariate_scatter.html")
    
    # ========== DASHBOARD 4: CITY-BY-CITY COMPARISON ==========
    
    def create_city_comparison_dashboard(self):
        """Create city-by-city detailed comparison"""
        print("\n📊 Creating city comparison dashboard...")
        
        latest_data = self.df[self.df['year'] == self.df['year'].max()].drop_duplicates(subset=['zipcode'])
        
        city_stats = latest_data.groupby('city').agg({
            'pct_alternative': 'mean',
            'all_median_income': 'mean',
            'pct_white': 'mean',
            'pct_black': 'mean',
            'pct_poverty': 'mean',
            'gini_index': 'mean',
            'Alternative_Financial': 'sum',
            'Traditional_Banking': 'sum'
        }).round(2)
        
        city_stats['total'] = city_stats['Alternative_Financial'] + city_stats['Traditional_Banking']
        city_stats = city_stats.sort_values('Alternative_Financial', ascending=False)
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "Mean % Alternative Services",
                "Mean Median Income",
                "Mean Poverty Rate",
                "Racial Diversity (% White vs % Black)"
            ),
            specs=[[{"type": "bar"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "scatter"}]]
        )
        
        # % Alt Services
        fig.add_trace(
            go.Bar(x=city_stats.index, y=city_stats['pct_alternative'],
                   marker_color='#A23B72', name='% Alt'),
            row=1, col=1
        )
        
        # Income
        fig.add_trace(
            go.Bar(x=city_stats.index, y=city_stats['all_median_income'],
                   marker_color='#F18F01', name='Median Income'),
            row=1, col=2
        )
        
        # Poverty
        fig.add_trace(
            go.Bar(x=city_stats.index, y=city_stats['pct_poverty'],
                   marker_color='#E74C3C', name='% Poverty'),
            row=2, col=1
        )
        
        # Racial composition scatter
        fig.add_trace(
            go.Scatter(x=city_stats['pct_white'], y=city_stats['pct_black'],
                      mode='markers+text',
                      marker=dict(size=15, color='#2E86AB', opacity=0.6),
                      text=city_stats.index,
                      textposition='top center',
                      name='Cities'),
            row=2, col=2
        )
        
        fig.update_yaxes(title_text="Mean % Alt", row=1, col=1)
        fig.update_yaxes(title_text="Mean Income ($)", row=1, col=2)
        fig.update_yaxes(title_text="Mean % Poverty", row=2, col=1)
        fig.update_yaxes(title_text="% Black", row=2, col=2)
        fig.update_xaxes(title_text="% White", row=2, col=2)
        
        fig.update_layout(
            height=800,
            title_text="City-by-City Demographic Comparison",
            showlegend=False
        )
        
        fig.write_html(self.output_dir / '04_city_comparison.html')
        print("  ✓ Saved 04_city_comparison.html")
    
    # ========== RUN ALL ==========
    
    def generate_all(self):
        """Generate all dashboards"""
        print("\n" + "="*60)
        print("🚀 GENERATING INTERACTIVE DASHBOARDS")
        print("="*60)
        
        try:
            self.create_overview_dashboard()
            self.create_correlation_dashboard()
            self.create_bivariate_scatter_dashboard()
            self.create_city_comparison_dashboard()
            
            print("\n" + "="*60)
            print("✅ ALL DASHBOARDS GENERATED!")
            print("="*60)
            print(f"\nOutputs saved to: {self.output_dir}/")
            print("\nFiles created:")
            for f in sorted(self.output_dir.glob('*.html')):
                print(f"  - {f.name}")
            
            return True
        except Exception as e:
            print(f"\n✗ Error: {e}")
            return False


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        data_path = sys.argv[1]
    else:
        data_path = 'data/fringe_demographic_merged.parquet'
    
    if not os.path.exists(data_path):
        print(f"✗ Data file not found: {data_path}")
        sys.exit(1)
    
    generator = DashboardGenerator(data_path)
    success = generator.generate_all()
    sys.exit(0 if success else 1)
