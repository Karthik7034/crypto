"""
NexusAI v5.0 — Market Structure Engine
LAYER 4: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Multi-Timeframe Trend Analysis, Higher Highs/Lows, BOS/CHoCH,
        Trend Strength (ADX), EMA Cloud, Structure Breaks
Data Source: Binance klines (no API key needed)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_ms_cache = {}
MS_CACHE_TTL = 120


def _fetch_klines(symbol, interval, limit=200):
    ck = f'ms_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _ms_cache.get(ck)
    if c and (now - c['ts']) < MS_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _ms_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        return []


# ═══════════════════════════════════════════
#  1. SWING HIGH/LOW STRUCTURE (HH/HL/LH/LL)
# ═══════════════════════════════════════════

def _analyze_swing_structure(highs, lows, lookback=5):
    """Detect Higher Highs/Higher Lows or Lower Highs/Lower Lows."""
    n = len(highs)
    if n < lookback * 4:
        return {'trend': 'unknown', 'swings': []}
    swing_highs, swing_lows = [], []
    for i in range(lookback, n - lookback):
        if highs[i] == np.max(highs[max(0, i - lookback):i + lookback + 1]):
            swing_highs.append({'price': float(highs[i]), 'index': i})
        if lows[i] == np.min(lows[max(0, i - lookback):i + lookback + 1]):
            swing_lows.append({'price': float(lows[i]), 'index': i})
    if len(swing_highs) < 2 or len(swing_lows) < 2:
        return {'trend': 'unknown', 'swings': []}

    # Check last 3 swings
    recent_sh = swing_highs[-3:] if len(swing_highs) >= 3 else swing_highs[-2:]
    recent_sl = swing_lows[-3:] if len(swing_lows) >= 3 else swing_lows[-2:]

    hh_count = sum(1 for i in range(1, len(recent_sh)) if recent_sh[i]['price'] > recent_sh[i-1]['price'])
    hl_count = sum(1 for i in range(1, len(recent_sl)) if recent_sl[i]['price'] > recent_sl[i-1]['price'])
    lh_count = sum(1 for i in range(1, len(recent_sh)) if recent_sh[i]['price'] < recent_sh[i-1]['price'])
    ll_count = sum(1 for i in range(1, len(recent_sl)) if recent_sl[i]['price'] < recent_sl[i-1]['price'])

    if hh_count >= 1 and hl_count >= 1:
        trend = 'uptrend'
    elif lh_count >= 1 and ll_count >= 1:
        trend = 'downtrend'
    else:
        trend = 'ranging'

    return {
        'trend': trend,
        'hh': hh_count, 'hl': hl_count, 'lh': lh_count, 'll': ll_count,
        'last_swing_high': swing_highs[-1]['price'] if swing_highs else 0,
        'last_swing_low': swing_lows[-1]['price'] if swing_lows else 0,
    }


# ═══════════════════════════════════════════
#  2. BOS / CHoCH DETECTION
# ═══════════════════════════════════════════

def _detect_bos_choch(highs, lows, closes, lookback=5):
    """Break of Structure (BOS) and Change of Character (CHoCH)."""
    n = len(closes)
    if n < 30:
        return {'bos': None, 'choch': None}

    # Find recent swing points
    swing_highs, swing_lows = [], []
    for i in range(lookback, n - lookback):
        if highs[i] == np.max(highs[max(0, i - lookback):i + lookback + 1]):
            swing_highs.append({'price': float(highs[i]), 'index': i})
        if lows[i] == np.min(lows[max(0, i - lookback):i + lookback + 1]):
            swing_lows.append({'price': float(lows[i]), 'index': i})

    if len(swing_highs) < 2 or len(swing_lows) < 2:
        return {'bos': None, 'choch': None}

    current = float(closes[-1])
    last_sh = swing_highs[-1]['price']
    prev_sh = swing_highs[-2]['price']
    last_sl = swing_lows[-1]['price']
    prev_sl = swing_lows[-2]['price']

    bos = None
    choch = None

    # BOS bullish: price breaks above recent swing high in uptrend
    if current > last_sh and last_sh > prev_sh:
        bos = 'bullish'
    # BOS bearish: price breaks below recent swing low in downtrend
    elif current < last_sl and last_sl < prev_sl:
        bos = 'bearish'

    # CHoCH: reversal — price breaks structure against prevailing trend
    if last_sh < prev_sh and current > last_sh:
        choch = 'bullish'  # Was making LH, now broke above
    elif last_sl > prev_sl and current < last_sl:
        choch = 'bearish'  # Was making HL, now broke below

    return {'bos': bos, 'choch': choch}


# ═══════════════════════════════════════════
#  3. ADX TREND STRENGTH
# ═══════════════════════════════════════════

def _compute_adx(highs, lows, closes, period=14):
    """ADX - Average Directional Index for trend strength."""
    n = len(closes)
    if n < period * 2:
        return {'adx': 0, 'plus_di': 0, 'minus_di': 0, 'strength': 'weak'}

    tr_list, plus_dm_list, minus_dm_list = [], [], []
    for i in range(1, n):
        h, l, pc = highs[i], lows[i], closes[i-1]
        tr = max(h - l, abs(h - pc), abs(l - pc))
        up_move = highs[i] - highs[i-1]
        down_move = lows[i-1] - lows[i]
        plus_dm = max(up_move, 0) if up_move > down_move else 0
        minus_dm = max(down_move, 0) if down_move > up_move else 0
        tr_list.append(tr)
        plus_dm_list.append(plus_dm)
        minus_dm_list.append(minus_dm)

    # Smoothed
    atr = [np.mean(tr_list[:period])]
    s_plus = [np.mean(plus_dm_list[:period])]
    s_minus = [np.mean(minus_dm_list[:period])]
    for i in range(period, len(tr_list)):
        atr.append((atr[-1] * (period - 1) + tr_list[i]) / period)
        s_plus.append((s_plus[-1] * (period - 1) + plus_dm_list[i]) / period)
        s_minus.append((s_minus[-1] * (period - 1) + minus_dm_list[i]) / period)

    plus_di = (s_plus[-1] / (atr[-1] + 1e-10)) * 100
    minus_di = (s_minus[-1] / (atr[-1] + 1e-10)) * 100
    dx_list = []
    for i in range(len(atr)):
        pdi = (s_plus[i] / (atr[i] + 1e-10)) * 100
        mdi = (s_minus[i] / (atr[i] + 1e-10)) * 100
        dx = abs(pdi - mdi) / (pdi + mdi + 1e-10) * 100
        dx_list.append(dx)
    adx = float(np.mean(dx_list[-period:])) if len(dx_list) >= period else float(np.mean(dx_list))

    if adx > 40:
        strength = 'strong'
    elif adx > 25:
        strength = 'moderate'
    elif adx > 15:
        strength = 'weak'
    else:
        strength = 'no_trend'

    trend_dir = 'bullish' if plus_di > minus_di else 'bearish'

    return {
        'adx': round(adx, 1), 'plus_di': round(plus_di, 1),
        'minus_di': round(minus_di, 1), 'strength': strength,
        'direction': trend_dir,
    }


# ═══════════════════════════════════════════
#  4. EMA CLOUD (20/50/200)
# ═══════════════════════════════════════════

def _ema(values, period):
    """Calculate EMA."""
    if len(values) < period:
        return float(np.mean(values))
    k = 2 / (period + 1)
    ema = values[0]
    for v in values[1:]:
        ema = v * k + ema * (1 - k)
    return float(ema)


def _analyze_ema_cloud(closes):
    """EMA 20/50/200 alignment."""
    if len(closes) < 50:
        return {'alignment': 'neutral', 'position': 'neutral'}

    ema20 = _ema(list(closes), 20)
    ema50 = _ema(list(closes), 50)
    ema200 = _ema(list(closes), min(200, len(closes)))
    current = float(closes[-1])

    if ema20 > ema50 > ema200:
        alignment = 'full_bullish'
    elif ema20 < ema50 < ema200:
        alignment = 'full_bearish'
    elif ema20 > ema50:
        alignment = 'bullish_cross'
    elif ema20 < ema50:
        alignment = 'bearish_cross'
    else:
        alignment = 'neutral'

    above_count = sum([current > ema20, current > ema50, current > ema200])
    if above_count == 3:
        position = 'above_all'
    elif above_count == 0:
        position = 'below_all'
    else:
        position = 'mixed'

    return {
        'alignment': alignment, 'position': position,
        'ema20': round(ema20, 8), 'ema50': round(ema50, 8), 'ema200': round(ema200, 8),
        'price': round(current, 8),
    }


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class MarketStructureAnalyzer:
    """Market Structure (Multi-TF) — Layer 4 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        klines_15m = _fetch_klines(self.symbol, '15m', 200)
        klines_1h = _fetch_klines(self.symbol, '1h', 200)
        klines_4h = _fetch_klines(self.symbol, '4h', 100)

        results = {}
        for label, klines in [('15M', klines_15m), ('1H', klines_1h), ('4H', klines_4h)]:
            if not klines or len(klines) < 30:
                continue
            highs = np.array([k['high'] for k in klines])
            lows = np.array([k['low'] for k in klines])
            closes = np.array([k['close'] for k in klines])

            structure = _analyze_swing_structure(highs, lows)
            bos_choch = _detect_bos_choch(highs, lows, closes)
            adx = _compute_adx(highs, lows, closes)
            ema = _analyze_ema_cloud(closes)

            results[label] = {
                'structure': structure, 'bos_choch': bos_choch,
                'adx': adx, 'ema_cloud': ema,
            }

        score, reasoning = self._compute_score(results)

        return {
            'layer': 4, 'name': 'Market Structure (Multi-TF)', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'timeframes': results,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, results):
        bull_pts, bear_pts = 0, 0
        reasons = []
        weights = {'4H': 2.0, '1H': 1.5, '15M': 1.0}

        for tf, data in results.items():
            w = weights.get(tf, 1.0)
            struct = data.get('structure', {})
            bos = data.get('bos_choch', {})
            adx = data.get('adx', {})
            ema = data.get('ema_cloud', {})

            # Swing structure (2 pts * weight)
            if struct.get('trend') == 'uptrend':
                bull_pts += int(2 * w)
                reasons.append(f'{tf} uptrend (HH/HL)')
            elif struct.get('trend') == 'downtrend':
                bear_pts += int(2 * w)
                reasons.append(f'{tf} downtrend (LH/LL)')

            # BOS/CHoCH (1 pt * weight)
            if bos.get('bos') == 'bullish':
                bull_pts += int(1 * w)
                reasons.append(f'{tf} bullish BOS')
            elif bos.get('bos') == 'bearish':
                bear_pts += int(1 * w)
                reasons.append(f'{tf} bearish BOS')
            if bos.get('choch') == 'bullish':
                bull_pts += int(2 * w)
                reasons.append(f'{tf} bullish CHoCH (reversal)')
            elif bos.get('choch') == 'bearish':
                bear_pts += int(2 * w)
                reasons.append(f'{tf} bearish CHoCH (reversal)')

            # EMA alignment (1 pt)
            if ema.get('alignment') == 'full_bullish':
                bull_pts += 1
            elif ema.get('alignment') == 'full_bearish':
                bear_pts += 1

            # ADX direction with strength
            if adx.get('strength') in ('strong', 'moderate'):
                if adx.get('direction') == 'bullish':
                    bull_pts += 1
                    reasons.append(f'{tf} ADX {adx["adx"]:.0f} bullish')
                elif adx.get('direction') == 'bearish':
                    bear_pts += 1
                    reasons.append(f'{tf} ADX {adx["adx"]:.0f} bearish')

        net = bull_pts - bear_pts
        if net >= 5:
            score = 1
        elif net <= -5:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons[:4]) if reasons else 'No clear structure'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Market Structure Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = MarketStructureAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        for tf in ['15M', '1H', '4H']:
            d = r.get('timeframes', {}).get(tf, {})
            struct = d.get('structure', {}).get('trend', '?')
            adx = d.get('adx', {})
            ema = d.get('ema_cloud', {}).get('alignment', '?')
            print(f'  {tf}: {struct} | ADX={adx.get("adx",0):.0f} ({adx.get("strength","?")}) | EMA={ema}')
