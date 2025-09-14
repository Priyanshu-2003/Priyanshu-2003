import sys
import os
from pathlib import Path
import pandas as pd

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.config_loader import load_config
from engine.broker.kite_broker import KiteBroker

def setup_and_download():
    """
    Sets up the broker using configuration and downloads the latest list of
    tradable instruments from Kite Connect, saving it to a CSV file.
    """
    # Determine the user-specific config path, falling back to default
    config_path = project_root / 'config' / 'config.yaml'
    if not config_path.exists():
        config_path = project_root / 'config' / 'default.yaml'
        print("Warning: 'config.yaml' not found. Using 'default.yaml'.")
        print("Please create a 'config.yaml' with your actual API credentials.")

    # Load configuration
    try:
        config = load_config(config_path)
    except FileNotFoundError:
        print(f"Error: Configuration file not found at {config_path}.")
        return

    # Validate essential configuration
    api_key = config.get('kite', {}).get('api_key')
    access_token = config.get('kite', {}).get('access_token')

    if not api_key or api_key == "YOUR_API_KEY" or not access_token:
        print("\nError: API key and access token are required.")
        print("Please perform the following steps:")
        print("1. Create a 'config.yaml' from 'default.yaml'.")
        print("2. Fill in your 'api_key' and 'api_secret'.")
        print("3. Run a separate login script (to be created) to generate an 'access_token'.")
        return

    # Initialize the broker and download instruments
    try:
        print("Initializing broker...")
        broker = KiteBroker(api_key=api_key, access_token=access_token)

        print("Downloading instruments for all exchanges...")
        instruments_df = broker.get_instruments(force_download=True)

        # Define and create the output directory if it doesn't exist
        output_dir = project_root / 'data'
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / 'instruments.csv'

        # Save to CSV
        instruments_df.to_csv(output_path, index=False)

        print(f"\nSuccess! Downloaded {len(instruments_df)} instruments.")
        print(f"Data saved to: {output_path}")

    except Exception as e:
        print(f"\nAn error occurred during the process: {e}")
        log.error("Failed to download instruments", exc_info=True)

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    log = logging.getLogger(__name__)
    setup_and_download()
