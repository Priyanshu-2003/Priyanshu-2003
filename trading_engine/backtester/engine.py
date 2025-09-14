import pandas as pd
from typing import Dict, Any, List
from ..engine.features.feature_calculator import FeatureCalculator
from ..engine.strategies.base_strategy import BaseStrategy
from .models import simple_slippage_model
import logging

log = logging.getLogger(__name__)

class Backtester:
    """
    A simplified, event-driven backtester for options strategies.

    This backtester iterates through historical data on a day-by-day basis,
    simulating how a strategy would have performed. It is designed to reuse
    the same feature and strategy logic as the live engine to ensure consistency.
    """

    def __init__(self, strategy: BaseStrategy, historical_data: Dict[str, pd.DataFrame],
                 config: Dict[str, Any]):
        """
        Initializes the Backtester.

        Args:
            strategy: An instantiated strategy object to test.
            historical_data: A dictionary where keys are dates ('YYYY-MM-DD') and
                             values are DataFrames of the option chain for that day.
                             This data must be prepared by the user.
            config: Backtesting configuration from the main config file, including
                    'initial_capital' and 'slippage_pct'.
        """
        log.info(f"Initializing backtester for strategy: {strategy.name}")
        self.strategy = strategy
        self.historical_data = historical_data
        self.config = config
        self.initial_capital = self.config.get('initial_capital', 1_000_000)
        self.slippage_pct = self.config.get('slippage_pct', 0.05)

        self.feature_calculator = FeatureCalculator()
        self.trade_log = []
        self.daily_pnl_log = []
        self.portfolio = {
            'cash': self.initial_capital,
            'positions': {}  # Key: tradingsymbol, Value: position dict
        }

    def run(self) -> Dict[str, Any]:
        """
        Runs the full backtest simulation from the start to the end date.
        """
        log.info(f"Running backtest from {min(self.historical_data.keys())} to {max(self.historical_data.keys())}...")

        sorted_dates = sorted(self.historical_data.keys())

        for date in sorted_dates:
            log.debug(f"Processing date: {date}")

            market_data_today = self.historical_data[date]

            # --- This is a major simplification. A real backtester would need a
            # --- more sophisticated way to get features for historical data.
            features_today = {}

            self._mark_to_market(date, market_data_today)
            self._check_for_exits(date, market_data_today)

            signals = self.strategy.find_trade_opportunities(
                {'MAIN_SYMBOL': market_data_today},  # Pass data under a generic key
                features_today
            )

            for signal in signals:
                self._execute_signal(signal, date, market_data_today)

            self._record_daily_pnl(date)

        log.info("Backtest finished.")
        return self._generate_report()

    def _execute_signal(self, signal: Dict[str, Any], date: str, market_data: pd.DataFrame):
        """Simulates the execution of a trade signal, including slippage."""
        log.info(f"Executing signal on {date} for strategy {signal['strategy']}")
        for leg in signal['legs']:
            symbol = leg['tradingsymbol']
            ideal_price = market_data[market_data['tradingsymbol'] == symbol]['last_price'].iloc[0]

            simulated_price = simple_slippage_model(
                ideal_price, leg['transaction_type'], self.slippage_pct
            )

            # For simplicity, assume quantity is part of the signal or a default
            quantity = leg.get('quantity', self.config.get('default_quantity', 50))

            cost = simulated_price * quantity

            if leg['transaction_type'] == 'BUY':
                self.portfolio['cash'] -= cost
            else: # SELL
                self.portfolio['cash'] += cost

            self.trade_log.append({
                'date': date, 'symbol': symbol, 'price': simulated_price,
                'quantity': quantity, 'type': leg['transaction_type']
            })
            log.debug(f"Logged trade: {self.trade_log[-1]}")

    def _mark_to_market(self, date: str, market_data: pd.DataFrame):
        """Placeholder for updating the value of open positions."""
        pass

    def _check_for_exits(self, date: str, market_data: pd.DataFrame):
        """Placeholder for logic to close positions."""
        pass

    def _get_positions_value(self, market_data: pd.DataFrame) -> float:
        """Placeholder for calculating the market value of open positions."""
        return 0.0

    def _record_daily_pnl(self, date: str):
        """Records the portfolio value at the end of each day."""
        # This is simplified; a real version would use _get_positions_value
        portfolio_value = self.portfolio['cash']
        self.daily_pnl_log.append({
            'date': date,
            'portfolio_value': portfolio_value
        })

    def _generate_report(self) -> Dict[str, Any]:
        """Generates a performance report from the backtest logs."""
        pnl_df = pd.DataFrame(self.daily_pnl_log)
        pnl_df['date'] = pd.to_datetime(pnl_df['date'])
        pnl_df = pnl_df.set_index('date')

        pnl_df['daily_return'] = pnl_df['portfolio_value'].pct_change()

        # Basic performance metrics
        total_return = (pnl_df['portfolio_value'][-1] / self.initial_capital) - 1
        sharpe_ratio = 0
        if not pnl_df['daily_return'].std() == 0:
            sharpe_ratio = (pnl_df['daily_return'].mean() / pnl_df['daily_return'].std()) * (252**0.5)

        report = {
            "total_return_pct": total_return * 100,
            "sharpe_ratio": sharpe_ratio,
            "trade_count": len(self.trade_log),
            "final_portfolio_value": self.portfolio['cash'],
            "trade_log": self.trade_log
        }
        log.info(f"Backtest Report: {report}")
        return report
