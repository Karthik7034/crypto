"""
NexusAI v5.0 — Advanced Pattern Recognition Engine
LAYER 7 (upgraded): STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Candlestick patterns, Chart patterns, Harmonic patterns, Divergences
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_pat_cache = {}
PAT_CACHE_TTL = 120

def _fetch_klines(symbol, interval, limit=200):
    ck = f'pat_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _pat_cache.get(ck)
    if c and (now - c['ts']) < PAT_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _pat_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [pattern] fetch err {symbol} {interval}: {e}')
        return []


# ═══════════════════════════════════════════════════════
#  1. CANDLESTICK PATTERN DETECTION
# ═══════════════════════════════════════════════════════

def _detect_candlestick_patterns(opens, highs, lows, closes, volumes):
    """Detect single and multi-candle patterns on the last few candles."""
    n = len(closes)
    if n < 5:
        return []
    patterns = []
    # Work on last 5 candles
    for i in range(max(0, n-3), n):
        o, h, l, c, v = opens[i], highs[i], lows[i], closes[i], volumes[i]
        body = abs(c - o)
        total_range = h - l
        if total_range == 0:
            continue
        body_pct = body / total_range
        upper_wick = h - max(o, c)
        lower_wick = min(o, c) - l
        is_bullish = c > o
        is_bearish = c < o
        prev_c = closes[i-1] if i > 0 else c
        prev_o = opens[i-1] if i > 0 else o
        prev_body = abs(prev_c - prev_o)

        # ── Hammer (bullish reversal) ──
        if lower_wick > body * 2 and upper_wick < body * 0.5 and body_pct < 0.35:
            if i > 5 and closes[i] < np.mean(closes[max(0,i-10):i]):
                patterns.append({'name': 'Hammer', 'type': 'bullish', 'strength': 'moderate',
                                 'candle_idx': i})

        # ── Inverted Hammer / Shooting Star ──
        if upper_wick > body * 2 and lower_wick < body * 0.5 and body_pct < 0.35:
            if i > 5 and closes[i] > np.mean(closes[max(0,i-10):i]):
                patterns.append({'name': 'Shooting Star', 'type': 'bearish', 'strength': 'moderate',
                                 'candle_idx': i})
            else:
                patterns.append({'name': 'Inverted Hammer', 'type': 'bullish', 'strength': 'weak',
                                 'candle_idx': i})

        # ── Doji ──
        if body_pct < 0.1:
            patterns.append({'name': 'Doji', 'type': 'neutral', 'strength': 'weak',
                             'candle_idx': i})

        # ── Engulfing ──
        if i > 0:
            if is_bullish and prev_c < prev_o:  # bullish engulfs bearish
                if c > prev_o and o < prev_c and body > prev_body * 1.2:
                    patterns.append({'name': 'Bullish Engulfing', 'type': 'bullish',
                                     'strength': 'strong', 'candle_idx': i})
            elif is_bearish and prev_c > prev_o:  # bearish engulfs bullish
                if o > prev_c and c < prev_o and body > prev_body * 1.2:
                    patterns.append({'name': 'Bearish Engulfing', 'type': 'bearish',
                                     'strength': 'strong', 'candle_idx': i})

        # ── Morning Star (3-candle bullish reversal) ──
        if i >= 2:
            c2, o2 = closes[i-2], opens[i-2]
            c1, o1 = closes[i-1], opens[i-1]
            if c2 < o2 and abs(c1-o1) < abs(c2-o2)*0.3 and c > o and c > (c2+o2)/2:
                patterns.append({'name': 'Morning Star', 'type': 'bullish',
                                 'strength': 'strong', 'candle_idx': i})

        # ── Evening Star (3-candle bearish reversal) ──
        if i >= 2:
            c2, o2 = closes[i-2], opens[i-2]
            c1, o1 = closes[i-1], opens[i-1]
            if c2 > o2 and abs(c1-o1) < abs(c2-o2)*0.3 and c < o and c < (c2+o2)/2:
                patterns.append({'name': 'Evening Star', 'type': 'bearish',
                                 'strength': 'strong', 'candle_idx': i})

        # ── Three White Soldiers / Three Black Crows ──
        if i >= 2:
            all_bull = all(closes[i-j] > opens[i-j] for j in range(3))
            all_bear = all(closes[i-j] < opens[i-j] for j in range(3))
            increasing = closes[i] > closes[i-1] > closes[i-2]
            decreasing = closes[i] < closes[i-1] < closes[i-2]
            if all_bull and increasing:
                patterns.append({'name': 'Three White Soldiers', 'type': 'bullish',
                                 'strength': 'strong', 'candle_idx': i})
            elif all_bear and decreasing:
                patterns.append({'name': 'Three Black Crows', 'type': 'bearish',
                                 'strength': 'strong', 'candle_idx': i})

    return patterns


# ═══════════════════════════════════════════════════════
#  2. CHART PATTERN DETECTION
# ═══════════════════════════════════════════════════════

def _detect_chart_patterns(closes, highs, lows, swing_highs, swing_lows):
    """Detect chart patterns: double top/bottom, H&S, wedges, channels, triangles."""
    patterns = []
    n = len(closes)
    if n < 30 or len(swing_highs) < 2 or len(swing_lows) < 2:
        return patterns
    cp = float(closes[-1])

    # ── Double Top ──
    if len(swing_highs) >= 2:
        sh1_i, sh1_p = swing_highs[-2]
        sh2_i, sh2_p = swing_highs[-1]
        if abs(sh1_p - sh2_p) / sh1_p < 0.015 and (sh2_i - sh1_i) >= 10:
            neck = min(float(np.min(lows[sh1_i:sh2_i+1])), float(lows[sh2_i]))
            if cp < sh2_p * 0.99:
                patterns.append({'name': 'Double Top', 'type': 'bearish', 'strength': 'strong',
                                 'resistance': round(sh2_p, 8), 'neckline': round(neck, 8),
                                 'confirmed': cp < neck})

    # ── Double Bottom ──
    if len(swing_lows) >= 2:
        sl1_i, sl1_p = swing_lows[-2]
        sl2_i, sl2_p = swing_lows[-1]
        if abs(sl1_p - sl2_p) / sl1_p < 0.015 and (sl2_i - sl1_i) >= 10:
            neck = max(float(np.max(highs[sl1_i:sl2_i+1])), float(highs[sl2_i]))
            if cp > sl2_p * 1.01:
                patterns.append({'name': 'Double Bottom', 'type': 'bullish', 'strength': 'strong',
                                 'support': round(sl2_p, 8), 'neckline': round(neck, 8),
                                 'confirmed': cp > neck})

    # ── Ascending Triangle ──
    if len(swing_highs) >= 3 and len(swing_lows) >= 3:
        sh_prices = [p for _, p in swing_highs[-3:]]
        sl_prices = [p for _, p in swing_lows[-3:]]
        flat_top = max(sh_prices) - min(sh_prices) < np.mean(sh_prices) * 0.01
        rising_lows = sl_prices[-1] > sl_prices[-2] > sl_prices[-3] if len(sl_prices) >= 3 else False
        if flat_top and rising_lows:
            patterns.append({'name': 'Ascending Triangle', 'type': 'bullish', 'strength': 'moderate',
                             'resistance': round(np.mean(sh_prices), 8)})

    # ── Descending Triangle ──
    if len(swing_highs) >= 3 and len(swing_lows) >= 3:
        sh_prices = [p for _, p in swing_highs[-3:]]
        sl_prices = [p for _, p in swing_lows[-3:]]
        flat_bottom = max(sl_prices) - min(sl_prices) < np.mean(sl_prices) * 0.01
        falling_highs = sh_prices[-1] < sh_prices[-2] < sh_prices[-3] if len(sh_prices) >= 3 else False
        if flat_bottom and falling_highs:
            patterns.append({'name': 'Descending Triangle', 'type': 'bearish', 'strength': 'moderate',
                             'support': round(np.mean(sl_prices), 8)})

    # ── Head and Shoulders (simplified) ──
    if len(swing_highs) >= 3:
        h1, h2, h3 = [p for _, p in swing_highs[-3:]]
        if h2 > h1 and h2 > h3 and abs(h1 - h3) / h1 < 0.02:
            patterns.append({'name': 'Head and Shoulders', 'type': 'bearish', 'strength': 'strong',
                             'head': round(h2, 8), 'left_shoulder': round(h1, 8),
                             'right_shoulder': round(h3, 8)})

    # ── Inverse Head and Shoulders ──
    if len(swing_lows) >= 3:
        l1, l2, l3 = [p for _, p in swing_lows[-3:]]
        if l2 < l1 and l2 < l3 and abs(l1 - l3) / l1 < 0.02:
            patterns.append({'name': 'Inverse Head and Shoulders', 'type': 'bullish', 'strength': 'strong',
                             'head': round(l2, 8), 'left_shoulder': round(l1, 8),
                             'right_shoulder': round(l3, 8)})

    return patterns


# ═══════════════════════════════════════════════════════
#  3. RSI / MACD DIVERGENCE DETECTION
# ═══════════════════════════════════════════════════════

def _compute_rsi(closes, period=14):
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    avg_gain = np.convolve(gains, np.ones(period)/period, mode='valid')
    avg_loss = np.convolve(losses, np.ones(period)/period, mode='valid')
    rs = avg_gain / (avg_loss + 1e-10)
    rsi = 100 - (100 / (1 + rs))
    # Pad to match length
    pad = len(closes) - len(rsi)
    return np.concatenate([np.full(pad, 50), rsi])

def _detect_divergences(closes, highs, lows, swing_highs, swing_lows):
    """Detect bullish and bearish RSI divergences."""
    divs = []
    n = len(closes)
    if n < 30:
        return divs
    rsi = _compute_rsi(closes)

    # ── Bearish Divergence: Price higher high, RSI lower high ──
    if len(swing_highs) >= 2:
        (i1, p1), (i2, p2) = swing_highs[-2], swing_highs[-1]
        if p2 > p1 and i1 < len(rsi) and i2 < len(rsi):
            if rsi[i2] < rsi[i1]:
                divs.append({'name': 'Bearish RSI Divergence', 'type': 'bearish',
                             'strength': 'moderate',
                             'price_high1': round(p1, 8), 'price_high2': round(p2, 8),
                             'rsi1': round(float(rsi[i1]), 1), 'rsi2': round(float(rsi[i2]), 1)})

    # ── Bullish Divergence: Price lower low, RSI higher low ──
    if len(swing_lows) >= 2:
        (i1, p1), (i2, p2) = swing_lows[-2], swing_lows[-1]
        if p2 < p1 and i1 < len(rsi) and i2 < len(rsi):
            if rsi[i2] > rsi[i1]:
                divs.append({'name': 'Bullish RSI Divergence', 'type': 'bullish',
                             'strength': 'moderate',
                             'price_low1': round(p1, 8), 'price_low2': round(p2, 8),
                             'rsi1': round(float(rsi[i1]), 1), 'rsi2': round(float(rsi[i2]), 1)})

    # ── RSI oversold/overbought ──
    current_rsi = float(rsi[-1])
    if current_rsi < 30:
        divs.append({'name': 'RSI Oversold', 'type': 'bullish', 'strength': 'weak',
                     'rsi': round(current_rsi, 1)})
    elif current_rsi > 70:
        divs.append({'name': 'RSI Overbought', 'type': 'bearish', 'strength': 'weak',
                     'rsi': round(current_rsi, 1)})

    return divs


# ═══════════════════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════════════════

def _find_swings(highs, lows, lb=5):
    n = len(highs)
    sh, sl = [], []
    for i in range(lb, n - lb):
        if highs[i] == np.max(highs[max(0,i-lb):i+lb+1]):
            sh.append((i, float(highs[i])))
        if lows[i] == np.min(lows[max(0,i-lb):i+lb+1]):
            sl.append((i, float(lows[i])))
    return sh, sl


class PatternAnalyzer:
    """Advanced Pattern Recognition - Layer 7 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_1h=None, klines_4h=None):
        if klines_1h is None:
            klines_1h = _fetch_klines(self.symbol, '1h', 200)
        if klines_4h is None:
            klines_4h = _fetch_klines(self.symbol, '4h', 100)

        # Primary: 1H, Secondary: 4H
        all_patterns = {'candlestick': [], 'chart': [], 'divergence': []}
        all_scores = []

        for label, klines in [('1H', klines_1h), ('4H', klines_4h)]:
            if not klines or len(klines) < 20:
                continue
            opens = np.array([k['open'] for k in klines])
            highs = np.array([k['high'] for k in klines])
            lows = np.array([k['low'] for k in klines])
            closes = np.array([k['close'] for k in klines])
            vols = np.array([k['volume'] for k in klines])
            sh, sl = _find_swings(highs, lows)

            # Candlestick
            candles = _detect_candlestick_patterns(opens, highs, lows, closes, vols)
            for p in candles:
                p['timeframe'] = label
            all_patterns['candlestick'].extend(candles)

            # Chart patterns
            charts = _detect_chart_patterns(closes, highs, lows, sh, sl)
            for p in charts:
                p['timeframe'] = label
            all_patterns['chart'].extend(charts)

            # Divergences
            divs = _detect_divergences(closes, highs, lows, sh, sl)
            for d in divs:
                d['timeframe'] = label
            all_patterns['divergence'].extend(divs)

        # Score
        score, reasoning = self._compute_score(all_patterns)
        total = (len(all_patterns['candlestick']) +
                 len(all_patterns['chart']) +
                 len(all_patterns['divergence']))

        return {
            'layer': 7, 'name': 'Pattern Recognition', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'candlestick_patterns': all_patterns['candlestick'],
            'chart_patterns': all_patterns['chart'],
            'divergences': all_patterns['divergence'],
            'total_patterns_found': total,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, patterns):
        bull_pts, bear_pts = 0, 0
        reasons = []
        strength_map = {'strong': 3, 'moderate': 2, 'weak': 1}

        for cat in ['chart', 'divergence', 'candlestick']:
            for p in patterns[cat]:
                w = strength_map.get(p.get('strength', 'weak'), 1)
                # 4H patterns worth more
                if p.get('timeframe') == '4H':
                    w = int(w * 1.5)
                if p['type'] == 'bullish':
                    bull_pts += w
                    if w >= 2:
                        reasons.append(f'{p["name"]} ({p.get("timeframe","?")}) [BULL]')
                elif p['type'] == 'bearish':
                    bear_pts += w
                    if w >= 2:
                        reasons.append(f'{p["name"]} ({p.get("timeframe","?")}) [BEAR]')

        net = bull_pts - bear_pts
        if net >= 4:
            score = 1
        elif net <= -4:
            score = -1
        else:
            score = 0

        if not reasons:
            reasons.append(f'{bull_pts} bull pts / {bear_pts} bear pts')
        reasoning = '; '.join(reasons[:4])
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Pattern Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = PatternAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        print(f'  Total patterns: {r["total_patterns_found"]}')
        for c in r.get('candlestick_patterns', [])[:3]:
            print(f'    Candle: {c["name"]} ({c["type"]}, {c.get("timeframe","?")})')
        for c in r.get('chart_patterns', [])[:3]:
            print(f'    Chart: {c["name"]} ({c["type"]}, {c.get("timeframe","?")})')
        for d in r.get('divergences', [])[:3]:
            print(f'    Div: {d["name"]} ({d["type"]}, {d.get("timeframe","?")})')
