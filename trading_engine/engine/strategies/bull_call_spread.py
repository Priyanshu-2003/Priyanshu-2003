import pandas as pd
from typing import List, Dict, Any
from .base_strategy import BaseStrategy

class BullCallSpreadStrategy(BaseStrategy):
    """
    A defined-risk, bullish strategy that involves buying a call option
    and selling another call option with a higher strike price.

    **Strategy Logic:**
    1.  Check if the underlying shows bullish momentum (e.g., EMA trends).
    2.  Filter the option chain for expirations within the configured DTE range.
    3.  Find a near-the-money call to BUY (long leg).
    4.  Find a further out-of-the-money call to SELL (short leg).
    5.  Ensure the selected options meet the delta criteria from the config.
    6.  Construct the trade signal if a valid spread is found.
    """

    def __init__(self, strategy_config: Dict[str, Any], redis_cache=None):
        super().__init__(strategy_config, redis_cache)
        self.name = "BullCallSpread"

    def find_trade_opportunities(self, market_data: Dict[str, pd.DataFrame],
                                 features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Identifies opportunities for a Bull Call Spread.

        Args:
            market_data: A dictionary containing option chain data for each symbol.
                         e.g., {'NIFTY': df_nifty_chain, ...}
            features: A dictionary with calculated features for each symbol.
                      e.g., {'NIFTY': {'ema_20': 18000, 'ema_50': 17900, ...}}

        Returns:
            A list of signal dictionaries, each representing a potential trade.
        """
        signals = []
        if not self.config.get('enabled', False):
            return signals

        # Get strategy-specific parameters from config
        target_delta_long = self.config.get('target_delta_long', 0.7)
        target_delta_short = self.config.get('target_delta_short', 0.4)
        min_dte = self.config.get('min_dte', 30)
        max_dte = self.config.get('max_dte', 45)

        for symbol, chain_df in market_data.items():
            symbol_features = features.get(symbol, {})

            # --- Entry Condition: Check for bullish signal ---
            # (This is a simplified example)
            ema_20 = symbol_features.get('EMA_20')
            ema_50 = symbol_features.get('EMA_50')
            if not ema_20 or not ema_50 or ema_20 <= ema_50:
                continue # Skip if not bullish

            # Filter chain for calls within the desired DTE range
            calls = chain_df[
                (chain_df['instrument_type'] == 'CE') &
                (chain_df['dte'] >= min_dte) &
                (chain_df['dte'] <= max_dte)
            ].copy()

            if calls.empty:
                continue

            # --- Find the two legs of the spread ---
            # Find the long leg (closest to target delta)
            calls['delta_diff_long'] = abs(calls['delta'] - target_delta_long)
            long_leg = calls.sort_values('delta_diff_long').iloc[0]

            # Find the short leg (higher strike, closest to target delta)
            short_leg_candidates = calls[calls['strike'] > long_leg['strike']].copy()
            if short_leg_candidates.empty:
                continue
            short_leg_candidates['delta_diff_short'] = abs(short_leg_candidates['delta'] - target_delta_short)
            short_leg = short_leg_candidates.sort_values('delta_diff_short').iloc[0]

            # --- Construct the signal ---
            if pd.notna(long_leg.name) and pd.notna(short_leg.name):
                # Basic risk/reward calculation
                net_premium = long_leg['last_price'] - short_leg['last_price']
                max_loss = net_premium
                max_profit = (short_leg['strike'] - long_leg['strike']) - net_premium

                if max_loss <= 0: # We want a debit spread
                    continue

                signal = {
                    "strategy": self.name,
                    "underlying": symbol,
                    "legs": [
                        {
                            "tradingsymbol": long_leg['tradingsymbol'],
                            "instrument_token": long_leg['instrument_token'],
                            "transaction_type": "BUY",
                            "product": "NRML",
                            "order_type": "LIMIT",
                            "price": long_leg['last_price']
                        },
                        {
                            "tradingsymbol": short_leg['tradingsymbol'],
                            "instrument_token": short_leg['instrument_token'],
                            "transaction_type": "SELL",
                            "product": "NRML",
                            "order_type": "LIMIT",
                            "price": short_leg['last_price']
                        }
                    ],
                    "metadata": {
                        "net_premium": round(net_premium, 2),
                        "max_profit": round(max_profit, 2),
                        "max_loss": round(max_loss, 2),
                        "break_even": long_leg['strike'] + net_premium,
                        "long_leg_delta": long_leg['delta'],
                        "short_leg_delta": short_leg['delta']
                    }
                }
                signals.append(signal)

        return signals
