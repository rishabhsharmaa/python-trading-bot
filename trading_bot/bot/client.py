import time
import hmac
import hashlib
import urllib.parse
import logging
import random
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger("trading_bot")

class BinanceAPIError(Exception):
    """Custom exception raised when Binance API returns an error payload."""
    def __init__(self, status_code: int, code: int, message: str):
        super().__init__(f"Binance API Error {code}: {message} (HTTP {status_code})")
        self.status_code = status_code
        self.code = code
        self.message = message

class BinanceFuturesClient:
    """
    Client for the Binance Futures (USDT-M) Testnet API.
    Handles time sync, request signing, and includes a mock
    fallback for testing without API keys.
    """
    BASE_URL = "https://testnet.binancefuture.com"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        mock: bool = False
    ):
        self.api_key = api_key
        self.api_secret = api_secret
        self.mock = mock
        self.time_offset = 0
        
        if self.mock:
            logger.info("Initializing client in [yellow]MOCK[/] mode.")
        else:
            if not self.api_key or not self.api_secret:
                logger.warning("API credentials missing. Falling back to [yellow]MOCK[/] mode.")
                self.mock = True
            else:
                logger.info("Initializing client in [green]LIVE Testnet[/] mode.")
                # Perform time synchronization immediately to prevent timestamp errors
                try:
                    self.sync_time()
                except Exception as e:
                    logger.error(f"Failed to synchronize clock with Binance server: {e}. Clock drift may occur.")

    def sync_time(self) -> int:
        """
        Synchronizes local clock with Binance Futures Server Time.
        Calculates offset: server_time - local_time.
        """
        if self.mock:
            self.time_offset = 0
            return 0
            
        url = f"{self.BASE_URL}/fapi/v1/time"
        logger.debug(f"Sending time-sync request to: {url}")
        
        try:
            start_local = int(time.time() * 1000)
            response = requests.get(url, timeout=10)
            end_local = int(time.time() * 1000)
            
            # Simple round-trip time latency estimation
            rtt = (end_local - start_local) // 2
            
            if response.status_code == 200:
                server_time = response.json()["serverTime"]
                # time_offset is the difference between server time and our local time
                # adjusting for RTT latency
                self.time_offset = server_time - (start_local + rtt)
                logger.info(f"Synchronized with server. Clock offset: {self.time_offset} ms (RTT: {rtt * 2} ms).")
                return self.time_offset
            else:
                logger.warning(f"Unexpected response syncing time: {response.status_code}. Using offset 0.")
                self.time_offset = 0
                return 0
        except Exception as e:
            logger.error(f"Error synchronizing server time: {e}. Using offset 0.")
            self.time_offset = 0
            return 0

    def _get_timestamp(self) -> int:
        """Returns the synchronized current time in milliseconds."""
        return int(time.time() * 1000) + self.time_offset

    def _sign_query(self, query_string: str) -> str:
        """Generates HMAC-SHA256 signature for a query string using the API Secret."""
        if not self.api_secret:
            return ""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False
    ) -> Dict[str, Any]:
        """
        Sends an HTTP request to Binance and handles signing + error parsing.
        """
        if self.mock:
            return self._mock_request(method, path, params, signed)
            
        url = f"{self.BASE_URL}{path}"
        headers = {}
        
        if params is None:
            params = {}
            
        if signed or self.api_key:
            headers["X-MBX-APIKEY"] = self.api_key
            
        if signed:
            params["timestamp"] = self._get_timestamp()
            params["recvWindow"] = 6000
            
            # Serialize query parameters exactly as they will be sent
            query_string = urllib.parse.urlencode(params)
            signature = self._sign_query(query_string)
            params["signature"] = signature
            
        # Log request details
        logger.debug(f"HTTP Request: {method} {url} | Params: {params} | Headers: {headers}")
        
        try:
            response = requests.request(
                method=method,
                url=url,
                params=params,
                headers=headers,
                timeout=15
            )
            
            # Log response details
            logger.debug(f"HTTP Response: Status {response.status_code} | Body: {response.text}")
            
            if response.status_code == 200:
                return response.json()
            else:
                try:
                    err_json = response.json()
                    code = err_json.get("code", -1)
                    msg = err_json.get("msg", "Unknown error")
                except Exception:
                    code = response.status_code
                    msg = response.text
                    
                raise BinanceAPIError(response.status_code, code, msg)
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error when calling {url}: {e}")
            raise

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Sends a POST request to place an order on the Binance Futures Testnet.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }
        
        # Inject order-type-specific parameters
        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = "GTC"  # Good Till Cancel is standard
        elif order_type == "STOP_MARKET":
            params["stopPrice"] = str(stop_price)
            # Quantity is required for STOP_MARKET
            
        return self._request("POST", "/fapi/v1/order", params, signed=True)

    def _mock_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False
    ) -> Dict[str, Any]:
        """
        Returns fake responses that mimic the Binance API, so we can
        test the CLI flow without needing real credentials.
        """
        url = f"{self.BASE_URL}{path} (MOCK)"
        headers = {"X-MBX-APIKEY": "MOCK_API_KEY"} if signed else {}
        
        if params is None:
            params = {}
            
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["recvWindow"] = 6000
            params["signature"] = "mock_signature_hex_value"
            
        logger.debug(f"HTTP Request [MOCK]: {method} {url} | Params: {params} | Headers: {headers}")
        
        # Brief artificial network latency simulation
        time.sleep(random.uniform(0.15, 0.4))
        
        # Simulate Responses
        if path == "/fapi/v1/time":
            response_data = {"serverTime": int(time.time() * 1000)}
        elif path == "/fapi/v1/order" and method == "POST":
            symbol = params.get("symbol", "BTCUSDT")
            side = params.get("side", "BUY")
            order_type = params.get("type", "MARKET")
            quantity = params.get("quantity", "0.0")
            
            # Anchor realistic mock market prices
            base_prices = {
                "BTCUSDT": 95000.0,
                "ETHUSDT": 3400.0,
                "SOLUSDT": 180.0,
                "BNBUSDT": 600.0
            }
            market_price = base_prices.get(symbol, 100.0)
            
            order_id = random.randint(100000000, 999999999)
            client_order_id = f"mock_{order_id}"
            
            response_data = {
                "clientOrderId": client_order_id,
                "cumQty": "0",
                "cumQuote": "0",
                "executedQty": "0",
                "orderId": order_id,
                "avgPrice": "0.00",
                "origQty": quantity,
                "price": "0.00",
                "reduceOnly": False,
                "side": side,
                "positionSide": "BOTH",
                "status": "NEW",
                "stopPrice": "0.00",
                "closePosition": False,
                "symbol": symbol,
                "timeInForce": "GTC",
                "type": order_type,
                "origType": order_type,
                "updateTime": int(time.time() * 1000),
                "workingType": "CONTRACT_PRICE",
                "priceProtect": False
            }
            
            if order_type == "MARKET":
                # Market orders fill immediately
                slippage = random.uniform(-0.0002, 0.0002) # Simulate slight execution variation
                fill_price = round(market_price * (1 + slippage), 2)
                
                response_data["status"] = "FILLED"
                response_data["executedQty"] = quantity
                response_data["avgPrice"] = f"{fill_price:.2f}"
                qty_val = float(quantity)
                response_data["cumQty"] = quantity
                response_data["cumQuote"] = f"{qty_val * fill_price:.2f}"
                
            elif order_type == "LIMIT":
                limit_price = float(params.get("price", "0"))
                response_data["price"] = f"{limit_price:.2f}"
                
                # If buying below market price or selling above, it rests as 'NEW'.
                # Otherwise, it might fill immediately. For simplicity, we mostly rest it.
                if (side == "BUY" and limit_price >= market_price) or (side == "SELL" and limit_price <= market_price):
                    response_data["status"] = "FILLED"
                    response_data["executedQty"] = quantity
                    response_data["avgPrice"] = f"{limit_price:.2f}"
                    response_data["cumQty"] = quantity
                    response_data["cumQuote"] = f"{float(quantity) * limit_price:.2f}"
                else:
                    response_data["status"] = "NEW"
                    
            elif order_type == "STOP_MARKET":
                stop_price = float(params.get("stopPrice", "0"))
                response_data["stopPrice"] = f"{stop_price:.2f}"
                response_data["status"] = "NEW" # Awaiting stop price trigger
                response_data["timeInForce"] = "GTC"
        else:
            response_data = {"msg": "Endpoint mocked successfully"}
            
        logger.debug(f"HTTP Response [MOCK]: Status 200 | Body: {response_data}")
        return response_data
