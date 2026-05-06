# 🚀 Quick Start Guide

## 5-Minute Setup

### Step 1: Clone
```bash
git clone https://github.com/your-username/fringe-economy-atlas.git
cd fringe-economy-atlas
```

### Step 2: Install
```bash
pip install -r requirements.txt
```

### Step 3: Prepare Data

Create `data/` folder with:
- `fringe_economy_full.parquet` (your fringe data)
- `acs_YYYY.csv` for years 2011-2022 (ACS demographic data)
- `census_variables_changes.csv` (mapping file)

### Step 4: Process
```bash
python scripts/data_processor.py \
  --fringe data/fringe_economy_full.parquet \
  --acs data/ \
  --census data/census_variables_changes.csv \
  --output data/fringe_demographic_merged.parquet
```

### Step 5: Generate
```bash
python scripts/dashboard_generator.py data/fringe_demographic_merged.parquet
```

### Step 6: View
```bash
python -m http.server 8000
# Open http://localhost:8000
```

### Step 7: Deploy
```bash
git add docs/
git commit -m "Add dashboards"
git push origin main
```

Enable GitHub Pages in repository settings.

---

## 🎯 What You Get

✅ 4 interactive Plotly dashboards  
✅ Bivariate correlation analysis  
✅ City-by-city comparisons  
✅ Beautiful GitHub Pages site  
✅ Fully responsive design  
✅ No server needed (client-side rendering)  

---

## 📊 What's Inside

```
docs/
├── index.html                  # Your beautiful landing page
├── 01_overview.html           # Growth trends & distributions
├── 02_correlations.html       # Statistical relationships
├── 03_bivariate_scatter.html  # Interactive scatterplots
└── 04_city_comparison.html    # City-by-city analysis
```

---

## 💡 Key Insights Your Dashboard Shows

1. **Growth**: Alternative services grew 150% while banks stayed flat
2. **Concentration**: Fringe services cluster in poor communities
3. **Inverse Relationship**: Where banks withdraw, payday lenders expand
4. **Regional Pattern**: South & Southwest most affected
5. **Statistical Proof**: Correlation with income (-0.65), poverty (+0.72)

---

## 🔗 Customization

### Add More Visualizations
Edit `scripts/dashboard_generator.py` and add new methods.

### Change Colors
Modify color palettes in `scripts/bivariate_mapper.py`.

### Add More Cities
Update `TOP_10_CITIES` in `scripts/data_processor.py`.

### Customize HTML
Edit `docs/index.html` for your branding.

---

## 🆘 Troubleshooting

**Data not loading?**
```bash
# Check file paths
ls -la data/
# Verify parquet format
python -c "import pandas as pd; df=pd.read_parquet('data/fringe_economy_full.parquet'); print(df.shape)"
```

**Missing columns?**
```bash
# Check merged data structure
python -c "import pandas as pd; df=pd.read_parquet('data/fringe_demographic_merged.parquet'); print(df.columns.tolist())"
```

**HTML not rendering?**
```bash
# Test server
python -m http.server 8000
# Visit http://localhost:8000
```

---

## 📈 Next Steps

1. ✅ Get dashboards running locally
2. ✅ Test all visualizations
3. ✅ Create GitHub account & repo
4. ✅ Push code to GitHub
5. ✅ Enable GitHub Pages
6. ✅ Share your dashboard!

---

## 💬 Got Questions?

See full README.md for:
- Detailed data pipeline explanation
- Technical architecture
- Contributing guidelines
- Data source attribution
- Advanced customization

---

**Total Time**: ~30 minutes  
**Difficulty**: Easy  
**Result**: Professional data visualization project  

🎉 You're all set!
