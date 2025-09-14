import logging
from typing import Dict, Any, List
from ..broker.kite_broker import KiteBroker

log = logging.getLogger(__name__)

class ExecutionHandler:
    """
    Handles the execution of trades based on signals from strategies.

    This class translates a trade signal, which defines one or more order legs,
    into actual orders placed through the broker interface. It is responsible
    for the "how" of placing a trade, including order types and parameters.
    """

    def __init__(self, broker: KiteBroker, config: Dict[str, Any]):
        """
        Initializes the ExecutionHandler.

        Args:
            broker: An instantiated and authenticated broker object (e.g., KiteBroker).
            config: The execution-specific configuration, which might contain
                    parameters like default quantity or order variety.
        """
        self.broker = broker
        self.config = config

    def execute_trade(self, signal: Dict[str, Any]) -> List[int]:
        """
        Executes a trade based on a signal dictionary from a strategy.

        For multi-leg trades, it attempts to place all orders. If any order
        fails, it will try to cancel any orders that were successfully placed
        as part of the same trade to prevent partial execution.

        Args:
            signal: A dictionary containing trade information, including
                    the strategy name and a list of order legs.

        Returns:
            A list of order IDs for the placed orders. Returns an empty
            list if execution fails.
        """
        strategy_name = signal.get("strategy", "UnknownStrategy")
        legs = signal.get("legs", [])

        if not legs:
            log.warning("Received a signal with no legs to execute.")
            return []

        log.info(f"Executing trade for strategy '{strategy_name}' with {len(legs)} legs.")

        placed_order_ids = []
        for leg in legs:
            try:
                # --- Prepare order parameters ---
                # Note: In a real system, quantity would come from a position sizer.
                # Here, we'll assume it's either in the leg or use a default.
                quantity = leg.get("quantity", self.config.get("default_quantity", 1))

                order_params = {
                    "variety": self.broker.kite.VARIETY_REGULAR,
                    "exchange": self.broker.kite.EXCHANGE_NFO,  # Hardcoded for options
                    "tradingsymbol": leg["tradingsymbol"],
                    "transaction_type": leg["transaction_type"],
                    "quantity": quantity,
                    "product": leg["product"],
                    "order_type": leg["order_type"],
                    "price": leg.get("price"),  # For LIMIT orders
                    "tag": strategy_name  # Tag the order with the strategy name
                }

                # The Kite API expects parameters with None values to be absent
                order_params = {k: v for k, v in order_params.items() if v is not None}

                # --- Place the order ---
                order_id = self.broker.place_order(**order_params)
                log.info(f"Placed order for leg {leg['tradingsymbol']}. Order ID: {order_id}")
                placed_order_ids.append(order_id)

            except Exception as e:
                log.error(f"Failed to place order for leg {leg['tradingsymbol']}: {e}", exc_info=True)
                # If one leg fails, cancel the others to avoid a partial fill.
                self._cancel_open_legs(placed_order_ids)
                return [] # Stop processing this trade

        return placed_order_ids

    def _cancel_open_legs(self, order_ids: List[int]):
        """A private helper to cancel a list of open orders."""
        if not order_ids:
            return

        log.warning(f"Attempting to cancel {len(order_ids)} recently placed orders due to a failure in a multi-leg trade.")
        for order_id in order_ids:
            try:
                # Using variety regular as it's the most common
                self.broker.cancel_order(variety=self.broker.kite.VARIETY_REGULAR, order_id=order_id)
                log.info(f"Successfully sent cancellation for order {order_id}.")
            except Exception as e:
                # Log error but continue trying to cancel others
                log.error(f"Failed to cancel order {order_id}: {e}", exc_info=True)
