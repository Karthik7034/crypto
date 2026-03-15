"""
NexusAI v5.0 — Volume & Order Flow Engine
LAYER 8: CRITICAL (Score: +2 / +1 / 0 / -1 / -2)
Covers: Volume Profile, CVD, OBV, VWAP, Delta, Absorption, Climactic Volume
Data Source: Binance klines + ticker (no API key needed)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_vol_cache = {}
VOL_CACHE_TTL = 120

def _fetch_klines(symbol, interval, limit=200):
    ck = f'vof_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _vol_cache.get(ck)
    if c and (now - c['ts']) < VOL_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5]),
                 'quote_vol': float(k[7]), 'taker_buy_vol': float(k[9]),
                 'taker_buy_quote': float(k[10])} for k in r.json()]
        _vol_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [volume] fetch err {symbol} {interval}: {e}')
        return []

def _fetch_24h_ticker(symbol):
    ck = f'vof_ticker_{symbol}'
    now = time.time()
    c = _vol_cache.get(ck)
    if c and (now - c['ts']) < VOL_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/ticker/24hr',
                         params={'symbol': symbol}, timeout=10)
        r.raise_for_status()
        data = r.json()
        _vol_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return {}


# ═══════════════════════════════════════════
#  1. CUMULATIVE VOLUME DELTA (CVD)
# ═══════════════════════════════════════════

def _compute_cvd(klines):
    """CVD = cumulative(taker_buy_vol - taker_sell_vol). Rising CVD = buyers dominating."""
    if not klines:
        return {'trend': 'neutral', 'current': 0, 'change_pct': 0}
    cvd = []
    running = 0.0
    for k in klines:
        buy_vol = k.get('taker_buy_vol', k['volume'] * 0.5)
        sell_vol = k['volume'] - buy_vol
        delta = buy_vol - sell_vol
        running += delta
        cvd.append(running)
    if len(cvd) < 20:
        return {'trend': 'neutral', 'current': running, 'change_pct': 0}
    cvd_arr = np.array(cvd)
    recent = cvd_arr[-10:]
    older = cvd_arr[-20:-10]
    recent_avg = float(np.mean(recent))
    older_avg = float(np.mean(older))
    if abs(older_avg) > 0:
        change_pct = (recent_avg - older_avg) / abs(older_avg) * 100
    else:
        change_pct = 0
    trend = 'rising' if change_pct > 10 else 'falling' if change_pct < -10 else 'flat'
    # CVD divergence: price up but CVD falling = bearish div
    price_up = klines[-1]['close'] > klines[-20]['close']
    cvd_up = recent_avg > older_avg
    divergence = None
    if price_up and not cvd_up:
        divergence = 'bearish'  # Price up, CVD down
    elif not price_up and cvd_up:
        divergence = 'bullish'  # Price down, CVD up
    return {'trend': trend, 'current': round(running, 2), 'change_pct': round(change_pct, 1),
            'divergence': divergence}


# ═══════════════════════════════════════════
#  2. OBV (On Balance Volume)
# ═══════════════════════════════════════════

def _compute_obv(klines):
    """OBV trend analysis - rising OBV confirms uptrend."""
    if not klines or len(klines) < 20:
        return {'trend': 'neutral', 'divergence': None}
    obv = [0.0]
    for i in range(1, len(klines)):
        if klines[i]['close'] > klines[i-1]['close']:
            obv.append(obv[-1] + klines[i]['volume'])
        elif klines[i]['close'] < klines[i-1]['close']:
            obv.append(obv[-1] - klines[i]['volume'])
        else:
            obv.append(obv[-1])
    obv_arr = np.array(obv)
    # OBV trend using slope of last 20 candles
    x = np.arange(20)
    y = obv_arr[-20:]
    slope = np.polyfit(x, y, 1)[0]
    normalized_slope = slope / (abs(np.mean(y)) + 1e-10) * 100
    trend = 'rising' if normalized_slope > 1 else 'falling' if normalized_slope < -1 else 'flat'
    # OBV divergence
    price_slope = np.polyfit(x, [k['close'] for k in klines[-20:]], 1)[0]
    divergence = None
    if price_slope > 0 and slope < 0:
        divergence = 'bearish'
    elif price_slope < 0 and slope > 0:
        divergence = 'bullish'
    return {'trend': trend, 'slope': round(normalized_slope, 2), 'divergence': divergence}


# ═══════════════════════════════════════════
#  3. VWAP Analysis
# ═══════════════════════════════════════════

def _compute_vwap(klines):
    """VWAP and price position relative to it."""
    if not klines or len(klines) < 10:
        return {'vwap': 0, 'position': 'neutral', 'distance_pct': 0}
    cum_tp_vol = 0.0
    cum_vol = 0.0
    for k in klines:
        tp = (k['high'] + k['low'] + k['close']) / 3
        cum_tp_vol += tp * k['volume']
        cum_vol += k['volume']
    vwap = cum_tp_vol / (cum_vol + 1e-10)
    current = klines[-1]['close']
    dist_pct = (current - vwap) / vwap * 100
    if dist_pct > 2:
        position = 'above'  # Bullish - price above VWAP
    elif dist_pct < -2:
        position = 'below'  # Bearish - price below VWAP
    else:
        position = 'at_vwap'
    return {'vwap': round(vwap, 8), 'position': position,
            'distance_pct': round(dist_pct, 2), 'price': round(current, 8)}


# ═══════════════════════════════════════════
#  4. VOLUME PROFILE (simplified POC/VAH/VAL)
# ═══════════════════════════════════════════

def _compute_volume_profile(klines, num_levels=20):
    """Simplified volume profile: POC, VAH, VAL."""
    if not klines or len(klines) < 20:
        return {'poc': 0, 'vah': 0, 'val': 0}
    all_highs = [k['high'] for k in klines]
    all_lows = [k['low'] for k in klines]
    price_max = max(all_highs)
    price_min = min(all_lows)
    step = (price_max - price_min) / num_levels
    if step == 0:
        return {'poc': price_min, 'vah': price_max, 'val': price_min}
    # Build volume at each price level
    levels = {}
    for k in klines:
        mid = (k['high'] + k['low']) / 2
        level_idx = int((mid - price_min) / step)
        level_idx = min(level_idx, num_levels - 1)
        level_price = price_min + (level_idx + 0.5) * step
        levels[level_price] = levels.get(level_price, 0) + k['volume']
    if not levels:
        return {'poc': 0, 'vah': 0, 'val': 0}
    # POC = price with highest volume
    poc = max(levels, key=levels.get)
    total_vol = sum(levels.values())
    # Value Area = 70% of volume around POC
    sorted_levels = sorted(levels.items(), key=lambda x: x[1], reverse=True)
    va_vol = 0
    va_prices = []
    for price, vol in sorted_levels:
        va_vol += vol
        va_prices.append(price)
        if va_vol >= total_vol * 0.70:
            break
    vah = max(va_prices) if va_prices else price_max
    val = min(va_prices) if va_prices else price_min
    current = klines[-1]['close']
    if current > vah:
        zone = 'above_value'
    elif current < val:
        zone = 'below_value'
    else:
        zone = 'inside_value'
    return {'poc': round(poc, 8), 'vah': round(vah, 8), 'val': round(val, 8),
            'zone': zone, 'price': round(current, 8)}


# ═══════════════════════════════════════════
#  5. CLIMACTIC VOLUME
# ═══════════════════════════════════════════

def _detect_climactic_volume(klines, lookback=50):
    """Detect climactic (exhaustion) volume spikes."""
    if not klines or len(klines) < lookback:
        return {'detected': False}
    vols = [k['volume'] for k in klines[-lookback:]]
    avg_vol = np.mean(vols[:-5])
    std_vol = np.std(vols[:-5])
    recent_vols = vols[-5:]
    climactic = []
    for i, v in enumerate(recent_vols):
        if v > avg_vol + 2.5 * std_vol:
            idx = len(klines) - 5 + i
            k = klines[idx]
            is_up = k['close'] > k['open']
            climactic.append({
                'type': 'buying_climax' if is_up else 'selling_climax',
                'volume_ratio': round(v / avg_vol, 1),
                'candle_index': idx,
            })
    return {'detected': len(climactic) > 0, 'events': climactic,
            'avg_volume': round(float(avg_vol), 2)}


# ═══════════════════════════════════════════
#  6. BUY/SELL PRESSURE RATIO
# ═══════════════════════════════════════════

def _buy_sell_pressure(klines, lookback=20):
    """Analyze taker buy vs sell volume ratio."""
    if not klines or len(klines) < lookback:
        return {'ratio': 1.0, 'bias': 'neutral'}
    recent = klines[-lookback:]
    total_buy = sum(k.get('taker_buy_vol', k['volume'] * 0.5) for k in recent)
    total_vol = sum(k['volume'] for k in recent)
    total_sell = total_vol - total_buy
    ratio = total_buy / (total_sell + 1e-10)
    if ratio > 1.3:
        bias = 'strong_buying'
    elif ratio > 1.1:
        bias = 'buying'
    elif ratio < 0.7:
        bias = 'strong_selling'
    elif ratio < 0.9:
        bias = 'selling'
    else:
        bias = 'neutral'
    return {'ratio': round(ratio, 3), 'bias': bias,
            'buy_pct': round(total_buy / (total_vol + 1e-10) * 100, 1)}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class VolumeOrderFlowAnalyzer:
    """Volume & Order Flow — Layer 8 (CRITICAL, +/-2)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_1h=None, klines_4h=None):
        if klines_1h is None:
            klines_1h = _fetch_klines(self.symbol, '1h', 200)
        if klines_4h is None:
            klines_4h = _fetch_klines(self.symbol, '4h', 100)
        ticker = _fetch_24h_ticker(self.symbol)

        klines = klines_1h if klines_1h and len(klines_1h) > 50 else klines_4h
        if not klines or len(klines) < 20:
            return self._empty('Insufficient data')

        cvd = _compute_cvd(klines)
        obv = _compute_obv(klines)
        vwap = _compute_vwap(klines)
        vol_profile = _compute_volume_profile(klines)
        climactic = _detect_climactic_volume(klines)
        pressure = _buy_sell_pressure(klines)

        # 24h volume from ticker
        vol_24h = float(ticker.get('quoteVolume', 0)) if ticker else 0

        score, reasoning = self._compute_score(cvd, obv, vwap, vol_profile,
                                                climactic, pressure, vol_24h)
        return {
            'layer': 8, 'name': 'Volume & Order Flow', 'weight': 'CRITICAL',
            'score': score, 'reasoning': reasoning,
            'cvd': cvd, 'obv': obv, 'vwap': vwap,
            'volume_profile': vol_profile, 'climactic': climactic,
            'buy_sell_pressure': pressure,
            'volume_24h_usd': round(vol_24h, 0),
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, cvd, obv, vwap, vp, climactic, pressure, vol_24h):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # CVD trend (2 pts)
        if cvd['trend'] == 'rising':
            bull_pts += 2; reasons.append(f'CVD rising ({cvd["change_pct"]:+.1f}%)')
        elif cvd['trend'] == 'falling':
            bear_pts += 2; reasons.append(f'CVD falling ({cvd["change_pct"]:+.1f}%)')
        # CVD divergence (1 pt)
        if cvd.get('divergence') == 'bullish':
            bull_pts += 1; reasons.append('CVD bullish divergence')
        elif cvd.get('divergence') == 'bearish':
            bear_pts += 1; reasons.append('CVD bearish divergence')

        # OBV (1 pt)
        if obv['trend'] == 'rising':
            bull_pts += 1; reasons.append('OBV rising')
        elif obv['trend'] == 'falling':
            bear_pts += 1; reasons.append('OBV falling')
        if obv.get('divergence') == 'bullish':
            bull_pts += 1; reasons.append('OBV bullish divergence')
        elif obv.get('divergence') == 'bearish':
            bear_pts += 1; reasons.append('OBV bearish divergence')

        # VWAP (1 pt)
        if vwap['position'] == 'above':
            bull_pts += 1; reasons.append(f'Price above VWAP (+{vwap["distance_pct"]:.1f}%)')
        elif vwap['position'] == 'below':
            bear_pts += 1; reasons.append(f'Price below VWAP ({vwap["distance_pct"]:.1f}%)')

        # Volume Profile zone (1 pt)
        zone = vp.get('zone', 'inside_value')
        if zone == 'above_value':
            bull_pts += 1; reasons.append('Price above Value Area High')
        elif zone == 'below_value':
            bear_pts += 1; reasons.append('Price below Value Area Low')

        # Buy/Sell pressure (1 pt)
        if pressure['bias'] in ('strong_buying', 'buying'):
            bull_pts += 1; reasons.append(f'Buy pressure {pressure["buy_pct"]:.0f}%')
        elif pressure['bias'] in ('strong_selling', 'selling'):
            bear_pts += 1; reasons.append(f'Sell pressure {100-pressure["buy_pct"]:.0f}%')

        # Climactic volume (1 pt — reversal signal)
        if climactic['detected']:
            for ev in climactic.get('events', []):
                if ev['type'] == 'selling_climax':
                    bull_pts += 1; reasons.append(f'Selling climax ({ev["volume_ratio"]:.1f}x avg)')
                elif ev['type'] == 'buying_climax':
                    bear_pts += 1; reasons.append(f'Buying climax ({ev["volume_ratio"]:.1f}x avg)')

        # Map to ±2
        net = bull_pts - bear_pts
        if net >= 5:
            score = 2
        elif net >= 2:
            score = 1
        elif net <= -5:
            score = -2
        elif net <= -2:
            score = -1
        else:
            score = 0

        # Low volume warning
        if vol_24h < 10_000_000:
            reasons.append(f'LOW VOL: ${vol_24h/1e6:.1f}M 24h')

        reasoning = '; '.join(reasons[:5]) if reasons else 'Volume neutral'
        return score, reasoning

    def _empty(self, reason):
        return {'layer': 8, 'name': 'Volume & Order Flow', 'weight': 'CRITICAL',
                'score': 0, 'reasoning': reason, 'cvd': {}, 'obv': {}, 'vwap': {},
                'timestamp': datetime.now(timezone.utc).isoformat()}


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Volume & Order Flow Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = VolumeOrderFlowAnalyzer(sym).analyze()
        s = r['score']
        label = {2:'STRONG BULL', 1:'BULLISH', 0:'NEUTRAL', -1:'BEARISH', -2:'STRONG BEAR'}[s]
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        print(f'  CVD: {r["cvd"].get("trend","?")} | OBV: {r["obv"].get("trend","?")}')
        print(f'  VWAP: {r["vwap"].get("position","?")} | Pressure: {r["buy_sell_pressure"].get("bias","?")}')
        print(f'  24h Vol: ${r.get("volume_24h_usd",0)/1e6:.0f}M')
