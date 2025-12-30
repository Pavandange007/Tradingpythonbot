import os
import logging
import json
from dotenv import load_dotenv
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from requests.exceptions import ReadTimeout, ConnectionError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot_activity.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BasicBot:
    """
    A modular Python-based Trading Bot for the Binance Futures Testnet (USDT-M).
    """

    def __init__(self, api_key: str, api_secret: str):
        """
        Initializes the Binance client and validates the connection.

        :param api_key: Binance API Key
        :param api_secret: Binance API Secret
        """
        try:
            # Initialize client with testnet=True
            self.client = Client(api_key, api_secret, testnet=True)
            
            # The python-binance library handles base URLs when testnet=True is passed. 
            # However, for Futures, we should ensure we are calling the correct methods.
            
            # Validate connection by fetching account info
            logger.info("Connecting to Binance Futures Testnet...")
            account_info = self.client.futures_account()
            logger.info("Successfully connected to Binance Futures Testnet.")
        except BinanceAPIException as e:
            if e.code == -2015:
                logger.error("API Error -2015: Invalid API-key, IP, or permissions.")
                logger.error("Ensure you are using FUTURES Testnet keys from https://testnet.binancefuture.com")
            else:
                logger.error(f"Binance API Exception during initialization: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during initialization: {e}")
            raise

    def get_balance(self, asset: str = 'USDT') -> float:
        """
        Checks the wallet balance for a specific asset.

        :param asset: The asset to check (e.g., 'USDT')
        :return: Available balance as a float
        """
        try:
            balances = self.client.futures_account_balance()
            for balance in balances:
                if balance['asset'] == asset:
                    amt = float(balance['withdrawAvailable'])
                    logger.info(f"Checked balance: {amt} {asset}")
                    return amt
            return 0.0
        except BinanceAPIException as e:
            logger.error(f"Error fetching balance: {e}")
            return 0.0

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None):
        """
        Places a MARKET or LIMIT order on Binance Futures.

        :param symbol: Trading pair (e.g., 'BTCUSDT')
        :param side: 'BUY' or 'SELL'
        :param order_type: 'MARKET' or 'LIMIT'
        :param quantity: Amount to trade
        :param price: Price for LIMIT orders
        :return: API response or None
        """
        try:
            logger.info(f"Attempting {order_type} {side} order for {quantity} {symbol}")
            
            params = {
                'symbol': symbol.upper(),
                'side': side.upper(),
                'type': order_type.upper(),
                'quantity': quantity,
            }

            if order_type.upper() == 'LIMIT':
                if price is None:
                    logger.error("Price is required for LIMIT orders.")
                    return None
                params['price'] = str(price)
                params['timeInForce'] = 'GTC'  # Good Till Cancelled

            # Log request
            logger.info(f"API Request: {json.dumps(params)}")
            
            response = self.client.futures_create_order(**params)
            
            # Log response
            logger.info(f"API Response: {json.dumps(response)}")
            return response

        except (BinanceAPIException, BinanceOrderException) as e:
            logger.error(f"Binance Order Error: {e}")
        except (ReadTimeout, ConnectionError) as e:
            logger.error(f"Network Timeout/Connection Error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error placing order: {e}")
        return None

    def place_stop_loss_limit(self, symbol: str, side: str, quantity: float, stop_price: float, limit_price: float):
        """
        Places a STOP_LOSS_LIMIT order as a safety method.

        :param symbol: Trading pair
        :param side: 'BUY' or 'SELL'
        :param quantity: Amount to trade
        :param stop_price: Trigger price
        :param limit_price: Execution price
        :return: API response or None
        """
        try:
            logger.info(f"Attempting STOP_LOSS_LIMIT {side} for {quantity} {symbol} at stop {stop_price}")
            
            params = {
                'symbol': symbol.upper(),
                'side': side.upper(),
                'type': 'STOP_LOSS_LIMIT',
                'quantity': quantity,
                'stopPrice': str(stop_price),
                'price': str(limit_price),
                'timeInForce': 'GTC'
            }

            logger.info(f"API Request: {json.dumps(params)}")
            response = self.client.futures_create_order(**params)
            logger.info(f"API Response: {json.dumps(response)}")
            return response

        except (BinanceAPIException, BinanceOrderException) as e:
            logger.error(f"Binance Stop Loss Error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
        return None

def main():
    api_key = os.getenv('BINANCE_API_KEY')
    api_secret = os.getenv('BINANCE_API_SECRET')

    if not api_key or not api_secret or api_key == "your_api_key_here":
        print("Error: Please set your BINANCE_API_KEY and BINANCE_API_SECRET in the .env file.")
        return

    try:
        bot = BasicBot(api_key, api_secret)
    except Exception:
        print("Could not initialize bot. Check bot_activity.log for details.")
        return

    while True:
        print("\n--- Binance Futures Bot Menu ---")
        print("1. Check USDT Balance")
        print("2. Place Order (MARKET/LIMIT)")
        print("3. Place Stop Loss Limit")
        print("4. Exit")
        
        choice = input("Enter choice: ").strip()

        if choice == '1':
            balance = bot.get_balance()
            print(f"Available USDT Balance: {balance}")

        elif choice == '2':
            try:
                symbol = input("Enter Symbol (e.g., BTCUSDT): ").strip().upper()
                side = input("Enter Side (BUY/SELL): ").strip().upper()
                if side not in ['BUY', 'SELL']:
                    print("Invalid side. Must be BUY or SELL.")
                    continue
                
                order_type = input("Order Type (MARKET/LIMIT): ").strip().upper()
                if order_type not in ['MARKET', 'LIMIT']:
                    print("Invalid order type.")
                    continue

                qty_str = input("Quantity: ").strip()
                quantity = float(qty_str)
                if quantity <= 0:
                    print("Quantity must be positive.")
                    continue

                price = None
                if order_type == 'LIMIT':
                    price_str = input("Price: ").strip()
                    price = float(price_str)

                # Check health before placing
                balance = bot.get_balance()
                if balance <= 0:
                    print("Warning: USDT Balance is 0 or less. Order might fail.")

                resp = bot.place_order(symbol, side, order_type, quantity, price)
                if resp:
                    print(f"Success! Order ID: {resp.get('orderId')}")
                else:
                    print("Order failed. Check logs.")

            except ValueError:
                print("Invalid numerical input.")
            except Exception as e:
                print(f"An error occurred: {e}")

        elif choice == '3':
            try:
                symbol = input("Enter Symbol: ").strip().upper()
                side = input("Enter Side (BUY/SELL): ").strip().upper()
                quantity = float(input("Quantity: ").strip())
                stop_price = float(input("Stop Price: ").strip())
                limit_price = float(input("Limit Price: ").strip())

                resp = bot.place_stop_loss_limit(symbol, side, quantity, stop_price, limit_price)
                if resp:
                    print(f"Stop Loss Order Placed! ID: {resp.get('orderId')}")
                else:
                    print("Order failed.")
            except ValueError:
                print("Invalid input.")

        elif choice == '4':
            print("Exiting...")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()
