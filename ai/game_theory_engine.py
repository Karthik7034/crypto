"""
NexusAI v5.0 — Game Theory & Behavioral Engine
LAYER 17: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Crowd Behavior Analysis, Contrarian Signals, Herd Psychology,
        Funding Rate extremes, Long/Short positioning game theory
Data Source: Binance Futures API + price action
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_gt_cache = {}
GT_CACHE_TTL = 120


def _cached_fetch(key, url, params=None, timeout=10):
    now = time.time()
    c = _gt_cache.get(key)
    if c and (now - c['ts']) < GT_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _gt_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


def _fetch_klines(symbol, interval, limit=100):
    ck = f'gt_klines_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _gt_cache.get(ck)
    if c and (now - c['ts']) < GT_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _gt_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


# ═══════════════════════════════════════════
#  1. CROWD POSITIONING (Funding + LS Ratio)
# ═══════════════════════════════════════════

def _analyze_crowd_positioning(symbol):
    """Analyze where the crowd is positioned — contrarian signal."""
    # Funding rate
    funding = _cached_fetch(f'gt_funding_{symbol}',
        'https://fapi.binance.com/fapi/v1/fundingRate',
        {'symbol': symbol, 'limit': 8})

    # Long/Short ratio
    ls_ratio = _cached_fetch(f'gt_ls_{symbol}',
        'https://fapi.binance.com/futures/data/globalLongShortAccountRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 12})

    result = {'funding': 0, 'ls_ratio': 1.0, 'crowd_bias': 'neutral'}

    if funding and isinstance(funding, list) and len(funding) > 0:
        recent_funding = float(funding[-1].get('fundingRate', 0))
        avg_funding = float(np.mean([float(f.get('fundingRate', 0)) for f in funding]))
        result['funding'] = round(recent_funding * 100, 4)  # Convert to %
        result['avg_funding'] = round(avg_funding * 100, 4)

        # Extreme funding = contrarian signal
        if recent_funding > 0.001:
            result['funding_signal'] = 'extreme_long'  # Too many longs
        elif recent_funding < -0.001:
            result['funding_signal'] = 'extreme_short'  # Too many shorts
        elif recent_funding > 0.0005:
            result['funding_signal'] = 'long_heavy'
        elif recent_funding < -0.0005:
            result['funding_signal'] = 'short_heavy'
        else:
            result['funding_signal'] = 'balanced'

    if ls_ratio and isinstance(ls_ratio, list) and len(ls_ratio) > 0:
        current_ratio = float(ls_ratio[-1].get('longShortRatio', 1.0))
        result['ls_ratio'] = round(current_ratio, 3)

        if current_ratio > 2.0:
            result['crowd_bias'] = 'extreme_long'
        elif current_ratio > 1.3:
            result['crowd_bias'] = 'long_heavy'
        elif current_ratio < 0.5:
            result['crowd_bias'] = 'extreme_short'
        elif current_ratio < 0.77:
            result['crowd_bias'] = 'short_heavy'
        else:
            result['crowd_bias'] = 'balanced'

    return result


# ═══════════════════════════════════════════
#  2. PAIN TRADE ANALYSIS
# ═══════════════════════════════════════════

def _analyze_pain_trade(symbol):
    """The pain trade is the direction that hurts the most people.
    If most are long → pain trade is down.
    If most are short → pain trade is up.
    Markets often move toward maximum pain."""
    crowd = _analyze_crowd_positioning(symbol)
    cb = crowd.get('crowd_bias', 'balanced')

    if cb in ('extreme_long', 'long_heavy'):
        pain_direction = 'bearish'
        note = 'Crowd is long-heavy; maximum pain = drop (contrarian short)'
    elif cb in ('extreme_short', 'short_heavy'):
        pain_direction = 'bullish'
        note = 'Crowd is short-heavy; maximum pain = pump (contrarian long)'
    else:
        pain_direction = 'neutral'
        note = 'Balanced positioning; no clear pain trade'

    return {
        'pain_direction': pain_direction, 'note': note,
        'crowd_data': crowd,
    }


# ═══════════════════════════════════════════
#  3. MEAN REVERSION SIGNAL
# ═══════════════════════════════════════════

def _analyze_mean_reversion(symbol):
    """Detect if price has extended too far from mean (RSI extreme + distance from SMA)."""
    klines = _fetch_klines(symbol, '4h', 50)
    if not klines or len(klines) < 20:
        return {'signal': 'neutral', 'deviation': 0}

    closes = [k['close'] for k in klines]
    sma20 = float(np.mean(closes[-20:]))
    current = closes[-1]
    deviation = (current - sma20) / sma20 * 100

    if deviation > 8:
        signal = 'overbought'  # Contrarian: expect pullback
    elif deviation < -8:
        signal = 'oversold'  # Contrarian: expect bounce
    elif deviation > 4:
        signal = 'extended_up'
    elif deviation < -4:
        signal = 'extended_down'
    else:
        signal = 'neutral'

    return {
        'signal': signal, 'deviation': round(deviation, 2),
        'sma20': round(sma20, 2), 'price': round(current, 2),
    }


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class GameTheoryAnalyzer:
    """Game Theory & Behavioral — Layer 17 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        pain = _analyze_pain_trade(self.symbol)
        reversion = _analyze_mean_reversion(self.symbol)

        score, reasoning = self._compute_score(pain, reversion)

        return {
            'layer': 17, 'name': 'Game Theory & Behavioral', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'pain_trade': pain, 'mean_reversion': reversion,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, pain, reversion):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Pain trade (contrarian, 2 pts)
        pd = pain.get('pain_direction', 'neutral')
        if pd == 'bullish':
            bull_pts += 2
            crowd = pain.get('crowd_data', {})
            reasons.append(f'Pain trade UP (crowd short, LS={crowd.get("ls_ratio",1):.2f})')
        elif pd == 'bearish':
            bear_pts += 2
            crowd = pain.get('crowd_data', {})
            reasons.append(f'Pain trade DOWN (crowd long, LS={crowd.get("ls_ratio",1):.2f})')

        # Mean reversion (1 pt)
        mr = reversion.get('signal', 'neutral')
        if mr in ('oversold', 'extended_down'):
            bull_pts += 1
            reasons.append(f'Mean reversion: oversold ({reversion.get("deviation",0):+.1f}% from SMA)')
        elif mr in ('overbought', 'extended_up'):
            bear_pts += 1
            reasons.append(f'Mean reversion: overbought ({reversion.get("deviation",0):+.1f}% from SMA)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Game theory neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Game Theory Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT']:
        print(f'\n  {sym}')
        r = GameTheoryAnalyzer(sym).analyze()
        print(f'  Score: {r["score"]} | {r["reasoning"][:100]}')
        pt = r.get('pain_trade', {})
        print(f'  Pain: {pt.get("pain_direction","?")} | LS={pt.get("crowd_data",{}).get("ls_ratio",0):.2f}')
