let map = L.map("map").setView([41.8781, -87.6298], 10);

let polygonLayer = null;
let circleLayer = null;
let legendControl = null;

const cityCenters = {
  "Chicago": [41.8781, -87.6298],
  "New York": [40.7128, -74.0060],
  "Los Angeles": [34.0522, -118.2437],
  "Houston": [29.7604, -95.3698],
  "Phoenix": [33.4484, -112.0740],
  "Philadelphia": [39.9526, -75.1652],
  "San Antonio": [29.4241, -98.4936],
  "San Diego": [32.7157, -117.1611],
  "Dallas": [32.7767, -96.7970],
  "San Jose": [37.3382, -121.8863]
};

const bivarColors = {
  "1-1": "#E8E8E8",
  "1-2": "#A8DADC",
  "1-3": "#3A86A8",

  "2-1": "#E6A8C7",
  "2-2": "#9D7BB0",
  "2-3": "#3F4D96",

  "3-1": "#C04C8A",
  "3-2": "#7A3E9D",
  "3-3": "#24306E",

  missing: "#F7F7F7"
};

L.tileLayer(
  "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
  {
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO"
  }
).addTo(map);

function cityToFileName(city) {
  return city.toLowerCase().replaceAll(" ", "_");
}

function numeric(value) {
  const n = Number(value);
  return isFinite(n) ? n : null;
}

function getQuantileBreaks(values) {
  const clean = values
    .filter(v => v !== null && isFinite(v))
    .sort((a, b) => a - b);

  if (clean.length === 0) return [null, null];

  return [
    clean[Math.floor(clean.length / 3)],
    clean[Math.floor((2 * clean.length) / 3)]
  ];
}

function classify(value, breaks) {
  if (value === null || breaks[0] === null || breaks[1] === null) return null;
  if (value <= breaks[0]) return 1;
  if (value <= breaks[1]) return 2;
  return 3;
}

function addBivariateClasses(features) {
  const whiteValues = features.map(f => numeric(f.properties.pct_white));
  const incomeValues = features.map(f => numeric(f.properties.all_median_income));

  const whiteBreaks = getQuantileBreaks(whiteValues);
  const incomeBreaks = getQuantileBreaks(incomeValues);

  features.forEach(f => {
    const p = f.properties;

    const whiteClass = classify(numeric(p.pct_white), whiteBreaks);
    const incomeClass = classify(numeric(p.all_median_income), incomeBreaks);

    if (whiteClass === null || incomeClass === null) {
      p.bivarClass = "missing";
    } else {
      p.bivarClass = `${incomeClass}-${whiteClass}`;
    }
  });

  return { whiteBreaks, incomeBreaks };
}

function circleRadius(value, maxValue) {
  if (!value || !maxValue || value <= 0) return 0;
  return 2.5 + 9 * Math.sqrt(value / maxValue);
}

async function loadCityMap() {
  const city = document.getElementById("citySelect").value;
  const year = Number(document.getElementById("yearSlider").value);

  document.getElementById("yearValue").innerText = year;

  const file = `geojson/${cityToFileName(city)}.geojson`;
  const response = await fetch(file);
  const geojson = await response.json();

  const features = geojson.features.filter(
    f => Number(f.properties.year) === year
  );

  const breaks = addBivariateClasses(features);

  const filteredGeojson = {
    type: "FeatureCollection",
    features: features
  };

  if (polygonLayer) map.removeLayer(polygonLayer);
  if (circleLayer) map.removeLayer(circleLayer);
  if (legendControl) map.removeControl(legendControl);

  polygonLayer = L.geoJSON(filteredGeojson, {
    style: feature => {
      const cls = feature.properties.bivarClass || "missing";

      return {
        fillColor: bivarColors[cls],
        color: "#FFFFFF",
        weight: 0.55,
        fillOpacity: 0.95
      };
    },

    onEachFeature: (feature, layer) => {
      const p = feature.properties;

      layer.bindTooltip(
        `
        <strong>ZIP ${p.zipcode}</strong><br>
        Median income: $${Math.round(numeric(p.all_median_income) || 0).toLocaleString()}<br>
        % White: ${(numeric(p.pct_white) || 0).toFixed(1)}%<br>
        Fringe count: ${numeric(p.fringe_count) || 0}<br>
        Fringe / 100k: ${(numeric(p.fringe_count) || 0).toFixed(1)}<br>
        Banks / 100k: ${(numeric(p.bank_per_100k) || 0).toFixed(1)}
        `,
        { sticky: true }
      );
    }
  }).addTo(map);

  const maxFringe = Math.max(
    ...features.map(f => numeric(f.properties.fringe_count) || 0)
  );

  circleLayer = L.layerGroup();

  features.forEach(f => {
    const p = f.properties;
    const value = numeric(p.fringe_count) || 0;
    const r = circleRadius(value, maxFringe);

    if (r > 0 && numeric(p.centroid_lat) && numeric(p.centroid_lon)) {
      L.circleMarker([p.centroid_lat, p.centroid_lon], {
        radius: r,
        fillColor: "#C8322B",
        color: "#FFFFFF",
        weight: 1.2,
        fillOpacity: 0.68
      })
        .bindTooltip(
          `
          <strong>ZIP ${p.zipcode}</strong><br>
          Fringe establishments: ${value}
          `,
          { sticky: true }
        )
        .addTo(circleLayer);
    }
  });

  circleLayer.addTo(map);

  if (features.length > 0) {
    map.fitBounds(polygonLayer.getBounds(), { padding: [20, 20] });
  } else {
    map.setView(cityCenters[city], 10);
  }

  addLegend(breaks, maxFringe);
  updateSummary(features);
  updateScatter(features);
}

function updateSummary(features) {
  let totalFringe = 0;
  let totalPop = 0;

  const incomeValues = [];

  features.forEach(f => {
    const p = f.properties;

    const fringe = numeric(p.fringe_count) || 0;
    const pop = numeric(p.total_pop_count) || 0;
    const income = numeric(p.all_median_income);

    totalFringe += fringe;
    totalPop += pop;

    if (income !== null) incomeValues.push(income);
  });

  const cityFringeRate =
    totalPop > 0 ? (totalFringe / totalPop) * 100000 : 0;

  const meanIncome =
    incomeValues.length > 0
      ? incomeValues.reduce((a, b) => a + b, 0) / incomeValues.length
      : 0;

  document.getElementById("fringeMetric").innerText =
    cityFringeRate.toFixed(1);

  document.getElementById("incomeMetric").innerText =
    "$" + Math.round(meanIncome).toLocaleString();
}

function updateScatter(features) {
  const x = [];
  const y = [];
  const text = [];

  features.forEach(f => {
    const p = f.properties;

    const income = numeric(p.all_median_income);
    const fringe = numeric(p.fringe_count);

    if (income !== null && fringe !== null) {
      x.push(income);
      y.push(fringe);
      text.push(`ZIP ${p.zipcode}`);
    }
  });

  const trace = {
    x: x,
    y: y,
    text: text,
    mode: "markers",
    type: "scatter",
    marker: {
      size: 7,
      color: "#C8322B",
      opacity: 0.72,
      line: {
        color: "#FFFFFF",
        width: 0.7
      }
    },
    hovertemplate:
      "<b>%{text}</b><br>Median income: $%{x:,.0f}<br>Fringe Economy Services: %{y:.1f}<extra></extra>"
  };

  const layout = {
    height: 300,
    margin: { l: 55, r: 20, t: 20, b: 55 },
    paper_bgcolor: "white",
    plot_bgcolor: "white",
    font: {
      family: "Helvetica, Arial, sans-serif",
      color: "#1F1F1F"
    },
    xaxis: {
      title: "Median income",
      gridcolor: "#E6E8EB",
      zeroline: false
    },
    yaxis: {
      title: "Fringe Economy Services",
      gridcolor: "#E6E8EB",
      zeroline: false
    }
  };

  Plotly.newPlot("scatterplot", [trace], layout, { displayModeBar: false });
}

function addLegend(breaks, maxFringe) {
  legendControl = L.control({ position: "bottomright" });

  legendControl.onAdd = function() {
    const div = L.DomUtil.create("div", "map-legend");

    div.innerHTML = `
      <div class="legend-title">% White Population × Income</div>

      <div class="bivar-grid">
        <div style="background:${bivarColors["1-1"]}"></div>
        <div style="background:${bivarColors["1-2"]}"></div>
        <div style="background:${bivarColors["1-3"]}"></div>

        <div style="background:${bivarColors["2-1"]}"></div>
        <div style="background:${bivarColors["2-2"]}"></div>
        <div style="background:${bivarColors["2-3"]}"></div>

        <div style="background:${bivarColors["3-1"]}"></div>
        <div style="background:${bivarColors["3-2"]}"></div>
        <div style="background:${bivarColors["3-3"]}"></div>
      </div>

      <div class="legend-axis legend-x">Higher % White →</div>
      <div class="legend-axis legend-y">Higher income ↑</div>

      <div class="circle-legend-title">Fringe services per 100,000</div>
      <div class="circle-row"><span class="circle small"></span> Low</div>
      <div class="circle-row"><span class="circle medium"></span> Medium</div>
      <div class="circle-row"><span class="circle large"></span> High</div>
    `;

    return div;
  };

  legendControl.addTo(map);
}

document.getElementById("citySelect").addEventListener("change", loadCityMap);
document.getElementById("yearSlider").addEventListener("input", loadCityMap);

loadCityMap();