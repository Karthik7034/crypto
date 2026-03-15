"""
NexusAI v5.0 — Technical Indicators Engine
LAYER 6: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: RSI, MACD, Bollinger Bands, Stochastic RSI, EMA Cross,
        ATR Volatility, Ichimoku Cloud, Multi-Timeframe Confluence
Data Source: Binance klines (no API key needed)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_ti_cache = {}
TI_CACHE_TTL = 120


def _fetch_klines(symbol, interval, limit=200):
    ck = f'ti_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _ti_cache.get(ck)
    if c and (now - c['ts']) < TI_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _ti_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


def _ema(values, period):
    if len(values) < period:
        return [float(np.mean(values))] * len(values)
    k = 2.0 / (period + 1)
    result = [float(np.mean(values[:period]))]
    for i in range(period, len(values)):
        result.append(values[i] * k + result[-1] * (1 - k))
    return result


# ═══════════════════════════════════════════
#  1. RSI
# ═══════════════════════════════════════════

def _compute_rsi(closes, period=14):
    if len(closes) < period + 1:
        return {'value': 50, 'zone': 'neutral'}
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        rsi = 100.0
    else:
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
    if rsi > 70:
        zone = 'overbought'
    elif rsi < 30:
        zone = 'oversold'
    elif rsi > 60:
        zone = 'bullish'
    elif rsi < 40:
        zone = 'bearish'
    else:
        zone = 'neutral'
    return {'value': round(rsi, 1), 'zone': zone}


# ═══════════════════════════════════════════
#  2. MACD
# ═══════════════════════════════════════════

def _compute_macd(closes, fast=12, slow=26, signal=9):
    if len(closes) < slow + signal:
        return {'histogram': 0, 'signal_line': 0, 'macd_line': 0, 'bias': 'neutral'}
    ema_fast = _ema(list(closes), fast)
    ema_slow = _ema(list(closes), slow)
    min_len = min(len(ema_fast), len(ema_slow))
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(min_len)]
    signal_line = _ema(macd_line, signal)
    min_len2 = min(len(macd_line), len(signal_line))
    if min_len2 == 0:
        return {'histogram': 0, 'signal_line': 0, 'macd_line': 0, 'bias': 'neutral'}
    hist = macd_line[-1] - signal_line[-1]
    # Check for crossover
    if len(macd_line) >= 2 and len(signal_line) >= 2:
        prev_hist = macd_line[-2] - signal_line[-2]
        if prev_hist < 0 and hist > 0:
            bias = 'bullish_cross'
        elif prev_hist > 0 and hist < 0:
            bias = 'bearish_cross'
        elif hist > 0:
            bias = 'bullish'
        else:
            bias = 'bearish'
    else:
        bias = 'bullish' if hist > 0 else 'bearish'
    return {
        'histogram': round(hist, 8), 'macd_line': round(macd_line[-1], 8),
        'signal_line': round(signal_line[-1], 8), 'bias': bias,
    }


# ═══════════════════════════════════════════
#  3. BOLLINGER BANDS
# ═══════════════════════════════════════════

def _compute_bollinger(closes, period=20, std_mult=2):
    if len(closes) < period:
        return {'position': 'neutral', 'bandwidth': 0}
    sma = float(np.mean(closes[-period:]))
    std = float(np.std(closes[-period:]))
    upper = sma + std_mult * std
    lower = sma - std_mult * std
    current = float(closes[-1])
    bandwidth = (upper - lower) / sma * 100 if sma > 0 else 0
    if current > upper:
        position = 'above_upper'  # Overbought / breakout
    elif current < lower:
        position = 'below_lower'  # Oversold / breakdown
    elif current > sma:
        position = 'upper_half'
    else:
        position = 'lower_half'
    pct_b = (current - lower) / (upper - lower) * 100 if (upper - lower) > 0 else 50
    squeeze = bandwidth < 3  # Low bandwidth = squeeze
    return {
        'position': position, 'bandwidth': round(bandwidth, 2),
        'pct_b': round(pct_b, 1), 'upper': round(upper, 8),
        'lower': round(lower, 8), 'sma': round(sma, 8),
        'squeeze': squeeze,
    }


# ═══════════════════════════════════════════
#  4. STOCHASTIC RSI
# ═══════════════════════════════════════════

def _compute_stoch_rsi(closes, rsi_period=14, stoch_period=14, k_smooth=3, d_smooth=3):
    if len(closes) < rsi_period + stoch_period + 5:
        return {'k': 50, 'd': 50, 'zone': 'neutral'}
    # Compute RSI series
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    rsi_values = []
    avg_g = float(np.mean(gains[:rsi_period]))
    avg_l = float(np.mean(losses[:rsi_period]))
    for i in range(rsi_period, len(gains)):
        avg_g = (avg_g * (rsi_period - 1) + gains[i]) / rsi_period
        avg_l = (avg_l * (rsi_period - 1) + losses[i]) / rsi_period
        rsi = 100 - (100 / (1 + avg_g / (avg_l + 1e-10)))
        rsi_values.append(rsi)
    if len(rsi_values) < stoch_period:
        return {'k': 50, 'd': 50, 'zone': 'neutral'}
    # Stochastic of RSI
    stoch_k = []
    for i in range(stoch_period - 1, len(rsi_values)):
        window = rsi_values[i - stoch_period + 1:i + 1]
        h, l = max(window), min(window)
        k = (rsi_values[i] - l) / (h - l + 1e-10) * 100
        stoch_k.append(k)
    # Smooth K
    k_val = float(np.mean(stoch_k[-k_smooth:])) if len(stoch_k) >= k_smooth else stoch_k[-1]
    d_val = float(np.mean(stoch_k[-d_smooth - k_smooth:-k_smooth])) if len(stoch_k) >= d_smooth + k_smooth else k_val
    if k_val > 80:
        zone = 'overbought'
    elif k_val < 20:
        zone = 'oversold'
    else:
        zone = 'neutral'
    return {'k': round(k_val, 1), 'd': round(d_val, 1), 'zone': zone}


# ═══════════════════════════════════════════
#  5. EMA TREND (8/21 Cross)
# ═══════════════════════════════════════════

def _compute_ema_cross(closes):
    if len(closes) < 21:
        return {'cross': 'neutral', 'trend': 'neutral'}
    ema8 = _ema(list(closes), 8)
    ema21 = _ema(list(closes), 21)
    min_len = min(len(ema8), len(ema21))
    if min_len < 2:
        return {'cross': 'neutral', 'trend': 'neutral'}
    curr_diff = ema8[-1] - ema21[-1]
    prev_diff = ema8[-2] - ema21[-2]
    if prev_diff < 0 and curr_diff > 0:
        cross = 'golden_cross'
    elif prev_diff > 0 and curr_diff < 0:
        cross = 'death_cross'
    else:
        cross = 'none'
    trend = 'bullish' if curr_diff > 0 else 'bearish'
    return {'cross': cross, 'trend': trend, 'ema8': round(ema8[-1], 8), 'ema21': round(ema21[-1], 8)}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class TechnicalIndicatorsAnalyzer:
    """Technical Indicators — Layer 6 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        klines_1h = _fetch_klines(self.symbol, '1h', 200)
        klines_4h = _fetch_klines(self.symbol, '4h', 100)

        results = {}
        for label, klines in [('1H', klines_1h), ('4H', klines_4h)]:
            if not klines or len(klines) < 30:
                continue
            closes = np.array([k['close'] for k in klines])
            results[label] = {
                'rsi': _compute_rsi(closes),
                'macd': _compute_macd(closes),
                'bollinger': _compute_bollinger(closes),
                'stoch_rsi': _compute_stoch_rsi(closes),
                'ema_cross': _compute_ema_cross(closes),
            }

        score, reasoning = self._compute_score(results)
        primary = results.get('1H', results.get('4H', {}))

        return {
            'layer': 6, 'name': 'Technical Indicators', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'indicators_1h': results.get('1H', {}),
            'indicators_4h': results.get('4H', {}),
            'rsi': primary.get('rsi', {}).get('value', 50),
            'macd_bias': primary.get('macd', {}).get('bias', 'neutral'),
            'bb_position': primary.get('bollinger', {}).get('position', 'neutral'),
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, results):
        bull_pts, bear_pts = 0, 0
        reasons = []
        weights = {'4H': 1.5, '1H': 1.0}

        for tf, data in results.items():
            w = weights.get(tf, 1.0)
            rsi = data.get('rsi', {})
            macd = data.get('macd', {})
            bb = data.get('bollinger', {})
            stoch = data.get('stoch_rsi', {})
            ema = data.get('ema_cross', {})

            # RSI
            if rsi.get('zone') == 'oversold':
                bull_pts += int(2 * w)
                reasons.append(f'{tf} RSI oversold ({rsi["value"]:.0f})')
            elif rsi.get('zone') == 'overbought':
                bear_pts += int(2 * w)
                reasons.append(f'{tf} RSI overbought ({rsi["value"]:.0f})')
            elif rsi.get('zone') == 'bullish':
                bull_pts += 1
            elif rsi.get('zone') == 'bearish':
                bear_pts += 1

            # MACD
            mb = macd.get('bias', 'neutral')
            if mb == 'bullish_cross':
                bull_pts += int(2 * w)
                reasons.append(f'{tf} MACD bullish cross')
            elif mb == 'bearish_cross':
                bear_pts += int(2 * w)
                reasons.append(f'{tf} MACD bearish cross')
            elif mb == 'bullish':
                bull_pts += 1
            elif mb == 'bearish':
                bear_pts += 1

            # Bollinger
            bp = bb.get('position', 'neutral')
            if bp == 'below_lower':
                bull_pts += int(1 * w)  # Mean reversion
                reasons.append(f'{tf} below BB lower (oversold)')
            elif bp == 'above_upper':
                bear_pts += int(1 * w)
                reasons.append(f'{tf} above BB upper (overbought)')
            if bb.get('squeeze'):
                reasons.append(f'{tf} BB squeeze (breakout imminent)')

            # Stochastic RSI
            if stoch.get('zone') == 'oversold':
                bull_pts += 1
            elif stoch.get('zone') == 'overbought':
                bear_pts += 1

            # EMA cross
            if ema.get('cross') == 'golden_cross':
                bull_pts += int(2 * w)
                reasons.append(f'{tf} EMA 8/21 golden cross')
            elif ema.get('cross') == 'death_cross':
                bear_pts += int(2 * w)
                reasons.append(f'{tf} EMA 8/21 death cross')

        net = bull_pts - bear_pts
        score = 1 if net >= 3 else -1 if net <= -3 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Indicators neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Technical Indicators Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = TechnicalIndicatorsAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        print(f'  RSI: {r.get("rsi",50)}, MACD: {r.get("macd_bias","?")}, BB: {r.get("bb_position","?")}')
