# Nifty OI Dashboard (Fyers API)

A clean, auto-refreshing dashboard to monitor **Nifty Open Interest (OI)** and **Change in OI** using the official Fyers API.

### Features

- Live Nifty Option Chain with **OI** and **Change in OI** (`oich`)
- Auto-refresh every 30–120 seconds (configurable)
- Highlights highest Call OI (resistance) and Put OI (support)
- Shows biggest OI build-up / unwinding
- PCR (Put-Call Ratio)
- Optional Greeks (Delta, IV, etc.)
- Works on Windows / Mac / Linux / Cloud (Streamlit Cloud, Railway, etc.)

> **Note**: NSE updates Open Interest roughly every 2–3 minutes. This dashboard polls the Fyers Option Chain API, so it cannot update OI every second.

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/nifty-oi-dashboard.git
cd nifty-oi-dashboard
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add your Fyers credentials

Create a file named `.env` in the project root:

```env
FYERS_APP_ID=your_app_id_here
FYERS_ACCESS_TOKEN=your_access_token_here
```

Or just paste them in the sidebar when the app is running.

### 4. Run the dashboard

```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`.

---

## How to get Fyers App ID & Access Token

1. Go to [https://myapi.fyers.in](https://myapi.fyers.in)
2. Create an App (if you don’t have one)
3. Generate Access Token (valid for 1 day usually)
4. Copy **App ID** and **Access Token**

---

## Project Structure

```
nifty-oi-dashboard/
├── app.py                 # Main Streamlit dashboard
├── requirements.txt
├── .env.example
├── README.md
└── .gitignore
```

---

## Tips

- Use **45 or 60 seconds** refresh for best balance between speed and rate limits.
- Highest Call OI ≈ Resistance zone
- Highest Put OI ≈ Support zone
- Positive ΔOI = fresh writing / build-up
- Negative ΔOI = covering / unwinding

---

## Disclaimer

This tool is for educational and informational purposes only.  
Options trading involves substantial risk of loss.  
Not financial advice.
