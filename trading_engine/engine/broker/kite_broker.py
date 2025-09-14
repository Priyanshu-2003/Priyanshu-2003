from kiteconnect import KiteConnect, KiteTicker
import logging
import pandas as pd
from typing import List, Dict, Any

log = logging.getLogger(__name__)

class KiteBroker:
    """
    A wrapper for the Zerodha Kite Connect API.

    This class handles authentication, data retrieval, order placement,
    and WebSocket connections for real-time data. It is designed to be
    initialized with API credentials and an access token from the config.
    """

    def __init__(self, api_key: str, access_token: str):
        """
        Initializes the KiteBroker.

        Args:
            api_key: The Kite Connect API key.
            access_token: A pre-generated access token.
        """
        self.api_key = api_key
        self.access_token = access_token
        self.kite = KiteConnect(api_key=self.api_key, access_token=self.access_token)

        self._ticker = None
        self._instruments_df = None

    # --- Connection and Authentication ---

    @staticmethod
    def generate_login_url(api_key: str) -> str:
        """Generates the login URL for manual authentication."""
        kite = KiteConnect(api_key=api_key)
        return kite.login_url()

    @staticmethod
    def generate_access_token(api_key: str, api_secret: str, request_token: str) -> str:
        """Generates an access token using a request token."""
        kite = KiteConnect(api_key=api_key)
        try:
            data = kite.generate_session(request_token, api_secret=api_secret)
            return data['access_token']
        except Exception as e:
            log.error(f"Authentication failed: {e}", exc_info=True)
            raise

    # --- Account Information ---

    def get_profile(self) -> Dict[str, Any]:
        """Retrieves user profile."""
        return self.kite.profile()

    def get_margins(self) -> Dict[str, Any]:
        """Retrieves user margins."""
        return self.kite.margins()

    def get_positions(self) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieves user's open positions."""
        return self.kite.positions()

    def get_holdings(self) -> List[Dict[str, Any]]:
        """Retrieves user's holdings."""
        return self.kite.holdings()

    # --- Market Data ---

    def get_instruments(self, exchange: str = None, force_download: bool = False) -> pd.DataFrame:
        """
        Retrieves the full list of tradable instruments and caches it.
        """
        if self._instruments_df is None or force_download:
            instrument_dump = self.kite.instruments(exchange)
            self._instruments_df = pd.DataFrame(instrument_dump)
        return self._instruments_df

    def get_quote(self, *instruments: str) -> Dict[str, Dict[str, Any]]:
        """Retrieves live quotes for one or more instruments."""
        return self.kite.quote(*instruments)

    def get_historical_data(self, instrument_token, from_date, to_date, interval, continuous=False, oi=False):
        """Fetches historical candle data."""
        return self.kite.historical_data(instrument_token, from_date, to_date, interval, continuous, oi)

    # --- Order Management ---

    def place_order(self, **kwargs) -> int:
        """Places an order with the specified parameters."""
        return self.kite.place_order(**kwargs)

    def modify_order(self, order_id: int, **kwargs) -> int:
        """Modifies a pending order."""
        return self.kite.modify_order(order_id=order_id, **kwargs)

    def cancel_order(self, order_id: int, **kwargs) -> int:
        """Cancels a pending order."""
        return self.kite.cancel_order(order_id=order_id, **kwargs)

    def get_orders(self) -> List[Dict[str, Any]]:
        """Retrieves the list of all orders for the day."""
        return self.kite.orders()

    # --- WebSocket for Live Data ---

    def start_websocket(self, on_ticks, on_connect=None, on_close=None, on_error=None):
        """Starts the WebSocket connection."""
        if not self._ticker:
            self._ticker = KiteTicker(self.api_key, self.access_token)
            self._ticker.on_ticks = on_ticks
            self._ticker.on_connect = on_connect
            self._ticker.on_close = on_close
            self._ticker.on_error = on_error

        self._ticker.connect(threaded=True)

    def stop_websocket(self):
        """Stops the WebSocket connection."""
        if self._ticker and self._ticker.is_connected():
            self._ticker.stop()

    def subscribe(self, instrument_tokens: List[int]):
        """Subscribes to a list of instrument tokens."""
        if self._ticker and self._ticker.is_connected():
            self._ticker.subscribe(instrument_tokens)
            self._ticker.set_mode(self.kite.Ticker.MODE_FULL, instrument_tokens)
        else:
            log.warning("WebSocket is not connected. Cannot subscribe.")

    def unsubscribe(self, instrument_tokens: List[int]):
        """Unsubscribes from a list of instrument tokens."""
        if self._ticker and self._ticker.is_connected():
            self._ticker.unsubscribe(instrument_tokens)
        else:
            log.warning("WebSocket is not connected. Cannot unsubscribe.")
