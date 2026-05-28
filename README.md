# Verity Trading Centre 📊
### Real-time Market Monitor for Nilesh

---

## What This Does
- Pulls live data every 5 minutes: Nifty, Sensex, Bank Nifty, VIX, Brent, WTI, Rupee, Global markets
- Fires alerts automatically: VIX spikes, double dip zone hits, Iran/crude trigger, support breaks
- Trade score + signal: NO TRADE / SMALL / FULL POSITION
- Pre-loaded Claude prompt: one copy-paste for full morning brief
- Works on Android (OnePlus) browser — no app install needed

---

## SETUP (One Time — 10 minutes)

### Option A: Run on Your Laptop (Easiest)
```bash
# 1. Install Python (if not already) — python.org
# 2. Open terminal/command prompt
# 3. Install packages
pip install streamlit yfinance pandas requests pytz streamlit-autorefresh

# 4. Run the app
streamlit run app.py

# 5. Opens at http://localhost:8501
# Access from phone: http://YOUR_LAPTOP_IP:8501
# (Find IP: ipconfig on Windows / ifconfig on Mac)
```

### Option B: Deploy Free on Streamlit Cloud (Access from anywhere)
1. Create free account at **share.streamlit.io**
2. Upload app.py + requirements.txt to a GitHub repo
3. Deploy from Streamlit Cloud — get a public URL
4. Open that URL on your OnePlus browser
5. Add to home screen → works like an app

### Option C: Deploy Free on Render.com
1. Create free account at **render.com**
2. New → Web Service → connect GitHub repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
5. Free tier — spins down after 15 min inactivity (ping it once to wake up)

---

## ANDROID (OnePlus) — Add to Home Screen
1. Open Chrome on your phone
2. Go to your app URL
3. Tap ⋮ menu → "Add to Home screen"
4. Name it "Trading Centre"
5. Now it opens like a native app — full screen

---

## Alert Thresholds (Edit in app.py → ALERTS section)
- VIX spike alert: 18.0
- VIX low (skip trading): 13.0
- Nifty double dip zone: 23800–23860
- Nifty resistance: 24200
- Crude Iran trigger: $95 (Brent)
- Double dip window: 10:15–10:45 AM IST

---

## Daily Workflow
1. **7:45 AM** — Open Trading Centre on phone
2. Check alerts, score, key levels
3. Copy pre-loaded prompt → paste into Claude → get full brief with scenarios
4. **9:15 AM** — Watch market open, centre auto-refreshes every 5 min
5. **10:15–10:45 AM** — Double dip window alert fires automatically if zone hit
6. Act on Claude's confirmed setup

---

## Data Sources (All Free)
- Indices, VIX, Crude, Rupee: Yahoo Finance (yfinance)
- FII data: Manual input still needed (check Moneycontrol morning)
- PCR/Max Pain: Manual input still needed (check NSE site)

---

## Notes
- No API keys needed — fully free to run
- FII futures + PCR + Max Pain cannot be auto-fetched (paid APIs only)
  → These show in Claude prompt for you to fill manually
- Iran deal status = manual monitor (news)
- To add Claude API autonomous analysis later: add ANTHROPIC_API_KEY to .env

---

*Verity Trading Systems — Built for Nilesh*
