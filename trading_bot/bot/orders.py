import os
import logging
from typing import Dict, Any, Optional
from trading_bot.bot.validators import validate_order_inputs
from trading_bot.bot.client import BinanceFuturesClient, BinanceAPIError

logger = logging.getLogger("trading_bot")

class OrderManager:
    """
    Ties together validation, the API client, and error handling
    into a single execute_order() call.
    """
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        mock: bool = False
    ):
        # Allow loading keys from env vars if not passed explicitly
        self.api_key = api_key or os.environ.get("BINANCE_API_KEY")
        self.api_secret = api_secret or os.environ.get("BINANCE_API_SECRET")
        self.mock = mock
        
        # Instantiate the Binance Futures Client
        self.client = BinanceFuturesClient(
            api_key=self.api_key,
            api_secret=self.api_secret,
            mock=self.mock
        )

    def execute_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Validates the inputs, places the order, and returns a dict
        with the result (success/failure + details).
        """
        report = {
            "success": False,
            "error_message": None,
            "request_summary": {
                "symbol": symbol,
                "side": side,
                "type": order_type,
                "quantity": quantity,
                "price": price,
                "stopPrice": stop_price,
                "mode": "MOCK" if self.client.mock else "LIVE"
            },
            "response_details": None
        }
        
        logger.info(f"Processing order: {side} {quantity} {symbol} ({order_type})")
        
        # 1. Validate inputs
        try:
            validated = validate_order_inputs(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price
            )
            # Update request summary with sanitized/uppercase inputs
            report["request_summary"].update({
                "symbol": validated["symbol"],
                "side": validated["side"],
                "type": validated["type"],
                "quantity": validated["quantity"],
                "price": validated["price"],
                "stopPrice": validated["stopPrice"]
            })
        except ValueError as ve:
            err_msg = str(ve)
            logger.error(f"Validation failure: {err_msg}")
            report["error_message"] = f"Validation Error: {err_msg}"
            return report

        # 2. Place Order via Client
        try:
            logger.info("Sending order to Binance Futures Testnet...")
            response = self.client.place_order(
                symbol=validated["symbol"],
                side=validated["side"],
                order_type=validated["type"],
                quantity=validated["quantity"],
                price=validated["price"],
                stop_price=validated["stopPrice"]
            )
            
            # Format order response details
            report["success"] = True
            report["response_details"] = {
                "orderId": response.get("orderId"),
                "status": response.get("status"),
                "executedQty": response.get("executedQty", "0.0"),
                "avgPrice": response.get("avgPrice", "0.0"),
                "clientOrderId": response.get("clientOrderId"),
                "cumQuote": response.get("cumQuote", "0.0"),
                "updateTime": response.get("updateTime")
            }
            logger.info(f"[green]Order successfully executed![/] OrderID: {report['response_details']['orderId']}")
            
        except BinanceAPIError as api_err:
            err_msg = f"Binance API returned code {api_err.code}: {api_err.message}"
            logger.error(err_msg)
            report["error_message"] = err_msg
            
        except Exception as net_err:
            # Catch raw connection errors or timeouts
            err_msg = f"Network or unexpected connection failure: {str(net_err)}"
            logger.error(err_msg)
            report["error_message"] = err_msg
            
        return report
