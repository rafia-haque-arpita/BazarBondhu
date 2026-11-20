# 🛒 Bazar Bondhu — বাজার বন্ধু

> AI-powered grocery budget planner for Bangladesh. Real market prices from 63 districts, ML-driven insights, and nutrition-aware meal planning — all in one Streamlit app.

---

## ✨ Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Market Price Browser** | Browse prices for 55+ products across 63 districts with Banglish / Bangla / English search |
| **Budget Planner** | LP-optimized weekly or daily shopping list meeting nutrition targets (2,100 kcal, 50 g protein per day) |
| **Nutrition Guide** | Compare foods by energy, protein, carbs, fat, fibre — per 100 g or per ৳10 spent |
| **Smart Swaps** | Find cheaper alternatives that deliver the same nutrition |
| **Price Shock Simulator** | See how a price increase affects your budget and how re-planning saves money |
| **Mile Kini (Group Buying)** | Simulate bulk-purchase savings for neighbourhood cooperatives |
| **Cheapest District Finder** | Rank all 63 districts by total grocery cost for your family |
| **Unit Converter** | Convert between kg, ser, pao, maund, hali, dozen |
| **CSV Data Upload** | Upload new price data with validation, preview, backup, and replace/append modes |

### AI / ML Models (7 models — all train on local CSV, no external APIs)

1. **Fair Price Checker** — Gradient Boosting model detects if a quoted price is fair for your district
2. **AI Price Estimator** — Fills missing district prices using cross-validated GBR (MAPE ≈ 16 %)
3. **Market Zone Clustering** — K-Means groups 63 districts into 3 price zones
4. **Price Anomaly Detector** — Isolation Forest flags suspicious prices per product
5. **Price Trend Forecaster** — Ridge regression with seasonal features predicts next month's prices
6. **Neural Price Predictor** — 3-layer MLP (64 → 32 → 8) with one-hot encoding, ≈ 26 % MAPE
7. **RL Diet Planner** — REINFORCE policy gradient generates varied meal plans balancing nutrition, variety, and budget

### Additional AI Features

- **Meal Recommender** — Cosine similarity finds nutritionally similar alternatives to excluded foods
- **Receipt Scanner** — TF-IDF Banglish-aware product matching + anomaly checking
- **Price Alerts** — Robust Z-score detection flags price spikes / drops across all districts
- **Product Embeddings** — t-SNE visualization of neural network food representations
- **Day-by-day Meal Plan** — RL planner output split into daily meal suggestions with group-aware rotation

---

## 🏗️ Architecture

```
bazarbondhu/
├── app.py              # Streamlit UI (6 tabs, ~750 lines)
├── data.py             # CSV loader + price fallback chain
├── planner.py          # LP optimizer (scipy.optimize.linprog)
├── nutrition.py        # 32 foods with full macro data
├── ml.py               # GBR price model, TF-IDF search, K-Means zones
├── ml_advanced.py      # Neural net, anomaly detection, forecasting, alerts
├── recommender.py      # Meal recommender + RL planner + day-by-day split
├── ui.py               # CSS theme + helper functions
├── requirements.txt    # Python dependencies
├── data/
│   └── bazarbondhu_prices.csv   # 886 price records, 63 districts
├── images/             # Food photos (CC-licensed)
├── tests/
│   ├── __init__.py
│   ├── test_planner.py # 8 tests for LP planner
│   └── test_ml.py      # 15 tests for ML models
└── .streamlit/
    └── config.toml
```

### Data Flow

```
CSV ─→ load_prices() ─→ get_price(product, district)
                              │
        ┌─────────────────────┤
        ↓                     ↓
  LP Planner              ML Models
  (linprog)          (GBR, MLP, IsoForest,
        │             Ridge, KMeans, RL)
        ↓                     ↓
  Shopping List         AI Insights
  + Nutrition       (fair price, zones,
    Summary          anomalies, forecasts)
```

### Price Fallback Chain

When a district has no recorded price for a food:

1. Try **AI estimate** (gradient boosting)
2. Try **division median**
3. Fall back to **national median**

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+

### Installation

```bash
git clone <repo-url>
cd bazarbondhu
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

### Run

```bash
python -m streamlit run app.py
```

The app opens at `http://localhost:8501`.

---

## 📊 Data

- **886 price records** from public market surveys
- **63 districts** across 8 divisions of Bangladesh
- **55+ products** including rice, lentils, fish, chicken, vegetables, oils, spices
- Prices in Bangladeshi Taka (৳ / BDT)

### Updating Data

Upload a new CSV via **More Tools → Data** tab, or replace `data/bazarbondhu_prices.csv` directly.

Required CSV columns: `division`, `district`, `category`, `product`, `unit`, `price_bdt`, `price_date`, `markets`

---

## 🧪 Running Tests

```bash
# With unittest
python -m unittest discover tests -v

# With pytest (if installed)
python -m pytest tests/ -v
```

**23 tests** covering the LP planner (8) and all ML models (15).

---

## 🔧 Tech Stack

| Component | Library |
|-----------|---------|
| UI Framework | Streamlit |
| Optimization | SciPy (`linprog`) |
| ML Models | scikit-learn (GradientBoostingRegressor, MLPRegressor, IsolationForest, Ridge, KMeans) |
| Data | pandas, NumPy |
| Search | TF-IDF (scikit-learn) |
| Visualization | Streamlit built-in charts |
| Image handling | Pillow |

---

## 📝 How It Works

### Budget Planner

Uses **linear programming** (`scipy.optimize.linprog`) to find the cheapest combination of 32 foods that meets:

- Energy ≥ 2,100 kcal × (adults + 0.7 × children) per day
- Protein ≥ 50 g per adult-equivalent per day
- Vegetables ≥ 1.4 kg per adult-equivalent per week
- Per-food min / max bounds (e.g., max 2.5 kg rice per week)

### RL Diet Planner

Uses a REINFORCE-like Monte Carlo policy search:

- Gaussian policy μ, σ over food quantities
- Reward = 0.35 × nutrition + 0.25 × variety + 0.15 × group diversity + 0.25 × budget compliance
- 300 episodes default, converges in ≈ 0.5 s
- Day-by-day breakdown via round-robin group-aware rotation

### Neural Network

- Architecture: 64 → 32 → 8 (ReLU, Adam)
- Features: one-hot product + one-hot division + district price level + month
- 5-fold cross-validated MAPE ≈ 26 %
- t-SNE product embeddings from first hidden layer

---

## 📄 License

MIT

---

## 🙏 Acknowledgements

- **Price data**: Public market survey data from Bangladesh
- **Food photos**: Wikimedia Commons (CC-licensed — see `images/CREDITS.txt`)
- **Nutrition values**: Approximate, based on standard food composition tables

---

*Built with ❤️ for Bangladeshi families*
