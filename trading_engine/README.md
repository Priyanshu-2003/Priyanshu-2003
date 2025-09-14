# Production-Grade Options Trading Engine Framework

This project provides a foundational framework for a sophisticated, production-grade options trading engine. It is designed for Python 3.11+ and is integrated with Zerodha Kite Connect and Redis. The goal of this framework is to provide a solid, extensible base upon which a complete, rules-based or AI-powered trading system can be built.

---

## :warning: CRITICAL DISCLAIMER & RISK WARNING :warning:

**This is not a "turn-key" money-making bot. It is a software development framework. Trading financial markets, especially options, involves substantial risk and you can lose all of your invested capital.**

- **Experimental Software:** This is experimental software. It has not been tested in a live market and is certain to contain bugs and design flaws.
- **Requires Expertise:** To use, extend, and operate this framework, you must be a skilled software developer with significant experience in financial markets and options trading.
- **No Guarantees:** There are absolutely no guarantees of profit. The default strategies and examples are for illustrative purposes only and are not investment advice.
- **Validation is Mandatory:** Before deploying any capital, you **must** run any strategy through extensive backtesting and, more importantly, forward-testing (paper trading) in a live market for a prolonged period (months, not days) to validate its performance and robustness.
- **Advanced Features Increase Risk:** The original project proposal includes highly advanced, high-risk features (like Kelly sizing, ML-based filtering, and adaptive stops). These features, when implemented, can dramatically increase the risk of catastrophic loss (tail risk) and require even more rigorous validation.

**By using this software, you agree that you are doing so at your own risk.**

---

## Project Status

This repository contains the foundational framework for the trading engine. Core components are in place, but the most advanced (and highest-risk) features from the original specification have **not** been implemented and are considered future work.

### Implemented Features
- **Modular Project Structure:** A clean, organized codebase.
- **Configuration:** Fully driven by a `config.yaml` file.
- **Broker Integration:** A robust wrapper for the Zerodha Kite Connect API.
- **Redis Caching:** A Redis client for caching and real-time messaging.
- **Feature Engine:** A class for calculating features like technical indicators and option greeks.
- **ML-Powered Strategy:** A `SpikeDirectionStrategy` that uses Open Interest data for market direction and a trained ML model to predict price spikes.
- **ML Training Pipeline:** Scripts to label historical data (`label_spikes.py`) and train a spike prediction model (`train_spike_model.py`).
- **Strategy Framework:** An abstract base class for creating new strategies.
- **Execution Handler:** A module to place orders received from strategies.
- **Risk Manager:** A foundational risk module for pre-trade checks and daily loss monitoring.
- **Live Dashboard:** A real-time dashboard built with Streamlit to visualize market direction signals and spike alerts (`dashboard.py`).
- **Backtesting Scripts:** A simplified backtester for the new spike strategy to evaluate model performance.

### Planned Future Enhancements
- **Advanced ML Models:** Implement more sophisticated models like LSTMs or Transformers for prediction.
- **More Sophisticated Strategies:** Add strategies like Dynamic Hedged Straddles, Gamma-Scalping, etc.
- **Advanced Execution:** Implement complex order types like laddered or IOC slice orders.
- **Full-Featured Backtester:** Enhance the backtesting engine to handle intraday data and complex events more accurately.

---

## Getting Started

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure the Engine:**
    -   Copy `config/default.yaml` to `config/config.yaml`.
    -   Populate `config/config.yaml` with your Zerodha `api_key` and `api_secret`.

3.  **Generate an Access Token:**
    -   You need to perform a one-time login to get an `access_token`. A helper script will be added for this, but for now, you can use the Kite Connect documentation to learn how to generate one.
    -   Add the generated `access_token` to your `config.yaml`.

4.  **Download Instruments:**
    -   Run the script to get the latest list of tradable instruments.
    ```bash
    python trading_engine/scripts/download_instruments.py
    ```

5.  **Run the Engine (Live/Paper Trading):**
    ```bash
    # Ensure your configuration is correct before running
    python -m trading_engine.main
    ```

---
## Workflow for the ML Strategy & Dashboard

This project includes a full pipeline for training a spike-prediction model and visualizing its output.

**Step 1: Label Historical Data**
-   This script downloads 5-minute data for an instrument and labels "spikes" based on price volatility.
    ```bash
    python trading_engine/scripts/label_spikes.py
    ```

**Step 2: Train the Spike Prediction Model**
-   This script uses the labeled data from the previous step to train a RandomForest model.
-   The trained model is saved to the `models/` directory.
    ```bash
    python trading_engine/scripts/train_spike_model.py
    ```

**Step 3: Backtest the Strategy (Optional but Recommended)**
-   This script runs a simplified backtest to evaluate the performance of the ML model.
    ```bash
    python trading_engine/scripts/backtest_spike_strategy.py
    ```

**Step 4: Launch the Dashboard**
-   Run the Streamlit dashboard in a separate terminal. It will connect to Redis to get live data from the engine.
    ```bash
    streamlit run trading_engine/dashboard.py
    ```

**Step 5: Run the Main Engine**
-   With the dashboard running, you can start the main engine. It will now use the trained model to generate spike alerts, which will appear on the dashboard.
    ```bash
    python -m trading_engine.main
    ```
