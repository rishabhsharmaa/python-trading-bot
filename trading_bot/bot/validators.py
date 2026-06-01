import re
from typing import Dict, Any, Optional

def validate_symbol(symbol: str) -> str:
    """Validates and formats the trading symbol."""
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    
    symbol_clean = symbol.strip().upper()
    
    # Enforce standard alphanumeric symbol format (e.g., BTCUSDT, ETHUSDT)
    if not re.match(r"^[A-Z0-9]{3,12}$", symbol_clean):
        raise ValueError(
            f"Invalid symbol format: '{symbol}'. "
            "Must be alphanumeric and 3-12 characters long (e.g., BTCUSDT)."
        )
    
    # A warning or check for USDT-M (since USDT-M is standard, let's keep it flexible but recommend USDT)
    if not symbol_clean.endswith(("USDT", "BUSD", "USDC", "USDE")):
        # Let it pass but maybe standard symbols are USDT
        pass
        
    return symbol_clean

def validate_side(side: str) -> str:
    """Validates the order side (BUY/SELL)."""
    if not side:
        raise ValueError("Order side cannot be empty.")
        
    side_clean = side.strip().upper()
    if side_clean not in ("BUY", "SELL"):
        raise ValueError(f"Invalid order side: '{side}'. Must be either 'BUY' or 'SELL'.")
        
    return side_clean

def validate_order_type(order_type: str) -> str:
    """Validates the order type (MARKET/LIMIT/STOP_MARKET)."""
    if not order_type:
        raise ValueError("Order type cannot be empty.")
        
    type_clean = order_type.strip().upper()
    valid_types = ("MARKET", "LIMIT", "STOP_MARKET")
    if type_clean not in valid_types:
        raise ValueError(f"Invalid order type: '{order_type}'. Must be one of {valid_types}.")
        
    return type_clean

def validate_quantity(quantity: float) -> float:
    """Validates the order quantity."""
    try:
        qty_float = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Quantity '{quantity}' must be a valid number.")
        
    if qty_float <= 0:
        raise ValueError(f"Quantity {qty_float} must be strictly positive (> 0).")
        
    return qty_float

def validate_price(price: Optional[float], required: bool = False) -> Optional[float]:
    """Validates the limit price."""
    if price is None:
        if required:
            raise ValueError("Price is required for LIMIT orders.")
        return None
        
    try:
        price_float = float(price)
    except (ValueError, TypeError):
        raise ValueError(f"Price '{price}' must be a valid number.")
        
    if price_float <= 0:
        raise ValueError(f"Price {price_float} must be strictly positive (> 0).")
        
    return price_float

def validate_stop_price(stop_price: Optional[float], required: bool = False) -> Optional[float]:
    """Validates the stop price for STOP_MARKET orders."""
    if stop_price is None:
        if required:
            raise ValueError("Stop Price is required for STOP_MARKET orders.")
        return None
        
    try:
        stop_price_float = float(stop_price)
    except (ValueError, TypeError):
        raise ValueError(f"Stop Price '{stop_price}' must be a valid number.")
        
    if stop_price_float <= 0:
        raise ValueError(f"Stop Price {stop_price_float} must be strictly positive (> 0).")
        
    return stop_price_float

def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None
) -> Dict[str, Any]:
    """
    Orchestrates validation for all order inputs and returns the cleaned dictionary.
    """
    validated = {}
    validated["symbol"] = validate_symbol(symbol)
    validated["side"] = validate_side(side)
    validated["type"] = validate_order_type(order_type)
    validated["quantity"] = validate_quantity(quantity)
    
    # Enforce type-specific validation rules
    if validated["type"] == "LIMIT":
        validated["price"] = validate_price(price, required=True)
        validated["stopPrice"] = None
    elif validated["type"] == "STOP_MARKET":
        validated["price"] = None
        validated["stopPrice"] = validate_stop_price(stop_price, required=True)
    else:  # MARKET
        validated["price"] = None
        validated["stopPrice"] = None
        
    return validated
