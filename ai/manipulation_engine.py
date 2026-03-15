"""
NexusAI v5.0 — Manipulation Detection Engine
LAYER 16: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Stop Hunt Detection, Spoofing Signals, Wash Trading Indicators,
        Wick Manipulation, Fake Breakouts, Liquidity Sweeps
Data Source: Binance klines + order book depth
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_manip_cache = {}
MANIP_CACHE_TTL = 60


def _fetch_klines(symbol, interval, limit=100):
    ck = f'manip_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _manip_cache.get(ck)
    if c and (now - c['ts']) < MANIP_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _manip_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


def _fetch_orderbook(symbol, limit=20):
    ck = f'manip_ob_{symbol}'
    now = time.time()
    c = _manip_cache.get(ck)
    if c and (now - c['ts']) < MANIP_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/depth',
                         params={'symbol': symbol, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = r.json()
        _manip_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


# ═══════════════════════════════════════════
#  1. STOP HUNT DETECTION
# ═══════════════════════════════════════════

def _detect_stop_hunts(klines):
    """Detect stop hunt patterns: wicks that pierce S&R then quickly reverse."""
    if not klines or len(klines) < 20:
        return {'detected': [], 'count': 0}

    events = []
    for i in range(-10, 0):
        k = klines[i]
        body = abs(k['close'] - k['open'])
        total_range = k['high'] - k['low']
        if total_range == 0:
            continue

        upper_wick = k['high'] - max(k['open'], k['close'])
        lower_wick = min(k['open'], k['close']) - k['low']
        body_pct = body / total_range

        # Stop hunt down: long lower wick + close near high (reversal)
        if lower_wick > body * 2 and k['close'] > k['open'] and body_pct < 0.35:
            events.append({
                'type': 'stop_hunt_down',
                'direction': 'bullish',  # Hunted shorts, reversed up
                'wick_ratio': round(lower_wick / total_range * 100, 0),
                'candles_ago': abs(i),
            })

        # Stop hunt up: long upper wick + close near low (reversal)
        if upper_wick > body * 2 and k['close'] < k['open'] and body_pct < 0.35:
            events.append({
                'type': 'stop_hunt_up',
                'direction': 'bearish',  # Hunted longs, reversed down
                'wick_ratio': round(upper_wick / total_range * 100, 0),
                'candles_ago': abs(i),
            })

    return {'detected': events[-5:], 'count': len(events)}


# ═══════════════════════════════════════════
#  2. WICK MANIPULATION (Abnormal Wicks)
# ═══════════════════════════════════════════

def _detect_wick_manipulation(klines):
    """Detect abnormally long wicks indicating manipulation."""
    if not klines or len(klines) < 20:
        return {'manipulation_count': 0, 'events': []}

    # Calculate average wick ratios
    wick_ratios = []
    for k in klines[:-5]:
        total = k['high'] - k['low']
        if total == 0:
            continue
        upper = k['high'] - max(k['open'], k['close'])
        lower = min(k['open'], k['close']) - k['low']
        max_wick = max(upper, lower)
        wick_ratios.append(max_wick / total)

    if not wick_ratios:
        return {'manipulation_count': 0, 'events': []}

    avg_wick = float(np.mean(wick_ratios))
    std_wick = float(np.std(wick_ratios))

    events = []
    for i in range(-5, 0):
        k = klines[i]
        total = k['high'] - k['low']
        if total == 0:
            continue
        upper = k['high'] - max(k['open'], k['close'])
        lower = min(k['open'], k['close']) - k['low']
        max_wick = max(upper, lower)
        ratio = max_wick / total

        if ratio > avg_wick + 2 * std_wick and ratio > 0.6:
            direction = 'upper' if upper > lower else 'lower'
            events.append({
                'type': 'abnormal_wick',
                'direction': direction,
                'wick_pct': round(ratio * 100, 0),
                'candles_ago': abs(i),
            })

    return {'manipulation_count': len(events), 'events': events}


# ═══════════════════════════════════════════
#  3. FAKE BREAKOUT DETECTION
# ═══════════════════════════════════════════

def _detect_fake_breakouts(klines, lookback=5):
    """Detect false breakouts above/below recent ranges."""
    if not klines or len(klines) < 30:
        return {'detected': [], 'count': 0}

    n = len(klines)
    events = []

    # Find range (last 20 candles, excluding last 5)
    range_klines = klines[-25:-5]
    if len(range_klines) < 10:
        return {'detected': [], 'count': 0}

    range_high = max(k['high'] for k in range_klines)
    range_low = min(k['low'] for k in range_klines)

    # Check last 5 candles for fake breakouts
    for i in range(-5, 0):
        k = klines[i]
        # Fake breakout up: pierced range high but closed below
        if k['high'] > range_high and k['close'] < range_high:
            events.append({
                'type': 'fake_breakout_up',
                'direction': 'bearish',
                'pierce_pct': round((k['high'] - range_high) / range_high * 100, 3),
                'candles_ago': abs(i),
            })
        # Fake breakout down: pierced range low but closed above
        if k['low'] < range_low and k['close'] > range_low:
            events.append({
                'type': 'fake_breakout_down',
                'direction': 'bullish',
                'pierce_pct': round((range_low - k['low']) / range_low * 100, 3),
                'candles_ago': abs(i),
            })

    return {'detected': events, 'count': len(events)}


# ═══════════════════════════════════════════
#  4. ORDER BOOK IMBALANCE (Spoofing Indicator)
# ═══════════════════════════════════════════

def _analyze_orderbook_imbalance(symbol):
    """Detect significant bid/ask imbalance (potential spoofing)."""
    ob = _fetch_orderbook(symbol)
    if not ob:
        return {'imbalance': 'unknown', 'ratio': 1.0}

    bids = ob.get('bids', [])
    asks = ob.get('asks', [])

    bid_vol = sum(float(b[1]) for b in bids[:10])
    ask_vol = sum(float(a[1]) for a in asks[:10])

    if ask_vol == 0:
        return {'imbalance': 'unknown', 'ratio': 1.0}

    ratio = bid_vol / ask_vol

    if ratio > 3.0:
        imbalance = 'heavy_bid_wall'
    elif ratio > 1.8:
        imbalance = 'bid_heavy'
    elif ratio < 0.33:
        imbalance = 'heavy_ask_wall'
    elif ratio < 0.55:
        imbalance = 'ask_heavy'
    else:
        imbalance = 'balanced'

    return {
        'imbalance': imbalance, 'ratio': round(ratio, 2),
        'bid_vol': round(bid_vol, 4), 'ask_vol': round(ask_vol, 4),
    }


# ═══════════════════════════════════════════
#  5. VOLUME ANOMALY DETECTION
# ═══════════════════════════════════════════

def _detect_volume_anomalies(klines):
    """Detect suspicious volume spikes (potential wash trading)."""
    if not klines or len(klines) < 20:
        return {'anomalies': 0, 'events': []}

    volumes = [k['volume'] for k in klines]
    avg_vol = float(np.mean(volumes[:-5]))
    std_vol = float(np.std(volumes[:-5]))

    events = []
    for i in range(-5, 0):
        k = klines[i]
        if std_vol > 0 and k['volume'] > avg_vol + 3 * std_vol:
            body = abs(k['close'] - k['open'])
            rng = k['high'] - k['low']
            # High volume but tiny body = suspicious
            if rng > 0 and body / rng < 0.2:
                events.append({
                    'type': 'wash_suspect',
                    'vol_ratio': round(k['volume'] / avg_vol, 1),
                    'body_pct': round(body / rng * 100, 0),
                    'candles_ago': abs(i),
                })
            else:
                events.append({
                    'type': 'volume_spike',
                    'vol_ratio': round(k['volume'] / avg_vol, 1),
                    'candles_ago': abs(i),
                })

    return {'anomalies': len(events), 'events': events}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class ManipulationDetector:
    """Manipulation Detection — Layer 16 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        klines_5m = _fetch_klines(self.symbol, '5m', 100)
        klines_15m = _fetch_klines(self.symbol, '15m', 100)
        klines_1h = _fetch_klines(self.symbol, '1h', 50)

        stop_hunts_5m = _detect_stop_hunts(klines_5m)
        stop_hunts_15m = _detect_stop_hunts(klines_15m)
        wicks = _detect_wick_manipulation(klines_15m)
        fake_bo = _detect_fake_breakouts(klines_1h)
        ob_imbalance = _analyze_orderbook_imbalance(self.symbol)
        vol_anomalies = _detect_volume_anomalies(klines_15m)

        score, reasoning = self._compute_score(
            stop_hunts_5m, stop_hunts_15m, wicks, fake_bo, ob_imbalance, vol_anomalies)

        return {
            'layer': 16, 'name': 'Manipulation Detection', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'stop_hunts': {'5m': stop_hunts_5m, '15m': stop_hunts_15m},
            'wick_manipulation': wicks,
            'fake_breakouts': fake_bo,
            'orderbook_imbalance': ob_imbalance,
            'volume_anomalies': vol_anomalies,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, sh_5m, sh_15m, wicks, fake_bo, ob, vol_anom):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Stop hunts (reversed = signal in reversal direction)
        for ev in (sh_5m.get('detected', []) + sh_15m.get('detected', []))[-3:]:
            if ev['direction'] == 'bullish':
                bull_pts += 1
                reasons.append(f'Stop hunt down (wick {ev["wick_ratio"]:.0f}%, {ev["candles_ago"]} candles ago)')
            elif ev['direction'] == 'bearish':
                bear_pts += 1
                reasons.append(f'Stop hunt up (wick {ev["wick_ratio"]:.0f}%, {ev["candles_ago"]} candles ago)')

        # Fake breakouts (reversed = signal)
        for ev in fake_bo.get('detected', [])[:2]:
            if ev['direction'] == 'bullish':
                bull_pts += 1
                reasons.append(f'Fake breakdown reversed (bullish trap)')
            elif ev['direction'] == 'bearish':
                bear_pts += 1
                reasons.append(f'Fake breakout reversed (bearish trap)')

        # Order book imbalance
        imb = ob.get('imbalance', 'balanced')
        if imb in ('heavy_bid_wall', 'bid_heavy'):
            # Could be spoofing support (might be pulled) — slight caution
            reasons.append(f'Bid wall detected (ratio {ob.get("ratio",1):.1f}x)')
        elif imb in ('heavy_ask_wall', 'ask_heavy'):
            reasons.append(f'Ask wall detected (ratio {ob.get("ratio",1):.1f}x)')

        # Wick manipulation
        if wicks.get('manipulation_count', 0) > 0:
            reasons.append(f'{wicks["manipulation_count"]} abnormal wicks detected')

        # Volume anomalies
        wash = [e for e in vol_anom.get('events', []) if e['type'] == 'wash_suspect']
        if wash:
            reasons.append(f'{len(wash)} wash trading suspect(s)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'No manipulation signals'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Manipulation Detection Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = ManipulationDetector(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        sh = r.get('stop_hunts', {})
        sh5 = sh.get('5m', {}).get('count', 0)
        sh15 = sh.get('15m', {}).get('count', 0)
        print(f'  Stop hunts: 5m={sh5}, 15m={sh15}')
        ob = r.get('orderbook_imbalance', {})
        print(f'  OB imbalance: {ob.get("imbalance","?")} (ratio {ob.get("ratio",1):.1f}x)')
        print(f'  Fake breakouts: {r.get("fake_breakouts",{}).get("count",0)}')
