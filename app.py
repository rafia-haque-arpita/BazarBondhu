import pandas as pd
import streamlit as st
from data import load_prices
from nutrition import FOODS, LOCAL_UNITS, NUTRIENTS, KCAL_PER_DAY, PROTEIN_PER_DAY, emoji_for
from planner import build_plan, best_for_budget, mile_kini, swap_ideas, district_costs
import ml
from data import get_price
from ui import CSS, pic, qty_text, stat
import ml_advanced
from recommender import find_alternatives, varied_diet_plan, split_into_days
from lang import t, DAY_NAMES, NUTRIENT_NAMES

st.set_page_config(page_title="Bazar Bondhu", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)
df = load_prices()
LABEL = {p: f"{f['emoji']} {f['label']}" for p, f in FOODS.items()}


@st.cache_data(show_spinner="Comparing districts…")
def cached_district_costs(_df, adults, children, excluded, days):
    return district_costs(_df, adults, children, excluded, days)


def basket(plan):
    cards = ""
    for _, r in plan.iterrows():
        f = FOODS[r["product"]]
        cards += (f'<div class="card {f["group"]}"><div class="pic">{pic(f["label"], f["emoji"])}</div><div class="body">'
                  f'<div class="nm">{f["label"]}<span class="bn">{f["bn"]}</span></div>'
                  f'<div class="qty">{qty_text(r["qty"], r["unit"])}</div>'
                  f'<div class="meta">৳{r["price"]:g} per {r["unit"]}<br>{r["price_source"]} · {r["price_date"]:%b %Y}</div>'
                  f'<span class="cost">৳{r["cost"]:,.0f}</span></div></div>')
    return f'<div class="grid">{cards}</div>'


# ===================================================================
# STEP 1: choose location
# ===================================================================
if "district" not in st.session_state:
    # language toggle on hero screen
    if "lang" not in st.session_state:
        st.session_state["lang"] = "en"
    L0 = st.session_state["lang"]
    _lc1, _lc2 = st.columns([8, 1])
    if _lc2.button("🇧🇩 বাংলা" if L0 == "en" else "🇬🇧 English", use_container_width=True):
        st.session_state["lang"] = "bn" if L0 == "en" else "en"
        st.rerun()
    L0 = st.session_state["lang"]
    st.markdown(f"""<div class="hero">
    <div class="hero-badge">{t("hero_badge", L0)}</div>
    <h1>{t("hero_title", L0)}</h1>
    <p>{t("hero_sub", L0)}</p>
    <span class="chip">📍 {t("chip_districts", L0)}</span><span class="chip">🤖 {t("chip_ai", L0)}</span><span class="chip">🥗 {t("chip_nutrition", L0)}</span><span class="chip">💰 {t("chip_budget", L0)}</span>
    <div class="feat-grid" style="margin-top:28px">
      <div class="feat"><div class="ico">🛒</div><div class="ft">{"বাজারের দাম" if L0=="bn" else "Market Prices"}</div><div class="fd">{"৬৪ জেলায় তাজা দাম" if L0=="bn" else "Live prices across 64 districts"}</div></div>
      <div class="feat"><div class="ico">💰</div><div class="ft">{"বাজেট পরিকল্পনা" if L0=="bn" else "Smart Budget Plan"}</div><div class="fd">{"পরিবারের জন্য সেরা পুষ্টি" if L0=="bn" else "Best nutrition for your family budget"}</div></div>
      <div class="feat"><div class="ico">🤖</div><div class="ft">{"AI বিশ্লেষণ" if L0=="bn" else "AI Analysis"}</div><div class="fd">{"দাম পূর্বাভাস ও অসামঞ্জস্য শনাক্ত" if L0=="bn" else "Price forecast & anomaly detection"}</div></div>
    </div>
    </div>""",
                unsafe_allow_html=True)
    st.markdown(f'<span class="step">{t("step1", L0)}</span>', unsafe_allow_html=True)
    divisions = sorted(df["division"].unique())
    c1, c2 = st.columns(2)
    division = c1.selectbox(t("division_label", L0), divisions, index=divisions.index("Dhaka"))
    dlist = sorted(df.loc[df["division"] == division, "district"].unique())
    district = c2.selectbox(t("district_label", L0), dlist, index=dlist.index("Dhaka") if "Dhaka" in dlist else 0)
    n_prices = int((df["district"] == district).sum())
    latest = df.loc[df["district"] == district, "price_date"].max()
    st.markdown(f'<div class="note">{t("n_prices_note", L0, n=n_prices, district=district, date=f"{latest:%B %Y}")}</div>',
                unsafe_allow_html=True)
    if st.button(t("show_market_btn", L0, district=district), type="primary"):
        st.session_state["district"] = district
        st.rerun()
    st.stop()

district = st.session_state["district"]


@st.cache_resource(show_spinner="Training the AI price model (first time only, a few seconds)…")
def warm_up():
    ml.price_model(); ml.estimates(); ml.market_zones(); ml.smart_search("rice")
    return True


warm_up()

# ---------- language & top bar ----------
if "lang" not in st.session_state:
    st.session_state["lang"] = "en"
L = st.session_state["lang"]

c1, c2, c3 = st.columns([5, 1, 1])
c1.markdown(f'<div class="topbar"><div class="brand">🛒 {t("app_title", L)}</div></div>', unsafe_allow_html=True)
if c2.button("🇧🇩 বাংলা" if L == "en" else "🇬🇧 English", use_container_width=True):
    st.session_state["lang"] = "bn" if L == "en" else "en"
    st.rerun()
if c3.button(t("change_location", L, district=district), use_container_width=True):
    del st.session_state["district"]
    st.rerun()

tabs = st.tabs([t("tab_market",L), t("tab_budget",L), t("tab_nutrition",L), t("tab_ailab",L), t("tab_advanced",L), t("tab_tools",L)])

# ===================================================================
# TAB 1: MARKET
# ===================================================================
with tabs[0]:
    rows = df[df["district"] == district].copy()
    st.markdown(f'<div class="sec">{t("prices_in", L, district=district)}</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([2, 3])
    search = c1.text_input(t("search_label", L), placeholder=t("search_ph", L))
    cats = [t("cat_label", L) if False else "All"] + sorted(rows["category"].unique())
    cat = c2.radio(t("cat_label", L), ["All"] + sorted(rows["category"].unique()), horizontal=True)
    if cat != "All":
        rows = rows[rows["category"] == cat]
    if search:                                   # AI search: understands Banglish and Bangla spellings
        hits = ml.smart_search(search)
        rows = rows[rows["product"].isin(hits)].copy()
        rows["_s"] = rows["product"].map(hits)
        rows = rows.sort_values("_s", ascending=False)
    