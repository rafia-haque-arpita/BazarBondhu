# Main Streamlit application for BazarBondhu  
# Integrates ML price forecasting, nutrition planner, and AI recommender                                    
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
    if rows.empty:
        st.markdown(f'<div class="empty"><div class="ei">🔍</div><div class="et">{t("no_products", L)}</div><div class="ed">{"অন্য কিছু খুঁজে দেখুন" if L=="bn" else "Try a different search term or category"}</div></div>',
                    unsafe_allow_html=True)
    cards = ""
    for _, r in (rows if search else rows.sort_values(["category", "product"])).iterrows():
        f = FOODS.get(r["product"])
        label = f["label"] if f else r["product"]
        em = f["emoji"] if f else emoji_for(r["product"])
        grp = f["group"] if f else ("protein" if "meat" in r["category"] else "veg" if "vegetables" in r["category"] else "other")
        bn = f'<span class="bn">{f["bn"]}</span>' if f else ""
        unit = r["unit"].lower().replace("1 piece", "piece").replace("kg", "kg")
        kcal_lbl = "ক্যালরি" if L == "bn" else "kcal"
        prot_lbl = "প্রোটিন" if L == "bn" else "protein"
        nut = (f'<span class="tag">🔥 {f["per100"]["kcal"]:g} {kcal_lbl}</span><span class="tag">💪 {f["per100"]["protein"]:g} g {prot_lbl}</span>'
               f'<div class="meta" style="min-height:0;margin-top:4px">{t("per_100g", L)}</div>') if f else ""
        cards += (f'<div class="card {grp}"><div class="pic">{pic(label, em)}</div><div class="body">'
                  f'<div class="nm">{label}{bn}</div><div class="price">৳{r["price_bdt"]:g}<span class="bn"> {t("per_unit", L, unit=unit)}</span></div>'
                  f'<div class="meta">{t("recorded", L, date=f"{r[chr(34)+chr(112)+chr(114)+chr(105)+chr(99)+chr(101)+chr(95)+chr(100)+chr(97)+chr(116)+chr(101)+chr(34)]:%-b %Y}" if False else r["price_date"].strftime("%b %Y"))}</div>{nut}</div></div>')
    st.markdown(f'<div class="grid">{cards}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="note">{t("market_note", L)}</div>', unsafe_allow_html=True)

# ===================================================================
# TAB 2: BUDGET PLANNER
# ===================================================================
with tabs[1]:
    st.markdown(f'<span class="step">{t("step2", L)}</span>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1.2, 1.4, 1, 1])
    _today, _week = t("today", L), t("this_week", L)
    period_raw = c1.radio(t("plan_for", L), [_today, _week], horizontal=True)
    days = 1 if period_raw == _today else 7
    period = _today if days == 1 else _week
    budget = c2.number_input(t("budget_label", L, period=period), 20, 100000, 300 if days == 1 else 2800, step=20 if days == 1 else 100,
                             key=f"budget_{days}")
    adults = c3.number_input(t("adults_label", L), 1, 10, 2)
    children = c4.number_input(t("children_label", L), 0, 10, 2)
    excluded = st.multiselect(t("exclude_label", L), list(FOODS), format_func=lambda p: LABEL[p])

    plan, s = build_plan(df, district, adults, children, budget, excluded, days=days)
    if plan is None:
        st.error(t("no_plan_error", L))
        st.stop()
    min_cost = s["total"]
    if min_cost <= budget:
        mode = "full"
    else:
        plan, s = best_for_budget(df, district, adults, children, budget, excluded, days)
        mode = "partial"

    st.markdown(f'<span class="step">{t("step3", L)}</span>', unsafe_allow_html=True)
    if mode == "full":
        st.markdown(f'<div class="banner ok">✅ {period} {t("stat_cost",L).lower()} <b>৳{s["total"]:,.0f}</b>. '
                    f'{t("stat_budget",L)}: <b>৳{s["left"]:,.0f}</b> {("অবশিষ্ট" if L=="bn" else "left")}.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="banner bad">⚠️ {period} {"এর" if L=="bn" else "fully healthy list needs"} <b>৳{min_cost:,.0f}</b>. '
                    f'৳{budget:,} {"দিয়ে" if L=="bn" else "→"} <b>{min(s["energy_pct"], s["protein_pct"])}%</b> '
                    f'{"পুষ্টি পূরণ" if L=="bn" else "of nutrition covered"}.</div>', unsafe_allow_html=True)
    used = 100 * s["total"] / budget
    st.markdown('<div class="stats">'
                + stat(t("stat_budget",L), f"৳{budget:,}", 100)
                + stat(t("stat_cost",L), f"৳{s['total']:,.0f}", used, "" if used <= 85 else "warn" if used <= 100 else "bad", f"{used:.0f}% of budget")
                + stat(t("stat_energy",L), f"{s['energy_pct']}%", s["energy_pct"], "" if s["energy_pct"] >= 95 else "warn",
                       f"{s['tot_kcal']:,.0f} of {s['need_kcal']:,.0f} kcal")
                + stat(t("stat_protein",L), f"{s['protein_pct']}%", s["protein_pct"], "" if s["protein_pct"] >= 95 else "warn",
                       f"{s['tot_protein']:,.0f} of {s['need_protein']:,.0f} g")
                + '</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="sec">{t("basket_title", L)}</div>', unsafe_allow_html=True)
    st.markdown(basket(plan), unsafe_allow_html=True)

    st.markdown(f'<div class="sec">{t("nutrition_title", L)}</div>', unsafe_allow_html=True)
    kc = {"carbs": 4 * s["tot_carbs"], "protein": 4 * s["tot_protein"], "fat": 9 * s["tot_fat"]}
    ksum = sum(kc.values()) or 1
    pc = {k: 100 * v / ksum for k, v in kc.items()}
    st.markdown('<div class="stats" style="grid-template-columns:repeat(4,1fr)">'
                + stat(t("stat_carbs",L), f"{s['tot_carbs']:,.0f} g", pc["carbs"], "c1", f"{pc['carbs']:.0f}% {t('pct_of_energy',L)}")
                + stat(t("stat_protein",L), f"{s['tot_protein']:,.0f} g", pc["protein"], "c2", f"{pc['protein']:.0f}% {t('pct_of_energy',L)}")
                + stat(t("stat_fat",L), f"{s['tot_fat']:,.0f} g", pc["fat"], "c3", f"{pc['fat']:.0f}% {t('pct_of_energy',L)}")
                + stat(t("stat_fibre",L), f"{s['tot_fibre']:,.0f} g", min(100, 100 * s["tot_fibre"] / (25 * days * (adults + 0.7 * children))), "",
                       "vs about 25 g a day per adult")
                + '</div>', unsafe_allow_html=True)
    tbl = plan[["item", "qty", "unit", "cost", "kcal", "protein", "carbs", "fat", "fibre"]].copy()
    tbl["qty"] = [qty_text(q, u) for q, u in zip(tbl["qty"], tbl["unit"])]
    tbl = tbl.drop(columns="unit").round(0)
    tbl.columns = ["Food", "Amount", "Cost ৳", "Energy kcal", "Protein g", "Carbs g", "Fat g", "Fibre g"]
    st.dataframe(tbl, hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{t('protein_chart', L)}**")
        st.bar_chart(plan.set_index("item")["protein"], color="#C62828", height=240)
    with c2:
        st.markdown(f"**{t('energy_chart', L)}**")
        st.bar_chart(plan.set_index("item")["kcal"], color="#F9A825", height=240)

    lines = [f"Bazar Bondhu - {period.lower()} list ({district})", ""]
    lines += [f"[ ] {r['item']}: {qty_text(r['qty'], r['unit'])}  (~{r['cost']:,.0f} taka)" for _, r in plan.iterrows()]
    lines += ["", f"Total: about {s['total']:,.0f} taka"]
    text = "\n".join(lines)
    d1, d2 = st.columns(2)
    d1.download_button(t("dl_txt", L), text, "bazar_list.txt", width="stretch")
    d2.download_button(t("dl_csv", L), plan.drop(columns=["product"]).to_csv(index=False), "bazar_list.csv", width="stretch")
    st.markdown(f'<div class="note">{t("planner_note", L)}</div>', unsafe_allow_html=True)

# ===================================================================
# TAB 3: NUTRITION GUIDE
# ===================================================================
with tabs[2]:
    st.markdown(f'<div class="sec">{t("nut_title", L)}</div>', unsafe_allow_html=True)
    names = NUTRIENT_NAMES[L]
    c1, c2 = st.columns(2)
    nut = c1.selectbox(t("compare_by", L), list(names), format_func=lambda n: names[n], index=1)
    view = c2.radio(t("show_view", L), [t("per_100g_view", L), t("per_10tk", L, district=district)], horizontal=True)
    recs = []
    for p, f in FOODS.items():
        price = get_price(df, p, district)[0]
        per_taka = f[nut] / price * 10                      # nutrient per ৳10 (price is per purchase unit)
        recs.append(dict(p=p, f=f, per100=f["per100"][nut], per10=per_taka))
    key = "per100" if view == t("per_100g_view", L) else "per10"
    recs.sort(key=lambda r: -r[key])
    top = recs[0]
    st.markdown(f'<div class="banner ok">🏆 Highest in {names[nut].split(" (")[0].lower()}: <b>{top["f"]["label"]}</b> '
                f'({top[key]:,.1f} {"per 100 g" if key == "per100" else "per ৳10"}).</div>', unsafe_allow_html=True)
    st.bar_chart(pd.Series({r["f"]["label"]: r[key] for r in recs}), color="#2E7D32", height=300)
    html = ""
    for r in recs:
        f = FOODS[r["p"]]
        n = f["per100"]
        html += (f'<div class="ncard"><div class="e">{pic(f["label"], f["emoji"])}</div><div><div class="t">{f["label"]} '
                 f'<span class="bn">{f["bn"]}</span></div><div class="r">{f["rich"]}</div></div>'
                 f'<div class="n">🔥 {n["kcal"]:g} kcal · 💪 {n["protein"]:g} g protein<br>🍞 {n["carbs"]:g} g carbs · 🥑 {n["fat"]:g} g fat · 🌾 {n["fibre"]:g} g fibre'
                 f'<div class="r">per 100 g</div></div></div>')
    st.markdown(html, unsafe_allow_html=True)
    st.markdown('<div class="note">Values are approximate and for raw, edible food. Replace them with the Bangladesh Food Composition Table for your final report.</div>',
                unsafe_allow_html=True)

# ===================================================================
# TAB 4: AI LAB
# ===================================================================
with tabs[3]:
    st.markdown(f'<div class="sec">🤖 {"AI ল্যাব: মেশিন কী শিখেছে" if L=="bn" else "AI Lab: what the machine learns from the price data"}</div>', unsafe_allow_html=True)
    a1, a2, a3, a4 = st.tabs([
        "🏷️ " + ("ন্যায্য মূল্য পরীক্ষা" if L=="bn" else "Fair price checker"),
        "🔮 " + ("AI মূল্য অনুমান" if L=="bn" else "AI price estimator"),
        "🗺️ " + ("বাজার অঞ্চল" if L=="bn" else "Market zones"),
        "💡 " + ("পুষ্টির খরচ" if L=="bn" else "Cost of nutrition"),
    ])

    with a1:
        _fair_intro = "বাজারে দাম বলা হয়েছে? পরীক্ষা করুন **{}** জেলায় ন্যায্য কিনা।".format(district) if L=="bn" else f"Quoted a price at the bazar? Check if it is fair for **{district}**."
        st.markdown(_fair_intro)
        c1, c2 = st.columns(2)
        fp = c1.selectbox("Item" if L=="en" else "পণ্য", list(FOODS), format_func=lambda p: LABEL[p], key="fp_item")
        e = ml.expected_price(fp, district)
        unit = FOODS[fp]["unit"]
        quoted = c2.number_input(f"Price you were quoted (৳ per {unit})", 1.0, 5000.0, float(round(e["mid"])), step=1.0)
        kind, text, z = ml.verdict(quoted, e)
        css = "ok" if kind in ("good", "fair") else "bad"
        icon = {"good": "🟢", "fair": "🟢", "high": "🟠", "very": "🔴"}[kind]
        st.markdown(f'<div class="banner {css}" style="font-size:1.1rem">{icon} <b>{text}.</b> Expected price in {district}: '
                    f'<b>৳{e["mid"]:,.0f}</b> per {unit}. Fair range: ৳{e["low"]:,.0f} to ৳{e["high"]:,.0f}.</div>', unsafe_allow_html=True)
        allp = df[df["product"] == fp]["price_bdt"]
        pct = 100 * (allp < quoted).mean()
        pos = max(0, min(100, 50 + 50 * z / 3))
        st.markdown(f'<div class="stat"><div class="lbl">Where your price sits</div>'
                    f'<div class="bar" style="margin-top:10px;position:relative"><div style="width:{pos}%"></div></div>'
                    f'<div class="sub">Cheaper than expected &larr; &rarr; More expensive than expected · higher than {pct:.0f}% of the {len(allp)} districts that report this item</div></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="note">The expected price comes from a machine-learning model that looks at the item\'s price across the country, '
                    'your division, and how expensive other items are in your district.</div>', unsafe_allow_html=True)

    with a2:
        gbr, m, ref = ml.price_model()
        _a2_intro = "কিছু জেলায় পণ্যের দাম নেই। একটি AI মডেল সেই দাম অনুমান করে।" if L=="bn" else "Some districts have no recorded price for an item. A gradient-boosting model estimates the missing prices, and the planner uses these estimates."
        st.markdown(_a2_intro)
        st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                    + stat("Model error (5-fold test)", f"{m['model_mape']:.1f}%", 100 - m["model_mape"] * 3, "", "average % off the true price")
                    + stat("Simple division median", f"{m['baseline_mape']:.1f}%", 100 - m["baseline_mape"] * 3, "warn", "the older method")
                    + stat("Prices used to train", f"{m['n']}", 100, "", "records with at least 3 districts per item")
                    + '</div>', unsafe_allow_html=True)
        est = [{"Item": LABEL[p], "Unit": FOODS[p]["unit"], "AI estimate ৳": round(v, 1)} for (d, p), v in ml.estimates().items() if d == district]
        _est_for = f"**{'অনুমানিত দাম' if L=='bn' else 'Prices estimated for'} {district}**"
        st.markdown(_est_for)
        if est:
            st.dataframe(pd.DataFrame(est), hide_index=True, width="stretch")
        else:
            st.success("Every food in the planner has a recorded price in this district, so nothing was estimated.")
        st.markdown('<div class="note">The error is measured by hiding known prices and predicting them. The gain over the simple median is small, '
                    'so treat estimates as approximate. A price <i>forecast</i> over time needs monthly price history, which this file does not have.</div>',
                    unsafe_allow_html=True)

    with a3:
        zones, sil = ml.market_zones()
        mine = zones[zones["district"] == district].iloc[0]
        st.markdown(f'<div class="banner ok">📍 {district} is in the <b>{mine["zone"]}</b>. Its prices are about '
                    f'<b>{mine["price_index"]:+.0f}%</b> compared with the national middle.</div>', unsafe_allow_html=True)
        summ = zones.groupby("zone").agg(Districts=("district", "count"), Average_price_index=("price_index", "mean")).round(1).reset_index()
        st.dataframe(summ.rename(columns={"zone": "Zone", "Average_price_index": "Avg price index %"}), hide_index=True, width="stretch")
        st.bar_chart(zones.set_index("district")["price_index"], color="#2E7D32", height=280)
        for zname in ["Lower-price zone", "Mid-price zone", "Higher-price zone"]:
            with st.expander(f"{zname}: {int((zones['zone'] == zname).sum())} districts"):
                st.write(", ".join(zones.loc[zones["zone"] == zname, "district"]))
        st.markdown(f'<div class="note">K-means clustering groups districts with similar price patterns across the 12 most reported foods (silhouette score {sil:.2f}). '
                    'Families in the same zone are good candidates for Mile Kini group buying.</div>', unsafe_allow_html=True)

    with a4:
        base_plan, base_s = build_plan(df, district, adults, children, 1e9, excluded, days=days)
        sh = base_s["shadow"]
        _a4_intro = f"আপনার পরিবারের জন্য প্রতি অতিরিক্ত পুষ্টির খরচ কত? ({period.lower()} এর জন্য)" if L=="bn" else f"What does each extra bit of nutrition cost your family for {period.lower()}? This comes from the optimizer's shadow prices."
        st.markdown(_a4_intro)
        st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                    + stat("Extra 100 kcal energy", f"৳{sh['kcal100']:.2f}", 100)
                    + stat("Extra 10 g protein", f"৳{sh['protein10']:.2f}", 100)
                    + stat("Healthy list for you", f"৳{base_s['total']:,.0f}", 100, "", f"for {period.lower()}")
                    + '</div>', unsafe_allow_html=True)
        _, add_a = build_plan(df, district, adults + 1, children, 1e9, excluded, days=days)
        _, add_c = build_plan(df, district, adults, children + 1, 1e9, excluded, days=days)
        st.markdown(f'<div class="banner ok">👨 One more adult adds about <b>৳{add_a["total"] - base_s["total"]:,.0f}</b> for {period.lower()} '
                    f'(about ৳{(add_a["total"] - base_s["total"]) * 30 / days:,.0f} a month). '
                    f'🧒 One more child adds about <b>৳{add_c["total"] - base_s["total"]:,.0f}</b> '
                    f'(about ৳{(add_c["total"] - base_s["total"]) * 30 / days:,.0f} a month).</div>', unsafe_allow_html=True)

# ===================================================================
# TAB 5: ADVANCED AI
# ===================================================================
with tabs[4]:
    st.markdown(f'<div class="sec">{t("adv_title", L)}</div>', unsafe_allow_html=True)
    # Friendly feature overview cards
    _adv_intro = "Seven AI models trained on your price data — pick any tab below to explore." if L == "en" else "সাতটি AI মডেল আপনার দামের তথ্য থেকে শিখেছে — নিচের যেকোনো ট্যাব বেছে নিন।"
    st.markdown(f"""<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px">
      <div style="background:#fff;border-radius:20px;padding:18px 16px;border:1.5px solid #E2F0DC;text-align:center">
        <div style="font-size:2rem">🔍</div>
        <div style="font-weight:700;font-size:.85rem;color:#14532D;margin:8px 0 4px">{"অসামঞ্জস্য শনাক্ত" if L=="bn" else "Anomaly Detector"}</div>
        <div style="font-size:.72rem;color:#6B8560">{"অস্বাভাবিক দাম চিহ্নিত করে" if L=="bn" else "Flags unusual prices"}</div>
      </div>
      <div style="background:#fff;border-radius:20px;padding:18px 16px;border:1.5px solid #E2F0DC;text-align:center">
        <div style="font-size:2rem">📈</div>
        <div style="font-weight:700;font-size:.85rem;color:#14532D;margin:8px 0 4px">{"মূল্য পূর্বাভাস" if L=="bn" else "Price Forecast"}</div>
        <div style="font-size:.72rem;color:#6B8560">{"পরের মাসের দাম" if L=="bn" else "Next month's prices"}</div>
      </div>
      <div style="background:#fff;border-radius:20px;padding:18px 16px;border:1.5px solid #E2F0DC;text-align:center">
        <div style="font-size:2rem">🧠</div>
        <div style="font-weight:700;font-size:.85rem;color:#14532D;margin:8px 0 4px">{"নিউরাল নেটওয়ার্ক" if L=="bn" else "Neural Network"}</div>
        <div style="font-size:.72rem;color:#6B8560">{"দাম প্যাটার্ন শেখে" if L=="bn" else "Learns price patterns"}</div>
      </div>
      <div style="background:#fff;border-radius:20px;padding:18px 16px;border:1.5px solid #E2F0DC;text-align:center">
        <div style="font-size:2rem">🎯</div>
        <div style="font-weight:700;font-size:.85rem;color:#14532D;margin:8px 0 4px">{"স্মার্ট ডায়েট" if L=="bn" else "Smart Diet (RL)"}</div>
        <div style="font-size:.72rem;color:#6B8560">{"বৈচিত্র্যময় খাদ্য পরিকল্পনা" if L=="bn" else "Varied meal planning"}</div>
      </div>
    </div>""", unsafe_allow_html=True)
    b1, b2, b3, b4, b5, b6, b7 = st.tabs([
        t("sub_anomaly",L), t("sub_forecast",L), t("sub_neural",L),
        t("sub_recommender",L), t("sub_rl",L), t("sub_receipt",L), t("sub_alerts",L)])

    # ---------- 1. ANOMALY DETECTOR ----------
    with b1:
        st.markdown("The **Isolation Forest** algorithm learns normal price patterns per product, "
                     "then flags prices that look unusual — helping detect data errors or market manipulation.")
        anomalies = ml_advanced.detect_anomalies()
        if anomalies.empty:
            st.success("No anomalies found — the price data looks clean!")
        else:
            n_anom = len(anomalies)
            n_prod = anomalies["product"].nunique()
            st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                        + stat("Anomalies found", str(n_anom), min(100, n_anom * 10), "warn")
                        + stat("Products affected", str(n_prod), min(100, n_prod * 20))
                        + stat("Detection model", "Isolation Forest", 100)
                        + '</div>', unsafe_allow_html=True)
            show_df = anomalies[["product", "district", "price_bdt", "median_price", "pct_off", "direction"]].copy()
            show_df.columns = ["Product", "District", "Price ৳", "Median ৳", "% Off", "Direction"]
            st.dataframe(show_df.round(1), hide_index=True, width="stretch")
            st.bar_chart(anomalies.groupby("product").size().sort_values(ascending=False), color="#C62828", height=250)

        st.markdown("---")
        st.markdown("**🧪 Check a price yourself**")
        c1, c2 = st.columns(2)
        chk_prod = c1.selectbox("Product", list(FOODS), format_func=lambda p: LABEL[p], key="anom_prod")
        chk_price = c2.number_input("Price you saw (৳)", 1.0, 5000.0, 50.0, step=1.0, key="anom_price")
        result = ml_advanced.check_user_price(chk_prod, chk_price)
        icon = "🔴" if result["is_anomaly"] else "🟢"
        css_cls = "bad" if result["is_anomaly"] else "ok"
        st.markdown(f'<div class="banner {css_cls}">{icon} <b>{result["message"]}</b> '
                     f'(z-score: {result["z"]:.2f})</div>', unsafe_allow_html=True)
        st.markdown('<div class="note">The Isolation Forest is trained on all price records per product. '
                     'A z-score beyond ±2.5 flags an anomaly. Crowdsourced price checking helps keep data honest.</div>',
                     unsafe_allow_html=True)

    # ---------- 2. PRICE FORECAST ----------
    with b2:
        st.markdown("A **Ridge regression** model with **seasonal features** (sin/cos of month) "
                     "learns price trends per product and predicts next month's price.")
        forecasts = ml_advanced.price_forecasts()
        if not forecasts:
            st.info("Not enough historical data to forecast.")
        else:
            fc_rows = []
            for p, f in forecasts.items():
                fc_rows.append(dict(Product=f["label"], Current=f"৳{f['current']:,.0f}",
                                    Predicted=f"৳{f['predicted']:,.0f}", Trend=f["direction"],
                                    Change=f"{f['trend_pct']:+.1f}%", Cheapest=f["cheapest_month"],
                                    Records=f["n"]))
            st.dataframe(pd.DataFrame(fc_rows), hide_index=True, width="stretch")

            rising = [f for f in forecasts.values() if f["trend_pct"] > 2]
            falling = [f for f in forecasts.values() if f["trend_pct"] < -2]
            stable = [f for f in forecasts.values() if -2 <= f["trend_pct"] <= 2]
            st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                        + stat("📈 Rising", str(len(rising)), len(rising) * 20, "warn" if rising else "")
                        + stat("📉 Falling", str(len(falling)), len(falling) * 20)
                        + stat("➡️ Stable", str(len(stable)), len(stable) * 20)
                        + '</div>', unsafe_allow_html=True)

            chart_data = pd.DataFrame({f["label"]: [f["current"], f["predicted"]]
                                        for _, f in list(forecasts.items())[:12]},
                                       index=["Current", "Predicted"])
            st.bar_chart(chart_data.T, height=280, color=["#2E7D32", "#FF9800"])
            st.markdown('<div class="note">Forecasts use Ridge regression with month-number (trend) and sin/cos features '
                         '(seasonality). With limited monthly snapshots, treat as directional guidance.</div>',
                         unsafe_allow_html=True)

    # ---------- 3. NEURAL NETWORK ----------
    with b3:
        st.markdown("A **3-layer neural network** (MLPRegressor) learns price patterns across all products, "
                     "districts, and divisions simultaneously — capturing relationships no simpler model can.")
        with st.spinner("Training neural network (first time only)…"):
            _, _, _, _, _, nn_metrics = ml_advanced.neural_price_model()

        st.markdown('<div class="stats" style="grid-template-columns:repeat(4,1fr)">'
                    + stat("Architecture", nn_metrics["arch"], 100)
                    + stat("Test error (MAPE)", f'{nn_metrics["mape"]:.1f}%', 100 - nn_metrics["mape"] * 3)
                    + stat("Training samples", str(nn_metrics["n"]), 100)
                    + stat("Products × Districts", f'{nn_metrics["n_products"]} × {nn_metrics["n_districts"]}', 100)
                    + '</div>', unsafe_allow_html=True)

        if nn_metrics["loss_curve"]:
            st.markdown("**Training loss curve**")
            st.line_chart(pd.Series(nn_metrics["loss_curve"], name="Loss"), color="#2E7D32", height=200)

        st.markdown("---")
        st.markdown("**🔮 Predict a price with the neural network**")
        c1, c2 = st.columns(2)
        nn_prod = c1.selectbox("Product", list(FOODS), format_func=lambda p: LABEL[p], key="nn_prod")
        _nn_districts = sorted(df["district"].unique().tolist())
        nn_dist = c2.selectbox("District", _nn_districts, key="nn_dist",
                                index=_nn_districts.index(district)
                                if district in _nn_districts else 0)
        nn_pred = ml_advanced.neural_predict(nn_prod, nn_dist)
        actual = get_price(df, nn_prod, nn_dist)
        if nn_pred:
            c1, c2, c3 = st.columns(3)
            c1.metric("Neural Net prediction", f"৳{nn_pred:,.1f}")
            c2.metric("Actual / fallback price", f"৳{actual[0]:,.1f}")
            diff_pct = (nn_pred - actual[0]) / actual[0] * 100
            c3.metric("Difference", f"{diff_pct:+.1f}%")

        st.markdown("---")
        st.markdown("**🗺️ Product embeddings (t-SNE)**")
        st.markdown("The neural network learns hidden representations. Products that are priced similarly "
                     "across districts cluster together.")
        emb_df = ml_advanced.product_embeddings_2d()
        if not emb_df.empty:
            st.scatter_chart(emb_df, x="x", y="y", color="group", height=350)
            st.dataframe(emb_df[["label", "group", "x", "y"]].rename(
                columns={"label": "Product", "group": "Group", "x": "Dim 1", "y": "Dim 2"}).round(2),
                hide_index=True, width="stretch")
        st.markdown('<div class="note">Embeddings are extracted from the first hidden layer (32 neurons) '
                     'and reduced to 2D via t-SNE. Foods in the same cluster have similar pricing behaviour.</div>',
                     unsafe_allow_html=True)

    # ---------- 4. MEAL RECOMMENDER ----------
    with b4:
        st.markdown("**Content-based filtering** uses cosine similarity on nutrition profiles. "
                     "When you exclude a food, the AI finds the most nutritionally similar alternatives.")
        rec_excluded = st.multiselect("🚫 Foods you want to replace", list(FOODS),
                                       format_func=lambda p: LABEL[p], key="rec_excl")
        if rec_excluded:
            alternatives = find_alternatives(rec_excluded, district, df)
            for group in alternatives:
                st.markdown(f'<div class="sec">{group["excluded_emoji"]} Replacing '
                             f'<b>{group["excluded_label"]}</b></div>', unsafe_allow_html=True)
                for alt in group["alternatives"]:
                    sim_bar = int(alt["similarity"])
                    price_note = f'৳{alt["price"]:,.0f}/{alt["unit"]}'
                    saving = f' — {alt["savings_pct"]:+.0f}% vs original' if alt["savings_pct"] != 0 else ""
                    st.markdown(
                        f'<div class="swap"><div>'
                        f'<div class="l">{alt["emoji"]} {alt["label"]}</div>'
                        f'<div class="s">{alt["rich"]} · {price_note}{saving}</div>'
                        f'</div>'
                        f'<div class="save" style="background:{"#2E7D32" if sim_bar>=80 else "#F57C00" if sim_bar>=60 else "#78909C"}">'
                        f'{sim_bar}% match</div></div>', unsafe_allow_html=True)
        else:
            st.info("Select one or more foods above to see AI-powered alternatives.")
        st.markdown('<div class="note">Similarity is based on cosine distance of [kcal, protein, carbs, fat, fibre] '
                     'vectors normalised per 100 g. A higher score means a closer nutritional match.</div>',
                     unsafe_allow_html=True)

    # ---------- 5. RL DIET PLANNER ----------
    with b5:
        st.markdown(t("rl_intro", L))
        c1, c2, c3, c4 = st.columns([1.2, 1.4, 1, 1])
        _rl_today, _rl_week = t("today", L), t("this_week", L)
        rl_period_raw = c1.radio(t("rl_period", L), [_rl_today, _rl_week], horizontal=True, key="rl_period")
        rl_days = 1 if rl_period_raw == _rl_today else 7
        rl_period = _rl_today if rl_days == 1 else _rl_week
        rl_budget = c2.number_input(t("rl_budget_lbl", L, period=rl_period), 20, 100000,
                                     300 if rl_days == 1 else 2800, step=20 if rl_days == 1 else 100,
                                     key="rl_budget")
        rl_adults = c3.number_input(t("adults_label", L), 1, 10, 2, key="rl_adults")
        rl_children = c4.number_input(t("children_label", L), 0, 10, 2, key="rl_children")
        rl_excluded = st.multiselect(t("rl_exclude", L), list(FOODS),
                                      format_func=lambda p: LABEL[p], key="rl_excl")
        rl_episodes = st.slider(t("rl_episodes", L), 50, 1000, 300, step=50, key="rl_eps")

        if st.button(t("rl_train_btn", L), type="primary", key="rl_go"):
            with st.spinner(f"Running {rl_episodes} training episodes…"):
                rl_plan, rl_s, rl_hist = varied_diet_plan(
                    df, district, rl_adults, rl_children, rl_budget, rl_excluded, rl_days, rl_episodes)
            if rl_plan is None or rl_plan.empty:
                st.error(t("rl_no_plan", L))
            else:
                st.markdown('<div class="stats" style="grid-template-columns:repeat(4,1fr)">'
                            + stat(t("stat_cost",L), f'৳{rl_s["total"]:,.0f}', min(100, 100 * rl_s["total"] / rl_budget))
                            + stat(t("stat_energy",L), f'{rl_s["energy_pct"]}%', rl_s["energy_pct"],
                                   "" if rl_s["energy_pct"] >= 90 else "warn")
                            + stat(t("stat_protein",L), f'{rl_s["protein_pct"]}%', rl_s["protein_pct"],
                                   "" if rl_s["protein_pct"] >= 90 else "warn")
                            + stat(t("stat_variety",L), f'{rl_s["variety_count"]}/{rl_s["total_foods"]} ' + ("খাবার" if L=="bn" else "foods"),
                                   rl_s["variety_pct"])
                            + '</div>', unsafe_allow_html=True)

                st.markdown(f'<div class="sec">{t("rl_basket", L)}</div>', unsafe_allow_html=True)
                st.markdown(basket(rl_plan), unsafe_allow_html=True)

                st.markdown(f"**{t('rl_reward', L)}**")
                st.line_chart(pd.Series(rl_hist, name="Reward"), color="#2E7D32", height=200)

                # Day-by-day breakdown
                daily = split_into_days(rl_plan, rl_days)
                _day_names = DAY_NAMES[L]
                if daily and rl_days > 1:
                    st.markdown(f'<div class="sec">{t("rl_dayplan", L)}</div>', unsafe_allow_html=True)
                    for day_info in daily:
                        _dname = _day_names[(day_info["day"] - 1) % 7]
                        with st.expander(f"📅 {_dname} ({('দিন' if L=='bn' else 'Day')} {day_info['day']}) — ৳{day_info['total_cost']:,.0f}"):
                            day_df = pd.DataFrame(day_info["items"])
                            if not day_df.empty:
                                _food_lbl = "খাবার" if L == "bn" else "Food"
                                _amt_lbl  = "পরিমাণ" if L == "bn" else "Amount"
                                _cost_lbl = "খরচ ৳" if L == "bn" else "Cost ৳"
                                _grp_lbl  = "গ্রুপ" if L == "bn" else "Group"
                                display_df = day_df[["item", "qty", "unit", "cost", "group"]].copy()
                                display_df.columns = [_food_lbl, _amt_lbl, "Unit", _cost_lbl, _grp_lbl]
                                st.dataframe(display_df, hide_index=True, use_container_width=True)

                # Compare with LP
                lp_plan, lp_s = build_plan(df, district, rl_adults, rl_children, rl_budget, rl_excluded, days=rl_days)
                if lp_plan is not None:
                    c1, c2 = st.columns(2)
                    c1.markdown(f"**{t('rl_lp_title', L)}**")
                    c1.metric(t("rl_cost", L), f"৳{lp_s['total']:,.0f}")
                    c1.metric(t("rl_foods_used", L), f"{len(lp_plan)}")
                    c2.markdown(f"**{t('rl_rl_title', L)}**")
                    c2.metric(t("rl_cost", L), f"৳{rl_s['total']:,.0f}")
                    c2.metric(t("rl_foods_used", L), f"{rl_s['variety_count']}")
        st.markdown(f'<div class="note">{t("rl_note", L)}</div>', unsafe_allow_html=True)

    # ---------- 6. RECEIPT SCANNER ----------
    with b6:
        st.markdown("Enter prices from your bazar receipt. The AI matches product names using "
                     "**Banglish-aware search** and checks each price against the anomaly detector.")
        img = st.file_uploader("📸 Upload receipt photo (optional — for reference while typing)",
                                type=["jpg", "jpeg", "png"], key="receipt_img")
        if img:
            st.image(img, width=300, caption="Your receipt")
            st.info("Read prices from the receipt and enter them below.")

        st.markdown(t("enter_items", L))
        n_items = st.number_input(t("num_items", L), 1, 20, 3, key="n_receipt")
        receipt_results = []
        for i in range(int(n_items)):
            c1, c2 = st.columns([3, 1])
            name = c1.text_input(f"{'পণ্য' if L=='bn' else 'Item'} {i+1}", key=f"ri_{i}",
                                  placeholder=t("item_name_ph", L))
            price = c2.number_input(t("price_label", L), min_value=0.0, step=1.0, key=f"rp_{i}")
            if name and price > 0:
                hits = ml.smart_search(name)
                if hits:
                    match_prod = max(hits, key=hits.get)
                    match_score = hits[match_prod]
                    match_label = FOODS[match_prod]["label"] if match_prod in FOODS else match_prod
                    check = ml_advanced.check_user_price(match_prod, price)
                    receipt_results.append(dict(
                        input=name, matched=match_label, product=match_prod,
                        score=round(match_score * 100), price=price, **check))
                else:
                    receipt_results.append(dict(
                        input=name, matched="(no match)", product=None,
                        score=0, price=price, is_anomaly=False, z=0,
                        message="Could not match to a known product."))
        if receipt_results:
            st.markdown(f'<div class="sec">{t("matched_results", L)}</div>', unsafe_allow_html=True)
            for item in receipt_results:
                icon = "🔴" if item.get("is_anomaly") else "🟢"
                match_info = f' (match: {item["score"]}%)' if item["score"] else ""
                st.markdown(
                    f'<div class="swap"><div>'
                    f'<div class="l">{item["input"]} → <b>{item["matched"]}</b>{match_info}</div>'
                    f'<div class="s">৳{item["price"]:g} — {item["message"]}</div>'
                    f'</div><div class="save" style="background:{"#C62828" if item.get("is_anomaly") else "#2E7D32"}">'
                    f'{icon}</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="note">Product matching uses TF-IDF character n-grams trained on Bangla, '
                     'Banglish, and English names. Anomaly detection uses the same z-score model from the anomaly tab.</div>',
                     unsafe_allow_html=True)

    # ---------- 7. PRICE ALERTS ----------
    with b7:
        st.markdown(t("alerts_intro", L))
        alerts = ml_advanced.price_alerts()
        if not alerts:
            st.success(t("no_alerts", L))
        else:
            _all_d = t("all_districts", L)
            alert_district = st.selectbox(t("filter_district", L),
                                           [_all_d] + sorted(df["district"].unique().tolist()),
                                           key="alert_dist")
            filtered = alerts if alert_district == _all_d else [a for a in alerts if a["district"] == alert_district]

            critical = [a for a in filtered if a["severity"] == "critical"]
            high     = [a for a in filtered if a["severity"] == "high"]
            medium   = [a for a in filtered if a["severity"] == "medium"]
            st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                        + stat(t("critical_lbl",L), str(len(critical)), min(100, len(critical) * 25), "bad" if critical else "")
                        + stat(t("high_lbl",L),     str(len(high)),     min(100, len(high) * 15),     "warn" if high else "")
                        + stat(t("medium_lbl",L),   str(len(medium)),   min(100, len(medium) * 10))
                        + '</div>', unsafe_allow_html=True)

            _vs_med = t("vs_median", L)
            for a in filtered[:20]:
                sev_color = {"critical": "#C62828", "high": "#F57C00", "medium": "#FBC02D"}[a["severity"]]
                sev_lbl   = {"critical": t("critical_lbl",L).replace("🔴 ",""), "high": t("high_lbl",L).replace("🟠 ",""), "medium": t("medium_lbl",L).replace("🟡 ","")}[a["severity"]]
                st.markdown(
                    f'<div class="swap"><div>'
                    f'<div class="l">{a["direction"]} {a["label"]} — {a["district"]}</div>'
                    f'<div class="s">৳{a["price"]:g} {_vs_med} ৳{a["national_median"]:g} '
                    f'({a["pct_diff"]:+.1f}%) · z = {a["z_score"]:.2f}</div>'
                    f'</div><div class="save" style="background:{sev_color}">{sev_lbl.upper()}</div></div>',
                    unsafe_allow_html=True)
            if len(filtered) > 20:
                st.caption(t("showing_of", L, n=len(filtered)))
        st.markdown(f'<div class="note">{t("alerts_note", L)}</div>', unsafe_allow_html=True)

# ===================================================================
# TAB 6: MORE TOOLS
# ===================================================================
with tabs[5]:
    t1, t2, t3, t4, t5, t6 = st.tabs([t("sub_swaps",L), t("sub_shock",L), t("sub_milekini",L), t("sub_cheapest",L), t("sub_units",L), t("sub_data",L)])
    month = 30 / days

    with t1:
        ideas = swap_ideas(df, plan, district, excluded)
        if not ideas:
            st.info(t("no_swaps", L))
        _buy_lbl    = "কিনুন" if L == "bn" else "Buy"
        _instead    = "এর পরিবর্তে" if L == "bn" else "instead"
        _save_lbl   = "সাশ্রয়" if L == "bn" else "Save"
        for i in ideas:
            st.markdown(f'<div class="swap"><div><div class="l">{i["from_emoji"]} {i["from_item"]} &rarr; {i["to_emoji"]} {i["to_item"]}</div>'
                        f'<div class="s">{_buy_lbl} {qty_text(i["qty"], i["unit"])} {i["to_item"]} {_instead} ({i["basis"]}). ৳{i["old_cost"]:,} &rarr; ৳{i["new_cost"]:,}</div></div>'
                        f'<div class="save">{_save_lbl} ৳{i["saving"]:,}</div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="note">{t("swaps_note", L)}</div>', unsafe_allow_html=True)

    with t2:
        c1, c2 = st.columns(2)
        _all_items = "সব পণ্য" if L == "bn" else "All items"
        target = c1.selectbox(t("shock_item", L), [_all_items] + list(FOODS), format_func=lambda p: p if p == _all_items else LABEL[p])
        rise = c2.slider(t("price_rise", L), 0, 50, 20)
        change = {p: 1 + rise / 100 for p in FOODS} if target == _all_items else {target: 1 + rise / 100}
        base_plan, base_s = build_plan(df, district, adults, children, budget, excluded, days=days)
        new_plan, ns = build_plan(df, district, adults, children, budget, excluded, change, days)
        same = float((base_plan["qty"] * base_plan["price"] * base_plan["product"].map(lambda p: change.get(p, 1))).sum())
        a, b, c = st.columns(3)
        a.metric(t("cost_now", L), f"৳{base_s['total']:,.0f}")
        b.metric(t("same_new_prices", L), f"৳{same:,.0f}", f"+৳{same - base_s['total']:,.0f}", delta_color="inverse")
        c.metric(t("replanned", L), f"৳{ns['total']:,.0f}", f"+৳{ns['total'] - base_s['total']:,.0f}", delta_color="inverse")
        st.markdown(f'<div class="banner ok">After re-planning you pay about <b>৳{(ns["total"] - base_s["total"]) * month:,.0f} more a month</b>, '
                    f'which is ৳{(same - ns["total"]) * month:,.0f} less than changing nothing.</div>', unsafe_allow_html=True)
        st.markdown(basket(new_plan), unsafe_allow_html=True)

    with t3:
        st.markdown(f'<div class="note" style="margin:0 0 10px">{t("milekini_note", L)}</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        n = c1.slider(t("nearby_fam", L), 2, 20, 4)
        d = c2.slider(t("bulk_discount", L), 0, 20, 8)
        r = mile_kini(s["total"], n, d)
        _fam_lbl = "পরিবারের জন্য পরিমাণ" if L == "bn" else f"Amount for {n} families"
        st.markdown('<div class="stats" style="grid-template-columns:repeat(3,1fr)">'
                    + stat(t("retail_total",L), f"৳{r['retail']:,}", 100)
                    + stat(t("joint_order",L),  f"৳{r['bulk']:,}",   100 - d)
                    + stat(t("saving_month",L),  f"৳{r['saving_per_family'] * month:,.0f}", d * 4)
                    + '</div>', unsafe_allow_html=True)
        joint = plan[["item", "qty", "unit"]].copy()
        joint["qty"] = [qty_text(q * n, u) for q, u in zip(joint["qty"], joint["unit"])]
        joint = joint.drop(columns="unit")
        joint.columns = ["Item", _fam_lbl]
        st.dataframe(joint, hide_index=True, width="stretch")

    with t4:
        dc = cached_district_costs(df, adults, children, tuple(excluded), days)
        rank = int(dc.index[dc["district"] == district][0]) + 1
        _cheap_lbl = "সবচেয়ে সস্তা" if L == "bn" else "Cheapest"
        _expen_lbl = "সবচেয়ে দামী" if L == "bn" else "Most expensive"
        _rank_of   = "র‌্যাংক" if L == "bn" else "ranks"
        _cheapest10 = "সেরা ১০ সস্তা জেলা" if L == "bn" else "10 cheapest districts"
        _by_div    = "বিভাগ অনুযায়ী (গড়)" if L == "bn" else "By division (average)"
        st.markdown(f'<div class="banner ok">📍 {district} {_rank_of} <b>{rank} of {len(dc)}</b> (1 = {_cheap_lbl.lower()}). {_cheap_lbl}: <b>{dc.iloc[0]["district"]}</b> '
                    f'(৳{dc.iloc[0]["cost"]:,.0f}). {_expen_lbl}: <b>{dc.iloc[-1]["district"]}</b> (৳{dc.iloc[-1]["cost"]:,.0f}).</div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        a.markdown(f"**{_cheapest10}**"); a.bar_chart(dc.head(10).set_index("district")["cost"], color="#2E7D32", height=300)
        b.markdown(f"**{_by_div}**"); b.bar_chart(dc.groupby("division")["cost"].mean().round().sort_values(), color="#66BB6A", height=300)
        st.markdown(f'<div class="note">{t("cheapest_note", L)}</div>', unsafe_allow_html=True)

    with t5:
        a, b = st.columns(2)
        qty = a.number_input(t("amount_label", L), 0.0, 1000.0, 1.0)
        unit = b.selectbox(t("local_unit", L), list(LOCAL_UNITS))
        base, factor = LOCAL_UNITS[unit]
        st.markdown(f'<div class="banner ok" style="font-size:1.1rem">{qty:g} {unit} = <b>{qty * factor:g} {base}</b></div>', unsafe_allow_html=True)
        rows_u = [{"Item": LABEL[r["product"]], "৳ per kg": r["price"], "৳ per ser": round(r["price"] * 0.9331, 1),
                   "৳ per pao": round(r["price"] * 0.2333, 1), "৳ per maund": round(r["price"] * 37.32)}
                  for _, r in plan[plan["unit"] == "kg"].iterrows()]
        st.dataframe(pd.DataFrame(rows_u), hide_index=True, width="stretch")
        st.markdown(f'<div class="note">{t("units_note", L)}</div>', unsafe_allow_html=True)

    with t6:
        st.markdown(f'<div class="sec">{t("data_title", L)}</div>', unsafe_allow_html=True)
        st.write(t("data_records", L, n=len(df), districts=df["district"].nunique(), products=df["product"].nunique()))

        st.markdown("---")
        st.markdown(f'<div class="sec">{t("upload_title", L)}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="note">{t("upload_note", L)}</div>', unsafe_allow_html=True)

        uploaded = st.file_uploader(t("upload_btn", L), type=["csv"], key="csv_upload")
        if uploaded is not None:
            try:
                new_df = pd.read_csv(uploaded, parse_dates=["price_date"])
                required = {"division", "district", "category", "product", "unit", "price_bdt", "price_date", "markets"}
                missing = required - set(new_df.columns)
                if missing:
                    st.error(f"❌ Missing required columns: {', '.join(sorted(missing))}")
                elif len(new_df) == 0:
                    st.error("❌ The uploaded file is empty.")
                else:
                    st.markdown(f'<div class="banner ok">✅ Valid CSV: <b>{len(new_df)}</b> records, '
                                f'<b>{new_df["district"].nunique()}</b> districts, '
                                f'<b>{new_df["product"].nunique()}</b> products.</div>',
                                unsafe_allow_html=True)

                    preview = new_df.head(5)
                    st.markdown("**Preview (first 5 rows):**")
                    st.dataframe(preview, hide_index=True, use_container_width=True)

                    c1, c2 = st.columns(2)
                    _replace = t("replace_all", L)
                    _append  = t("append_mode", L)
                    mode = c1.radio(t("upload_mode", L), [_replace, _append], horizontal=True)

                    if c2.button(t("save_btn", L), type="primary"):
                        import shutil
                        from data import CSV_PATH
                        backup_path = CSV_PATH.replace(".csv", "_backup.csv")
                        try:
                            shutil.copy2(CSV_PATH, backup_path)
                            st.caption(f"📁 Backup saved to {backup_path}")
                        except FileNotFoundError:
                            pass

                        if mode == _append:
                            combined = pd.concat([df, new_df], ignore_index=True)
                            combined.to_csv(CSV_PATH, index=False)
                            st.success(f"✅ Appended {len(new_df)} records. Total: {len(combined)} records.")
                        else:
                            new_df.to_csv(CSV_PATH, index=False)
                            st.success(f"✅ Replaced data with {len(new_df)} records.")

                        st.cache_data.clear()
                        st.cache_resource.clear()
                        st.rerun()
            except Exception as e:
                st.error(f"❌ Error reading CSV: {e}")

        st.markdown("---")
        st.markdown(f"**{t('data_browser', L)}**")
        st.dataframe(df.sort_values(["district", "product"]), hide_index=True, width="stretch")

        st.download_button(t("dl_data", L),
                          df.to_csv(index=False),
                          "bazarbondhu_prices.csv",
                          "text/csv",
                          use_container_width=True)