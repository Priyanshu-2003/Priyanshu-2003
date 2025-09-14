import streamlit as st
import pandas as pd
import redis
import json
import time
from pathlib import Path
import sys

# --- Path Setup ---
# This allows running the dashboard from the project root (e.g., `streamlit run trading_engine/dashboard.py`)
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))


# --- Page Configuration ---
st.set_page_config(
    page_title="Trading Engine Dashboard",
    layout="wide",
)

# --- Redis Connection ---
@st.cache_resource
def get_redis_client():
    """Caches the Redis connection."""
    try:
        from utils.config_loader import load_config
        config_path = project_root / 'config' / 'config.yaml'
        if not config_path.exists():
            config_path = project_root / 'config' / 'default.yaml'
        config = load_config(config_path)
        redis_config = config.get('redis', {})
        client = redis.Redis(
            host=redis_config.get('host', 'localhost'),
            port=redis_config.get('port', 6379),
            db=redis_config.get('db', 0),
            decode_responses=True
        )
        # Check connection
        client.ping()
        return client
    except Exception as e:
        st.error(f"Failed to connect to Redis. Please ensure Redis is running and config is correct. Error: {e}")
        st.stop()

redis_client = get_redis_client()


# --- UI Functions ---

def display_strategy_data(symbol: str):
    """Loads and displays data for a specific strategy and symbol."""
    st.subheader(f"📊 {symbol} Analysis")

    # Key for SpikeDirectionStrategy
    redis_key = f"dashboard:strategy:SpikeDirectionStrategy:{symbol}"

    try:
        raw_data = redis_client.get(redis_key)
        if not raw_data:
            st.warning("Waiting for data from engine...")
            return

        data = json.loads(raw_data)

        direction = data.get('predicted_direction', 'Neutral')
        oi_pcr = data.get('oi_pcr', 0)
        timestamp = pd.to_datetime(data.get('timestamp', 'N/A')).strftime('%Y-%m-%d %H:%M:%S')

        # Color coding for direction
        if direction == "Bullish":
            color = "#2E8B57" # SeaGreen
        elif direction == "Bearish":
            color = "#B22222" # FireBrick
        else:
            color = "#DAA520" # GoldenRod

        st.markdown(
            f"""
            <div style="background-color:{color}; padding:10px; border-radius:5px; text-align:center;">
                <h3 style="color:white;">{direction.upper()}</h3>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown("---") # Visual separator

        col1, col2 = st.columns(2)
        col1.metric("OI Put-Call Ratio", f"{oi_pcr:.2f}")
        col2.metric("Total Call OI", f"{data.get('total_call_oi', 0):,}")
        st.metric("Total Put OI", f"{data.get('total_put_oi', 0):,}")

        st.caption(f"Last updated: {timestamp}")

    except Exception as e:
        st.error(f"Failed to load or parse data for {symbol}. Error: {e}")


# --- Alert Display Function ---
def display_alerts(client):
    """Checks for and displays new spike alerts using st.toast."""
    if 'last_alert_timestamp' not in st.session_state:
        st.session_state.last_alert_timestamp = None

    try:
        latest_alert_raw = client.lrange("dashboard:alerts", 0, 0)
        if not latest_alert_raw:
            return

        alert = json.loads(latest_alert_raw[0])
        alert_timestamp = alert.get('timestamp')

        if alert_timestamp and alert_timestamp != st.session_state.last_alert_timestamp:
            message = alert.get('message', 'New alert received!')
            st.toast(f"🚨 {message}", icon="🔥")
            st.session_state.last_alert_timestamp = alert_timestamp

    except Exception as e:
        # Fail silently for alerts
        print(f"Error checking for alerts: {e}")


# --- Main Dashboard Layout ---

st.title("📈 Real-Time Trading Signal Dashboard")

# Display alerts at the top of the page
display_alerts(redis_client)

# Get symbols from config
try:
    from utils.config_loader import load_config
    config_path = project_root / 'config' / 'config.yaml'
    if not config_path.exists():
        config_path = project_root / 'config' / 'default.yaml'
    config = load_config(config_path)
    tradeable_symbols = config.get('account', {}).get('tradeable_symbols', ['NIFTY', 'BANKNIFTY'])
except Exception as e:
    st.error(f"Failed to load configuration to get symbols. Error: {e}")
    tradeable_symbols = []


# Create columns for each symbol
if tradeable_symbols:
    cols = st.columns(len(tradeable_symbols))
    # Display data in columns
    for i, symbol in enumerate(tradeable_symbols):
        with cols[i]:
            display_strategy_data(symbol)

st.info("This dashboard will auto-refresh every 5 seconds.", icon="ℹ️")

# Auto-refresh loop
time.sleep(5)
st.rerun()
