#!/usr/bin/env python3

import geopandas as gpd
import pandas as pd
import numpy as np
import folium


BIVARIATE_COLORS = {
    '1-1': '#E8EDF2',
    '1-2': '#B7C6D9',
    '1-3': '#6D8FB3',

    '2-1': '#D7B8BE',
    '2-2': '#A47D89',
    '2-3': '#6B4B59',

    '3-1': '#C67A85',
    '3-2': '#943B4A',
    '3-3': '#5A1622'
}

class BivariateMapper:

    def __init__(self, gdf):
        self.gdf = gdf.copy()

    def classify_variable(self, series):

        return pd.qcut(
            series,
            q=3,
            labels=[1, 2, 3]
        )

    def build_bivariate(self, x, y):

        x_q = self.classify_variable(self.gdf[x])
        y_q = self.classify_variable(self.gdf[y])

        self.gdf['bivariate_class'] = (
            x_q.astype(str) + '-' + y_q.astype(str)
        )

        self.gdf['color'] = (
            self.gdf['bivariate_class']
            .map(BIVARIATE_COLORS)
        )

    def create_map(
        self,
        city,
        year,
        x='fringe_per_10k',
        y='all_median_income'
    ):

        city_gdf = self.gdf[
            (self.gdf['city'] == city) &
            (self.gdf['year'] == year)
        ].copy()

        self.gdf = city_gdf

        self.build_bivariate(x, y)

        center = [
            city_gdf.geometry.centroid.y.mean(),
            city_gdf.geometry.centroid.x.mean()
        ]

        m = folium.Map(
            location=center,
            zoom_start=10,
            tiles='CartoDB positron'
        )
        folium.GeoJson(
            city_gdf,
            style_function=lambda feature: {
                'fillColor': feature['properties']['color'],
                'color': '#1F1F1F',
                'weight': 0.3,
                'fillOpacity': 0.85
            },
            tooltip=folium.GeoJsonTooltip(
                fields=[
                    'zipcode',
                    'fringe_per_10k',
                    'all_median_income',
                    'pct_white'
                ],
                aliases=[
                    'ZIP',
                    'Fringe per 10k',
                    'Median Income',
                    '% White'
                ]
            )
        ).add_to(m)

        return m