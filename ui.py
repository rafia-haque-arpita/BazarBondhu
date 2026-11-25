import base64
import os

CSS = """
<style>
/* ═══════════════════════════════════════════════
   FONTS — system stack (works offline)
   ═══════════════════════════════════════════════ */
html, body, [class*="css"], .stMarkdown, button, input, textarea, select {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans Bengali',
               Roboto, Oxygen, Ubuntu, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}

/* ═══════════════════════════════════════════════
   GLOBAL BACKGROUND & RESET
   ═══════════════════════════════════════════════ */
.stApp, .main {
  background: #F7FAF5 !important;
}
#MainMenu, footer, header[data-testid="stHeader"],
section[data-testid="stSidebar"],
div[data-testid="stSidebarCollapsedControl"] { display: none; }
.block-container { padding-top: .6rem; max-width: 1180px; }

::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #B5D4B0; border-radius: 99px; }

/* ═══════════════════════════════════════════════
   TOP BAR
   ═══════════════════════════════════════════════ */
.topbar {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px; padding: 8px 0;
}
.brand {
  font-size: 1.6rem; font-weight: 900; letter-spacing: -0.03em;
  background: linear-gradient(135deg, #166534 0%, #16A34A 100%);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}

/* ═══════════════════════════════════════════════
   HERO — warm, welcoming, food-app feel
   ═══════════════════════════════════════════════ */
.hero {
  background: linear-gradient(135deg, #14532D 0%, #166534 40%, #16A34A 75%, #22C55E 100%);
  border-radius: 32px; padding: 56px 52px 50px; color: #fff;
  margin-bottom: 30px; position: relative; overflow: hidden;
  box-shadow: 0 20px 60px rgba(22,101,52,.35), 0 4px 20px rgba(22,101,52,.15);
}
/* floating food emoji decoration */
.hero::before {
  content: '🥦 🥕 🍅 🌽 🥚 🍗 🫚 🧅';
  position: absolute; top: 18px; right: 24px;
  font-size: 1.6rem; opacity: 0.22; letter-spacing: 10px;
  pointer-events: none; white-space: nowrap;
}
/* glow blob */
.hero::after {
  content: ''; position: absolute; bottom: -50%; left: -10%;
  width: 500px; height: 500px;
  background: radial-gradient(circle, rgba(74,222,128,.18) 0%, transparent 65%);
  border-radius: 50%; pointer-events: none;
}
.hero-badge {
  display: inline-block; position: relative; z-index: 1;
  background: rgba(255,255,255,.14); backdrop-filter: blur(8px);
  border: 1px solid rgba(255,255,255,.22);
  padding: 6px 18px; border-radius: 999px;
  font-size: .72rem; font-weight: 700; letter-spacing: .08em;
  text-transform: uppercase; margin-bottom: 18px;
}
.hero h1 {
  margin: 0; font-size: 3rem; font-weight: 900; color: #fff;
  letter-spacing: -0.04em; line-height: 1.05; position: relative; z-index: 1;
}
.hero p {
  margin: 16px 0 26px; font-size: 1.08rem; opacity: .88;
  max-width: 560px; line-height: 1.75; font-weight: 400;
  position: relative; z-index: 1;
}
.chip {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(255,255,255,.13); backdrop-filter: blur(8px);
  border: 1px solid rgba(255,255,255,.22);
  padding: 8px 18px; border-radius: 999px;
  font-size: .82rem; font-weight: 600;
  margin: 0 8px 10px 0; position: relative; z-index: 1;
  cursor: default;
}

/* ═══════════════════════════════════════════════
   STEP BADGE
   ═══════════════════════════════════════════════ */
.step {
  display: inline-flex; align-items: center; gap: 7px;
  background: linear-gradient(135deg, #DCFCE7, #BBF7D0);
  color: #14532D; font-weight: 800; border-radius: 999px;
  padding: 6px 20px; font-size: .78rem;
  margin-bottom: 12px; letter-spacing: .02em;
  box-shadow: 0 2px 10px rgba(34,197,94,.15);
}

/* ═══════════════════════════════════════════════
   SECTION HEADERS
   ═══════════════════════════════════════════════ */
.sec {
  font-size: 1.2rem; font-weight: 800; margin: 26px 0 16px;
  color: #14532D; letter-spacing: -0.02em;
  display: flex; align-items: center; gap: 10px;
}
.sec::after {
  content: ''; flex: 1; height: 2px;
  background: linear-gradient(90deg, #86EFAC, transparent 80%);
  border-radius: 2px;
}

/* ═══════════════════════════════════════════════
   STAT CARDS — colourful, friendly
   ═══════════════════════════════════════════════ */
.stats {
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 14px; margin-bottom: 20px;
}
.stat {
  background: #fff; border-radius: 22px; padding: 22px 22px 18px;
  border: 1.5px solid #E2F0DC;
  box-shadow: 0 1px 4px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.03);
  position: relative; overflow: hidden;
  transition: transform .2s ease, box-shadow .2s ease;
}
.stat:hover {
  transform: translateY(-4px);
  box-shadow: 0 10px 36px rgba(0,0,0,.09);
}
.stat::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 4px;
  background: linear-gradient(90deg, #16A34A, #4ADE80, #86EFAC);
  border-radius: 22px 22px 0 0;
}
.stat .lbl {
  color: #6B8560; font-size: .7rem; text-transform: uppercase;
  letter-spacing: .08em; font-weight: 700;
}
.stat .val {
  font-size: 1.9rem; font-weight: 900; color: #0F172A;
  margin: 8px 0 12px; letter-spacing: -0.04em; line-height: 1;
}
.stat .sub { color: #8BA585; font-size: .72rem; margin-top: 8px; line-height: 1.4; }

/* ═══════════════════════════════════════════════
   PROGRESS BARS
   ═══════════════════════════════════════════════ */
.bar {
  height: 7px; background: #E4EFE0; border-radius: 99px; overflow: hidden;
}
.bar > div {
  height: 100%; border-radius: 99px;
  background: linear-gradient(90deg, #16A34A, #4ADE80);
  transition: width .7s cubic-bezier(.4,0,.2,1);
}
.bar.warn > div { background: linear-gradient(90deg, #F59E0B, #FCD34D); }
.bar.bad  > div { background: linear-gradient(90deg, #EF4444, #FCA5A5); }
.bar.c1   > div { background: linear-gradient(90deg, #F59E0B, #FCD34D); }
.bar.c2   > div { background: linear-gradient(90deg, #F87171, #FCA5A5); }
.bar.c3   > div { background: linear-gradient(90deg, #60A5FA, #93C5FD); }

/* ═══════════════════════════════════════════════
   BANNERS — friendly, rounded
   ═══════════════════════════════════════════════ */
.banner {
  border-radius: 22px; padding: 18px 24px; margin: 10px 0 22px;
  font-weight: 500; font-size: .94rem; line-height: 1.6;
  display: flex; align-items: flex-start; gap: 12px;
}
.banner.ok {
  background: linear-gradient(135deg, #F0FDF4 0%, #DCFCE7 100%);
  color: #14532D; border: 1.5px solid #86EFAC;
  box-shadow: 0 4px 18px rgba(34,197,94,.10);
}
.banner.bad {
  background: linear-gradient(135deg, #FFF7ED 0%, #FFEDD5 100%);
  color: #7C2D12; border: 1.5px solid #FDB072;
  box-shadow: 0 4px 18px rgba(251,146,60,.10);
}

/* ═══════════════════════════════════════════════
   PRODUCT CARD GRID — bigger, friendlier
   ═══════════════════════════════════════════════ */
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 18px;
}
.card {
  background: #fff; border-radius: 24px;
  border: 1.5px solid #E2F0DC; overflow: hidden;
  box-shadow: 0 2px 6px rgba(0,0,0,.04), 0 6px 20px rgba(0,0,0,.03);
  transition: transform .22s ease, box-shadow .22s ease, border-color .22s;
}
.card:hover {
  transform: translateY(-6px) scale(1.008);
  box-shadow: 0 18px 44px rgba(0,0,0,.11);
  border-color: #86EFAC;
}
.card .pic {
  height: 120px; display: flex; align-items: center; justify-content: center;
  font-size: 4rem; position: relative;
  background: linear-gradient(145deg, #F0FDF4, #DCFCE7);
}
.card .pic img { width: 100%; height: 120px; object-fit: cover; }
.card.protein .pic { background: linear-gradient(145deg, #FFFBEB, #FEF3C7); }
.card.veg .pic     { background: linear-gradient(145deg, #F0FDF4, #DCFCE7); }
.card.oil .pic, .card.other .pic, .card.spice .pic {
  background: linear-gradient(145deg, #FFFBEB, #FEF9C3);
}
.card .body { padding: 14px 18px 20px; }
.card .nm {
  font-weight: 700; font-size: .97rem; color: #0F172A;
  letter-spacing: -0.01em;
}
.card .bn { color: #8BA585; font-size: .8rem; margin-left: 6px; font-weight: 500; }
.card .qty {
  font-size: 1.35rem; font-weight: 900; color: #16A34A;
  margin: 10px 0 4px; letter-spacing: -0.03em;
}
.card .price {
  font-size: 1.28rem; font-weight: 900; color: #16A34A;
  margin: 10px 0 4px; letter-spacing: -0.03em;
}
.card .meta {
  color: #8BA585; font-size: .72rem; line-height: 1.5; min-height: 28px;
}
.card .cost {
  display: inline-block; margin-top: 10px;
  background: linear-gradient(135deg, #DCFCE7, #BBF7D0);
  color: #14532D; font-weight: 800;
  padding: 6px 18px; border-radius: 999px; font-size: .86rem;
  letter-spacing: -0.01em;
}
.tag {
  display: inline-block;
  background: linear-gradient(135deg, #F0FDF4, #DCFCE7);
  color: #166534; border-radius: 12px;
  padding: 3px 12px; font-size: .68rem; font-weight: 700;
  margin: 8px 6px 0 0;
}

/* ═══════════════════════════════════════════════
   SWAP CARDS
   ═══════════════════════════════════════════════ */
.swap {
  background: #fff; border: 1.5px solid #E2F0DC;
  border-radius: 22px; padding: 18px 22px; margin-bottom: 12px;
  display: flex; align-items: center;
  justify-content: space-between; gap: 14px;
  transition: transform .18s, box-shadow .18s, border-color .18s;
}
.swap:hover {
  transform: translateX(6px);
  box-shadow: 0 8px 24px rgba(0,0,0,.07);
  border-color: #86EFAC;
}
.swap .l { font-size: 1rem; font-weight: 700; color: #0F172A; }
.swap .s { color: #8BA585; font-size: .8rem; margin-top: 3px; line-height: 1.4; }
.save {
  background: linear-gradient(135deg, #14532D, #16A34A);
  color: #fff; font-weight: 700;
  padding: 9px 22px; border-radius: 999px;
  white-space: nowrap; font-size: .84rem;
  box-shadow: 0 4px 14px rgba(22,163,74,.30);
  letter-spacing: -0.01em;
}

/* ═══════════════════════════════════════════════
   NUTRITION CARDS
   ═══════════════════════════════════════════════ */
.ncard {
  background: #fff; border: 1.5px solid #E2F0DC;
  border-radius: 22px; padding: 18px 20px;
  display: flex; gap: 16px; align-items: center;
  margin-bottom: 12px;
  transition: transform .18s, border-color .18s;
}
.ncard:hover { transform: translateX(4px); border-color: #86EFAC; }
.ncard .e {
  font-size: 2.2rem; width: 64px; height: 64px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(145deg, #F0FDF4, #DCFCE7);
  border-radius: 20px; flex-shrink: 0;
}
.ncard .e img { width: 64px; height: 64px; object-fit: cover; border-radius: 20px; }
.ncard .t { font-weight: 700; color: #0F172A; letter-spacing: -0.01em; }
.ncard .r { color: #8BA585; font-size: .75rem; }
.ncard .n {
  margin-left: auto; text-align: right;
  font-size: .79rem; color: #166534; line-height: 1.65;
}

/* ═══════════════════════════════════════════════
   TABS — pill style, colourful active state
   ═══════════════════════════════════════════════ */
.stTabs [data-baseweb="tab-list"] {
  gap: 8px; flex-wrap: wrap; padding-bottom: 8px;
  background: transparent;
}
.stTabs [data-baseweb="tab"] {
  background: #fff; border: 1.5px solid #D1EAC8;
  border-radius: 999px; padding: 10px 22px; height: auto;
  font-weight: 600; font-size: .88rem;
  box-shadow: 0 1px 4px rgba(0,0,0,.04);
  transition: all .2s ease;
}
.stTabs [data-baseweb="tab"]:hover {
  border-color: #16A34A; background: #F0FDF4;
  box-shadow: 0 2px 10px rgba(22,163,74,.10);
  transform: translateY(-1px);
}
.stTabs [aria-selected="true"] {
  background: linear-gradient(135deg, #14532D, #16A34A) !important;
  border-color: #14532D !important;
  box-shadow: 0 6px 22px rgba(22,163,74,.32) !important;
  transform: translateY(-2px) !important;
}
.stTabs [aria-selected="true"] p { color: #fff !important; font-weight: 700 !important; }
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] { display: none; }

/* ═══════════════════════════════════════════════
   NOTES
   ═══════════════════════════════════════════════ */
.note {
  color: #6B8560; font-size: .76rem; margin-top: 16px;
  line-height: 1.6; padding: 14px 18px;
  background: linear-gradient(135deg, #F7FAF5, #EEF7EA);
  border-radius: 16px;
  border-left: 3px solid #86EFAC;
}

/* ═══════════════════════════════════════════════
   STREAMLIT OVERRIDES — buttons, inputs
   ═══════════════════════════════════════════════ */
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #14532D, #16A34A) !important;
  color: #fff !important; border: none !important;
  border-radius: 999px !important; padding: 10px 36px !important;
  font-weight: 700 !important; font-size: .9rem !important;
  letter-spacing: -0.01em !important;
  box-shadow: 0 4px 16px rgba(22,163,74,.30) !important;
  transition: all .2s !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  transform: translateY(-2px) scale(1.02) !important;
  box-shadow: 0 8px 28px rgba(22,163,74,.42) !important;
}
div[data-baseweb="select"] > div,
.stTextInput > div > div > input,
.stNumberInput > div > div > input {
  border-radius: 14px !important;
  border-color: #D1EAC8 !important;
}
div[data-baseweb="select"] > div:focus-within,
.stTextInput > div > div > input:focus {
  border-color: #16A34A !important;
  box-shadow: 0 0 0 3px rgba(22,163,74,.12) !important;
}

/* ═══════════════════════════════════════════════
   FEATURE CARDS (hero screen icons)
   ═══════════════════════════════════════════════ */
.feat-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px;
  margin-top: 16px;
}
.feat {
  background: rgba(255,255,255,.10); backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,.20);
  border-radius: 20px; padding: 20px 18px;
  text-align: center; position: relative; z-index: 1;
  transition: background .2s, transform .2s;
}
.feat:hover { background: rgba(255,255,255,.18); transform: translateY(-3px); }
.feat .ico { font-size: 2.2rem; margin-bottom: 10px; }
.feat .ft { font-size: .84rem; font-weight: 700; color: #fff; margin-bottom: 4px; }
.feat .fd { font-size: .72rem; opacity: .75; color: #fff; line-height: 1.45; }

/git add ui.py
git commit -m "style(ui): setup custom CSS styling and theme helpers"