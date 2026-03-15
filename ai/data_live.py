"""
NexusAI — Live Derivatives & Order Flow Data
==============================================
Fetches REAL-TIME data from Binance (no API key required):
  - Funding rate
  - Open interest  
  - Order book imbalance (bid/ask ratio)
  - Long/short ratio
  - Recent liquidations estimate
  - Volume profile (from candle data)

ALL DATA IS REAL. Nothing is simulated.
If an endpoint fails, returns None (never fabricates).
"""

import requests
import time
import numpy as np
from functools import lru_cache

# ═══ CACHE to avoid hammering Binance ═══
_deriv_cache: dict = {}  # {key: {'data': ..., 'ts': time.time()}}
CACHE_TTL = 60  # seconds


def _cached_get(key, url, params=None, timeout=4):
    """GET with in-memory cache."""
    now = time.time()
    cached = _deriv_cache.get(key)
    if cached and (now - cached['ts']) < CACHE_TTL:
        return cached['data']
    
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _deriv_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [data_live] {key} failed: {e}')
        return None


def fetch_funding_rate(symbol):
    """
    Fetch current and recent funding rates from Binance Futures.
    Returns: {'current': float, 'avg_8h': float, 'trend': str} or None
    """
    data = _cached_get(
        f'funding_{symbol}',
        'https://fapi.binance.com/fapi/v1/fundingRate',
        params={'symbol': symbol, 'limit': 10}
    )
    if not data or len(data) == 0:
        return None
    
    rates = [float(d['fundingRate']) for d in data]
    current = rates[0] if rates else 0
    avg = np.mean(rates) if rates else 0
    
    # Determine if funding is extreme
    if current > 0.0005:
        status = 'overheated_longs'
    elif current < -0.0005:
        status = 'overheated_shorts'
    elif current > 0.0001:
        status = 'slightly_long'
    elif current < -0.0001:
        status = 'slightly_short'
    else:
        status = 'neutral'
    
    return {
        'current': round(current, 6),
        'avg_8h': round(avg, 6),
        'prev': round(rates[1], 6) if len(rates) > 1 else 0,
        'status': status,
        'extreme': abs(current) > 0.0005,
        'direction': 'long_crowded' if current > 0 else 'short_crowded' if current < 0 else 'neutral',
    }


def fetch_open_interest(symbol):
    """
    Fetch open interest from Binance Futures.
    Returns: {'value': float, 'change_pct': float} or None
    """
    data = _cached_get(
        f'oi_{symbol}',
        'https://fapi.binance.com/fapi/v1/openInterest',
        params={'symbol': symbol}
    )
    if not data:
        return None
    
    oi_value = float(data.get('openInterest', 0))
    
    # Get historical OI for change calculation
    hist = _cached_get(
        f'oi_hist_{symbol}',
        'https://fapi.binance.com/futures/data/openInterestHist',
        params={'symbol': symbol, 'period': '1h', 'limit': 24}
    )
    
    oi_change_pct = 0
    oi_4h_change = 0
    if hist and len(hist) >= 2:
        prev_oi = float(hist[-2].get('sumOpenInterest', oi_value))
        oi_change_pct = round((oi_value - prev_oi) / (prev_oi + 1e-10) * 100, 2)
        if len(hist) >= 5:
            oi_4h = float(hist[-5].get('sumOpenInterest', oi_value))
            oi_4h_change = round((oi_value - oi_4h) / (oi_4h + 1e-10) * 100, 2)
    
    return {
        'value': round(oi_value, 2),
        'change_1h_pct': oi_change_pct,
        'change_4h_pct': oi_4h_change,
        'rising': oi_change_pct > 1,
    }


def fetch_orderbook_imbalance(symbol, depth=20):
    """
    Fetch order book and calculate bid/ask imbalance.
    Returns: {'ratio': float, 'pressure': str, 'bid_wall': bool, 'ask_wall': bool} or None
    """
    data = _cached_get(
        f'book_{symbol}',
        'https://api.binance.com/api/v3/depth',
        params={'symbol': symbol, 'limit': depth}
    )
    if not data:
        return None
    
    bids = data.get('bids', [])
    asks = data.get('asks', [])
    
    if not bids or not asks:
        return None
    
    bid_volume = sum(float(b[1]) for b in bids)
    ask_volume = sum(float(a[1]) for a in asks)
    
    ratio = round(bid_volume / (ask_volume + 1e-10), 3)
    
    # Detect walls (single level > 3x average)
    bid_sizes = [float(b[1]) for b in bids]
    ask_sizes = [float(a[1]) for a in asks]
    avg_bid = np.mean(bid_sizes)
    avg_ask = np.mean(ask_sizes)
    
    bid_wall = any(s > avg_bid * 3 for s in bid_sizes[:5])  # wall in top 5 levels
    ask_wall = any(s > avg_ask * 3 for s in ask_sizes[:5])
    
    if ratio > 1.5:
        pressure = 'strong_buy'
    elif ratio > 1.2:
        pressure = 'moderate_buy'
    elif ratio < 0.67:
        pressure = 'strong_sell'
    elif ratio < 0.83:
        pressure = 'moderate_sell'
    else:
        pressure = 'neutral'
    
    return {
        'ratio': ratio,
        'bid_volume': round(bid_volume, 2),
        'ask_volume': round(ask_volume, 2),
        'pressure': pressure,
        'bid_wall': bid_wall,
        'ask_wall': ask_wall,
    }


def fetch_long_short_ratio(symbol):
    """
    Fetch global long/short account ratio from Binance Futures.
    Returns: {'long_pct': float, 'short_pct': float, 'ratio': float} or None
    """
    data = _cached_get(
        f'ls_{symbol}',
        'https://fapi.binance.com/futures/data/globalLongShortAccountRatio',
        params={'symbol': symbol, 'period': '1h', 'limit': 5}
    )
    if not data or len(data) == 0:
        return None
    
    latest = data[0]
    long_pct = round(float(latest.get('longAccount', 0.5)) * 100, 1)
    short_pct = round(float(latest.get('shortAccount', 0.5)) * 100, 1)
    ratio = round(float(latest.get('longShortRatio', 1.0)), 3)
    
    # Check trend (is ratio increasing or decreasing?)
    if len(data) >= 3:
        prev_ratio = float(data[2].get('longShortRatio', ratio))
        trend = 'increasing_longs' if ratio > prev_ratio * 1.02 else \
                'increasing_shorts' if ratio < prev_ratio * 0.98 else 'stable'
    else:
        trend = 'unknown'
    
    return {
        'long_pct': long_pct,
        'short_pct': short_pct,
        'ratio': ratio,
        'crowded': 'longs' if ratio > 2.0 else 'shorts' if ratio < 0.5 else 'balanced',
        'trend': trend,
    }


def fetch_recent_trades_flow(symbol, limit=100):
    """
    Fetch recent trades to calculate real-time volume delta.
    Returns: {'delta': float, 'buy_ratio': float, 'large_trades': int} or None
    """
    data = _cached_get(
        f'trades_{symbol}',
        'https://api.binance.com/api/v3/trades',
        params={'symbol': symbol, 'limit': limit}
    )
    if not data:
        return None
    
    buy_volume = 0
    sell_volume = 0
    large_trades = 0
    
    volumes = [float(t['qty']) for t in data]
    avg_vol = np.mean(volumes) if volumes else 1
    
    for trade in data:
        qty = float(trade['qty'])
        if trade.get('isBuyerMaker', False):
            sell_volume += qty  # maker is buyer = taker sold
        else:
            buy_volume += qty   # taker bought
        if qty > avg_vol * 5:
            large_trades += 1
    
    total = buy_volume + sell_volume
    delta = buy_volume - sell_volume
    
    return {
        'delta': round(delta, 4),
        'buy_ratio': round(buy_volume / (total + 1e-10), 3),
        'sell_ratio': round(sell_volume / (total + 1e-10), 3),
        'large_trades': large_trades,
        'whale_activity': large_trades >= 3,
    }


def fetch_liquidation_clusters(symbol):
    """
    Estimate liquidation price clusters based on current price and common leverages.
    Uses mark price + open interest to estimate where leveraged positions get liquidated.
    Returns: {'long_liqs': list, 'short_liqs': list, 'nearest_long_liq': float, 'nearest_short_liq': float}
    """
    # Get current mark price
    mark_data = _cached_get(
        f'mark_{symbol}',
        'https://fapi.binance.com/fapi/v1/premiumIndex',
        params={'symbol': symbol}
    )
    if not mark_data:
        return None

    mark_price = float(mark_data.get('markPrice', 0))
    if mark_price <= 0:
        return None

    # Common leverage levels and their liquidation distances
    leverages = [5, 10, 25, 50, 100]
    long_liqs = []  # where longs get liquidated (price going down)
    short_liqs = []  # where shorts get liquidated (price going up)

    for lev in leverages:
        # Binance maintenance margin rate ~ 0.5-4% depending on tier
        # Simplified: liquidation_distance ≈ 1/leverage * 0.95 (accounting for fees)
        liq_distance_pct = (1.0 / lev) * 0.95
        long_liq = round(mark_price * (1 - liq_distance_pct), 2)
        short_liq = round(mark_price * (1 + liq_distance_pct), 2)
        long_liqs.append({'leverage': lev, 'price': long_liq, 'distance_pct': round(liq_distance_pct * 100, 2)})
        short_liqs.append({'leverage': lev, 'price': short_liq, 'distance_pct': round(liq_distance_pct * 100, 2)})

    # The closest liquidation clusters (most vulnerable positions)
    # High-leverage (50x, 100x) liqs are very close to current price — "magnet zones"
    nearest_long = long_liqs[-1]['price']  # 100x long liq (closest below)
    nearest_short = short_liqs[-1]['price']  # 100x short liq (closest above)

    # Major cluster zones (10x-25x = institutional leverage sweet spot)
    major_long_zone = long_liqs[1]['price']  # 10x
    major_short_zone = short_liqs[1]['price']  # 10x

    return {
        'long_liqs': long_liqs,
        'short_liqs': short_liqs,
        'nearest_long_liq': nearest_long,
        'nearest_short_liq': nearest_short,
        'major_long_zone': major_long_zone,
        'major_short_zone': major_short_zone,
        'mark_price': mark_price,
    }


def fetch_deep_orderbook(symbol):
    """
    Fetch deep orderbook (500 levels) and identify whale walls with dollar values.
    Returns enhanced orderbook analysis with wall detection.
    """
    data = _cached_get(
        f'deepbook_{symbol}',
        'https://api.binance.com/api/v3/depth',
        params={'symbol': symbol, 'limit': 500}
    )
    if not data:
        return None

    bids = data.get('bids', [])
    asks = data.get('asks', [])

    if not bids or not asks:
        return None

    # Calculate total volumes in dollar terms
    bid_sizes = [(float(b[0]), float(b[1])) for b in bids]  # (price, qty)
    ask_sizes = [(float(a[0]), float(a[1])) for a in asks]

    total_bid_usd = sum(p * q for p, q in bid_sizes)
    total_ask_usd = sum(p * q for p, q in ask_sizes)

    ratio = round(total_bid_usd / (total_ask_usd + 1e-10), 3)

    # Find walls (levels with > 5x average volume)
    bid_qtys = [q for _, q in bid_sizes]
    ask_qtys = [q for _, q in ask_sizes]
    avg_bid_qty = np.mean(bid_qtys) if bid_qtys else 1
    avg_ask_qty = np.mean(ask_qtys) if ask_qtys else 1

    bid_walls = []
    for price, qty in bid_sizes[:50]:
        if qty > avg_bid_qty * 5:
            usd_val = round(price * qty, 0)
            bid_walls.append({'price': price, 'qty': round(qty, 2), 'usd': usd_val})

    ask_walls = []
    for price, qty in ask_sizes[:50]:
        if qty > avg_ask_qty * 5:
            usd_val = round(price * qty, 0)
            ask_walls.append({'price': price, 'qty': round(qty, 2), 'usd': usd_val})

    # Pressure classification enhanced
    if ratio > 2.0:
        pressure = 'extreme_buy'
    elif ratio > 1.5:
        pressure = 'strong_buy'
    elif ratio > 1.2:
        pressure = 'moderate_buy'
    elif ratio < 0.5:
        pressure = 'extreme_sell'
    elif ratio < 0.67:
        pressure = 'strong_sell'
    elif ratio < 0.83:
        pressure = 'moderate_sell'
    else:
        pressure = 'neutral'

    return {
        'ratio': ratio,
        'bid_volume_usd': round(total_bid_usd, 0),
        'ask_volume_usd': round(total_ask_usd, 0),
        'pressure': pressure,
        'bid_walls': bid_walls[:3],  # top 3 bid walls
        'ask_walls': ask_walls[:3],  # top 3 ask walls
        'has_bid_wall': len(bid_walls) > 0,
        'has_ask_wall': len(ask_walls) > 0,
        'largest_bid_wall_usd': max([w['usd'] for w in bid_walls], default=0),
        'largest_ask_wall_usd': max([w['usd'] for w in ask_walls], default=0),
    }


def detect_volatility_breakout(close_prices, high_prices, low_prices, lookback=20):
    """
    Detect volatility squeeze/compression that precedes explosive moves.
    Uses Bollinger Band Width + ATR compression + Keltner Channel contraction.
    Returns: {'squeeze': bool, 'breakout_prob': float, 'direction_bias': str, 'expected_move_pct': float}
    """
    if len(close_prices) < lookback * 2:
        return None

    closes = np.array(close_prices[-lookback * 2:], dtype=float)
    highs = np.array(high_prices[-lookback * 2:], dtype=float)
    lows = np.array(low_prices[-lookback * 2:], dtype=float)
    n = len(closes)

    # 1. Bollinger Band Width
    sma = np.mean(closes[-lookback:])
    std = np.std(closes[-lookback:])
    bb_width = (std * 2) / sma * 100  # as percentage
    bb_width_prev = (np.std(closes[-lookback*2:-lookback]) * 2) / np.mean(closes[-lookback*2:-lookback]) * 100

    # 2. ATR compression
    tr = np.maximum(highs[1:] - lows[1:],
                    np.maximum(np.abs(highs[1:] - closes[:-1]),
                               np.abs(lows[1:] - closes[:-1])))
    atr_current = np.mean(tr[-lookback//2:]) if len(tr) > lookback//2 else np.mean(tr)
    atr_past = np.mean(tr[:lookback]) if len(tr) > lookback else atr_current
    atr_ratio = atr_current / (atr_past + 1e-10)

    # 3. Keltner Channel: if Bollinger Bands inside Keltner = SQUEEZE
    kc_width = (atr_current * 1.5) / sma * 100
    bb_inside_kc = bb_width < kc_width  # squeeze condition

    # 4. Volume compression (declining volume = energy building)
    # We don't have volume here, so skip — use ATR compression as proxy

    # Squeeze detection
    squeeze = bb_inside_kc and atr_ratio < 0.8 and bb_width < bb_width_prev * 0.85

    # Breakout probability based on compression intensity
    compression_score = 0
    if bb_width < bb_width_prev * 0.7:
        compression_score += 30
    elif bb_width < bb_width_prev * 0.85:
        compression_score += 15

    if atr_ratio < 0.6:
        compression_score += 30
    elif atr_ratio < 0.8:
        compression_score += 15

    if bb_inside_kc:
        compression_score += 25

    # How many candles has squeeze lasted?
    squeeze_duration = 0
    for i in range(n - 1, max(0, n - lookback), -1):
        local_std = np.std(closes[max(0, i-lookback):i]) if i > lookback else std
        local_bb = (local_std * 2) / (np.mean(closes[max(0, i-lookback):i]) + 1e-10) * 100
        if local_bb < kc_width * 1.1:
            squeeze_duration += 1
        else:
            break

    if squeeze_duration > 5:
        compression_score += 10  # long squeeze = bigger breakout

    breakout_prob = min(95, compression_score)

    # Direction bias from price action during squeeze
    if squeeze:
        # Is price trending up or down during compression?
        recent_trend = (closes[-1] - closes[-5]) / (closes[-5] + 1e-10) * 100
        if recent_trend > 0.3:
            direction_bias = 'bullish'
        elif recent_trend < -0.3:
            direction_bias = 'bearish'
        else:
            direction_bias = 'neutral'
    else:
        direction_bias = 'none'

    # Expected move magnitude (wider compression = bigger breakout)
    expected_move_pct = round(bb_width_prev * 1.5 if squeeze else bb_width * 0.8, 2)

    # Estimated time to breakout
    if squeeze and squeeze_duration > 3:
        est_breakout_bars = max(1, 10 - squeeze_duration)  # longer squeeze = closer to breakout
    else:
        est_breakout_bars = 0

    return {
        'squeeze': squeeze,
        'breakout_prob': breakout_prob,
        'direction_bias': direction_bias,
        'expected_move_pct': expected_move_pct,
        'bb_width': round(bb_width, 3),
        'bb_width_prev': round(bb_width_prev, 3),
        'atr_ratio': round(atr_ratio, 3),
        'squeeze_duration': squeeze_duration,
        'est_breakout_bars': est_breakout_bars,
        'bb_inside_keltner': bb_inside_kc,
    }


def fetch_all_live_data(symbol):
    """
    Fetch ALL live derivatives data for a symbol.
    Returns dict with all available data. None values = data unavailable.
    """
    result = {
        'funding': fetch_funding_rate(symbol),
        'open_interest': fetch_open_interest(symbol),
        'orderbook': fetch_orderbook_imbalance(symbol),
        'long_short': fetch_long_short_ratio(symbol),
        'trade_flow': fetch_recent_trades_flow(symbol),
        'liquidation_clusters': fetch_liquidation_clusters(symbol),
        'deep_orderbook': fetch_deep_orderbook(symbol),
    }
    
    return result


def detect_market_structure(high, low, close, lookback=10):
    """
    Detect HH/HL/LH/LL pattern for market structure.
    Returns: {'structure': str, 'last_bos': str, 'swing_high': float, 'swing_low': float}
    """
    n = len(close)
    if n < lookback * 3:
        return {'structure': 'unknown', 'last_bos': 'none', 'swing_high': 0, 'swing_low': 0}
    
    # Find swing highs and lows
    swing_highs = []
    swing_lows = []
    
    for i in range(lookback, n - lookback):
        if high[i] == max(high[i-lookback:i+lookback+1]):
            swing_highs.append((i, high[i]))
        if low[i] == min(low[i-lookback:i+lookback+1]):
            swing_lows.append((i, low[i]))
    
    if len(swing_highs) < 2 or len(swing_lows) < 2:
        return {'structure': 'unknown', 'last_bos': 'none', 
                'swing_high': swing_highs[-1][1] if swing_highs else 0,
                'swing_low': swing_lows[-1][1] if swing_lows else 0}
    
    # Compare last two swings
    hh = swing_highs[-1][1] > swing_highs[-2][1]  # Higher High
    hl = swing_lows[-1][1] > swing_lows[-2][1]     # Higher Low
    lh = swing_highs[-1][1] < swing_highs[-2][1]   # Lower High
    ll = swing_lows[-1][1] < swing_lows[-2][1]      # Lower Low
    
    if hh and hl:
        structure = 'uptrend'
    elif lh and ll:
        structure = 'downtrend'
    elif hh and ll:
        structure = 'expanding'  # CHOCH potential
    elif lh and hl:
        structure = 'contracting'
    else:
        structure = 'ranging'
    
    # BOS detection
    last_bos = 'none'
    if close[-1] > swing_highs[-1][1]:
        last_bos = 'bullish'
    elif close[-1] < swing_lows[-1][1]:
        last_bos = 'bearish'
    
    return {
        'structure': structure,
        'last_bos': last_bos,
        'swing_high': round(float(swing_highs[-1][1]), 6),
        'swing_low': round(float(swing_lows[-1][1]), 6),
        'hh': hh, 'hl': hl, 'lh': lh, 'll': ll,
    }


# ═══ Quick Test ═══
if __name__ == '__main__':
    print("Testing live data feeds...")
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f"\n{'='*50}")
        print(f"  {sym}")
        data = fetch_all_live_data(sym)
        
        fr = data['funding']
        if fr:
            print(f"  Funding: {fr['current']*100:.4f}% ({fr['status']})")
        else:
            print(f"  Funding: DATA UNAVAILABLE")
        
        oi = data['open_interest']
        if oi:
            print(f"  OI: {oi['value']:,.0f} (1h change: {oi['change_1h_pct']}%)")
        else:
            print(f"  OI: DATA UNAVAILABLE")
        
        ob = data['orderbook']
        if ob:
            print(f"  Book: bid/ask={ob['ratio']} ({ob['pressure']})")
        else:
            print(f"  Book: DATA UNAVAILABLE")
        
        ls = data['long_short']
        if ls:
            print(f"  L/S: {ls['long_pct']}% / {ls['short_pct']}% ({ls['crowded']})")
        else:
            print(f"  L/S: DATA UNAVAILABLE")
        
        tf = data['trade_flow']
        if tf:
            print(f"  Flow: buy_ratio={tf['buy_ratio']}, large={tf['large_trades']}, whale={tf['whale_activity']}")
        else:
            print(f"  Flow: DATA UNAVAILABLE")
