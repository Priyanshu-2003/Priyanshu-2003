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

### Implemented Foundational Features
- **Modular Project Structure:** A clean, organized codebase.
- **Configuration:** Fully driven by a `config.yaml` file.
- **Broker Integration:** A robust wrapper for the Zerodha Kite Connect API.
- **Redis Caching:** A Redis client for caching and real-time messaging.
- **Feature Engine:** A class for calculating features like technical indicators and basic option greeks.
- **Strategy Framework:** An abstract base class for strategies, with a sample `BullCallSpreadStrategy`.
- **Execution Handler:** A module to place orders received from strategies.
- **Risk Manager:** A foundational risk module for pre-trade checks and daily loss monitoring.
- **Auditable Logging:** Structured JSON logging for production environments.
- **Backtesting Framework:** A simplified, event-driven backtester to simulate strategy performance.

### Planned Advanced Features (Not Implemented)
- **Machine Learning:** HMM regime models, MLP+LSTM trade filters, Bayesian hyperparameter tuning.
- **Advanced Strategies:** Dynamic Hedged Straddles, Gamma-Scalping, OI Arbitrage.
- **Sophisticated Sizing:** Volatility targeting, Kelly Criterion sizing.
- **Complex Execution:** Laddered or IOC slice orders.
- **Advanced Risk Rules:** Adaptive stops based on volatility predictions.
- **Dashboards:** Streamlit or Grafana UI for monitoring.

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
