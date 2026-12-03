# Tickwire MT5 Python Compatibility Wrapper

A Python-based MetaTrader 5 (MT5) compatibility wrapper developed by **Ezee Kits** to connect existing MT5-style Python trading applications and automated trading bots to **Tickwire's cloud-based MT5 infrastructure**.

The project provides an MT5-style interface for retrieving market data, accessing account information, managing trading positions, and executing trades through the Tickwire API.

## About the Project

Many Python trading applications are built around the MetaTrader 5 Python package. Migrating these applications to another trading infrastructure can require substantial code modifications.

This project aims to simplify that process by providing an MT5-compatible interface that translates supported MT5-style function calls into requests to Tickwire's API.

Instead of directly rewriting every supported trading operation in an application, developers can import `tickwiremt5` and use its implemented MT5-style functions.

## Acknowledgements

Special thanks to **[Tickwire](https://tickwire.io/)** for providing the cloud-based MT5 infrastructure and API that make this integration possible.

This wrapper was independently developed by Ezee Kits to simplify the integration of existing Python-based MT5 trading applications with Tickwire.

Tickwire provides the underlying trading infrastructure, while this project provides the Python compatibility layer.

## Features

### 1. Account Information
- Retrieve account balance and equity.
- Retrieve free margin and used margin.
- Access account leverage, currency, and server information.

### 2. Market Information
- Retrieve available trading symbols.
- Check symbol availability.
- Retrieve current Bid and Ask prices.
- Retrieve symbol specifications, including volume limits, tick size, digits, and stop levels.

### 3. Historical Market Data
- Retrieve historical candlestick data.
- Retrieve the currently forming candle.
- Support MT5-style candle indexing.
- Distinguish between the currently forming candle and previously closed candles.
- Convert returned candle data into an MT5-style format.

### 4. Trading Operations
- Execute BUY market orders.
- Execute SELL market orders.
- Close existing positions.
- Partially close existing positions.
- Modify existing Stop Loss and Take Profit levels.
- Pass trade comments and magic numbers.
- Support request idempotency keys.

### 5. Position Management
- Retrieve open trading positions.
- Filter positions by symbol.
- Access position tickets, direction, volume, entry price, current price, Stop Loss, Take Profit, commission, swap, and profit.

### 6. Error Handling
- MT5-style `last_error()` function.
- HTTP error reporting.
- API response validation.
- Trading operation return codes.
- Detailed error messages for rejected requests.

## Supported MT5-Style Functions

| Function | Description |
|---|---|
| `initialize()` | Initialize Tickwire API session |
| `shutdown()` | Close API session |
| `last_error()` | Retrieve last error |
| `symbols_get()` | Retrieve available symbols |
| `symbol_select()` | Check symbol availability |
| `symbol_info()` | Retrieve symbol specifications |
| `symbol_info_tick()` | Retrieve current Bid/Ask |
| `account_info()` | Retrieve account information |
| `positions_get()` | Retrieve open positions |
| `copy_rates_from_pos()` | Retrieve candlestick data |
| `order_send()` | Execute supported trading operations |

## Supported Timeframes

- M1
- M5
- M10
- M15
- M30
- H1
- H4
- D1
- W1
- MN1

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Ezee-Kits/tickwire-mt5-python-wrapper.git
```

### 2. Navigate into the project directory

```bash
cd tickwire-mt5-python-wrapper
```

### 3. Install dependencies

```bash
pip install requests
```

## Configuration

You need a valid Tickwire API key and account ID.

**Important:** Never hardcode your API credentials in publicly shared source code.

Set the following environment variables before running your application:

```python
import os
import tickwiremt5 as mt5

API_KEY = os.getenv("TICKWIRE_API_KEY")
ACCOUNT_ID = os.getenv("TICKWIRE_ACCOUNT_ID")

if not mt5.initialize(
    api_key=API_KEY,
    account_id=ACCOUNT_ID
):
    raise RuntimeError(f"Initialization failed: {mt5.last_error()}")

print("Successfully connected to Tickwire!")
```

## Usage Example

### Retrieve Account Information

```python
import tickwiremt5 as mt5

account = mt5.account_info()

if account:
    print("Balance:", account.balance)
    print("Equity:", account.equity)
    print("Leverage:", account.leverage)
    print("Currency:", account.currency)
```

### Retrieve Available Symbols

```python
symbols = mt5.symbols_get()

if symbols:
    for symbol in symbols:
        print(symbol.name)
```

### Retrieve Current Market Prices

```python
tick = mt5.symbol_info_tick("EURUSD")

if tick:
    print("Bid:", tick.bid)
    print("Ask:", tick.ask)
```

### Retrieve Historical Candles

```python
rates = mt5.copy_rates_from_pos(
    "EURUSD",
    mt5.TIMEFRAME_M10,
    1,
    100
)

if rates:
    print(rates)
```

Using `start_pos=1` retrieves previously closed candles, excluding the currently forming candle.

### Execute a BUY Order

```python
request = {
    "action": mt5.TRADE_ACTION_DEAL,
    "symbol": "EURUSD",
    "volume": 0.01,
    "type": mt5.ORDER_TYPE_BUY,
    "magic": 123456,
    "comment": "Python BUY test"
}

result = mt5.order_send(request)

if result and result.retcode == mt5.TRADE_RETCODE_DONE:
    print("BUY order executed successfully!")
else:
    print("Order failed:", mt5.last_error())
```

### Execute a SELL Order

```python
request = {
    "action": mt5.TRADE_ACTION_DEAL,
    "symbol": "EURUSD",
    "volume": 0.01,
    "type": mt5.ORDER_TYPE_SELL,
    "magic": 123456,
    "comment": "Python SELL test"
}

result = mt5.order_send(request)

if result and result.retcode == mt5.TRADE_RETCODE_DONE:
    print("SELL order executed successfully!")
else:
    print("Order failed:", mt5.last_error())
```

## Compatibility Notes

This project implements a selected subset of MT5-style Python functionality. It is not a complete replacement for the official MetaTrader 5 Python package.

The following should be considered:

- Only the functions and trading operations implemented in this wrapper are supported.
- Pending orders and other unimplemented MT5 trading actions are not currently supported.
- Symbol selection currently checks symbol availability; it does not implement full MT5 Market Watch management.
- Returned objects provide MT5-style attributes but are not native MetaTrader 5 objects.
- Trading behaviour, symbol availability, execution rules, and market data depend on Tickwire and the connected trading account.

Developers should test their applications in a sandbox or demo environment before using a live trading account.

## Testing

The wrapper has been tested against Tickwire's sandbox environment.

Tested operations include:

- API initialization and account information retrieval.
- Symbol information and current market prices.
- Historical and currently forming candle retrieval.
- BUY and SELL market execution.
- Open position retrieval.
- Full position closure.
- Partial position closure.
- Stop Loss and Take Profit modification requests.
- Trading error handling and rejected-order responses.

Testing is ongoing, and additional MT5-compatible functionality may be introduced in future updates.

## Project Developer

**Ezee Kits**

Electrical and Electronics Engineer | Python Developer

Developed independently to make integration between Python-based MT5 trading applications and Tickwire's cloud infrastructure more accessible.

## Connect With Ezee Kits

- **GitHub:** https://github.com/Ezee-Kits/
- **Portfolio:** https://ezee-kits-portfolio.onrender.com/
- **YouTube:** https://www.youtube.com/@Ezee_Kits/
- **Telegram Bot:** https://t.me/EzeeKitsAlphaBot
- **Email:** ezeekits@gmail.com

## Disclaimer

This project is an independently developed compatibility wrapper and is not an official Tickwire or MetaQuotes product.

Tickwire provides the underlying cloud trading infrastructure and API. Ezee Kits is responsible for the development of this Python wrapper.

Trading involves financial risk. Always test thoroughly using a sandbox or demo account before deploying automated trading applications in a live environment.

---

**Developed by Ezee Kits | Powered by Tickwire Infrastructure**
