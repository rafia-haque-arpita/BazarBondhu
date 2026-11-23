"""Advanced AI / ML features for BazarBondhu.

Every function trains on the price CSV — no external APIs needed.
1. Price Anomaly Detection   (Isolation Forest)
2. Price Trend Forecasting   (Ridge regression + seasonality)
3. Neural Price Prediction   (MLPRegressor — a real neural network)
4. Smart Price Alerts        (robust Z-score change detection)
"""
from functools import lru_cache

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.manifold import TSNE
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler

from data import load_prices
from nutrition import FOODS


# ============================================================
# 1. PRICE ANOMALY DETECTION  (Isolation Forest)
# ============================================================

@lru_cache(maxsize=1)
def detect_anomalies():
    """Train an Isolation Forest per product and return anomalous records."""
    df = load_prices()
    parts = []
    for product in df["product"].unique():
        sub = df[df["product"] == product].copy()
        if len(sub) < 4:
            continue
        sub["log_price"] = np.log(sub["price_bdt"])
        iso = IsolationForest(contamination=0.12, n_estimators=100, random_state=0)
        sub["anomaly"] = iso.fit_predict(sub[["log_price"]])
        sub["anomaly_score"] = iso.decision_function(sub[["log_price"]])
        outliers = sub[sub["anomaly"] == -1].copy()
        if outliers.empty:
            continue
        med = float(sub["price_bdt"].median())
        outliers["median_price"] = med
        outliers["pct_off"] = ((outliers["price_bdt"] - med) / med * 100).round(1)
        outliers["direction"] = outliers["pct_off"].apply(
            lambda x: "📈 Above median" if x > 0 else "📉 Below median")
        parts.append(outliers)
    return pd.concat(parts).sort_values("anomaly_score") if parts else pd.DataFrame()


def check_user_price(product, price):
    """Check whether a user-reported price is anomalous."""
    df = load_prices()
    sub = df[df["product"] == product]
    if len(sub) < 3:
        return dict(is_anomaly=False, z=0.0, message="Too few records to validate.")
    lp = np.log(sub["price_bdt"].values)
    z = float((np.log(price) - lp.mean()) / (lp.std() or 1.0))
    med = float(np.exp(lp.mean()))
    if abs(z) > 2.5:
        d = "higher" if z > 0 else "lower"
        return dict(is_anomaly=True, z=round(z, 2),
                    message=f"Unusual — {abs(z):.1f}σ {d} than typical (≈৳{med:,.0f}).", median=med)
    if abs(z) > 1.5:
        d = "high" if z > 0 else "low"
        return dict(is_anomaly=False, z=round(z, 2),
                    message=f"Slightly {d} but within range (≈৳{med:,.0f}).", median=med)
    return dict(is_anomaly=False, z=round(z, 2),
                message=f"Looks normal (≈৳{med:,.0f}).", median=med)


# ============================================================
# 2. PRICE TREND FORECASTING  (Ridge + seasonality)
# ============================================================

_MN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
       7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}


@lru_cache(maxsize=1)
def price_forecasts():
    """Train a Ridge model per product to forecast next month's price."""
    df = load_prices().copy()
    df["mn"] = df["price_date"].dt.year * 12 + df["price_date"].dt.month
    df["sin"] = np.sin(2 * np.pi * df["price_date"].dt.month / 12)
    df["cos"] = np.cos(2 * np.pi * df["price_date"].dt.month / 12)
    df["lp"] = np.log(df["price_bdt"])
    out = {}
    for product in sorted(df["product"].unique()):
        s = df[df["product"] == product]
        if len(s) < 4:
            continue
        X, y = s[["mn", "sin", "cos"]].values, s["lp"].values
        m = Ridge(alpha=1.0).fit(X, y)
        last = int(s["mn"].max())
        nxt = last + 1
        nxt_cal = ((nxt - 1) % 12) + 1
        pred = float(np.exp(m.predict([[nxt, np.sin(2 * np.pi * nxt_cal / 12),
                                        np.cos(2 * np.pi * nxt_cal / 12)]])[0]))
        cur = float(s["price_bdt"].median())
        pct = round((pred - cur) / cur * 100, 1)
        monthly = s.groupby(s["price_date"].dt.month)["price_bdt"].median()
        cheap = int(monthly.idxmin()) if len(monthly) > 1 else None
        out[product] = dict(
            current=round(cur, 1), predicted=round(pred, 1), trend_pct=pct,
            direction="📈 Rising" if pct > 2 else ("📉 Falling" if pct < -2 else "➡️ Stable"),
            cheapest_month=_MN.get(cheap, "—"), n=len(s),
            label=FOODS[product]["label"] if product in FOODS else product,
        )
    return out


# ============================================================
# 3. NEURAL PRICE PREDICTION  (MLPRegressor)
# ============================================================

@lru_cache(maxsize=1)
def neural_price_model():
    """Train a 3-layer neural network on the full price data set.

    Uses one-hot encoding for product and division so the network can learn
    proper representations instead of treating label-encoded ints as ordinal.
    """
    df = load_prices().reset_index(drop=True).copy()
    df["lp"] = np.log(df["price_bdt"])
    df["month"] = (df["price_date"].dt.year - 2025) * 12 + df["price_date"].dt.month - 10

  