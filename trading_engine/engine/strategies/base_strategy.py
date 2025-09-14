from abc import ABC, abstractmethod
from typing import List, Dict, Any
import pandas as pd

class BaseStrategy(ABC):
    """
    Abstract Base Class for all trading strategies.

    This class defines the standard interface that every strategy implementation
    must follow. It ensures that the main trading engine can interact with any

    strategy in a consistent manner.
    """

    def __init__(self, strategy_config: Dict[str, Any], redis_cache=None):
        """
        Initializes the strategy with its specific configuration.

        Args:
            strategy_config: A dictionary containing all parameters
                             relevant to this strategy, loaded from the
                             main config file.
            redis_cache: An optional RedisCache client instance.
        """
        self.config = strategy_config
        self.name = self.config.get('name', 'UnnamedStrategy')
        self.redis_cache = redis_cache

    @abstractmethod
    def find_trade_opportunities(self, market_data: Dict[str, pd.DataFrame],
                                 features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Scans market data and features to identify and generate trade signals.

        This is the core method of any strategy. It should contain the logic
        for identifying trade setups according to the strategy's rules.

        Args:
            market_data: A dictionary where keys are instrument symbols and
                         values are DataFrames of market data (e.g., option chain).
            features: A dictionary containing pre-calculated features from the
                      FeatureCalculator, such as technical indicators or IV Rank.

        Returns:
            A list of trade signals. Each signal is a dictionary that
            describes a complete trade (including all legs) to be executed.
            Returns an empty list if no opportunities are found.
        """
        pass
