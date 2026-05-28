import streamlit as st
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime, time
import pytz
import json
import time as time_module
from streamlit_autorefresh import st_autorefresh

# ─── CONFIG ───────────────────────────────────────────────────────────────────
IST = pytz.timezone("Asia/Kolkata")
REFRESH_INTERVAL = 300  # 5 minutes in seconds

# Alert thresholds
ALERTS = {
    "vix_spike": 18.0,        # VIX above this = alert
    "vix_cool": 13.0,         # VIX below this = low vol warning
    "nifty_support_low": 23800,
    "nifty_support_high": 23850,
    "nifty_resistance": 24200,
    "crude_crash_level": 95.0, # Iran deal trigger watch
    "double_dip_low": 23800,
    "double_dip_high": 23860,
}

st.set_page_config(
    page_title="Verity Trading Centre",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─── STYLES ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700;800&family=Inter:wght@400;600;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #0a0a0f;
    color: #e8e8e8;
}
.stApp { background-color: #0a0a0f; }

.metric-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 8px;
}
.metric-card.green { border-left: 3px solid #00ff88; }
.metric-card.red   { border-left: 3px solid #ff4466; }
.metric-card.yellow{ border-left: 3px solid #ffcc00; }
.metric-card.blue  { border-left: 3px solid #00ccff; }
.metric-card.purple{ border-left: 3px solid #aa88ff; }
.metric-card.orange{ border-left: 3px solid #ff9944; }

.label { font-size: 10px; color: #666; letter-spacing: 2px; text-transform: uppercase; font-family: 'JetBrains Mono', monospace; }
.value { font-size: 22px; font-weight: 800; font-family: 'JetBrains Mono', monospace; }
.subval { font-size: 11px; color: #888; font-family: 'JetBrains Mono', monospace; }
.up { color: #00ff88; }
.dn { color: #ff4466; }
.nt { color: #ffcc00; }

.signal-banner {
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.signal-full  { background: rgba(0,255,136,0.1);  border: 2px solid #00ff88; }
.signal-small { background: rgba(255,204,0,0.1);  border: 2px solid #ffcc00; }
.signal-none  { background: rgba(255,68,102,0.1); border: 2px solid #ff4466; }

.alert-box {
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
    font-size: 12px;
    font-family: 'JetBrains Mono', monospace;
}
.alert-fire   { background: rgba(255,68,102,0.15); border: 1px solid #ff4466; color: #ff8899; }
.alert-watch  { background: rgba(255,204,0,0.1);   border: 1px solid #ffcc00; color: #ffcc00; }
.alert-good   { background: rgba(0,255,136,0.08);  border: 1px solid #00ff88; color: #00ff88; }
.alert-info   { background: rgba(0,200,255,0.08);  border: 1px solid #00ccff; color: #00ccff; }

.section-title {
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #444;
    margin: 16px 0 8px 0;
    font-family: 'JetBrains Mono', monospace;
    border-bottom: 1px solid rgba(255,255,255,0.05);
    padding-bottom: 4px;
}

.claude-btn {
    background: #00ff88;
    color: #000;
    border: none;
    border-radius: 8px;
    padding: 12px 20px;
    font-size: 13px;
    font-weight: 800;
    cursor: pointer;
    width: 100%;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 1px;
}
.stButton > button {
    background: #00ff88 !important;
    color: #000 !important;
    font-weight: 800 !important;
    border: none !important;
    font-family: 'JetBrains Mono', monospace !important;
    letter-spacing: 1px !important;
}
.chip {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
}
.chip-green  { background: rgba(0,255,136,0.15); color: #00ff88; border: 1px solid rgba(0,255,136,0.3); }
.chip-red    { background: rgba(255,68,102,0.15); color: #ff4466; border: 1px solid rgba(255,68,102,0.3); }
.chip-yellow { background: rgba(255,204,0,0.15); color: #ffcc00; border: 1px solid rgba(255,204,0,0.3); }
.chip-blue   { background: rgba(0,200,255,0.15); color: #00ccff; border: 1px solid rgba(0,200,255,0.3); }

div[data-testid="stHorizontalBlock"] { gap: 8px; }
</style>
""", unsafe_allow_html=True)

# ─── DATA FETCHERS ─────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def fetch_yf(ticker, period="1d", interval="5m"):
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period=period, interval=interval)
        if hist.empty:
            return None
        return hist
    except:
        return None

@st.cache_data(ttl=300)
def get_nifty():
    try:
        hist = fetch_yf("^NSEI")
        if hist is None: return None
        last = hist.iloc[-1]
        prev_close = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev_close
        change_pct = (change / prev_close) * 100
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "high": round(hist['High'].max(), 2),
            "low": round(hist['Low'].min(), 2),
            "open": round(hist.iloc[0]['Open'], 2)
        }
    except Exception as e:
        return None

@st.cache_data(ttl=300)
def get_sensex():
    try:
        hist = fetch_yf("^BSESN")
        if hist is None: return None
        last = hist.iloc[-1]
        prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 2),
            "change_pct": round((change/prev)*100, 2)
        }
    except:
        return None

@st.cache_data(ttl=300)
def get_banknifty():
    try:
        hist = fetch_yf("^NSEBANK")
        if hist is None: return None
        last = hist.iloc[-1]
        prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 2),
            "change_pct": round((change/prev)*100, 2),
            "high": round(hist['High'].max(), 2),
            "low": round(hist['Low'].min(), 2)
        }
    except:
        return None

@st.cache_data(ttl=300)
def get_vix():
    try:
        hist = fetch_yf("^INDIAVIX")
        if hist is None: return None
        last = hist.iloc[-1]
        prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 2),
            "change_pct": round((change/prev)*100, 2)
        }
    except:
        return None

@st.cache_data(ttl=300)
def get_crude():
    try:
        brent_hist = fetch_yf("BZ=F")
        wti_hist = fetch_yf("CL=F")
        result = {}
        if brent_hist is not None:
            last = brent_hist.iloc[-1]
            prev = brent_hist.iloc[-2]['Close'] if len(brent_hist) > 1 else last['Close']
            change = last['Close'] - prev
            result['brent'] = {
                "value": round(last['Close'], 2),
                "change": round(change, 2),
                "change_pct": round((change/prev)*100, 2)
            }
        if wti_hist is not None:
            last = wti_hist.iloc[-1]
            prev = wti_hist.iloc[-2]['Close'] if len(wti_hist) > 1 else last['Close']
            change = last['Close'] - prev
            result['wti'] = {
                "value": round(last['Close'], 2),
                "change": round(change, 2),
                "change_pct": round((change/prev)*100, 2)
            }
        # Backwardation/contango check
        if 'brent' in result and 'wti' in result:
            spread = result['brent']['value'] - result['wti']['value']
            result['spread'] = round(spread, 2)
            result['structure'] = "Backwardation" if result['brent']['change_pct'] < -0.5 else "Contango"
        return result if result else None
    except:
        return None

@st.cache_data(ttl=300)
def get_rupee():
    try:
        hist = fetch_yf("USDINR=X")
        if hist is None: return None
        last = hist.iloc[-1]
        prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 4),
            "change_pct": round((change/prev)*100, 3)
        }
    except:
        return None

@st.cache_data(ttl=300)
def get_global():
    try:
        dow = fetch_yf("YM=F")
        nasdaq = fetch_yf("NQ=F")
        sgx = fetch_yf("^STI")
        result = {}
        for name, hist in [("dow", dow), ("nasdaq", nasdaq), ("sgx", sgx)]:
            if hist is not None:
                last = hist.iloc[-1]
                prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
                change = last['Close'] - prev
                result[name] = {
                    "value": round(last['Close'], 2),
                    "change_pct": round((change/prev)*100, 2)
                }
        return result if result else None
    except:
        return None

@st.cache_data(ttl=300)
def get_gift_nifty():
    try:
        # SGX Nifty / GIFT Nifty proxy
        hist = fetch_yf("NIFTY_I.NS")
        if hist is None:
            # Try alternate
            hist = fetch_yf("^NSEI")
        if hist is None: return None
        last = hist.iloc[-1]
        prev = hist.iloc[-2]['Close'] if len(hist) > 1 else last['Close']
        change = last['Close'] - prev
        return {
            "value": round(last['Close'], 2),
            "change": round(change, 2),
            "change_pct": round((change/prev)*100, 2)
        }
    except:
        return None

# ─── ALERT ENGINE ──────────────────────────────────────────────────────────────

def check_alerts(nifty, vix, crude, ist_now):
    alerts = []
    market_hour = ist_now.hour
    market_min = ist_now.minute
    is_market_hours = (9 <= market_hour < 15) or (market_hour == 15 and market_min <= 30)

    if vix:
        if vix['value'] > ALERTS['vix_spike']:
            alerts.append({"type": "fire", "msg": f"⚡ VIX SPIKE: {vix['value']} — High volatility. Review position sizing."})
        elif vix['value'] < ALERTS['vix_cool']:
            alerts.append({"type": "watch", "msg": f"💤 VIX LOW: {vix['value']} — Narrow range likely. Skip if no setup."})

    if nifty and is_market_hours:
        # Double dip zone
        if ALERTS['double_dip_low'] <= nifty['value'] <= ALERTS['double_dip_high']:
            alerts.append({"type": "fire", "msg": f"🎯 DOUBLE DIP ZONE HIT: Nifty at {nifty['value']} — Watch for reversal candle! Check timing."})
        # Support zone approach
        elif nifty['value'] < ALERTS['nifty_support_low']:
            alerts.append({"type": "watch", "msg": f"⚠️ SUPPORT BREACH: Nifty {nifty['value']} below 23800 — FII in control, STAY OUT."})
        # Resistance approach
        elif nifty['value'] >= ALERTS['nifty_resistance']:
            alerts.append({"type": "watch", "msg": f"🔴 RESISTANCE ZONE: Nifty at {nifty['value']} — Consider PE if rejection."})

        # Second dip timing alert (10:15-10:45 AM)
        if market_hour == 10 and 15 <= market_min <= 45:
            if nifty['value'] <= ALERTS['nifty_support_high']:
                alerts.append({"type": "fire", "msg": f"⏰ SECOND DIP WINDOW: 10:{market_min:02d} AM + Nifty at support — HIGH PROBABILITY SETUP!"})

    if crude:
        brent = crude.get('brent', {})
        if brent.get('value', 999) < ALERTS['crude_crash_level']:
            alerts.append({"type": "fire", "msg": f"🛢️ IRAN/CRUDE TRIGGER: Brent ${brent['value']} below $95 — Check deal news! Straddle setup?"})
        elif brent.get('change_pct', 0) < -2.0:
            alerts.append({"type": "watch", "msg": f"🛢️ CRUDE SHARP DROP: Brent {brent['change_pct']}% — Macro shift. Review."})
        elif brent.get('change_pct', 0) > 2.0:
            alerts.append({"type": "watch", "msg": f"🛢️ CRUDE SPIKE: Brent +{brent['change_pct']}% — Risk-off possible."})

    if not alerts and is_market_hours:
        alerts.append({"type": "good", "msg": "✅ All clear — No major alerts. Monitor normally."})

    return alerts

# ─── TRADE SCORE ───────────────────────────────────────────────────────────────

def calculate_score(nifty, vix, crude, rupee):
    score = 0
    notes = []

    # Crude (15 pts)
    if crude and 'brent' in crude:
        brent_chg = crude['brent'].get('change_pct', 0)
        if -1 < brent_chg < 1:
            score += 15
            notes.append("Crude stable +15")
        elif -2 < brent_chg <= -1 or 1 <= brent_chg < 2:
            score += 8
            notes.append("Crude mild move +8")
        else:
            score += 2
            notes.append("Crude volatile +2")

    # Rupee (10 pts)
    if rupee:
        r_chg = rupee.get('change_pct', 0)
        if abs(r_chg) < 0.3:
            score += 10
            notes.append("Rupee stable +10")
        elif abs(r_chg) < 0.6:
            score += 5
            notes.append("Rupee mild +5")
        else:
            score += 0
            notes.append("Rupee volatile +0")

    # Hormuz/Iran — assume stable unless crude crashing (15 pts)
    if crude and 'brent' in crude:
        if crude['brent']['value'] > 95:
            score += 12
            notes.append("Hormuz stable +12")
        else:
            score += 3
            notes.append("Hormuz risk +3")

    # VIX (5 pts)
    if vix:
        if vix['value'] < 14:
            score += 3
            notes.append("VIX low (narrow range) +3")
        elif vix['value'] < 18:
            score += 5
            notes.append("VIX moderate +5")
        else:
            score += 1
            notes.append("VIX high +1")

    # Nifty trend (10 pts)
    if nifty:
        if nifty['change_pct'] > 0.3:
            score += 10
            notes.append("Nifty bullish +10")
        elif nifty['change_pct'] < -0.3:
            score += 8
            notes.append("Nifty bearish (trade PE) +8")
        else:
            score += 5
            notes.append("Nifty flat +5")

    # Max possible here ~55, add base for PCR/OI (not available free) = 20 assumed moderate
    score += 20
    notes.append("PCR/OI assumed moderate +20")

    score = min(score, 100)

    if score >= 60:
        signal = "FULL POSITION"
        sig_class = "signal-full"
    elif score >= 40:
        signal = "SMALL POSITION"
        sig_class = "signal-small"
    else:
        signal = "NO TRADE"
        sig_class = "signal-none"

    return score, signal, sig_class, notes

# ─── CLAUDE PROMPT BUILDER ─────────────────────────────────────────────────────

def build_claude_prompt(nifty, sensex, banknifty, vix, crude, rupee, alerts, ist_now):
    day_name = ist_now.strftime("%A")
    instrument = "Sensex" if day_name in ["Monday", "Tuesday"] else "Nifty"

    lines = [
        f"MORNING BRIEF REQUEST — {ist_now.strftime('%d %b %Y, %H:%M IST')}",
        f"Today is {day_name}. Instrument: {instrument} options.",
        "",
        "LIVE DATA:",
    ]
    if nifty:
        lines.append(f"Nifty: {nifty['value']} ({'+' if nifty['change_pct']>=0 else ''}{nifty['change_pct']}%) | H:{nifty['high']} L:{nifty['low']}")
    if sensex:
        lines.append(f"Sensex: {sensex['value']} ({'+' if sensex['change_pct']>=0 else ''}{sensex['change_pct']}%)")
    if banknifty:
        lines.append(f"Bank Nifty: {banknifty['value']} ({'+' if banknifty['change_pct']>=0 else ''}{banknifty['change_pct']}%)")
    if vix:
        lines.append(f"India VIX: {vix['value']} ({'+' if vix['change_pct']>=0 else ''}{vix['change_pct']}%)")
    if crude:
        if 'brent' in crude:
            lines.append(f"Brent: ${crude['brent']['value']} ({'+' if crude['brent']['change_pct']>=0 else ''}{crude['brent']['change_pct']}%)")
        if 'wti' in crude:
            lines.append(f"WTI: ${crude['wti']['value']} ({'+' if crude['wti']['change_pct']>=0 else ''}{crude['wti']['change_pct']}%)")
    if rupee:
        lines.append(f"USD/INR: {rupee['value']} ({'+' if rupee['change_pct']>=0 else ''}{rupee['change_pct']}%)")
    if alerts:
        lines.append("\nACTIVE ALERTS:")
        for a in alerts:
            lines.append(f"• {a['msg']}")
    lines.append("\nPlease give me the full morning briefing with 3 scenarios, key levels, entry/exit/stop, and your one-line call.")
    return "\n".join(lines)

# ─── HELPERS ───────────────────────────────────────────────────────────────────

def fmt_change(val, pct, invert=False):
    if val is None: return "—"
    pos = val >= 0
    if invert: pos = not pos
    color = "up" if pos else "dn"
    arrow = "▲" if val >= 0 else "▼"
    return f'<span class="{color}">{arrow} {abs(val):.2f} ({abs(pct):.2f}%)</span>'

def chip(text, color="green"):
    return f'<span class="chip chip-{color}">{text}</span>'

# ─── MAIN APP ──────────────────────────────────────────────────────────────────

def main():
    # Auto-refresh every 5 minutes
    count = st_autorefresh(interval=REFRESH_INTERVAL * 1000, key="autorefresh")

    ist_now = datetime.now(IST)
    day_name = ist_now.strftime("%A")
    instrument = "Sensex" if day_name in ["Monday", "Tuesday"] else "Nifty"
    is_holiday = day_name in ["Saturday", "Sunday"]

    # ── HEADER ──
    st.markdown(f"""
    <div style="margin-bottom:16px;">
        <div style="font-size:9px;letter-spacing:4px;color:#444;margin-bottom:2px;font-family:'JetBrains Mono',monospace;">VERITY TRADING SYSTEMS</div>
        <div style="font-size:24px;font-weight:900;color:#fff;font-family:'JetBrains Mono',monospace;">
            MARKET<span style="color:#00ff88">_</span>CENTRE
        </div>
        <div style="font-size:10px;color:#555;font-family:'JetBrains Mono',monospace;">
            {ist_now.strftime('%A, %d %B %Y  •  %H:%M:%S IST')}
            &nbsp;•&nbsp; Instrument: <span style="color:#00ccff">{instrument}</span>
            &nbsp;•&nbsp; Auto-refresh: 5min
        </div>
    </div>
    """, unsafe_allow_html=True)

    if is_holiday:
        st.markdown('<div class="alert-box alert-watch">🗓️ MARKET HOLIDAY — No trading today. Data shown for monitoring only.</div>', unsafe_allow_html=True)

    # ── FETCH DATA ──
    with st.spinner("Fetching live data..."):
        nifty     = get_nifty()
        sensex    = get_sensex()
        banknifty = get_banknifty()
        vix       = get_vix()
        crude     = get_crude()
        rupee     = get_rupee()
        global_m  = get_global()

    # ── ALERTS ──
    alerts = check_alerts(nifty, vix, crude, ist_now)

    st.markdown('<div class="section-title">🚨 Live Alerts</div>', unsafe_allow_html=True)
    for a in alerts:
        cls = {"fire": "alert-fire", "watch": "alert-watch", "good": "alert-good", "info": "alert-info"}.get(a["type"], "alert-info")
        st.markdown(f'<div class="alert-box {cls}">{a["msg"]}</div>', unsafe_allow_html=True)

    # ── TRADE SCORE ──
    score, signal, sig_class, score_notes = calculate_score(nifty, vix, crude, rupee)
    sig_color = "#00ff88" if signal == "FULL POSITION" else "#ffcc00" if signal == "SMALL POSITION" else "#ff4466"

    st.markdown(f"""
    <div class="signal-banner {sig_class}">
        <div>
            <div style="font-size:9px;color:{sig_color};letter-spacing:3px;font-family:'JetBrains Mono',monospace;">TODAY'S SIGNAL</div>
            <div style="font-size:22px;font-weight:900;color:{sig_color};font-family:'JetBrains Mono',monospace;">{signal}</div>
            <div style="font-size:10px;color:#666;font-family:'JetBrains Mono',monospace;">{instrument} options • {day_name}</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:9px;color:#555;font-family:'JetBrains Mono',monospace;">SCORE</div>
            <div style="font-size:36px;font-weight:900;color:{sig_color};font-family:'JetBrains Mono',monospace;">{score}</div>
            <div style="font-size:9px;color:#555;font-family:'JetBrains Mono',monospace;">/100</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── INDICES ──
    st.markdown('<div class="section-title">📈 Indices</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)

    with col1:
        if nifty:
            color = "green" if nifty['change_pct'] >= 0 else "red"
            st.markdown(f"""
            <div class="metric-card {color}">
                <div class="label">Nifty 50</div>
                <div class="value {'up' if nifty['change_pct']>=0 else 'dn'}">{nifty['value']:,.2f}</div>
                <div class="subval">{fmt_change(nifty['change'], nifty['change_pct'])}</div>
                <div class="subval">H: {nifty['high']:,} | L: {nifty['low']:,}</div>
            </div>
            """, unsafe_allow_html=True)
        if banknifty:
            color = "green" if banknifty['change_pct'] >= 0 else "red"
            st.markdown(f"""
            <div class="metric-card {color}">
                <div class="label">Bank Nifty</div>
                <div class="value {'up' if banknifty['change_pct']>=0 else 'dn'}">{banknifty['value']:,.2f}</div>
                <div class="subval">{fmt_change(banknifty['change'], banknifty['change_pct'])}</div>
                <div class="subval">H: {banknifty['high']:,} | L: {banknifty['low']:,}</div>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        if sensex:
            color = "green" if sensex['change_pct'] >= 0 else "red"
            st.markdown(f"""
            <div class="metric-card {color}">
                <div class="label">BSE Sensex</div>
                <div class="value {'up' if sensex['change_pct']>=0 else 'dn'}">{sensex['value']:,.2f}</div>
                <div class="subval">{fmt_change(sensex['change'], sensex['change_pct'])}</div>
            </div>
            """, unsafe_allow_html=True)
        if vix:
            vix_color = "red" if vix['value'] > 18 else "yellow" if vix['value'] > 14 else "green"
            vix_signal = "HIGH RISK" if vix['value'] > 18 else "MODERATE" if vix['value'] > 14 else "LOW VOL"
            st.markdown(f"""
            <div class="metric-card {vix_color}">
                <div class="label">India VIX</div>
                <div class="value {'dn' if vix['value']>18 else 'nt' if vix['value']>14 else 'up'}">{vix['value']}</div>
                <div class="subval">{fmt_change(vix['change'], vix['change_pct'], invert=True)}</div>
                <div class="subval">{chip(vix_signal, vix_color)}</div>
            </div>
            """, unsafe_allow_html=True)

    # ── CRUDE + RUPEE ──
    st.markdown('<div class="section-title">🛢️ Crude Oil & Rupee</div>', unsafe_allow_html=True)
    col3, col4 = st.columns(2)

    with col3:
        if crude and 'brent' in crude:
            b = crude['brent']
            color = "green" if b['change_pct'] >= 0 else "red"
            iran_note = " ⚡IRAN WATCH" if b['value'] < 95 else ""
            st.markdown(f"""
            <div class="metric-card orange">
                <div class="label">Brent Crude{iran_note}</div>
                <div class="value {'up' if b['change_pct']>=0 else 'dn'}">${b['value']}</div>
                <div class="subval">{fmt_change(b['change'], b['change_pct'])}</div>
                <div class="subval">{crude.get('structure','—')}</div>
            </div>
            """, unsafe_allow_html=True)

    with col4:
        if crude and 'wti' in crude:
            w = crude['wti']
            st.markdown(f"""
            <div class="metric-card orange">
                <div class="label">WTI Crude</div>
                <div class="value {'up' if w['change_pct']>=0 else 'dn'}">${w['value']}</div>
                <div class="subval">{fmt_change(w['change'], w['change_pct'])}</div>
            </div>
            """, unsafe_allow_html=True)

        if rupee:
            # Rupee: INR strengthening = lower value = good for markets
            r_good = rupee['change'] <= 0
            st.markdown(f"""
            <div class="metric-card purple">
                <div class="label">USD / INR</div>
                <div class="value">₹{rupee['value']}</div>
                <div class="subval">{fmt_change(rupee['change'], rupee['change_pct'], invert=True)}</div>
                <div class="subval">{'Strengthening ↑' if r_good else 'Weakening ↓'}</div>
            </div>
            """, unsafe_allow_html=True)

    # ── KEY LEVELS ──
    st.markdown('<div class="section-title">🎯 Key Levels (Nifty)</div>', unsafe_allow_html=True)

    if nifty:
        current = nifty['value']
        levels = [
            ("Strong Support", 23800, "green"),
            ("Support Zone", 23850, "green"),
            ("CURRENT", current, "blue"),
            ("Resistance", 24000, "red"),
            ("Strong Resistance", 24200, "red"),
        ]
        for name, level, color in levels:
            dist = round(current - level, 1)
            dist_str = f"+{dist}" if dist > 0 else str(dist)
            marker = "◀ HERE" if name == "CURRENT" else f"{dist_str} pts"
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;
                        padding:6px 12px;margin-bottom:4px;
                        background:rgba(255,255,255,0.02);border-radius:6px;
                        border-left:3px solid {'#00ff88' if color=='green' else '#ff4466' if color=='red' else '#00ccff'};">
                <span style="font-size:11px;color:#888;font-family:'JetBrains Mono',monospace;">{name}</span>
                <span style="font-size:13px;font-weight:700;color:{'#00ff88' if color=='green' else '#ff4466' if color=='red' else '#fff'};
                             font-family:'JetBrains Mono',monospace;">{level:,}</span>
                <span style="font-size:10px;color:#555;font-family:'JetBrains Mono',monospace;">{marker}</span>
            </div>
            """, unsafe_allow_html=True)

    # ── DOUBLE DIP WATCH ──
    st.markdown('<div class="section-title">⚡ Double Dip Watch</div>', unsafe_allow_html=True)
    ist_hour = ist_now.hour
    ist_min = ist_now.minute
    in_window = ist_hour == 10 and 15 <= ist_min <= 45
    in_zone = nifty and ALERTS['double_dip_low'] <= nifty['value'] <= ALERTS['double_dip_high'] if nifty else False

    dip_status = "🔴 ZONE HIT + WINDOW ACTIVE — WATCH FOR REVERSAL CANDLE!" if (in_zone and in_window) else \
                 "🟡 IN ZONE — Wait for 10:15-10:45 window" if in_zone else \
                 "🟡 IN WINDOW — Wait for dip to 23800-23860" if in_window else \
                 "⚪ Monitoring — Zone: 23800-23860 | Window: 10:15-10:45 AM"

    cls = "alert-fire" if (in_zone and in_window) else "alert-watch" if (in_zone or in_window) else "alert-info"
    st.markdown(f"""
    <div class="alert-box {cls}">
        <strong>Double Dip Pattern</strong><br>
        {dip_status}<br>
        <span style="font-size:10px;color:#666;">Rule: Don't enter on 1st dip. Wait for 2nd dip + reversal candle → CE long</span>
    </div>
    """, unsafe_allow_html=True)

    # ── IRAN CRUDE TRIGGER ──
    st.markdown('<div class="section-title">🌍 Iran/Crude Squeeze Monitor</div>', unsafe_allow_html=True)
    brent_val = crude['brent']['value'] if crude and 'brent' in crude else 999
    cond1 = brent_val < 95
    cond2 = False  # Iran deal — can't auto-detect, manual
    cond3 = False  # FII futures net long — needs manual input
    conditions_met = sum([cond1, cond2, cond3])

    iran_cls = "alert-fire" if conditions_met >= 2 else "alert-watch" if conditions_met == 1 else "alert-info"
    st.markdown(f"""
    <div class="alert-box {iran_cls}">
        <strong>Iran Deal / Crude Crash Setup</strong> — {conditions_met}/3 conditions met<br>
        {'✅' if cond1 else '❌'} Brent below $95 (Current: ${brent_val})<br>
        {'✅' if cond2 else '⏳'} Iran deal reaching final stage (Manual monitor)<br>
        {'✅' if cond3 else '⏳'} FII futures turning net long (Check morning data)<br>
        <span style="font-size:10px;color:#666;">When all 3 met → Bank Nifty monthly straddle. Advance notice needed.</span>
    </div>
    """, unsafe_allow_html=True)

    # ── GLOBAL MARKETS ──
    if global_m:
        st.markdown('<div class="section-title">🌐 Global Markets</div>', unsafe_allow_html=True)
        gcol1, gcol2 = st.columns(2)
        items = list(global_m.items())
        names = {"dow": "Dow Futures", "nasdaq": "Nasdaq Futures", "sgx": "SGX/STI"}
        for i, (k, v) in enumerate(items):
            col = gcol1 if i % 2 == 0 else gcol2
            with col:
                color = "green" if v['change_pct'] >= 0 else "red"
                st.markdown(f"""
                <div class="metric-card {color}">
                    <div class="label">{names.get(k, k)}</div>
                    <div class="value {'up' if v['change_pct']>=0 else 'dn'}">{v['value']:,.0f}</div>
                    <div class="subval">{'▲' if v['change_pct']>=0 else '▼'} {abs(v['change_pct']):.2f}%</div>
                </div>
                """, unsafe_allow_html=True)

    # ── CLAUDE BRIEF BUTTON ──
    st.markdown('<div class="section-title">🤖 Ask Claude</div>', unsafe_allow_html=True)
    prompt = build_claude_prompt(nifty, sensex, banknifty, vix, crude, rupee, alerts, ist_now)

    st.markdown("""
    <div style="background:rgba(0,255,136,0.05);border:1px solid rgba(0,255,136,0.2);
                border-radius:8px;padding:12px;margin-bottom:10px;
                font-size:10px;color:#555;font-family:'JetBrains Mono',monospace;line-height:1.8;">
    👆 Copy the prompt below → Paste into Claude chat → Get full briefing with scenarios
    </div>
    """, unsafe_allow_html=True)

    st.text_area(
        "Pre-loaded Claude Prompt (copy & paste)",
        value=prompt,
        height=200,
        key="claude_prompt"
    )

    # ── FOOTER ──
    st.markdown(f"""
    <div style="text-align:center;padding:16px 0 8px;font-size:9px;color:#333;
                font-family:'JetBrains Mono',monospace;letter-spacing:2px;">
        VERITY TRADING SYSTEMS • AUTO-REFRESH: 5 MIN • LAST UPDATE: {ist_now.strftime('%H:%M:%S IST')}
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
