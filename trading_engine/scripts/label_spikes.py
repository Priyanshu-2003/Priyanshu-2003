import sys
from pathlib import Path
import pandas as pd
import numpy as np
import logging

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.config_loader import load_config
from engine.broker.kite_broker import KiteBroker

log = logging.getLogger(__name__)

def label_spikes(symbol: str, start_date: str, end_date: str, interval: str, spike_window: int, spike_threshold: float):
    """
    Downloads historical data, labels spikes, and saves the result to a CSV file.
    """
    log.info(f"Starting spike labeling for {symbol} from {start_date} to {end_date}...")

    # --- Setup ---
    config_path = project_root / 'config' / 'config.yaml'
    if not config_path.exists():
        config_path = project_root / 'config' / 'default.yaml'
        log.warning("--- 'config.yaml' not found. Using 'default.yaml'. ---")

    config = load_config(config_path)
    api_key = config.get('kite', {}).get('api_key')
    access_token = config.get('kite', {}).get('access_token')

    if not api_key or api_key == "YOUR_API_KEY" or not access_token:
        log.error("API key and access token are required in config.yaml.")
        return

    broker = KiteBroker(api_key=api_key, access_token=access_token)

    # --- Get Instrument Token ---
    try:
        instruments_df = broker.get_instruments()
        # For indices like NIFTY, the tradingsymbol is 'NIFTY 50'. Let's handle that.
        instrument_series = instruments_df[instruments_df['tradingsymbol'] == symbol]
        if instrument_series.empty:
             instrument_series = instruments_df[instruments_df['name'] == symbol]

        instrument = instrument_series.iloc[0]
        instrument_token = instrument['instrument_token']
        log.info(f"Found instrument token for {symbol}: {instrument_token}")
    except Exception as e:
        log.error(f"Could not find instrument token for {symbol}. Error: {e}", exc_info=True)
        return

    # --- Download Data ---
    try:
        log.info(f"Downloading historical data for {symbol}...")
        historical_data = broker.get_historical_data(instrument_token, start_date, end_date, interval)
        if not historical_data:
            log.warning("No historical data returned.")
            return
        df = pd.DataFrame(historical_data)
        log.info(f"Downloaded {len(df)} data points.")
    except Exception as e:
        log.error(f"Failed to download historical data. Error: {e}", exc_info=True)
        return

    # --- Label Spikes ---
    log.info("Calculating returns and labeling spikes...")
    df['returns'] = df['close'].pct_change()

    # Calculate rolling standard deviation of returns
    df['rolling_std'] = df['returns'].rolling(window=spike_window).std()

    # Define spike condition
    spike_condition = abs(df['returns']) > (df['rolling_std'] * spike_threshold)

    df['is_spike'] = np.where(spike_condition, 1, 0)

    num_spikes = df['is_spike'].sum()
    log.info(f"Found {num_spikes} spikes in the data ({num_spikes / len(df) * 100:.2f}% of data points).")

    # --- Save Labeled Data ---
    output_dir = project_root / 'data'
    output_dir.mkdir(exist_ok=True)
    output_filename = f"{symbol}_{interval}_spikes_labeled.csv"
    output_path = output_dir / output_filename

    df.to_csv(output_path, index=False)
    log.info(f"Successfully saved labeled data to {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # --- Configuration ---
    # In a real application, these would come from command-line arguments
    SYMBOL_TO_LABEL = "NIFTY 50" # Using a major index as an example. Note: tradingsymbol is 'NIFTY 50'
    START_DATE = "2023-01-01"
    END_DATE = "2023-06-01"
    INTERVAL = "5minute"
    SPIKE_WINDOW = 12 # Rolling window for std dev (e.g., 12 * 5min = 1 hour)
    SPIKE_THRESHOLD = 3.0 # Number of standard deviations to qualify as a spike

    label_spikes(
        symbol=SYMBOL_TO_LABEL,
        start_date=START_DATE,
        end_date=END_DATE,
        interval=INTERVAL,
        spike_window=SPIKE_WINDOW,
        spike_threshold=SPIKE_THRESHOLD
    )
