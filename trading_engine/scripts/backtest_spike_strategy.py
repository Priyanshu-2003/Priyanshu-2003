import sys
from pathlib import Path
import pandas as pd
import logging

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from engine.strategies.spike_direction_strategy import SpikeDirectionStrategy
from utils.config_loader import load_config

log = logging.getLogger(__name__)

def run_strategy_backtest(labeled_data_path: str, strategy_config: dict):
    """
    Runs a simplified, signal-only backtest for the SpikeDirectionStrategy.
    This backtest focuses on evaluating the quality of the generated signals,
    especially the spike predictions.
    """
    log.info("--- Starting Spike Strategy Backtest ---")

    # --- Load Data ---
    try:
        df = pd.read_csv(labeled_data_path, parse_dates=['date'])
        log.info(f"Loaded {len(df)} rows of labeled historical data.")
    except FileNotFoundError:
        log.error(f"Data file not found at {labeled_data_path}. Please run label_spikes.py first.")
        return

    # --- Setup Strategy ---
    # The strategy will be instantiated with the ML model loaded.
    strategy = SpikeDirectionStrategy(strategy_config, redis_cache=None)
    if not strategy.model:
        log.error("ML model could not be loaded in the strategy. Aborting backtest.")
        return

    # --- Simulation Loop ---
    true_positives = 0
    false_positives = 0
    true_negatives = 0
    false_negatives = 0

    total_signals = 0

    # Iterate through the historical data, simulating the engine's loop
    for i in range(6, len(df)): # Start from 6 to ensure we have enough data for lags

        # 1. Prepare data for the current tick
        current_tick_df = df.iloc[:i]

        # The strategy expects data in a specific dictionary format.
        # We need to simulate this.

        # a) Simulate `features` dictionary
        features_for_tick = {
            'NIFTY 50': { # Assuming the symbol
                'minute_data': current_tick_df
            }
        }

        # b) Simulate `market_data` (option chain)
        # This is a major simplification. We'll create a dummy chain.
        # The current strategy only uses OI for PCR calculation.
        dummy_chain = pd.DataFrame({
            'oi': [10000, 20000],
            'option_type': ['CE', 'PE']
        })
        market_data_for_tick = {'NIFTY 50': dummy_chain}

        # 2. Call the strategy
        signals = strategy.find_trade_opportunities(market_data_for_tick, features_for_tick)

        # 3. Evaluate the signal
        if signals:
            total_signals += 1
            signal = signals[0] # We expect one signal per tick

            actual_spike = df.iloc[i]['is_spike'] == 1
            predicted_spike = signal.get('spike_alert', False)

            if predicted_spike and actual_spike:
                true_positives += 1
            elif predicted_spike and not actual_spike:
                false_positives += 1
            elif not predicted_spike and not actual_spike:
                true_negatives += 1
            elif not predicted_spike and actual_spike:
                false_negatives += 1

    # --- Report Results ---
    log.info("--- Backtest Finished ---")
    log.info(f"Processed {len(df) - 6} data points.")
    log.info(f"Generated {total_signals} signals.")

    log.info(f"\n--- Spike Prediction Performance ---")
    log.info(f"True Positives (Correctly predicted spike): {true_positives}")
    log.info(f"False Positives (Predicted spike, but no spike): {false_positives}")
    log.info(f"True Negatives (Correctly predicted no spike): {true_negatives}")
    log.info(f"False Negatives (Missed a real spike): {false_negatives}")

    try:
        precision = true_positives / (true_positives + false_positives)
        recall = true_positives / (true_positives + false_negatives)
        f1_score = 2 * (precision * recall) / (precision + recall)
        accuracy = (true_positives + true_negatives) / (i - 5)

        log.info(f"\nAccuracy: {accuracy:.2%}")
        log.info(f"Precision: {precision:.2%}")
        log.info(f"Recall: {recall:.2%}")
        log.info(f"F1-Score: {f1_score:.2%}")
    except ZeroDivisionError:
        log.warning("Could not calculate performance metrics due to zero divisions (e.g., no spikes predicted).")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # --- Configuration ---
    config_path = project_root / 'config' / 'config.yaml'
    if not config_path.exists():
        config_path = project_root / 'config' / 'default.yaml'
    config = load_config(config_path)

    strategy_config = config.get('strategies', {}).get('spike_direction_strategy', {})

    SYMBOL = "NIFTY 50"
    INTERVAL = "5minute"
    LABELED_DATA_FILENAME = f"{SYMBOL}_{INTERVAL}_spikes_labeled.csv"
    input_path = project_root / 'data' / LABELED_DATA_FILENAME

    run_strategy_backtest(
        labeled_data_path=str(input_path),
        strategy_config=strategy_config
    )
