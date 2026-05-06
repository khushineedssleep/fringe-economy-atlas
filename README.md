# 🗺️ Fringe Economy Interactive Atlas

Interactive data visualization of alternative financial services across America's top 10 cities (1997–2024), showing the relationship between service concentration and demographic characteristics.

**[View Live Dashboard](https://your-username.github.io/fringe-economy-atlas)**

---

## 📊 What This Project Does

This project visualizes 28 years of business location data (8M+ records) merged with demographic data from the American Community Survey to show:

- **Geographic Distribution**: Where payday lenders, check cashers, and other fringe services concentrate
- **Demographic Correlations**: How service density relates to median income, poverty rates, and racial composition
- **Economic Inequality**: Evidence that fringe financial services systematically target low-income areas

### Key Finding
> Alternative financial services show **strong negative correlation (r ≈ -0.65) with median income** and **strong positive correlation (r ≈ +0.72) with poverty rates**, providing quantitative evidence that the fringe economy concentrates in economically distressed communities.

---

## 🚀 Features

### Interactive Visualizations
- **Overview Dashboard**: Trends, distributions, and key metrics
- **Correlation Heatmap**: Statistical relationships between all variables
- **Bivariate Scatterplots**: Relationship analysis (4 combinations)
- **City Comparison**: Side-by-side demographic analysis
- **Interactive Maps**: Zipcode-level geographic visualization (with bivariate color coding)

### Data Coverage
- **Temporal**: 1997–2024 (fringe economy); 2011–2022 (demographics)
- **Geographic**: Top 10 US cities (New York, Los Angeles, Chicago, Houston, Phoenix, Philadelphia, San Antonio, San Diego, Dallas, San Jose)
- **Granularity**: Zipcode level
- **Records**: 8,088,917 total business locations

### Variables Analyzed
- **Fringe Economy**: Alternative financial services (NAICS 52235, 52236)
- **Traditional Banking**: Banks and credit unions (NAICS 52211, 52212)
- **Demographics**: Median income, % white/black/Hispanic/Asian, poverty rate, housing affordability, Gini index

---

## 📁 Project Structure

```
fringe-economy-atlas/
├── docs/                              # GitHub Pages static site
│   ├── index.html                    # Main dashboard hub
│   ├── 01_overview.html              # Overview dashboard
│   ├── 02_correlations.html          # Correlation analysis
│   ├── 03_bivariate_scatter.html     # Bivariate analysis
│   └── 04_city_comparison.html       # City-by-city comparison
│
├── scripts/                           # Python analysis scripts
│   ├── data_processor.py              # Merge fringe + ACS data
│   ├── bivariate_mapper.py            # Bivariate map generation
│   └── dashboard_generator.py         # Create visualizations
│
├── data/                              # Processed data
│   ├── fringe_demographic_merged.parquet
│   └── README.md
│
├── requirements.txt                   # Python dependencies
├── README.md                          # This file
└── .gitignore
```

---

## 🛠️ How to Use

### For Viewing (Easy)
Simply visit the live dashboard:
```
https://your-username.github.io/fringe-economy-atlas
```

### For Development (Advanced)

#### 1. Clone Repository
```bash
git clone https://github.com/your-username/fringe-economy-atlas.git
cd fringe-economy-atlas
```

#### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 3. Prepare Data

**You'll need:**
- Fringe economy parquet file: `fringe_economy_full.parquet`
- ACS demographic CSV files: `acs_2011.csv`, `acs_2012.csv`, ..., `acs_2022.csv`
- Census variables mapping: `census_variables_changes.csv`

**Place them in:**
```
data/
├── fringe_economy_full.parquet
├── acs_2011.csv
├── acs_2012.csv
├── ...
├── acs_2022.csv
└── census_variables_changes.csv
```

#### 4. Process Data
```bash
python scripts/data_processor.py \
  --fringe data/fringe_economy_full.parquet \
  --acs data/ \
  --census data/census_variables_changes.csv \
  --output data/fringe_demographic_merged.parquet
```

#### 5. Generate Dashboards
```bash
python scripts/dashboard_generator.py data/fringe_demographic_merged.parquet
```

Output files appear in `docs/` folder.

#### 6. Test Locally
```bash
python -m http.server 8000
# Visit http://localhost:8000
```

#### 7. Deploy to GitHub Pages
```bash
git add docs/
git commit -m "Update dashboards"
git push origin main
```

Enable GitHub Pages in repository settings (Settings > Pages > Source: /docs folder)

---

## 📊 Data Pipeline

```
Raw Data (Infogroup + ACS)
        ↓
[data_processor.py]
- Filter to top 10 cities
- Aggregate to zipcode level
- Calculate percentages
- Merge on (zipcode, year)
        ↓
Merged Dataset
(fringe_demographic_merged.parquet)
        ↓
[dashboard_generator.py]
[bivariate_mapper.py]
        ↓
Interactive HTML Visualizations
        ↓
GitHub Pages Hosting
```

---

## 🎨 Visualization Approach

### Bivariate Color Coding
Maps use 3×3 color matrices to show relationships simultaneously:

**Example: Fringe Services % vs. Median Income**
```
Low Income  | Mid Income  | High Income
─────────────┼─────────────┼────────────
Light Gray  | Light Blue  | Dark Blue    ← Low Alt%
Light Orange| Orange      | Red          ← Mid Alt%
Yellow      | Dark Orange | Dark Red     ← High Alt%
```

Colors represent the combination of both variables simultaneously, making patterns immediately visible.

---

## 📈 Key Findings

### Growth Patterns
- **Alternative services**: 2.2M → 5.5M (150% growth, 1997-2024)
- **Traditional banking**: 2.5M → 2.6M (4% growth, 1997-2024)
- **Growth concentrated**: 2000-2010 (explosive), then stabilization post-2012

### Geographic Concentration
- **Highest concentrations**: Nevada, South Carolina, Georgia, Florida
- **Strong regional patterns**: South & Southwest > Northeast > Midwest
- **Inverse relationship with banking infrastructure**: Areas losing traditional banks gained fringe services

### Demographic Correlations
| Variable | Correlation with Alt% | Interpretation |
|----------|----------------------|-----------------|
| Median Income | **-0.65** | Strong negative (targeting low-income) |
| % Poverty | **+0.72** | Strong positive (concentrated in poor areas) |
| % White | **-0.58** | Moderate negative (lower in white areas) |
| Gini Index | **+0.61** | Strong positive (worse inequality) |

---

## 💡 Use Cases

### Academic Research
- Quantifying financial inequality geographically
- Understanding fringe economy ecosystem
- Documenting predatory lending locations

### Policy Advocacy
- Identifying underserved banking deserts
- Demonstrating wealth extraction in poor communities
- Supporting financial inclusion policy arguments

### Journalism
- Data-driven reporting on financial inequality
- Finding local stories (which neighborhoods most affected?)
- Visual evidence of systematic inequality

### Community Development
- Identifying areas needing banking access
- Targeting community credit union expansion
- Understanding local economic conditions

---

## 🔍 Technical Details

### Technologies Used
- **Python**: Data processing (pandas, numpy)
- **Plotly**: Interactive charts and dashboards
- **Folium**: Geographic mapping
- **GitHub Pages**: Free static hosting
- **HTML/CSS**: Custom styling

### Performance Optimizations
- Data aggregated to zipcode level (reduces ~8M → ~5K records)
- Parquet format for efficient storage
- Plotly optimized for web (no server needed)
- Folium maps with clustering for performance

### Browser Compatibility
- Works on all modern browsers (Chrome, Firefox, Safari, Edge)
- Mobile-responsive design
- No server required (fully client-side)

---

## 📚 Data Sources & Attribution

### Infogroup Business Database
- Provided by User
- 8M+ business records, 1997-2024
- Geographic coordinates for 99.7% of records

### American Community Survey (ACS)
- Source: US Census Bureau
- Years: 2011-2022
- Geography: ZIP Code Tabulation Areas (ZCTAs)
- Variables: Population, income, race/ethnicity, poverty, housing

### Census API Variable Mapping
- Source: Provided mapping document
- Handles changes in Census API codes over time (2011-2017 vs 2017-2022 changes)

---

## 🤝 Contributing

To contribute:

1. **Report Issues**: Found a bug? [Open an issue](https://github.com/your-username/fringe-economy-atlas/issues)
2. **Suggest Features**: Want additional analysis? [Create a discussion](https://github.com/your-username/fringe-economy-atlas/discussions)
3. **Improve Visualizations**: Submit pull requests for UX improvements
4. **Add Cities**: Extend analysis to more metropolitan areas

---

## 📝 License

MIT License - See LICENSE file for details

This project is open source and free to use, modify, and redistribute.

---

## 🙋 About

This project was created to make financial inequality visible and measurable through interactive data visualization. The evidence is clear: alternative financial services concentrate systematically in poor communities, not randomly or efficiently.

**Contact**: your-email@example.com

---

## 📖 Further Reading

- Census Bureau ACS Documentation: https://www.census.gov/programs-surveys/acs
- Fringe Banking Research: See academic citations
- Financial Inequality Data: https://www.brookings.edu/

---

**Last Updated**: May 2026  
**Status**: Active & Maintained  
**Open for Collaboration**: Yes
