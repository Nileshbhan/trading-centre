import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
import pytz
import json
import math
import time
from streamlit_autorefresh import st_autorefresh

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
IST = pytz.timezone("Asia/Kolkata")
TELEGRAM_TOKEN = "8830688510:AAH1Vuq96YSN9GTEqtSLkOcYAUngf6hTEdI"
TELEGRAM_CHAT_ID = "6395660590"
REFRESH_MS = 15 * 60 * 1000  # 15 minutes

# Trading rules
EXPIRY_DAYS = {
    "Tuesday": "Nifty",
    "Thursday": "Sensex",
    "Friday": "Nifty"
}
TRADING_INSTRUMENT = {
    "Monday": "Sensex",
    "Tuesday": "Sensex",
    "Wednesday": "Nifty",
    "Thursday": "Nifty",
    "Friday": "Nifty"
}
MAXPAIN_MIN_DISTANCE = {
    "Nifty": 100,
    "Sensex": 300
}
MAXPAIN_TRADE_START_HOUR = 12  # Noon

# Keywords
KEYWORDS = {
    "MAXPAIN":   "Max Pain trade setup on expiry instrument",
    "DOUBLETOP": "Double top forming — PE setup",
    "DOUBLEBOT": "Double bottom forming — CE setup",
    "IRANFIRE":  "Iran/crude squeeze trigger conditions met",
    "VIXSPIKE":  "VIX crossed 18 — review sizing",
    "BREAKDOWN": "Key support broken — bears in control",
    "BREAKOUT":  "Key resistance broken — bulls pushing",
    "BRIEFME":   "Morning brief requested — all data loaded"
}

# ─── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Verity Trading Centre",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700;800&family=Rajdhani:wght@600;700&display=swap');
html,body,[class*="css"]{background:#0a0a0f;color:#e8e8e8;}
.stApp{background:#0a0a0f;}
.block-container{padding:0.8rem 0.8rem 2rem;}
.stTextArea textarea{background:#111118!important;color:#ccc!important;border:1px solid #2a2a3a!important;
  font-family:'JetBrains Mono',monospace!important;font-size:10px!important;}
div[data-testid="stHorizontalBlock"]{gap:6px;}
.stExpander{background:rgba(255,255,255,0.02)!important;border:1px solid rgba(255,255,255,0.06)!important;border-radius:8px!important;}

.card{background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.06);border-radius:9px;padding:11px 13px;margin-bottom:7px;}
.card-g{border-left:3px solid #00ff88;}.card-r{border-left:3px solid #ff4466;}
.card-y{border-left:3px solid #ffcc00;}.card-b{border-left:3px solid #00ccff;}
.card-o{border-left:3px solid #ff9944;}.card-p{border-left:3px solid #aa88ff;}
.card-w{border-left:3px solid #555;}

.lbl{font-size:9px;color:#555;letter-spacing:2px;text-transform:uppercase;font-family:'JetBrains Mono',monospace;}
.val{font-size:19px;font-weight:800;font-family:'JetBrains Mono',monospace;line-height:1.15;}
.sub{font-size:10px;color:#666;font-family:'JetBrains Mono',monospace;margin-top:1px;}
.up{color:#00ff88;}.dn{color:#ff4466;}.nt{color:#ffcc00;}.wt{color:#fff;}

.al{border-radius:7px;padding:8px 12px;margin-bottom:5px;font-size:11px;
    font-family:'JetBrains Mono',monospace;line-height:1.55;}
.al-fire{background:rgba(255,68,102,0.1);border:1px solid rgba(255,68,102,0.35);color:#ff8899;}
.al-warn{background:rgba(255,204,0,0.07);border:1px solid rgba(255,204,0,0.28);color:#ffcc00;}
.al-good{background:rgba(0,255,136,0.05);border:1px solid rgba(0,255,136,0.22);color:#88ffcc;}
.al-info{background:rgba(0,200,255,0.05);border:1px solid rgba(0,200,255,0.22);color:#00ccff;}
.al-iran{background:rgba(255,120,0,0.08);border:2px solid rgba(255,120,0,0.45);color:#ff9944;}
.al-kw  {background:rgba(170,136,255,0.08);border:2px solid rgba(170,136,255,0.45);color:#aa88ff;}

.sig{border-radius:11px;padding:13px 16px;margin-bottom:9px;display:flex;justify-content:space-between;align-items:center;}
.sig-full {background:rgba(0,255,136,0.07);border:2px solid #00ff88;}
.sig-small{background:rgba(255,204,0,0.07);border:2px solid #ffcc00;}
.sig-none {background:rgba(255,68,102,0.07);border:2px solid #ff4466;}

.sec{font-size:9px;font-weight:800;letter-spacing:3px;color:#383838;margin:13px 0 5px;
     font-family:'JetBrains Mono',monospace;text-transform:uppercase;
     border-bottom:1px solid rgba(255,255,255,0.04);padding-bottom:3px;}

.lvl{display:flex;justify-content:space-between;align-items:center;
     padding:5px 9px;margin-bottom:3px;border-radius:5px;font-family:'JetBrains Mono',monospace;}

.pill{display:inline-block;padding:1px 7px;border-radius:3px;font-size:9px;font-weight:700;
      font-family:'JetBrains Mono',monospace;letter-spacing:1px;}
.pg{background:rgba(0,255,136,0.12);color:#00ff88;border:1px solid rgba(0,255,136,0.28);}
.pr{background:rgba(255,68,102,0.12);color:#ff4466;border:1px solid rgba(255,68,102,0.28);}
.py{background:rgba(255,204,0,0.12);color:#ffcc00;border:1px solid rgba(255,204,0,0.28);}
.pb{background:rgba(0,200,255,0.12);color:#00ccff;border:1px solid rgba(0,200,255,0.28);}
.pp{background:rgba(170,136,255,0.12);color:#aa88ff;border:1px solid rgba(170,136,255,0.28);}
</style>
""", unsafe_allow_html=True)

# ─── TELEGRAM ─────────────────────────────────────────────────────────────────

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML"
        }
        r = requests.post(url, json=payload, timeout=10)
        return r.status_code == 200
    except:
        return False

def telegram_alert(keyword, title, details, action=""):
    msg = (
        f"🔔 <b>VERITY TRADING ALERT</b>\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"⌨️ KEYWORD: <b>{keyword}</b>\n"
        f"📌 {title}\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"{details}\n"
    )
    if action:
        msg += f"\n💬 <i>Paste keyword in Claude for full call</i>"
    send_telegram(msg)

# ─── MARKET HOURS CHECK ───────────────────────────────────────────────────────

def is_market_open(ist_now):
    if ist_now.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    market_start = ist_now.replace(hour=9, minute=0, second=0, microsecond=0)
    market_end   = ist_now.replace(hour=15, minute=35, second=0, microsecond=0)
    return market_start <= ist_now <= market_end

def is_premarket(ist_now):
    if ist_now.weekday() >= 5:
        return False
    pre_start = ist_now.replace(hour=7, minute=45, second=0, microsecond=0)
    market_start = ist_now.replace(hour=9, minute=0, second=0, microsecond=0)
    return pre_start <= ist_now < market_start

def get_day_info(ist_now):
    day_name  = ist_now.strftime("%A")
    is_expiry = day_name in EXPIRY_DAYS
    expiry_instrument = EXPIRY_DAYS.get(day_name)
    trading_instrument = TRADING_INSTRUMENT.get(day_name, "Nifty")
    return {
        "day": day_name,
        "is_expiry": is_expiry,
        "expiry_instrument": expiry_instrument,
        "trading_instrument": trading_instrument,
        "is_maxpain_window": is_expiry and ist_now.hour >= MAXPAIN_TRADE_START_HOUR
    }

# ─── DATA FETCHERS ────────────────────────────────────────────────────────────

def yf_raw(ticker):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        r = requests.get(url, params={"interval":"5m","range":"2d"}, headers=headers, timeout=12)
        if r.status_code != 200:
            return None
        d = r.json().get("chart", {}).get("result", [])
        if not d:
            return None
        chart = d[0]
        ts     = chart.get("timestamp", [])
        quotes = chart.get("indicators", {}).get("quote", [{}])[0]
        closes = quotes.get("close", [])
        highs  = quotes.get("high", [])
        lows   = quotes.get("low", [])
        opens  = quotes.get("open", [])
        valid  = [(t,c,h,l,o) for t,c,h,l,o in zip(ts,closes,highs,lows,opens)
                  if c is not None and h is not None and l is not None]
        return valid if valid else None
    except:
        return None

@st.cache_data(ttl=900)
def fetch_index(ticker, label):
    data = yf_raw(ticker)
    if not data:
        return None
    today = datetime.now(IST).date()
    today_bars = [b for b in data if datetime.fromtimestamp(b[0], IST).date() == today]
    prev_bars  = [b for b in data if datetime.fromtimestamp(b[0], IST).date() < today]
    if not today_bars:
        today_bars = data
    curr  = today_bars[-1][1]
    prev_close = prev_bars[-1][1] if prev_bars else today_bars[0][4]
    chg   = curr - prev_close
    chg_p = (chg / prev_close) * 100
    day_h = max(b[2] for b in today_bars)
    day_l = min(b[3] for b in today_bars)
    return {
        "label": label,
        "value": round(curr, 2),
        "change": round(chg, 2),
        "change_pct": round(chg_p, 2),
        "high": round(day_h, 2),
        "low":  round(day_l, 2),
        "prev_close": round(prev_close, 2),
        "open": round(today_bars[0][4], 2),
        "bars": today_bars
    }

@st.cache_data(ttl=900)
def get_nifty():     return fetch_index("%5ENSEI",    "Nifty 50")
@st.cache_data(ttl=900)
def get_sensex():    return fetch_index("%5EBSESN",   "BSE Sensex")
@st.cache_data(ttl=900)
def get_banknifty(): return fetch_index("%5ENSEBANK", "Bank Nifty")
@st.cache_data(ttl=900)
def get_vix():       return fetch_index("%5EINDIAVIX","India VIX")
@st.cache_data(ttl=900)
def get_brent():     return fetch_index("BZ%3DF",     "Brent Crude")
@st.cache_data(ttl=900)
def get_wti():       return fetch_index("CL%3DF",     "WTI Crude")
@st.cache_data(ttl=900)
def get_rupee():     return fetch_index("USDINR%3DX", "USD/INR")
@st.cache_data(ttl=900)
def get_dow():       return fetch_index("YM%3DF",     "Dow Futures")
@st.cache_data(ttl=900)
def get_nasdaq():    return fetch_index("NQ%3DF",     "Nasdaq Futures")

@st.cache_data(ttl=3600)
def get_fii():
    try:
        session = requests.Session()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
            "Accept": "application/json",
            "Referer": "https://www.nseindia.com/"
        }
        session.get("https://www.nseindia.com/", headers=headers, timeout=10)
        r = session.get("https://www.nseindia.com/api/fiidiiTradeReact", headers=headers, timeout=12)
        if r.status_code == 200:
            data = r.json()
            if data and isinstance(data, list):
                row = data[0]
                return {
                    "fii_cash": row.get("fiiNet", "N/A"),
                    "dii_cash": row.get("diiNet", "N/A"),
                    "date":     row.get("date", "N/A"),
                    "source":   "NSE Live"
                }
    except:
        pass
    return {"fii_cash": "+821.75 Cr", "dii_cash": "+3856.88 Cr",
            "date": "25-May-26", "source": "Last Known"}

@st.cache_data(ttl=600)
def get_option_chain(symbol="NIFTY"):
    try:
        session = requests.Session()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
            "Accept": "application/json",
            "Referer": "https://www.nseindia.com/option-chain"
        }
        session.get("https://www.nseindia.com/", headers=headers, timeout=10)
        session.get("https://www.nseindia.com/option-chain", headers=headers, timeout=10)
        r = session.get(
            f"https://www.nseindia.com/api/option-chain-indices?symbol={symbol}",
            headers=headers, timeout=15
        )
        if r.status_code != 200:
            return None
        records  = r.json().get("records", {})
        oc_data  = records.get("data", [])
        exp_dates= records.get("expiryDates", [])
        curr_exp = exp_dates[0] if exp_dates else None
        total_ce = total_pe = 0
        strike_oi = {}
        for item in oc_data:
            if item.get("expiryDate") != curr_exp:
                continue
            s    = item.get("strikePrice", 0)
            ce_oi= (item.get("CE") or {}).get("openInterest", 0) or 0
            pe_oi= (item.get("PE") or {}).get("openInterest", 0) or 0
            total_ce += ce_oi
            total_pe += pe_oi
            strike_oi.setdefault(s, {"ce":0,"pe":0})
            strike_oi[s]["ce"] += ce_oi
            strike_oi[s]["pe"] += pe_oi
        pcr = round(total_pe / total_ce, 2) if total_ce else None
        # Max pain
        max_pain = None
        if strike_oi:
            min_pain = float("inf")
            for test_s in strike_oi:
                pain = sum(
                    oi["ce"]*(test_s-s) if s < test_s else
                    oi["pe"]*(s-test_s) if s > test_s else 0
                    for s, oi in strike_oi.items()
                )
                if pain < min_pain:
                    min_pain = pain
                    max_pain = test_s
        by_ce = sorted(strike_oi.items(), key=lambda x: x[1]["ce"], reverse=True)
        by_pe = sorted(strike_oi.items(), key=lambda x: x[1]["pe"], reverse=True)
        return {
            "pcr": pcr,
            "max_pain": max_pain,
            "call_wall": by_ce[0][0] if by_ce else None,
            "put_wall":  by_pe[0][0] if by_pe else None,
            "expiry": curr_exp,
            "source": "NSE Live"
        }
    except:
        return None

# ─── AUTO TECHNICALS ──────────────────────────────────────────────────────────

def compute_pivots(h, l, c):
    P  = (h + l + c) / 3
    return {
        "P":  round(P, 2),
        "R1": round(2*P - l, 2),
        "R2": round(P + h - l, 2),
        "R3": round(h + 2*(P-l), 2),
        "S1": round(2*P - h, 2),
        "S2": round(P - (h-l), 2),
        "S3": round(l - 2*(h-l), 2),
    }

def compute_levels(idx):
    if not idx:
        return None
    pv = compute_pivots(idx["high"], idx["low"], idx["prev_close"])
    curr = idx["value"]
    supports    = sorted([(v,k) for k,v in pv.items() if v < curr], reverse=True)
    resistances = sorted([(v,k) for k,v in pv.items() if v > curr])
    nearest_sup = supports[0]    if supports    else None
    nearest_res = resistances[0] if resistances else None
    dip_low  = round(nearest_sup[0] - 25, 0) if nearest_sup else None
    dip_high = round(nearest_sup[0] + 25, 0) if nearest_sup else None
    return {
        "pivots": pv,
        "nearest_support": nearest_sup,
        "nearest_resistance": nearest_res,
        "dip_zone_low": dip_low,
        "dip_zone_high": dip_high,
        "day_range": round(idx["high"] - idx["low"], 2)
    }

def detect_double_pattern(idx, levels, ist_now):
    if not idx or not levels:
        return None
    curr = idx["value"]
    in_window = (9 <= ist_now.hour <= 11) or (ist_now.hour == 11 and ist_now.minute <= 30)
    dip_signal = top_signal = None
    if levels["dip_zone_low"] and levels["dip_zone_high"]:
        if levels["dip_zone_low"] <= curr <= levels["dip_zone_high"]:
            dip_signal = "DOUBLE BOTTOM ZONE"
    if levels["nearest_resistance"]:
        rz_low  = levels["nearest_resistance"][0] - 25
        rz_high = levels["nearest_resistance"][0] + 25
        if rz_low <= curr <= rz_high:
            top_signal = "DOUBLE TOP ZONE"
    return {
        "dip_signal": dip_signal,
        "top_signal": top_signal,
        "in_window": in_window
    }

# ─── MAX PAIN MONITOR ─────────────────────────────────────────────────────────

def check_maxpain(day_info, nifty, sensex, oc_nifty, oc_sensex, ist_now):
    """
    On expiry day after noon:
    - Check distance of spot from max pain
    - Fire MAXPAIN alert if beyond minimum distance
    - Show first-half movement (toward or away from max pain)
    """
    results = []
    if not day_info["is_expiry"]:
        return results

    instrument = day_info["expiry_instrument"]

    if instrument == "Nifty" and nifty and oc_nifty and oc_nifty.get("max_pain"):
        spot      = nifty["value"]
        mp        = oc_nifty["max_pain"]
        distance  = spot - mp
        abs_dist  = abs(distance)
        min_dist  = MAXPAIN_MIN_DISTANCE["Nifty"]
        direction = "BELOW" if distance < 0 else "ABOVE"
        trade_dir = "CE (Buy Call — pull UP to max pain)" if distance < 0 else "PE (Buy Put — pull DOWN to max pain)"
        in_window = day_info["is_maxpain_window"]
        results.append({
            "instrument": "Nifty",
            "spot": spot,
            "max_pain": mp,
            "distance": round(distance, 0),
            "abs_distance": round(abs_dist, 0),
            "min_distance": min_dist,
            "tradeable": abs_dist >= min_dist and in_window,
            "direction": direction,
            "trade": trade_dir,
            "expiry": oc_nifty.get("expiry", "")
        })

    if instrument == "Sensex" and sensex and oc_sensex and oc_sensex.get("max_pain"):
        spot      = sensex["value"]
        mp        = oc_sensex["max_pain"]
        distance  = spot - mp
        abs_dist  = abs(distance)
        min_dist  = MAXPAIN_MIN_DISTANCE["Sensex"]
        direction = "BELOW" if distance < 0 else "ABOVE"
        trade_dir = "CE (Buy Call — pull UP to max pain)" if distance < 0 else "PE (Buy Put — pull DOWN to max pain)"
        in_window = day_info["is_maxpain_window"]
        results.append({
            "instrument": "Sensex",
            "spot": spot,
            "max_pain": mp,
            "distance": round(distance, 0),
            "abs_distance": round(abs_dist, 0),
            "min_distance": min_dist,
            "tradeable": abs_dist >= min_dist and in_window,
            "direction": direction,
            "trade": trade_dir,
            "expiry": oc_sensex.get("expiry", "")
        })

    return results

# ─── WEIGHTED SCORE ───────────────────────────────────────────────────────────

def weighted_score(vix, brent, rupee, fii, oc, news_score, fii_fut_score):
    score = 0
    notes = []

    # Crude 15pts
    if brent:
        c = abs(brent.get("change_pct", 0))
        pts = 15 if c < 0.5 else 9 if c < 1.5 else 5 if c < 3 else 1
        score += pts; notes.append(f"Crude ({brent['change_pct']:+.1f}%): +{pts}")

    # Rupee 10pts
    if rupee:
        c = abs(rupee.get("change_pct", 0))
        pts = 10 if c < 0.2 else 6 if c < 0.5 else 2
        score += pts; notes.append(f"Rupee ({rupee['change_pct']:+.3f}%): +{pts}")

    # News/Geo 15pts (0-10 slider → 0-15)
    geo_pts = round((news_score / 10) * 15)
    score += geo_pts; notes.append(f"Geo/News score: +{geo_pts}")

    # FII cash 10pts
    try:
        fv = float(str(fii.get("fii_cash","0")).replace("+","").replace(" Cr","").split("(")[0].strip())
        pts = 10 if fv > 500 else 7 if fv > 0 else 4 if fv > -500 else 1
    except:
        pts = 5
    score += pts; notes.append(f"FII cash: +{pts}")

    # FII futures 10pts (0-10 slider)
    score += fii_fut_score; notes.append(f"FII futures: +{fii_fut_score}")

    # OI / PCR 15pts
    pcr = oc.get("pcr") if oc else None
    if pcr:
        pts = 15 if 0.9<=pcr<=1.3 else 10 if pcr>1.3 else 5
        score += pts; notes.append(f"PCR ({pcr}): +{pts}")
    else:
        score += 8; notes.append("PCR (est): +8")

    # VIX 5pts
    if vix:
        v = vix["value"]
        pts = 5 if 12<=v<=17 else 2 if v<12 else 3
        score += pts; notes.append(f"VIX ({v}): +{pts}")

    # Max pain 5pts + PCR tech 5pts
    score += 8; notes.append("MaxPain+PCR tech: +8")

    score = min(score, 100)
    if score >= 60:
        return score, "FULL POSITION",  "sig-full",  "#00ff88", notes
    elif score >= 40:
        return score, "SMALL POSITION", "sig-small", "#ffcc00", notes
    else:
        return score, "NO TRADE",       "sig-none",  "#ff4466", notes

# ─── ALERT ENGINE ────────────────────────────────────────────────────────────

def generate_alerts(nifty, vix, brent, levels, double_pat, mp_results, ist_now, sent_alerts):
    alerts  = []
    new_tg  = []  # New telegram notifications

    # Max pain alerts
    for mp in mp_results:
        if mp["tradeable"]:
            msg = (f"🎯 MAXPAIN TRADE — {mp['instrument']}\n"
                   f"Spot: {mp['spot']:,} | MaxPain: {mp['max_pain']:,}\n"
                   f"Distance: {mp['abs_distance']:.0f} pts ({mp['direction']})\n"
                   f"Trade: {mp['trade']}")
            alerts.append(("fire", f"🎯 <b>MAXPAIN</b> — {mp['instrument']} spot {mp['abs_distance']:.0f}pts from max pain {mp['max_pain']:,} → {mp['trade']}"))
            tg_key = f"MAXPAIN_{mp['instrument']}_{mp['max_pain']}"
            if tg_key not in sent_alerts:
                new_tg.append(("MAXPAIN", f"Max Pain Trade — {mp['instrument']}", msg))
                sent_alerts.add(tg_key)
        else:
            dist_str = f"{mp['abs_distance']:.0f} pts ({mp['direction']} max pain {mp['max_pain']:,})"
            if ist_now.hour < MAXPAIN_TRADE_START_HOUR:
                alerts.append(("info", f"⏳ Max Pain Watch — {mp['instrument']}: {dist_str} | Trade window opens 12:00 noon"))
            else:
                alerts.append(("warn", f"📍 Max Pain — {mp['instrument']}: only {mp['abs_distance']:.0f} pts away (need {mp['min_distance']}+)"))

    # Double patterns
    if double_pat:
        if double_pat["dip_signal"] and double_pat["in_window"]:
            alerts.append(("fire", "🎯 <b>DOUBLEBOT</b> — Double bottom zone + trade window → Wait for reversal candle → CE"))
            if "DOUBLEBOT" not in sent_alerts:
                new_tg.append(("DOUBLEBOT", "Double Bottom Zone Active", f"Nifty in double bottom zone\nTrade window 9:30-11:30 AM active\nWait for reversal candle → CE long"))
                sent_alerts.add("DOUBLEBOT")
        elif double_pat["dip_signal"]:
            alerts.append(("warn", "📍 DOUBLEBOT watch — In double bottom zone, window not yet open"))

        if double_pat["top_signal"] and double_pat["in_window"]:
            alerts.append(("fire", "🎯 <b>DOUBLETOP</b> — Double top zone + trade window → Wait for rejection candle → PE"))
            if "DOUBLETOP" not in sent_alerts:
                new_tg.append(("DOUBLETOP", "Double Top Zone Active", f"Nifty in double top zone\nTrade window 9:30-11:30 AM active\nWait for rejection candle → PE"))
                sent_alerts.add("DOUBLETOP")
        elif double_pat["top_signal"]:
            alerts.append(("warn", "📍 DOUBLETOP watch — In double top zone, window not yet open"))

    # VIX
    if vix:
        v = vix["value"]
        if v > 20:
            alerts.append(("fire", f"⚡ <b>VIXSPIKE</b> — VIX {v} — High risk. Reduce size."))
            if "VIXSPIKE" not in sent_alerts:
                new_tg.append(("VIXSPIKE", f"VIX Spike: {v}", f"India VIX at {v}\nHigh volatility — reduce position size or stay out"))
                sent_alerts.add("VIXSPIKE")
        elif v > 17:
            alerts.append(("warn", f"⚠️ VIX elevated: {v} — trade carefully"))
        elif v < 12:
            alerts.append(("warn", f"💤 VIX too low: {v} — narrow range, skip if no setup"))

    # Crude / Iran
    if brent:
        chg = brent.get("change_pct", 0)
        val = brent.get("value", 100)
        if val < 95:
            alerts.append(("iran", f"🛢️ <b>IRANFIRE</b> watch — Brent ${val} below $95"))
            if "IRANFIRE_CRUDE" not in sent_alerts:
                new_tg.append(("IRANFIRE", "Crude Below $95!", f"Brent at ${val}\nIran trigger condition 1 met\nCheck deal news + FII futures"))
                sent_alerts.add("IRANFIRE_CRUDE")
        elif abs(chg) > 2:
            alerts.append(("warn", f"🛢️ Crude sharp move: {chg:+.2f}% — macro shift"))

    # Support / Resistance break
    if nifty and levels:
        curr = nifty["value"]
        s1   = levels["pivots"]["S1"]
        r1   = levels["pivots"]["R1"]
        if curr < s1:
            alerts.append(("fire", f"🔴 <b>BREAKDOWN</b> — Nifty {curr:,} below S1 {s1:,}"))
            if "BREAKDOWN" not in sent_alerts:
                new_tg.append(("BREAKDOWN", f"Support Broken: {curr:,} < S1 {s1:,}", f"Nifty broke below S1 pivot\nSpot: {curr:,} | S1: {s1:,}\nBears in control — review positions"))
                sent_alerts.add("BREAKDOWN")
        elif curr > r1:
            alerts.append(("fire", f"🟢 <b>BREAKOUT</b> — Nifty {curr:,} above R1 {r1:,}"))
            if "BREAKOUT" not in sent_alerts:
                new_tg.append(("BREAKOUT", f"Resistance Broken: {curr:,} > R1 {r1:,}", f"Nifty broke above R1 pivot\nSpot: {curr:,} | R1: {r1:,}\nBulls pushing — review positions"))
                sent_alerts.add("BREAKOUT")

    if not alerts:
        alerts.append(("good", "✅ All clear — No alerts. Monitor normally."))

    return alerts, new_tg, sent_alerts

# ─── CLAUDE PROMPT BUILDER ────────────────────────────────────────────────────

def build_prompt(nifty, sensex, bnf, vix, brent, wti, rupee, fii, oc_n, oc_s,
                 levels, alerts, mp_results, score, signal, day_info, ist_now, news_ctx):
    lines = [
        f"MORNING BRIEF — {ist_now.strftime('%d %b %Y %H:%M IST')}",
        f"Day: {day_info['day']} | Trading: {day_info['trading_instrument']} options"
        + (f" | EXPIRY: {day_info['expiry_instrument']}" if day_info['is_expiry'] else ""),
        f"News context: {news_ctx or 'None flagged'}",
        "",
        "── LIVE INDICES ──"
    ]
    for idx in [nifty, sensex, bnf]:
        if idx:
            lines.append(f"{idx['label']:12} {idx['value']:>10,.2f}  {idx['change_pct']:+.2f}%  H:{idx['high']:,} L:{idx['low']:,}")
    if vix:
        lines.append(f"India VIX    {vix['value']:>10}  {vix['change_pct']:+.2f}%")
    lines.append("\n── CRUDE & RUPEE ──")
    if brent: lines.append(f"Brent  ${brent['value']}  {brent['change_pct']:+.2f}%")
    if wti:   lines.append(f"WTI    ${wti['value']}  {wti['change_pct']:+.2f}%")
    if rupee: lines.append(f"USDINR ₹{rupee['value']}  {rupee['change_pct']:+.3f}%")
    lines.append("\n── FII ──")
    lines.append(f"FII Cash: {fii.get('fii_cash','N/A')} | DII: {fii.get('dii_cash','N/A')} | {fii.get('date','')} ({fii.get('source','')})")
    lines.append("\n── OPTION CHAIN (Nifty) ──")
    if oc_n:
        lines.append(f"PCR: {oc_n.get('pcr','N/A')} | MaxPain: {oc_n.get('max_pain','N/A')} | "
                     f"Call Wall: {oc_n.get('call_wall','N/A')} | Put Wall: {oc_n.get('put_wall','N/A')} | Expiry: {oc_n.get('expiry','')}")
    if oc_s:
        lines.append(f"Sensex OC: PCR {oc_s.get('pcr','N/A')} | MaxPain: {oc_s.get('max_pain','N/A')} | Expiry: {oc_s.get('expiry','')}")
    if levels:
        pv = levels["pivots"]
        lines.append(f"\n── AUTO LEVELS (Nifty) ──")
        lines.append(f"R3:{pv['R3']:,} R2:{pv['R2']:,} R1:{pv['R1']:,} P:{pv['P']:,} S1:{pv['S1']:,} S2:{pv['S2']:,} S3:{pv['S3']:,}")
        if levels["dip_zone_low"]:
            lines.append(f"Double Top/Bot Zone: {levels['dip_zone_low']:,}–{levels['dip_zone_high']:,} | Window: 9:30–11:30 AM")
    if mp_results:
        lines.append("\n── MAX PAIN STATUS ──")
        for mp in mp_results:
            lines.append(f"{mp['instrument']}: Spot {mp['spot']:,} | MaxPain {mp['max_pain']:,} | Distance {mp['abs_distance']:.0f}pts {mp['direction']} | {'TRADEABLE ✅' if mp['tradeable'] else 'Monitoring'}")
    lines.append(f"\n── APP SCORE: {score}/100 → {signal} ──")
    lines.append("\n── ACTIVE ALERTS ──")
    for t, msg in alerts:
        import re
        clean_msg = re.sub(r'<[^>]+>', '', msg)
        lines.append(f"• {clean_msg}")
    lines.append("\nPlease give: 3 scenarios (bull/bear/sideways) with probability %, entry strike, target pts, stop pts, timing. Plus one-line trade call.")
    return "\n".join(lines)

# ─── RENDER HELPERS ───────────────────────────────────────────────────────────

def card(label, val, chg, chg_p, sub="", color="g", invert=False):
    pos = (chg >= 0) ^ invert
    cls = "up" if pos else "dn"
    arr = "▲" if chg >= 0 else "▼"
    st.markdown(f"""
    <div class="card card-{color}">
        <div class="lbl">{label}</div>
        <div class="val {cls}">{val}</div>
        <div class="sub"><span class="{cls}">{arr} {abs(chg):.2f} ({abs(chg_p):.2f}%)</span></div>
        {f'<div class="sub">{sub}</div>' if sub else ''}
    </div>""", unsafe_allow_html=True)

def alert_html(t, msg):
    cls = {"fire":"al-fire","warn":"al-warn","good":"al-good","info":"al-info","iran":"al-iran","kw":"al-kw"}.get(t,"al-info")
    st.markdown(f'<div class="al {cls}">{msg}</div>', unsafe_allow_html=True)

# ─── MAIN APP ─────────────────────────────────────────────────────────────────

def main():
    # Session state
    for k, v in [("news_ctx",""), ("news_score",7), ("fii_fut_score",5),
                  ("iran_deal",False), ("fii_fut_long",False),
                  ("sent_alerts",set()), ("prev_mp_nifty",None), ("prev_mp_sensex",None),
                  ("last_tg_time", 0)]:
        if k not in st.session_state:
            st.session_state[k] = v

    ist_now   = datetime.now(IST)
    day_info  = get_day_info(ist_now)
    mkt_open  = is_market_open(ist_now)
    pre_mkt   = is_premarket(ist_now)
    is_wknd   = ist_now.weekday() >= 5

    # Auto-refresh only during market hours + premarket
    if mkt_open or pre_mkt:
        st_autorefresh(interval=REFRESH_MS, key="refresh")

    # ── HEADER ──
    status_color = "#00ff88" if mkt_open else "#ffcc00" if pre_mkt else "#555"
    status_text  = "MARKET OPEN" if mkt_open else "PRE-MARKET" if pre_mkt else "MARKET CLOSED"
    st.markdown(f"""
    <div style="margin-bottom:10px;">
        <div style="font-size:9px;letter-spacing:3px;color:#2a2a2a;font-family:'JetBrains Mono',monospace;">VERITY TRADING SYSTEMS v2</div>
        <div style="font-size:21px;font-weight:700;color:#fff;font-family:'Rajdhani',sans-serif;letter-spacing:1px;">
            MARKET<span style="color:#00ff88">_</span>CENTRE
        </div>
        <div style="font-size:10px;color:#444;font-family:'JetBrains Mono',monospace;">
            {ist_now.strftime('%a %d %b %Y  •  %H:%M IST')}
            &nbsp;•&nbsp;<span style="color:{status_color}">{status_text}</span>
            &nbsp;•&nbsp;<span style="color:#00ccff">{day_info['trading_instrument']}</span> day
            {('&nbsp;•&nbsp;<span style="color:#ff9944">⚡ ' + day_info['expiry_instrument'] + ' EXPIRY</span>') if day_info['is_expiry'] else ''}
        </div>
    </div>""", unsafe_allow_html=True)

    # ── CLOSED SCREEN ──
    if is_wknd:
        st.markdown('<div class="al al-warn">🗓️ Weekend — Market closed. No data refresh. Monitoring Iran/crude news only.</div>', unsafe_allow_html=True)
        if brent := get_brent():
            card("Brent Crude (Weekend Monitor)", f"${brent['value']}", brent['change'], brent['change_pct'],
                 "⚡ IRAN WATCH" if brent['value'] < 95 else "", "o")
        st.markdown(f"""
        <div class="al al-info" style="margin-top:10px;">
            <b>Keywords ready for Monday:</b><br>
            {'  '.join(f'<span class="pill pp">{k}</span>' for k in KEYWORDS)}
        </div>""", unsafe_allow_html=True)
        return

    # ── MORNING INPUT ──
    with st.expander("☀️ Morning Input — fill once (30 sec)", expanded=(ist_now.hour < 10)):
        st.session_state.news_ctx = st.text_input(
            "Today's news in one line",
            value=st.session_state.news_ctx,
            placeholder="e.g. Iran strikes overnight, Asia weak, crude up 2%"
        )
        c1, c2 = st.columns(2)
        with c1:
            st.session_state.news_score    = st.slider("Geo calm (10=calm, 0=crisis)", 0, 10, st.session_state.news_score)
            st.session_state.iran_deal     = st.checkbox("Iran deal news active?", value=st.session_state.iran_deal)
        with c2:
            st.session_state.fii_fut_score = st.slider("FII futures (10=heavy long, 0=heavy short)", 0, 10, st.session_state.fii_fut_score)
            st.session_state.fii_fut_long  = st.checkbox("FII futures net long?", value=st.session_state.fii_fut_long)

    # ── FETCH DATA (only during market/premarket) ──
    if mkt_open or pre_mkt:
        with st.spinner("Fetching live data..."):
            nifty  = get_nifty()
            sensex = get_sensex()
            bnf    = get_banknifty()
            vix    = get_vix()
            brent  = get_brent()
            wti    = get_wti()
            rupee  = get_rupee()
            fii    = get_fii()
            oc_n   = get_option_chain("NIFTY")
            oc_s   = get_option_chain("SENSEX") if day_info["is_expiry"] and day_info["expiry_instrument"] == "Sensex" else None
    else:
        nifty=sensex=bnf=vix=brent=wti=rupee=None
        fii={"fii_cash":"—","dii_cash":"—","date":"—","source":"Closed"}
        oc_n=oc_s=None
        st.markdown('<div class="al al-info">⏰ Outside market hours — data paused to save battery. App resumes 7:45 AM IST.</div>', unsafe_allow_html=True)

    # ── COMPUTE ──
    levels     = compute_levels(nifty)
    double_pat = detect_double_pattern(nifty, levels, ist_now)
    mp_results = check_maxpain(day_info, nifty, sensex, oc_n, oc_s, ist_now)
    score, signal, sig_cls, sig_col, breakdown = weighted_score(
        vix, brent, rupee, fii, oc_n,
        st.session_state.news_score,
        st.session_state.fii_fut_score
    )
    alerts, new_tg, st.session_state.sent_alerts = generate_alerts(
        nifty, vix, brent, levels, double_pat, mp_results,
        ist_now, st.session_state.sent_alerts
    )

    # ── SEND TELEGRAM (rate limit: max 1 per 5 min per alert type) ──
    now_ts = time.time()
    if new_tg and (now_ts - st.session_state.last_tg_time > 300):
        for kw, title, details in new_tg:
            telegram_alert(kw, title, details, action=True)
        st.session_state.last_tg_time = now_ts

    # ── ALERTS ──
    st.markdown('<div class="sec">🚨 Live Alerts</div>', unsafe_allow_html=True)
    for t, msg in alerts:
        alert_html(t, msg)

    # ── SIGNAL BANNER ──
    if mkt_open or pre_mkt:
        st.markdown(f"""
        <div class="sig {sig_cls}">
            <div>
                <div style="font-size:9px;color:{sig_col};letter-spacing:3px;font-family:'JetBrains Mono',monospace;">SIGNAL</div>
                <div style="font-size:19px;font-weight:900;color:{sig_col};font-family:'JetBrains Mono',monospace;">{signal}</div>
                <div style="font-size:9px;color:#444;font-family:'JetBrains Mono',monospace;">{day_info['trading_instrument']} • {day_info['day']}</div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:9px;color:#444;">SCORE</div>
                <div style="font-size:30px;font-weight:900;color:{sig_col};font-family:'JetBrains Mono',monospace;">{score}</div>
                <div style="font-size:9px;color:#333;">/100</div>
            </div>
        </div>""", unsafe_allow_html=True)

    # ── INDICES ──
    if nifty or sensex:
        st.markdown('<div class="sec">📈 Indices</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if nifty:
                card("Nifty 50", f"{nifty['value']:,.2f}", nifty['change'], nifty['change_pct'],
                     f"H:{nifty['high']:,}  L:{nifty['low']:,}", "g" if nifty['change_pct']>=0 else "r")
            if bnf:
                card("Bank Nifty", f"{bnf['value']:,.2f}", bnf['change'], bnf['change_pct'],
                     f"H:{bnf['high']:,}  L:{bnf['low']:,}", "g" if bnf['change_pct']>=0 else "r")
        with c2:
            if sensex:
                card("BSE Sensex", f"{sensex['value']:,.2f}", sensex['change'], sensex['change_pct'],
                     color="g" if sensex['change_pct']>=0 else "r")
            if vix:
                vc = "r" if vix['value']>18 else "y" if vix['value']>14 else "g"
                sig_v = "HIGH RISK" if vix['value']>18 else "MODERATE" if vix['value']>14 else "LOW VOL"
                card("India VIX", str(vix['value']), vix['change'], vix['change_pct'], sig_v, vc, invert=True)

    # ── CRUDE + RUPEE ──
    if brent or rupee:
        st.markdown('<div class="sec">🛢️ Crude & Rupee</div>', unsafe_allow_html=True)
        c3, c4 = st.columns(2)
        with c3:
            if brent:
                card("Brent Crude", f"${brent['value']}", brent['change'], brent['change_pct'],
                     "⚡ IRAN WATCH — below $95" if brent['value']<95 else "", "o")
            if wti:
                card("WTI Crude", f"${wti['value']}", wti['change'], wti['change_pct'], color="o")
        with c4:
            if rupee:
                card("USD/INR", f"₹{rupee['value']}", rupee['change'], rupee['change_pct'],
                     "Strengthening ↑" if rupee['change']<0 else "Weakening ↓", "p", invert=True)

    # ── MAX PAIN MONITOR ──
    if day_info["is_expiry"] and mp_results:
        st.markdown('<div class="sec">🎯 Max Pain Monitor — Expiry Day</div>', unsafe_allow_html=True)
        for mp in mp_results:
            cls  = "al-fire" if mp["tradeable"] else "al-warn" if mp["abs_distance"] >= mp["min_distance"]*0.7 else "al-info"
            d_col= "dn" if mp["distance"]>0 else "up"
            st.markdown(f"""
            <div class="al {cls}">
                <b>{mp['instrument']} Max Pain — Expiry {mp['expiry']}</b><br>
                Spot: <b>{mp['spot']:,}</b> &nbsp;|&nbsp; Max Pain: <b>{mp['max_pain']:,}</b><br>
                Distance: <span class="{d_col}"><b>{mp['abs_distance']:.0f} pts {mp['direction']}</b></span>
                &nbsp;(min needed: {mp['min_distance']}pts)<br>
                {'✅ <b>TRADEABLE</b> → ' + mp['trade'] if mp['tradeable'] else
                 ('⏳ Waiting for noon window' if ist_now.hour < 12 else f"📍 Distance only {mp['abs_distance']:.0f}pts — need {mp['min_distance']}+")}
            </div>""", unsafe_allow_html=True)

    # ── AUTO LEVELS ──
    if levels and nifty:
        st.markdown('<div class="sec">📐 Auto-Computed Pivot Levels</div>', unsafe_allow_html=True)
        curr = nifty["value"]
        pv   = levels["pivots"]
        rows = [
            (pv["R3"],"R3","resistance","weak"),
            (pv["R2"],"R2","resistance","moderate"),
            (pv["R1"],"R1 ← Key","resistance","strong"),
            (pv["P"], "Pivot","pivot","strong"),
            (pv["S1"],"S1 ← Key","support","strong"),
            (pv["S2"],"S2","support","moderate"),
            (pv["S3"],"S3","support","weak"),
        ]
        for lvl, name, ltype, strength in sorted(rows, key=lambda x: x[0], reverse=True):
            near = abs(lvl - curr) < 35
            col  = "#00ff88" if ltype=="support" else "#ff4466" if ltype=="resistance" else "#ffcc00"
            bg   = "rgba(255,255,255,0.05)" if near else "rgba(255,255,255,0.02)"
            dist = curr - lvl
            dist_str = f"+{abs(dist):.0f}" if dist < 0 else f"-{abs(dist):.0f}"
            st.markdown(f"""
            <div class="lvl" style="background:{bg};border-left:2px solid {col}20;">
                <span style="font-size:10px;color:#777;">{name}</span>
                <span style="font-size:13px;font-weight:700;color:{col};">{lvl:,}</span>
                <span style="font-size:10px;color:#444;">{"◀ NEAR" if near else dist_str+" pts"}</span>
            </div>""", unsafe_allow_html=True)

        if levels["dip_zone_low"]:
            in_dip = levels["dip_zone_low"] <= curr <= levels["dip_zone_high"]
            in_win = 9 <= ist_now.hour <= 11
            dip_cls = "al-fire" if (in_dip and in_win) else "al-warn" if in_dip or in_win else "al-info"
            st.markdown(f"""
            <div class="al {dip_cls}" style="margin-top:6px;">
                ⚡ <b>Double Top/Bot Zone: {levels['dip_zone_low']:,}–{levels['dip_zone_high']:,}</b>
                &nbsp;|&nbsp; Window: 9:30–11:30 AM &nbsp;|&nbsp; Range today: {levels['day_range']} pts<br>
                {'🔴 <b>ZONE HIT + WINDOW ACTIVE</b> — Watch for confirmation candle!' if (in_dip and in_win) else
                 '📍 In zone — window not open yet' if in_dip else
                 '⏰ Window open — watch for price to enter zone' if in_win else
                 'Monitoring...'}
            </div>""", unsafe_allow_html=True)

    # ── OPTIONS DATA ──
    if oc_n:
        st.markdown('<div class="sec">📊 Options Data</div>', unsafe_allow_html=True)
        c5, c6 = st.columns(2)
        with c5:
            pcr = oc_n.get("pcr")
            pc  = "g" if pcr and 0.9<=pcr<=1.3 else "r" if pcr and pcr<0.8 else "y"
            ps  = "BULLISH" if pcr and pcr>1.3 else "BEARISH" if pcr and pcr<0.8 else "NEUTRAL"
            st.markdown(f"""
            <div class="card card-{pc}">
                <div class="lbl">PCR — {oc_n.get('expiry','')}</div>
                <div class="val {'up' if pcr and pcr>=1 else 'dn' if pcr and pcr<0.8 else 'nt'}">{pcr or '—'}</div>
                <div class="sub"><span class="pill p{pc}">{ps}</span></div>
            </div>""", unsafe_allow_html=True)
            mp = oc_n.get("max_pain")
            mp_dist = round(nifty["value"] - mp, 0) if mp and nifty else None
            st.markdown(f"""
            <div class="card card-y">
                <div class="lbl">Max Pain (Nifty)</div>
                <div class="val nt">{f'{mp:,}' if mp else '—'}</div>
                <div class="sub">{f'Spot is {abs(mp_dist):.0f}pts {"above" if mp_dist>0 else "below"}' if mp_dist is not None else ''}</div>
            </div>""", unsafe_allow_html=True)
        with c6:
            cw = oc_n.get("call_wall")
            pw = oc_n.get("put_wall")
            st.markdown(f"""
            <div class="card card-r"><div class="lbl">Call Wall (Resistance)</div>
            <div class="val dn">{f'{cw:,}' if cw else '—'}</div></div>
            <div class="card card-g"><div class="lbl">Put Wall (Support)</div>
            <div class="val up">{f'{pw:,}' if pw else '—'}</div></div>
            """, unsafe_allow_html=True)

    # ── FII ──
    st.markdown('<div class="sec">🏦 FII / DII</div>', unsafe_allow_html=True)
    c7, c8 = st.columns(2)
    fv = str(fii.get("fii_cash","—"))
    with c7:
        st.markdown(f"""
        <div class="card card-{'g' if '+' in fv else 'r'}">
            <div class="lbl">FII Cash ({fii.get('source','')})</div>
            <div class="val {'up' if '+' in fv else 'dn'}">{fv}</div>
            <div class="sub">{fii.get('date','')}</div>
        </div>""", unsafe_allow_html=True)
    with c8:
        st.markdown(f"""
        <div class="card card-b">
            <div class="lbl">DII Cash</div>
            <div class="val wt">{fii.get('dii_cash','—')}</div>
        </div>""", unsafe_allow_html=True)

    # ── IRAN TRIGGER ──
    st.markdown('<div class="sec">🌍 Iran / Crude Trigger</div>', unsafe_allow_html=True)
    c1_iran = (brent["value"] < 95) if brent else False
    c2_iran = st.session_state.iran_deal
    c3_iran = st.session_state.fii_fut_long
    iran_met = sum([c1_iran, c2_iran, c3_iran])
    iran_cls = "al-iran" if iran_met >= 2 else "al-warn" if iran_met == 1 else "al-info"
    st.markdown(f"""
    <div class="al {iran_cls}">
        <b>{'⚡ IRANFIRE — TRIGGER ACTIVE' if iran_met>=2 else f'Monitoring — {iran_met}/3 conditions'}</b><br>
        {'✅' if c1_iran else '❌'} Brent below $95 — Current: <b>${brent['value'] if brent else '—'}</b><br>
        {'✅' if c2_iran else '⏳'} Iran deal final stage (set above)<br>
        {'✅' if c3_iran else '⏳'} FII futures net long (set above)<br>
        <span style="font-size:9px;color:#666;">All 3 → Bank Nifty monthly straddle | Keyword: <b>IRANFIRE</b></span>
    </div>""", unsafe_allow_html=True)

    # ── KEYWORDS REFERENCE ──
    st.markdown('<div class="sec">⌨️ Alert Keywords</div>', unsafe_allow_html=True)
    kw_html = " &nbsp; ".join(f'<span class="pill pp">{k}</span> <span style="font-size:9px;color:#555;">{v}</span>' for k,v in KEYWORDS.items())
    st.markdown(f'<div style="line-height:2.2;">{kw_html}</div>', unsafe_allow_html=True)

    # ── SCORE BREAKDOWN ──
    with st.expander("📐 Score Breakdown", expanded=False):
        for b in breakdown:
            st.markdown(f'<div style="font-size:10px;color:#555;font-family:\'JetBrains Mono\',monospace;padding:2px 0;">• {b}</div>', unsafe_allow_html=True)

    # ── CLAUDE PROMPT ──
    st.markdown('<div class="sec">🤖 Morning Brief Prompt — Copy & Paste to Claude</div>', unsafe_allow_html=True)
    prompt = build_prompt(nifty, sensex, bnf, vix, brent, wti, rupee, fii, oc_n, oc_s,
                          levels, alerts, mp_results, score, signal, day_info, ist_now,
                          st.session_state.news_ctx)
    st.text_area("All live data pre-loaded — copy and paste into Claude chat", value=prompt, height=220)

    # ── FOOTER ──
    st.markdown(f"""
    <div style="text-align:center;padding:12px 0 4px;font-size:9px;color:#1e1e1e;
                font-family:'JetBrains Mono',monospace;letter-spacing:2px;">
        VERITY v2 • AUTO-LEVELS • TELEGRAM ALERTS • 15MIN REFRESH • {ist_now.strftime('%H:%M IST')}
    </div>""", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
