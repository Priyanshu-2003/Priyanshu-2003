import pandas as pd
from typing import List, Dict, Any
from .base_strategy import BaseStrategy
import logging
import json
import joblib
from pathlib import Path

log = logging.getLogger(__name__)

class SpikeDirectionStrategy(BaseStrategy):
    """
    A strategy that predicts market direction based on OI analysis and
    predicts price spikes using a trained ML model.
    """

    def __init__(self, strategy_config: Dict[str, Any], redis_cache=None):
        super().__init__(strategy_config, redis_cache)
        self.name = "SpikeDirectionStrategy"
        self.model = None

        # Load the ML model for spike prediction
        model_path_str = self.config.get('trade_filter_model_path')
        if model_path_str:
            # Assumes the script is run from the project root
            model_path = Path.cwd() / model_path_str
            try:
                self.model = joblib.load(model_path)
                log.info(f"[{self.name}] Spike prediction model loaded successfully from {model_path}")
            except FileNotFoundError:
                log.error(f"[{self.name}] Spike prediction model not found at {model_path}. The strategy will not generate spike alerts.")
            except Exception as e:
                log.error(f"[{self.name}] Error loading spike prediction model: {e}", exc_info=True)

    def find_trade_opportunities(self, market_data: Dict[str, pd.DataFrame],
                                 features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Analyzes order book and OI to predict market direction.
        """
        signals = []

        for symbol, option_chain in market_data.items():
            if option_chain.empty:
                continue

            log.info(f"[{self.name}] Analyzing {symbol}...")

            # 1. Analyze OI Distribution (Put-Call Ratio)
            total_call_oi = option_chain[option_chain['option_type'] == 'CE']['oi'].sum()
            total_put_oi = option_chain[option_chain['option_type'] == 'PE']['oi'].sum()

            if total_call_oi == 0:
                oi_pcr = float('inf') # Avoid division by zero
            else:
                oi_pcr = total_put_oi / total_call_oi

            # 2. Analyze Order Book Pressure (using snapshot total buy/sell quantity)
            # This is a simplification. A real implementation would use WebSocket data.
            # For now, this part is deferred until WebSocket integration.

            # 3. Determine market direction based on OI PCR
            direction = "Neutral"
            if oi_pcr > self.config.get('oi_pcr_threshold_bearish', 1.2):
                direction = "Bearish"
            elif oi_pcr < self.config.get('oi_pcr_threshold_bullish', 0.8):
                direction = "Bullish"

            log.info(f"[{self.name}] Analysis for {symbol}: "
                     f"Total Call OI: {total_call_oi}, Total Put OI: {total_put_oi}, "
                     f"OI PCR: {oi_pcr:.2f}, Predicted Direction: {direction}")

            # Store the prediction in Redis for the dashboard
            if self.redis_cache:
                redis_key = f"dashboard:strategy:{self.name}:{symbol}"
                data_to_store = {
                    'predicted_direction': direction,
                    'oi_pcr': round(oi_pcr, 2),
                    'total_call_oi': total_call_oi,
                    'total_put_oi': total_put_oi,
                    'timestamp': pd.Timestamp.now().isoformat()
                }
                self.redis_cache.set(redis_key, json.dumps(data_to_store), ex=600) # Expire after 10 mins

            # This is an informational signal, not a trade signal.
            # It will be used by the UI and potentially by other strategies.
            signal_info = {
                'underlying': symbol,
                'strategy': self.name,
                'signal_type': 'DirectionalPrediction',
                'predicted_direction': direction,
                'metadata': {
                    'oi_pcr': oi_pcr,
                    'total_call_oi': total_call_oi,
                    'total_put_oi': total_put_oi
                }
            }

            # 4. Predict Spikes using the loaded ML model
            if self.model and features.get(symbol) and 'minute_data' in features[symbol]:
                minute_df = features[symbol]['minute_data']

                # Ensure we have enough data to create features
                if len(minute_df) > 6:
                    latest_data = minute_df.iloc[-1]

                    # Create the feature vector for the latest data point
                    feature_vector_data = {
                        f'returns_lag_{i}': [minute_df['returns'].iloc[-1-i]] for i in range(1, 6)
                    }
                    feature_vector_data['rolling_volatility'] = [minute_df['rolling_std'].iloc[-1]]

                    feature_vector = pd.DataFrame(feature_vector_data)

                    # The model expects features in a specific order.
                    # This must match the order in the training script.
                    training_features = [f'returns_lag_{i}' for i in range(1, 6)] + ['rolling_volatility']
                    feature_vector = feature_vector[training_features]

                    try:
                        prediction = self.model.predict(feature_vector)[0]
                        if prediction == 1:
                            alert_message = f"ML Model predicts potential spike for {symbol}!"
                            log.warning(alert_message)
                            signal_info['spike_alert'] = True

                            if self.redis_cache:
                                alert_data = {
                                    'symbol': symbol,
                                    'message': alert_message,
                                    'timestamp': pd.Timestamp.now().isoformat()
                                }
                                self.redis_cache.lpush("dashboard:alerts", json.dumps(alert_data))
                                self.redis_cache.ltrim("dashboard:alerts", 0, 19)
                    except Exception as e:
                        log.error(f"[{self.name}] Error during model prediction for {symbol}: {e}")

            signals.append(signal_info)

        return signals
