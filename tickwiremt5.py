# ============================================================
# TICKWIRE MT5 COMPATIBILITY WRAPPER
# ============================================================
import uuid
import fnmatch
import requests
from datetime import datetime
from urllib.parse import quote
from types import SimpleNamespace

# ============================================================
# CONFIGURATION
# ============================================================

API_URL = "https://api.tickwire.io"

API_KEY = ""
ACCOUNT_ID = ""

SESSION = None

LAST_ERROR = (0, "Success")

# ==========================================
# TIMEFRAME CONSTANTS
# ==========================================

TIMEFRAME_M1 = "1M"
TIMEFRAME_M5 = "5M"
TIMEFRAME_M10 = "10M"
TIMEFRAME_M15 = "15M"
TIMEFRAME_M30 = "30M"

TIMEFRAME_H1 = "1H"
TIMEFRAME_H4 = "4H"
TIMEFRAME_D1 = "1D"
TIMEFRAME_W1 = "1W"
TIMEFRAME_MN1 = "1MN"

# ==========================================
# ORDER TYPE CONSTANTS
# ==========================================

ORDER_TYPE_BUY = 0
ORDER_TYPE_SELL = 1

# ==========================================
# TRADE CONSTANTS
# ==========================================

TRADE_ACTION_DEAL = 1
TRADE_ACTION_SLTP = 6
ORDER_TIME_GTC = 0

TRADE_RETCODE_DONE = 10009
TRADE_RETCODE_DONE_PARTIAL = 10010


# ============================================================
# INITIALIZE
# ============================================================


def initialize(api_key=None, account_id=None):

    global API_KEY, ACCOUNT_ID, SESSION, LAST_ERROR

    if api_key is not None:
        API_KEY = api_key

    if account_id is not None:
        ACCOUNT_ID = account_id

    if not API_KEY or not ACCOUNT_ID:
        LAST_ERROR = (-2, "Invalid API credentials or account ID")
        return False

    if SESSION is not None:
        SESSION.close()

    SESSION = requests.Session()

    SESSION.headers.update({"auth-token": API_KEY})

    LAST_ERROR = (0, "Success")

    return True


# ============================================================
# LAST ERROR
# ============================================================


def last_error():

    return LAST_ERROR


# ============================================================
# INTERNAL REQUEST FUNCTION
# ============================================================


def _REQUEST(METHOD, ENDPOINT, **kwargs):

    global LAST_ERROR

    if SESSION is None:
        LAST_ERROR = (-10004, "Tickwire session not initialized")
        return None

    URL = f"{API_URL}/users/current/accounts/" f"{ACCOUNT_ID}/{ENDPOINT.lstrip('/')}"

    try:

        RESPONSE = SESSION.request(METHOD, URL, timeout=50, **kwargs)

        RESPONSE.raise_for_status()

        try:
            DATA = RESPONSE.json()

        except ValueError as ERROR:
            LAST_ERROR = (
                -1,
                f"Invalid JSON response: {ERROR}; " f"Response: {RESPONSE.text[:1000]}",
            )
            return None

        LAST_ERROR = (0, "Success")

        return DATA

    except requests.RequestException as ERROR:

        STATUS_CODE = ERROR.response.status_code if ERROR.response is not None else -1

        RESPONSE_TEXT = (
            ERROR.response.text[:2000]
            if ERROR.response is not None
            else "No response received"
        )

        LAST_ERROR = (STATUS_CODE, f"{ERROR}; Response: {RESPONSE_TEXT}")

        return None


# ==========================================
# CONVERT MT5 TIMEFRAME TO TICKWIRE FORMAT
# ==========================================


def _convert_timeframe(timeframe):

    timeframe_map = {
        "1M": "1m",
        "5M": "5m",
        "10M": "10m",
        "15M": "15m",
        "30M": "30m",
        "1H": "1h",
        "4H": "4h",
        "1D": "1d",
        "1W": "1w",
        "1MN": "1mn",
    }

    return timeframe_map.get(str(timeframe).upper())



# ============================================================
# SYMBOLS GET
# ============================================================

def symbols_get(group=None):

    SYMBOLS = _REQUEST("GET", "symbols")

    if SYMBOLS is None:
        return None

    if not isinstance(SYMBOLS, list):
        global LAST_ERROR
        LAST_ERROR = (-1, "Unexpected symbols response format")
        return None

    # ========================================================
    # GROUP FILTER
    # ========================================================

    if group:

        PATTERNS = [PATTERN.strip() for PATTERN in group.split(",") if PATTERN.strip()]

        INCLUDE = [PATTERN for PATTERN in PATTERNS if not PATTERN.startswith("!")]

        EXCLUDE = [PATTERN[1:] for PATTERN in PATTERNS if PATTERN.startswith("!")]

        if INCLUDE:

            SYMBOLS = [
                SYMBOL
                for SYMBOL in SYMBOLS
                if any(fnmatch.fnmatchcase(SYMBOL, PATTERN) for PATTERN in INCLUDE)
            ]

        if EXCLUDE:

            SYMBOLS = [
                SYMBOL
                for SYMBOL in SYMBOLS
                if not any(fnmatch.fnmatchcase(SYMBOL, PATTERN) for PATTERN in EXCLUDE)
            ]

    # ========================================================
    # MT5-LIKE RETURN OBJECTS
    # ========================================================

    return tuple(SimpleNamespace(name=SYMBOL) for SYMBOL in SYMBOLS)




# ==========================================
# SELECT SYMBOL
# ==========================================

def symbol_select(symbol, enable=True):
    global LAST_ERROR

    # ========================================================
    # 1. DISABLE SYMBOL
    # ========================================================

    if not enable:
        LAST_ERROR = (0, "Success")
        return True

    # ========================================================
    # 2. GET AVAILABLE SYMBOLS
    # ========================================================

    symbols = symbols_get()

    if symbols is None:
        LAST_ERROR = (-1, "Failed to retrieve available symbols")
        return False

    # ========================================================
    # 3. CHECK SYMBOL AVAILABILITY
    # ========================================================

    available_symbols = [item.name for item in symbols]

    if symbol not in available_symbols:
        LAST_ERROR = (-1, f"Symbol not found: {symbol}")
        return False

    # ========================================================
    # 4. SUCCESS
    # ========================================================

    LAST_ERROR = (0, "Success")

    return True



# ==========================================
# GET OPEN POSITIONS
# ==========================================

def positions_get(symbol=None):

    positions = _REQUEST("GET", "positions")

    if positions is None:
        return None

    if not isinstance(positions, list):
        return None

    results = []

    for p in positions:

        # Filter by symbol if provided
        if symbol is not None and p.get("symbol") != symbol:
            continue

        # Convert Tickwire position type to MT5 integer
        position_type = str(p.get("type", "")).upper()

        if position_type in ("BUY", "POSITION_TYPE_BUY", "ORDER_TYPE_BUY", "0"):
            position_type = ORDER_TYPE_BUY

        elif position_type in ("SELL", "POSITION_TYPE_SELL", "ORDER_TYPE_SELL", "1"):
            position_type = ORDER_TYPE_SELL

        else:
            continue

        results.append(
            SimpleNamespace(
                ticket=p.get("id"),
                symbol=p.get("symbol"),
                type=position_type,
                volume=p.get("volume"),
                price_open=p.get("openPrice"),
                price_current=p.get("currentPrice"),
                swap=p.get("swap"),
                commission=p.get("commission"),
                profit=p.get("profit"),
                sl=p.get("sl", 0.0),
                tp=p.get("tp", 0.0),
                magic=p.get("magic", 0),
            )
        )

    return tuple(results)



# ==========================================
# GET CURRENT SYMBOL TICK
# ==========================================

def symbol_info_tick(symbol):

    tick = _REQUEST("GET", f"symbols/{symbol}/current-price")

    if not isinstance(tick, dict):
        return None

    try:
        return SimpleNamespace(
            bid=float(tick["bid"]),
            ask=float(tick["ask"]),
            last=float(tick.get("last", 0.0)),
            volume=tick.get("volume", 0),
            time=tick.get("time"),
        )

    except (KeyError, TypeError, ValueError):
        return None



# ==========================================
# GET ACCOUNT INFORMATION
# ==========================================

def account_info():

    account = _REQUEST("GET", "account-information")

    if not isinstance(account, dict):
        return None

    try:
        return SimpleNamespace(
            login=account["login"],
            balance=float(account["balance"]),
            equity=float(account["equity"]),
            margin=float(account.get("margin", 0.0)),
            margin_free=float(account["freeMargin"]),
            leverage=int(account["leverage"]),
            currency=account.get("currency"),
            server=account.get("server"),
        )

    except (KeyError, TypeError, ValueError):
        return None



# ==========================================
# GET SYMBOL INFORMATION
# ==========================================

def symbol_info(symbol):

    encoded_symbol = quote(symbol, safe="")

    # Get symbol specifications
    info = _REQUEST("GET", f"symbols/{encoded_symbol}/specification")

    if not isinstance(info, dict):
        return None

    # Get current tick values
    price_info = _REQUEST("GET", f"symbols/{encoded_symbol}/current-price")

    if not isinstance(price_info, dict):
        price_info = {}

    try:

        profit_tick_value = price_info.get("profitTickValue")
        loss_tick_value = price_info.get("lossTickValue")

        return SimpleNamespace(
            name=symbol,
            # Volume specifications
            volume_min=float(info["minVolume"]),
            volume_max=float(info["maxVolume"]),
            volume_step=float(info["volumeStep"]),
            # Price specifications
            trade_tick_size=float(info["tickSize"]),
            trade_tick_value=(
                float(profit_tick_value) if profit_tick_value is not None else None
            ),
            trade_tick_value_profit=(
                float(profit_tick_value) if profit_tick_value is not None else None
            ),
            trade_tick_value_loss=(
                float(loss_tick_value) if loss_tick_value is not None else None
            ),
            point=float(info["point"]),
            digits=int(info["digits"]),
            # Stop and freeze levels
            trade_stops_level=float(info.get("stopsLevel", 0)),
            trade_freeze_level=float(info.get("freezeLevel", 0)),
        )

    except (KeyError, TypeError, ValueError):
        return None




# ==========================================
# GET CURRENT + HISTORICAL CANDLES
# ==========================================

def copy_rates_from_pos(symbol, timeframe, start_pos, count):
    global LAST_ERROR

    # ========================================================
    # 1. VALIDATION
    # ========================================================

    tf = _convert_timeframe(timeframe)

    if tf is None:
        LAST_ERROR = (-1, f"Unsupported timeframe: {timeframe}")
        return None

    try:
        start_pos = int(start_pos)
        count = int(count)

        if start_pos < 0 or count <= 0:
            raise ValueError

    except (TypeError, ValueError):
        LAST_ERROR = (-1, "Invalid start_pos or count")
        return None

    encoded_symbol = quote(symbol, safe="")

    # ========================================================
    # 2. FETCH CURRENT FORMING CANDLE
    # ========================================================

    current_candle = _REQUEST(
        "GET", (f"symbols/{encoded_symbol}/" f"current-candles/{tf}")
    )

    if not isinstance(current_candle, dict):
        LAST_ERROR = (-1, "Failed to fetch current forming candle")
        return None

    current_broker_time = current_candle.get("brokerTime")

    if not current_broker_time:
        LAST_ERROR = (-1, "Current candle brokerTime is missing")
        return None

    try:
        current_broker_datetime = datetime.fromisoformat(current_broker_time)

        if current_broker_datetime.tzinfo is not None:
            raise ValueError("Expected broker-local timestamp")

    except (TypeError, ValueError):
        LAST_ERROR = (-1, "Invalid current candle brokerTime")
        return None

    # ========================================================
    # 3. FETCH HISTORICAL CANDLES
    # ========================================================

    # For start_pos=0, count=1, only the current candle
    # is required. No historical request is necessary.

    historical = []

    if not (start_pos == 0 and count == 1):

        fetch_count = count + start_pos

        if fetch_count > 1000:
            LAST_ERROR = (-1, "Maximum historical request is 1000 candles")
            return None

        historical = _REQUEST(
            "GET",
            (
                f"historical-market-data/symbols/"
                f"{encoded_symbol}/timeframes/{tf}/candles"
            ),
            params={"limit": fetch_count},
        )

        if not isinstance(historical, list):
            return None

    # ========================================================
    # 4. IDENTIFY AND REMOVE FORMING/FUTURE HISTORICAL BARS
    # ========================================================

    closed_candles = {}

    for candle in historical:

        broker_time = candle.get("brokerTime")

        if not broker_time:
            LAST_ERROR = (-1, "Historical candle brokerTime is missing")
            return None

        try:
            broker_datetime = datetime.fromisoformat(broker_time)

            if broker_datetime.tzinfo is not None:
                raise ValueError("Expected broker-local timestamp")

        except (TypeError, ValueError):
            LAST_ERROR = (-1, "Invalid historical candle brokerTime")
            return None

        # Only candles strictly older than the current
        # forming candle are considered closed.
        if broker_datetime < current_broker_datetime:
            closed_candles[broker_time] = candle

    # ========================================================
    # 5. BUILD COMPLETE CHRONOLOGICAL CANDLE SEQUENCE
    # ========================================================

    ordered_candles = sorted(
        closed_candles.values(),
        key=lambda candle: datetime.fromisoformat(candle["brokerTime"]),
    )

    # Append the currently forming candle.
    ordered_candles.append(current_candle)

    # ========================================================
    # 6. APPLY MT5 START POSITION AND COUNT
    # ========================================================

    # MT5 indexing:
    # start_pos=0 -> current forming candle
    # start_pos=1 -> latest closed candle
    # start_pos=2 -> previous closed candle
    # start_pos=3 -> one candle further back

    end_index = len(ordered_candles) - start_pos
    start_index = end_index - count

    if end_index <= 0:
        selected_candles = []

    else:
        selected_candles = ordered_candles[max(start_index, 0) : end_index]

    # ========================================================
    # 7. CONVERT TO MT5-COMPATIBLE FORMAT
    # ========================================================

    rates = []

    try:

        for candle in selected_candles:

            candle_time = candle.get("time")

            if not candle_time:
                LAST_ERROR = (-1, "Candle UTC timestamp is missing")
                return None

            dt = datetime.fromisoformat(candle_time.replace("Z", "+00:00"))

            if dt.tzinfo is None:
                LAST_ERROR = (-1, "Candle UTC timestamp has no timezone")
                return None

            rates.append(
                {
                    "time": int(dt.timestamp()),
                    "open": float(candle["open"]),
                    "high": float(candle["high"]),
                    "low": float(candle["low"]),
                    "close": float(candle["close"]),
                    "tick_volume": int(candle.get("tickVolume", 0)),
                    "spread": int(candle.get("spread", 0)),
                    "real_volume": int(candle.get("volume", 0)),
                }
            )

    except (KeyError, TypeError, ValueError, OverflowError) as error:

        LAST_ERROR = (-1, f"Invalid candle data: {error}")

        return None

    LAST_ERROR = (0, "Success")

    return rates




# ==========================================
# SEND TRADE REQUEST
# ==========================================

def order_send(request):

    global LAST_ERROR

    action = request.get("action")
    ticket = request.get("position")

    payload = {}
    client_key = None

    # ==========================================
    # 1. MARKET ORDER: OPEN BUY / SELL
    # ==========================================

    if action == TRADE_ACTION_DEAL and not ticket:

        symbol = request.get("symbol")
        order_type = request.get("type")

        if not symbol:
            LAST_ERROR = (-1, "Symbol is required")
            return None

        if order_type == ORDER_TYPE_BUY:
            action_type = "ORDER_TYPE_BUY"

        elif order_type == ORDER_TYPE_SELL:
            action_type = "ORDER_TYPE_SELL"

        else:
            LAST_ERROR = (-1, "Unsupported market order type")
            return None

        try:
            volume = float(request["volume"])

            if volume <= 0:
                raise ValueError

        except (KeyError, TypeError, ValueError):
            LAST_ERROR = (-1, "Invalid opening volume")
            return None

        payload = {
            "actionType": action_type,
            "symbol": symbol,
            "volume": volume,
            "magic": request.get("magic", 0),
            "comment": request.get("comment", "Market order"),
        }

        # Initial stop loss
        sl = float(request.get("sl", 0) or 0)

        if sl < 0:
            LAST_ERROR = (-1, "Invalid stop loss")
            return None

        if sl > 0:
            payload["stopLoss"] = sl

        # Initial take profit
        tp = float(request.get("tp", 0) or 0)

        if tp < 0:
            LAST_ERROR = (-1, "Invalid take profit")
            return None

        if tp > 0:
            payload["takeProfit"] = tp

        # MT5 deviation -> Tickwire slippage
        deviation = request.get("deviation")

        if deviation is not None:
            payload["slippage"] = int(deviation)

        # A unique signal key can be supplied by the caller.
        # Otherwise, generate a unique key for this request.
        client_key = request.get("idempotency_key") or f"open-{uuid.uuid4().hex}"

    # ==========================================
    # 2. DEAL: PARTIAL CLOSE / FULL CLOSE
    # ==========================================

    elif action == TRADE_ACTION_DEAL and ticket:

        symbol = request.get("symbol")

        try:
            close_volume = float(request["volume"])

            if close_volume <= 0:
                raise ValueError

        except (KeyError, TypeError, ValueError):
            LAST_ERROR = (-1, "Invalid closing volume")
            return None

        # --------------------------------------
        # Retrieve the existing position
        # --------------------------------------

        positions = positions_get(symbol=symbol) if symbol else positions_get()

        if positions is None:
            LAST_ERROR = (-1, "Unable to retrieve position information")
            return None

        position = next((p for p in positions if str(p.ticket) == str(ticket)), None)

        if position is None:
            LAST_ERROR = (-1, f"Position {ticket} was not found")
            return None

        try:
            position_volume = float(position.volume)

        except (TypeError, ValueError, AttributeError):
            LAST_ERROR = (-1, "Invalid existing position volume")
            return None

        tolerance = 1e-8

        if close_volume > position_volume + tolerance:
            LAST_ERROR = (-1, "Closing volume exceeds existing position volume")
            return None

        # --------------------------------------
        # Validate opposite closing direction
        # --------------------------------------

        close_type = request.get("type")

        if position.type == ORDER_TYPE_BUY:
            expected_close_type = ORDER_TYPE_SELL

        elif position.type == ORDER_TYPE_SELL:
            expected_close_type = ORDER_TYPE_BUY

        else:
            LAST_ERROR = (-1, "Unsupported existing position type")
            return None

        if close_type != expected_close_type:
            LAST_ERROR = (-1, "Closing order must use opposite direction")
            return None

        # --------------------------------------
        # Determine full or partial close
        # --------------------------------------

        if abs(close_volume - position_volume) <= tolerance:

            # FULL POSITION CLOSE
            payload = {
                "actionType": "POSITION_CLOSE_ID",
                "positionId": str(ticket),
                "magic": request.get("magic", 0),
                "comment": request.get("comment", "Full close"),
            }

            client_key = request.get("idempotency_key") or f"close-{ticket}"

        else:

            # PARTIAL POSITION CLOSE
            payload = {
                "actionType": "POSITION_PARTIAL",
                "positionId": str(ticket),
                "volume": close_volume,
                "magic": request.get("magic", 0),
                "comment": request.get("comment", "Partial close"),
            }

            client_key = request.get("idempotency_key") or f"partial-{uuid.uuid4().hex}"

    # ==========================================
    # 3. MODIFY STOP LOSS / TAKE PROFIT
    # ==========================================

    elif action == TRADE_ACTION_SLTP:

        if not ticket:
            LAST_ERROR = (-1, "Position ticket is required")
            return None

        try:
            sl = float(request["sl"])
            tp = float(request["tp"])

            if sl < 0 or tp < 0:
                raise ValueError

        except (KeyError, TypeError, ValueError):
            LAST_ERROR = (-1, "Invalid SL/TP values")
            return None

        payload = {
            "actionType": "POSITION_MODIFY",
            "positionId": str(ticket),
            "stopLoss": sl,
            "takeProfit": tp,
        }

        # Repeating the same modification uses the same key.
        client_key = (
            request.get("idempotency_key") or f"modify-{ticket}-{sl:.10f}-{tp:.10f}"
        )

    # ==========================================
    # 4. UNSUPPORTED REQUEST
    # ==========================================

    else:

        LAST_ERROR = (-1, f"Unsupported trade action: {action}")

        return None

    # ==========================================
    # 5. SEND REQUEST TO TICKWIRE
    # ==========================================

    result = _REQUEST(
        "POST", "trade", json=payload, headers={"Idempotency-Key": client_key}
    )

    # ==========================================
    # 6. PROCESS API RESPONSE
    # ==========================================

    if not isinstance(result, dict):
        return None

    try:

        retcode = int(result.get("numericCode", result.get("retcode", 0)))

        message = result.get("message", result.get("stringCode", ""))

        LAST_ERROR = (retcode, message)

        return SimpleNamespace(
            retcode=retcode,
            comment=message,
            order=result.get("orderId"),
            deal=result.get("dealId"),
            position=result.get("positionId"),
            volume=result.get("volume", 0.0),
            price=result.get("price", 0.0),
            outcome=result.get("outcome", "unknown"),
            request_id=result.get("requestId"),
            replayed=result.get("replayed", False),
        )

    except (TypeError, ValueError):

        LAST_ERROR = (-1, "Invalid trade response")
        return None


# ============================================================
# SHUTDOWN
# ============================================================


def shutdown():

    global SESSION, LAST_ERROR

    if SESSION is not None:
        SESSION.close()
        SESSION = None

    LAST_ERROR = (0, "Success")

    return True
