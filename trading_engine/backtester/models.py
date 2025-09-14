import random

def simple_slippage_model(price: float, transaction_type: str, slippage_pct: float = 0.05) -> float:
    """
    A simple percentage-based slippage model to simulate trade execution variance.

    Slippage is the difference between the expected price of a trade and the
    price at which the trade is actually executed. This model applies a
    fixed percentage adjustment to the ideal price.

    Args:
        price: The ideal (e.g., last traded) execution price.
        transaction_type: The type of transaction, either 'BUY' or 'SELL'.
        slippage_pct: The percentage of slippage to apply (e.g., 0.05 for 0.05%).

    Returns:
        The adjusted price after applying slippage. For buys, the price
        increases; for sells, the price decreases.
    """
    if price <= 0:
        return 0

    slippage_amount = price * (slippage_pct / 100)

    if transaction_type.upper() == 'BUY':
        # For buys, slippage results in a higher, less favorable price
        return price + slippage_amount
    elif transaction_type.upper() == 'SELL':
        # For sells, slippage results in a lower, less favorable price
        return price - slippage_amount
    else:
        # If transaction type is unknown, return the original price
        return price
