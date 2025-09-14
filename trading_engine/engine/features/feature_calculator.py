import pandas as pd
import numpy as np
import pandas_ta as ta
from py_vollib.black_scholes_merton import greeks
from py_vollib.black_scholes_merton.implied_volatility import implied_volatility
from typing import Dict, Any

class FeatureCalculator:
    """
    Calculates a variety of financial and technical features for options
    and their underlying assets.

    This class provides methods to compute:
    - Technical indicators (ATR, EMA, etc.) for an underlying asset.
    - Implied Volatility (IV) for an option.
    - Option Greeks (Delta, Gamma, Vega, Theta).
    - Implied Volatility Rank (IV Rank).
    - Open Interest (OI) Flow.
    """

    def __init__(self, risk_free_rate: float = 0.05):
        """
        Initializes the feature calculator.

        Args:
            risk_free_rate: The annualized risk-free interest rate to be
                            used in options pricing calculations (e.g., 0.05 for 5%).
        """
        self.risk_free_rate = risk_free_rate

    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds common technical indicators to a DataFrame of historical underlying prices.

        The input DataFrame is expected to have columns: ['high', 'low', 'close', 'volume'].
        Indicators added: ATR, EMA(20), EMA(50), and the slope of the 20-period EMA.

        Args:
            df: A pandas DataFrame with historical price data.

        Returns:
            The original DataFrame with new indicator columns appended.
        """
        if df.empty:
            return df

        # Use pandas-ta to append indicators
        df.ta.atr(length=14, append=True)
        df.ta.ema(length=20, append=True)
        df.ta.ema(length=50, append=True)

        # Calculate the slope of the 20-period EMA
        df['ema_20_slope'] = df['EMA_20'].diff()

        return df

    def calculate_iv(self, option_price: float, underlying_price: float, strike_price: float,
                     time_to_expiration_years: float, flag: str) -> float:
        """
        Calculates the Implied Volatility (IV) for a single option.

        Args:
            option_price: The market price of the option.
            underlying_price: The current price of the underlying asset.
            strike_price: The strike price of the option.
            time_to_expiration_years: Time to expiration in years (e.g., 30/365).
            flag: The option type, 'c' for call or 'p' for put.

        Returns:
            The calculated implied volatility, or NaN if calculation fails.
        """
        try:
            # Note: py_vollib can be slow; for production, a C++ or Rust library might be better.
            iv = implied_volatility(
                price=option_price,
                S=underlying_price,
                K=strike_price,
                t=time_to_expiration_years,
                r=self.risk_free_rate,
                flag=flag
            )
            return iv
        except Exception:
            return np.nan

    def calculate_greeks(self, underlying_price: float, strike_price: float,
                         time_to_expiration_years: float, iv: float, flag: str) -> Dict[str, float]:
        """
        Calculates the primary option Greeks (Delta, Gamma, Vega, Theta).

        Args:
            underlying_price: The current price of the underlying asset.
            strike_price: The strike price of the option.
            time_to_expiration_years: Time to expiration in years.
            iv: The implied volatility of the option.
            flag: The option type, 'c' for call or 'p' for put.

        Returns:
            A dictionary containing the calculated Greeks, or NaNs if calculation fails.
        """
        try:
            g = greeks.analytical(flag, underlying_price, strike_price, time_to_expiration_years, self.risk_free_rate, iv)
            return {
                'delta': g.get('delta', np.nan),
                'gamma': g.get('gamma', np.nan),
                'vega': g.get('vega', np.nan),
                'theta': g.get('theta', np.nan)
            }
        except Exception:
            return {'delta': np.nan, 'gamma': np.nan, 'vega': np.nan, 'theta': np.nan}

    def calculate_iv_rank(self, current_iv: float, historical_iv_series: pd.Series) -> float:
        """
        Calculates the IV Rank, indicating where the current IV lies in its historical range.

        Args:
            current_iv: The current implied volatility.
            historical_iv_series: A pandas Series of historical IV values (e.g., for the past year).

        Returns:
            The IV Rank, scaled from 0 to 100. Returns NaN if historical data is insufficient.
        """
        if historical_iv_series.empty or len(historical_iv_series) < 2:
            return np.nan

        iv_min = historical_iv_series.min()
        iv_max = historical_iv_series.max()

        if iv_max == iv_min:
            return 50.0  # Avoid division by zero; return a neutral mid-point.

        iv_rank = ((current_iv - iv_min) / (iv_max - iv_min)) * 100
        return iv_rank

    def calculate_oi_flow(self, current_oi: int, previous_oi: int) -> int:
        """
        Calculates the simple change in Open Interest (OI Flow).

        Args:
            current_oi: The current open interest.
            previous_oi: The open interest from the previous period.

        Returns:
            The difference in open interest.
        """
        return current_oi - previous_oi
