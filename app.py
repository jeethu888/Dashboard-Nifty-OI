import os
import time
from datetime import datetime
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from fyers_apiv3 import fyersModel
from streamlit_autorefresh import st_autorefresh

# -------------------------------------------------
# Page Config
# -------------------------------------------------
st.set_page_config(
    page_title="Nifty OI Dashboard | Fyers",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------
# Load Credentials
# -------------------------------------------------
load_dotenv()

APP_ID = os.getenv("FYERS_APP_ID", "")
ACCESS_TOKEN = os.getenv("FYERS_ACCESS_TOKEN", "")

# -------------------------------------------------
# Sidebar - Settings
# -------------------------------------------------
with st.sidebar:
    st.title("⚙️ Settings")
    
    st.markdown("### Credentials")
    app_id_input = st.text_input("Fyers App ID", value=APP_ID, type="default")
    access_token_input = st.text_input("Access Token", value=ACCESS_TOKEN, type="password")
    
    st.markdown("---")
    st.markdown("### Dashboard Options")
    
    strike_count = st.slider("Strikes on each side of ATM", min_value=5, max_value=25, value=15, step=1)
    refresh_seconds = st.selectbox("Auto Refresh (seconds)", options=[30, 45, 60, 90, 120], index=1)
    
    show_greeks = st.checkbox("Show Greeks (Delta, IV)", value=False)
    
    st.markdown("---")
    st.caption("OI data updates from NSE approximately every 2-3 minutes.")
    st.caption("This dashboard polls Fyers Option Chain API.")

# Use inputs if provided
APP_ID = app_id_input.strip() or APP_ID
ACCESS_TOKEN = access_token_input.strip() or ACCESS_TOKEN

# -------------------------------------------------
# Helper Functions
# -------------------------------------------------
@st.cache_resource
def get_fyers_client(app_id: str, access_token: str):
    if not app_id or not access_token:
        return None
    return fyersModel.FyersModel(client_id=app_id, token=access_token, is_async=False, log_path="")


def fetch_option_chain(fyers, strike_count: int = 15, greeks: bool = False):
    """Fetch Nifty option chain from Fyers"""
    data = {
        "symbol": "NSE:NIFTY50-INDEX",
        "strikecount": strike_count,
    }
    if greeks:
        data["greeks"] = "1"
    
    response = fyers.optionchain(data=data)
    return response


def process_option_chain(response: dict) -> tuple[pd.DataFrame, dict]:
    """Convert Fyers response into a clean DataFrame + summary"""
    if response.get("s") != "ok":
        raise Exception(response.get("message", "Unknown error from Fyers API"))
    
    data = response.get("data", {})
    options = data.get("optionsChain", [])
    
    if not options:
        raise Exception("No option chain data received")
    
    # Separate Calls and Puts
    calls = []
    puts = []
    
    for item in options:
        row = {
            "strike": item.get("strike_price"),
            "symbol": item.get("symbol"),
            "ltp": item.get("ltp"),
            "oi": item.get("oi", 0),
            "oich": item.get("oich", 0),
            "oichp": item.get("oichp", 0),
            "volume": item.get("volume", 0),
            "prev_oi": item.get("prev_oi", 0),
            "bid": item.get("bid"),
            "ask": item.get("ask"),
        }
        
        # Greeks if available
        if "delta" in item:
            row["delta"] = item.get("delta")
            row["iv"] = item.get("iv")
            row["gamma"] = item.get("gamma")
            row["theta"] = item.get("theta")
            row["vega"] = item.get("vega")
        
        if item.get("option_type") == "CE":
            calls.append(row)
        elif item.get("option_type") == "PE":
            puts.append(row)
    
    df_calls = pd.DataFrame(calls).sort_values("strike")
    df_puts = pd.DataFrame(puts).sort_values("strike")
    
    # Merge on strike
    df = pd.merge(
        df_calls,
        df_puts,
        on="strike",
        how="outer",
        suffixes=("_ce", "_pe")
    ).sort_values("strike").reset_index(drop=True)
    
    # Summary
    summary = {
        "call_oi_total": data.get("callOi", 0),
        "put_oi_total": data.get("putOi", 0),
        "expiry": data.get("date") or data.get("expiryData", [{}])[0].get("date", "N/A"),
        "spot": None,
    }
    
    # Try to get spot from first item or India VIX section
    if options:
        # Some responses include underlying price
        summary["spot"] = options[0].get("fp")  # future price sometimes available
    
    return df, summary


def style_oi_change(val):
    """Color positive/negative OI change"""
    if pd.isna(val):
        return ""
    if val > 0:
        return "color: #00c853; font-weight: 600"
    elif val < 0:
        return "color: #ff1744; font-weight: 600"
    return ""


# -------------------------------------------------
# Main App
# -------------------------------------------------
st.title("📊 Nifty OI + Change in OI Dashboard")
st.caption(f"Powered by Fyers API  •  Auto-refresh every {refresh_seconds}s")

# Auto refresh
st_autorefresh(interval=refresh_seconds * 1000, key="oi_refresh")

if not APP_ID or not ACCESS_TOKEN:
    st.error("⚠️ Please enter your **Fyers App ID** and **Access Token** in the sidebar.")
    st.info("You can also create a `.env` file with `FYERS_APP_ID` and `FYERS_ACCESS_TOKEN`.")
    st.stop()

fyers = get_fyers_client(APP_ID, ACCESS_TOKEN)

if fyers is None:
    st.error("Failed to initialize Fyers client. Check your credentials.")
    st.stop()

# Fetch data
with st.spinner("Fetching latest Option Chain..."):
    try:
        response = fetch_option_chain(fyers, strike_count=strike_count, greeks=show_greeks)
        df, summary = process_option_chain(response)
    except Exception as e:
        st.error(f"Error fetching data: {str(e)}")
        st.stop()

# -------------------------------------------------
# Top Metrics
# -------------------------------------------------
col1, col2, col3, col4, col5 = st.columns(5)

total_call_oi = summary["call_oi_total"]
total_put_oi = summary["put_oi_total"]
pcr = round(total_put_oi / total_call_oi, 3) if total_call_oi > 0 else 0

with col1:
    st.metric("Total Call OI", f"{total_call_oi:,.0f}")
with col2:
    st.metric("Total Put OI", f"{total_put_oi:,.0f}")
with col3:
    st.metric("PCR (OI)", pcr, help="Put OI / Call OI")
with col4:
    st.metric("Expiry", summary["expiry"])
with col5:
    st.metric("Last Updated", datetime.now().strftime("%H:%M:%S"))

st.markdown("---")

# -------------------------------------------------
# Main OI Table
# -------------------------------------------------
st.subheader("Strike-wise Open Interest & Change in OI")

# Prepare display dataframe
display_cols = {
    "strike": "Strike",
    "oi_ce": "Call OI",
    "oich_ce": "Call ΔOI",
    "volume_ce": "Call Vol",
    "ltp_ce": "CE LTP",
    "ltp_pe": "PE LTP",
    "volume_pe": "Put Vol",
    "oich_pe": "Put ΔOI",
    "oi_pe": "Put OI",
}

# Rename for display
df_display = df.rename(columns=display_cols)

# Select only needed columns that exist
available_cols = [c for c in display_cols.values() if c in df_display.columns]
df_show = df_display[available_cols].copy()

# Format numbers
for col in ["Call OI", "Put OI", "Call ΔOI", "Put ΔOI", "Call Vol", "Put Vol"]:
    if col in df_show.columns:
        df_show[col] = df_show[col].fillna(0).astype(int)

# Highlight highest OI
if "Call OI" in df_show.columns and "Put OI" in df_show.columns:
    max_call_oi = df_show["Call OI"].max()
    max_put_oi = df_show["Put OI"].max()
    
    def highlight_max_oi(row):
        styles = [""] * len(row)
        if "Call OI" in row.index and row["Call OI"] == max_call_oi and max_call_oi > 0:
            styles[row.index.get_loc("Call OI")] = "background-color: #ffcdd2; font-weight: bold"
        if "Put OI" in row.index and row["Put OI"] == max_put_oi and max_put_oi > 0:
            styles[row.index.get_loc("Put OI")] = "background-color: #c8e6c9; font-weight: bold"
        return styles
    
    styled = df_show.style.apply(highlight_max_oi, axis=1)
    
    # Color ΔOI
    if "Call ΔOI" in df_show.columns:
        styled = styled.map(style_oi_change, subset=["Call ΔOI"])
    if "Put ΔOI" in df_show.columns:
        styled = styled.map(style_oi_change, subset=["Put ΔOI"])
else:
    styled = df_show.style

st.dataframe(
    styled,
    use_container_width=True,
    height=600,
    hide_index=True
)

# -------------------------------------------------
# Quick Insights
# -------------------------------------------------
st.markdown("---")
st.subheader("Quick Insights")

col_a, col_b = st.columns(2)

with col_a:
    if "Call OI" in df_show.columns:
        top_call = df_show.loc[df_show["Call OI"].idxmax()]
        st.info(f"**Highest Call OI (Resistance zone):** {int(top_call['Strike'])}  •  OI: {int(top_call['Call OI']):,}")

with col_b:
    if "Put OI" in df_show.columns:
        top_put = df_show.loc[df_show["Put OI"].idxmax()]
        st.success(f"**Highest Put OI (Support zone):** {int(top_put['Strike'])}  •  OI: {int(top_put['Put OI']):,}")

# Biggest OI changes
st.markdown("#### Biggest Change in OI (today)")

col_c, col_d = st.columns(2)

with col_c:
    if "Call ΔOI" in df_show.columns:
        biggest_call_build = df_show.loc[df_show["Call ΔOI"].idxmax()]
        biggest_call_unwind = df_show.loc[df_show["Call ΔOI"].idxmin()]
        st.write(f"Call Build-up: **{int(biggest_call_build['Strike'])}** (+{int(biggest_call_build['Call ΔOI']):,})")
        st.write(f"Call Unwinding: **{int(biggest_call_unwind['Strike'])}** ({int(biggest_call_unwind['Call ΔOI']):,})")

with col_d:
    if "Put ΔOI" in df_show.columns:
        biggest_put_build = df_show.loc[df_show["Put ΔOI"].idxmax()]
        biggest_put_unwind = df_show.loc[df_show["Put ΔOI"].idxmin()]
        st.write(f"Put Build-up: **{int(biggest_put_build['Strike'])}** (+{int(biggest_put_build['Put ΔOI']):,})")
        st.write(f"Put Unwinding: **{int(biggest_put_unwind['Strike'])}** ({int(biggest_put_unwind['Put ΔOI']):,})")

# -------------------------------------------------
# Footer
# -------------------------------------------------
st.markdown("---")
st.caption("This is an educational tool. OI data is delayed as per exchange updates. Not financial advice.")
st.caption("Built with Fyers API + Streamlit")
