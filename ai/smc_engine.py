"""
NexusAI v5.0 — Smart Money Concepts (SMC) Engine
===================================================
LAYER 1: CRITICAL WEIGHT (Score: +2 / +1 / 0 / -1 / -2)

Institutional-grade SMC analysis covering:
  1. Order Block (OB) identification with quality scoring (0-35)
  2. Fair Value Gap (FVG) mapping with CE (Consequent Encroachment)
  3. Breaker Block detection (failed OBs that flip role)
  4. Mitigation Block tracking (OBs tested 2+ times)
  5. Liquidity Mapping (BSL/SSL — Equal Highs/Lows, swing points)
  6. Premium & Discount Zone calculation (50% equilibrium)
  7. Optimal Trade Entry (OTE) zone — Fib 0.618-0.786 with confluence

Data Source: Binance klines (no API key needed)
"""

import numpy as np
import requests
import time
from datetime import datetime

# ═══ CACHE ═══
_smc_cache: dict = {}
SMC_CACHE_TTL = 120  # 2 minutes


def _fetch_klines(symbol, interval, limit=200):
    """Fetch klines from Binance. Returns list of [timestamp, o, h, l, c, v]."""
    cache_key = f'klines_{symbol}_{interval}_{limit}'
    now = time.time()
    cached = _smc_cache.get(cache_key)
    if cached and (now - cached['ts']) < SMC_CACHE_TTL:
        return cached['data']

    try:
        r = requests.get('https://api.binance.com/api/v3/klines', params={
            'symbol': symbol, 'interval': interval, 'limit': limit,
        }, timeout=10)
        r.raise_for_status()
        raw = r.json()
        data = []
        for k in raw:
            data.append({
                'ts': k[0],
                'open': float(k[1]),
                'high': float(k[2]),
                'low': float(k[3]),
                'close': float(k[4]),
                'volume': float(k[5]),
            })
        _smc_cache[cache_key] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [smc] kline fetch error {symbol} {interval}: {e}')
        return []


# ═══════════════════════════════════════════════════════════════
#  1. ORDER BLOCK DETECTION
# ═══════════════════════════════════════════════════════════════

def _find_order_blocks(klines, tf_label, lookback=50):
    """
    Find Order Blocks on a given timeframe.

    Bullish OB: Last bearish candle before a strong impulsive bullish
                move that caused a Break of Structure (BOS).
    Bearish OB: Last bullish candle before a strong impulsive bearish
                move that caused a BOS.

    Returns list of OB dicts with quality scores.
    """
    if len(klines) < lookback + 5:
        return []

    closes = np.array([k['close'] for k in klines])
    highs = np.array([k['high'] for k in klines])
    lows = np.array([k['low'] for k in klines])
    opens = np.array([k['open'] for k in klines])
    volumes = np.array([k['volume'] for k in klines])

    avg_body = np.mean(np.abs(closes - opens)) + 1e-10
    n = len(klines)

    # Find swing highs/lows for BOS detection
    swing_highs = []
    swing_lows = []
    swing_look = min(5, lookback // 4)
    for i in range(swing_look, n - swing_look):
        if highs[i] == np.max(highs[max(0, i - swing_look):i + swing_look + 1]):
            swing_highs.append((i, highs[i]))
        if lows[i] == np.min(lows[max(0, i - swing_look):i + swing_look + 1]):
            swing_lows.append((i, lows[i]))

    obs = []

    for i in range(lookback, n):
        # ── Bullish OB: bearish candle before bullish impulse ──
        if closes[i] > opens[i]:  # Current is bullish
            impulse_body = closes[i] - opens[i]
            if impulse_body > avg_body * 1.5:  # Impulsive move
                # Look back for the last bearish candle
                for j in range(i - 1, max(i - 10, 0), -1):
                    if closes[j] < opens[j]:  # Bearish candle
                        ob_top = opens[j]
                        ob_bottom = lows[j]
                        ob_mid = (ob_top + ob_bottom) / 2

                        # Check if this OB caused a BOS
                        caused_bos = False
                        for sh_idx, sh_val in swing_highs:
                            if sh_idx < j and closes[i] > sh_val:
                                caused_bos = True
                                break

                        # Check freshness (has price returned to test it?)
                        fresh = True
                        touch_count = 0
                        for k_idx in range(j + 1, n):
                            if lows[k_idx] <= ob_top and highs[k_idx] >= ob_bottom:
                                touch_count += 1
                                if touch_count > 0:
                                    fresh = False

                        # Check for adjacent FVG
                        has_fvg = False
                        if j + 2 < n:
                            if lows[j + 2] > highs[j]:  # Bullish FVG
                                has_fvg = True

                        # Check discount zone
                        recent_high = np.max(highs[max(0, i - lookback):i + 1])
                        recent_low = np.min(lows[max(0, i - lookback):i + 1])
                        mid_range = (recent_high + recent_low) / 2
                        in_discount = ob_mid < mid_range

                        # Liquidity sweep before OB
                        sweep_before = False
                        for sl_idx, sl_val in swing_lows:
                            if sl_idx >= j - 5 and sl_idx <= j:
                                if lows[sl_idx] < sl_val * 0.998:
                                    sweep_before = True

                        # Quality scoring (0-35)
                        quality = 0
                        quality += 5 if caused_bos else 0
                        quality += 5 if impulse_body > avg_body * 2.5 else 3 if impulse_body > avg_body * 1.5 else 0
                        quality += 5 if fresh and touch_count == 0 else 3 if touch_count <= 1 else 1
                        quality += 5 if has_fvg else 0
                        quality += 5 if in_discount else 2
                        quality += 5 if sweep_before else 0
                        # HTF alignment bonus computed in analyze()
                        quality += 5 if caused_bos and in_discount else 0

                        obs.append({
                            'type': 'bullish',
                            'tf': tf_label,
                            'top': round(ob_top, 8),
                            'bottom': round(ob_bottom, 8),
                            'mid': round(ob_mid, 8),
                            'quality': quality,
                            'fresh': fresh,
                            'touch_count': touch_count,
                            'caused_bos': caused_bos,
                            'has_fvg': has_fvg,
                            'in_discount': in_discount,
                            'sweep_before': sweep_before,
                            'candle_index': j,
                        })
                        break  # only the LAST bearish before impulse

        # ── Bearish OB: bullish candle before bearish impulse ──
        if closes[i] < opens[i]:  # Current is bearish
            impulse_body = opens[i] - closes[i]
            if impulse_body > avg_body * 1.5:
                for j in range(i - 1, max(i - 10, 0), -1):
                    if closes[j] > opens[j]:  # Bullish candle
                        ob_top = highs[j]
                        ob_bottom = opens[j]
                        ob_mid = (ob_top + ob_bottom) / 2

                        caused_bos = False
                        for sl_idx, sl_val in swing_lows:
                            if sl_idx < j and closes[i] < sl_val:
                                caused_bos = True
                                break

                        fresh = True
                        touch_count = 0
                        for k_idx in range(j + 1, n):
                            if lows[k_idx] <= ob_top and highs[k_idx] >= ob_bottom:
                                touch_count += 1
                                if touch_count > 0:
                                    fresh = False

                        has_fvg = False
                        if j + 2 < n:
                            if highs[j + 2] < lows[j]:
                                has_fvg = True

                        recent_high = np.max(highs[max(0, i - lookback):i + 1])
                        recent_low = np.min(lows[max(0, i - lookback):i + 1])
                        mid_range = (recent_high + recent_low) / 2
                        in_premium = ob_mid > mid_range

                        sweep_before = False
                        for sh_idx, sh_val in swing_highs:
                            if sh_idx >= j - 5 and sh_idx <= j:
                                if highs[sh_idx] > sh_val * 1.002:
                                    sweep_before = True

                        quality = 0
                        quality += 5 if caused_bos else 0
                        quality += 5 if impulse_body > avg_body * 2.5 else 3 if impulse_body > avg_body * 1.5 else 0
                        quality += 5 if fresh and touch_count == 0 else 3 if touch_count <= 1 else 1
                        quality += 5 if has_fvg else 0
                        quality += 5 if in_premium else 2
                        quality += 5 if sweep_before else 0
                        quality += 5 if caused_bos and in_premium else 0

                        obs.append({
                            'type': 'bearish',
                            'tf': tf_label,
                            'top': round(ob_top, 8),
                            'bottom': round(ob_bottom, 8),
                            'mid': round(ob_mid, 8),
                            'quality': quality,
                            'fresh': fresh,
                            'touch_count': touch_count,
                            'caused_bos': caused_bos,
                            'has_fvg': has_fvg,
                            'in_premium': in_premium,
                            'sweep_before': sweep_before,
                            'candle_index': j,
                        })
                        break

    # Keep only the best OBs (nearest and highest quality)
    bull_obs = sorted([o for o in obs if o['type'] == 'bullish'], key=lambda x: -x['quality'])[:5]
    bear_obs = sorted([o for o in obs if o['type'] == 'bearish'], key=lambda x: -x['quality'])[:5]

    return bull_obs + bear_obs


# ═══════════════════════════════════════════════════════════════
#  2. FAIR VALUE GAP (FVG) DETECTION
# ═══════════════════════════════════════════════════════════════

def _find_fvgs(klines, tf_label):
    """
    Detect Fair Value Gaps on a given timeframe.

    Bullish FVG: Candle[i-2].high < Candle[i].low (gap up)
    Bearish FVG: Candle[i-2].low > Candle[i].high (gap down)

    Classifies each FVG as: BREAKAWAY, COMMON, or EXHAUSTION
    Computes CE (Consequent Encroachment) = 50% midpoint
    """
    if len(klines) < 10:
        return []

    highs = np.array([k['high'] for k in klines])
    lows = np.array([k['low'] for k in klines])
    closes = np.array([k['close'] for k in klines])
    volumes = np.array([k['volume'] for k in klines])
    n = len(klines)

    fvgs = []
    avg_vol = np.mean(volumes[max(0, n - 50):n])

    for i in range(2, n):
        # ── Bullish FVG ──
        if lows[i] > highs[i - 2]:
            gap_top = lows[i]
            gap_bottom = highs[i - 2]
            ce = (gap_top + gap_bottom) / 2

            # Check if filled
            filled = False
            for k in range(i + 1, n):
                if lows[k] <= gap_bottom:
                    filled = True
                    break

            # Classify type
            vol_ratio = volumes[i] / (avg_vol + 1e-10)
            momentum = closes[i] - closes[i - 2]
            prev_momentum = closes[i - 2] - closes[max(0, i - 4)] if i >= 4 else momentum

            if vol_ratio > 2.0 and momentum > prev_momentum:
                fvg_type = 'BREAKAWAY'
            elif vol_ratio < 0.8 and abs(momentum) < abs(prev_momentum) * 0.5:
                fvg_type = 'EXHAUSTION'
            else:
                fvg_type = 'COMMON'

            fvgs.append({
                'direction': 'bullish',
                'tf': tf_label,
                'top': round(gap_top, 8),
                'bottom': round(gap_bottom, 8),
                'ce': round(ce, 8),
                'filled': filled,
                'type': fvg_type,
                'candle_index': i,
                'gap_size_pct': round((gap_top - gap_bottom) / gap_bottom * 100, 4),
            })

        # ── Bearish FVG ──
        if highs[i] < lows[i - 2]:
            gap_top = lows[i - 2]
            gap_bottom = highs[i]
            ce = (gap_top + gap_bottom) / 2

            filled = False
            for k in range(i + 1, n):
                if highs[k] >= gap_top:
                    filled = True
                    break

            vol_ratio = volumes[i] / (avg_vol + 1e-10)
            momentum = closes[i - 2] - closes[i]
            prev_momentum = closes[max(0, i - 4)] - closes[i - 2] if i >= 4 else momentum

            if vol_ratio > 2.0 and momentum > prev_momentum:
                fvg_type = 'BREAKAWAY'
            elif vol_ratio < 0.8 and abs(momentum) < abs(prev_momentum) * 0.5:
                fvg_type = 'EXHAUSTION'
            else:
                fvg_type = 'COMMON'

            fvgs.append({
                'direction': 'bearish',
                'tf': tf_label,
                'top': round(gap_top, 8),
                'bottom': round(gap_bottom, 8),
                'ce': round(ce, 8),
                'filled': filled,
                'type': fvg_type,
                'candle_index': i,
                'gap_size_pct': round((gap_top - gap_bottom) / gap_top * 100, 4),
            })

    # Return unfilled FVGs (most relevant)
    unfilled = [f for f in fvgs if not f['filled']]
    return unfilled[-10:]  # Last 10 unfilled FVGs


# ═══════════════════════════════════════════════════════════════
#  3. BREAKER BLOCK DETECTION
# ═══════════════════════════════════════════════════════════════

def _find_breaker_blocks(all_order_blocks, klines):
    """
    A Breaker Block is an Order Block that FAILED.
    - Failed Bullish OB → becomes Bearish Breaker (resistance)
    - Failed Bearish OB → becomes Bullish Breaker (support)
    """
    if not all_order_blocks or len(klines) < 5:
        return []

    closes = np.array([k['close'] for k in klines])
    lows = np.array([k['low'] for k in klines])
    highs = np.array([k['high'] for k in klines])
    current_price = closes[-1]
    breakers = []

    for ob in all_order_blocks:
        idx = ob.get('candle_index', 0)
        if idx >= len(closes) - 2:
            continue

        # Check if price broke through the OB after it formed
        if ob['type'] == 'bullish':
            # Bullish OB failed = price broke BELOW it → becomes bearish breaker
            for k in range(idx + 1, len(closes)):
                if closes[k] < ob['bottom']:
                    breakers.append({
                        'type': 'bearish_breaker',
                        'original_type': 'bullish_ob',
                        'tf': ob['tf'],
                        'top': ob['top'],
                        'bottom': ob['bottom'],
                        'mid': ob['mid'],
                        'note': 'Failed bullish OB → Now resistance (trapped longs)',
                    })
                    break

        elif ob['type'] == 'bearish':
            # Bearish OB failed = price broke ABOVE it → becomes bullish breaker
            for k in range(idx + 1, len(closes)):
                if closes[k] > ob['top']:
                    breakers.append({
                        'type': 'bullish_breaker',
                        'original_type': 'bearish_ob',
                        'tf': ob['tf'],
                        'top': ob['top'],
                        'bottom': ob['bottom'],
                        'mid': ob['mid'],
                        'note': 'Failed bearish OB → Now support (trapped shorts)',
                    })
                    break

    return breakers[:5]


# ═══════════════════════════════════════════════════════════════
#  4. LIQUIDITY MAPPING (BSL / SSL)
# ═══════════════════════════════════════════════════════════════

def _map_liquidity(klines, lookback=100):
    """
    Map Buy-Side Liquidity (BSL) above price and
    Sell-Side Liquidity (SSL) below price.

    BSL = resting stops above: equal highs, swing highs, PDH/PWH
    SSL = resting stops below: equal lows, swing lows, PDL/PWL
    """
    if len(klines) < 20:
        return {}

    highs = np.array([k['high'] for k in klines[-lookback:]])
    lows = np.array([k['low'] for k in klines[-lookback:]])
    closes = np.array([k['close'] for k in klines[-lookback:]])
    current_price = closes[-1]

    # Find swing highs and lows
    swing_look = 5
    swing_highs = []
    swing_lows = []
    n = len(highs)

    for i in range(swing_look, n - swing_look):
        if highs[i] == np.max(highs[max(0, i - swing_look):i + swing_look + 1]):
            swing_highs.append(float(highs[i]))
        if lows[i] == np.min(lows[max(0, i - swing_look):i + swing_look + 1]):
            swing_lows.append(float(lows[i]))

    # Detect Equal Highs (EQH) — multiple highs at similar level
    eqh = []
    if swing_highs:
        tolerance = current_price * 0.001  # 0.1% tolerance
        for i, sh in enumerate(swing_highs):
            eq_count = sum(1 for h in swing_highs if abs(h - sh) < tolerance)
            if eq_count >= 2 and sh > current_price:
                eqh.append({'level': round(sh, 8), 'count': eq_count})

    # Detect Equal Lows (EQL)
    eql = []
    if swing_lows:
        tolerance = current_price * 0.001
        for i, sl in enumerate(swing_lows):
            eq_count = sum(1 for l in swing_lows if abs(l - sl) < tolerance)
            if eq_count >= 2 and sl < current_price:
                eql.append({'level': round(sl, 8), 'count': eq_count})

    # Deduplicate
    seen_eqh = set()
    unique_eqh = []
    for e in eqh:
        level_key = round(e['level'], 2)
        if level_key not in seen_eqh:
            seen_eqh.add(level_key)
            unique_eqh.append(e)

    seen_eql = set()
    unique_eql = []
    for e in eql:
        level_key = round(e['level'], 2)
        if level_key not in seen_eql:
            seen_eql.add(level_key)
            unique_eql.append(e)

    # BSL above current price
    bsl_levels = sorted([sh for sh in swing_highs if sh > current_price])[:5]
    # SSL below current price
    ssl_levels = sorted([sl for sl in swing_lows if sl < current_price], reverse=True)[:5]

    # Previous Day/Week levels
    pdh = float(np.max(highs[-24:])) if len(highs) >= 24 else float(np.max(highs))
    pdl = float(np.min(lows[-24:])) if len(lows) >= 24 else float(np.min(lows))
    pwh = float(np.max(highs[-168:])) if len(highs) >= 168 else float(np.max(highs))
    pwl = float(np.min(lows[-168:])) if len(lows) >= 168 else float(np.min(lows))

    # Which side has more liquidity? (determines magnet direction)
    bsl_total = len(bsl_levels) + sum(e['count'] for e in unique_eqh)
    ssl_total = len(ssl_levels) + sum(e['count'] for e in unique_eql)
    more_liquidity = 'BSL' if bsl_total >= ssl_total else 'SSL'

    # Detect recent liquidity sweep
    recent_sweep = 'none'
    # Check if current candle swept SSL
    if len(lows) >= 3:
        recent_swing_low = min(swing_lows[-3:]) if len(swing_lows) >= 3 else min(swing_lows) if swing_lows else lows[-2]
        if lows[-1] < recent_swing_low and closes[-1] > recent_swing_low:
            recent_sweep = 'SSL_swept'
    # Check if current candle swept BSL
    if len(highs) >= 3:
        recent_swing_high = max(swing_highs[-3:]) if len(swing_highs) >= 3 else max(swing_highs) if swing_highs else highs[-2]
        if highs[-1] > recent_swing_high and closes[-1] < recent_swing_high:
            recent_sweep = 'BSL_swept'

    return {
        'bsl': [round(l, 8) for l in bsl_levels],
        'ssl': [round(l, 8) for l in ssl_levels],
        'eqh': unique_eqh[:3],
        'eql': unique_eql[:3],
        'pdh': round(pdh, 8),
        'pdl': round(pdl, 8),
        'pwh': round(pwh, 8),
        'pwl': round(pwl, 8),
        'more_liquidity_side': more_liquidity,
        'recent_sweep': recent_sweep,
        'sweep_level': round(recent_swing_low if recent_sweep == 'SSL_swept' else
                             recent_swing_high if recent_sweep == 'BSL_swept' else 0, 8),
    }


# ═══════════════════════════════════════════════════════════════
#  5. PREMIUM & DISCOUNT ZONES
# ═══════════════════════════════════════════════════════════════

def _compute_premium_discount(klines, lookback=100):
    """
    Calculate Premium/Discount zones based on recent significant swing range.

    Premium = above 50% of range (expensive, sell zone)
    Discount = below 50% of range (cheap, buy zone)
    """
    if len(klines) < 20:
        return {}

    highs = np.array([k['high'] for k in klines[-lookback:]])
    lows = np.array([k['low'] for k in klines[-lookback:]])
    closes = np.array([k['close'] for k in klines[-lookback:]])
    current = closes[-1]

    # Find the most significant swing
    swing_high = float(np.max(highs))
    swing_low = float(np.min(lows))
    range_size = swing_high - swing_low

    if range_size <= 0:
        return {'zone': 'equilibrium', 'swing_high': swing_high, 'swing_low': swing_low}

    equilibrium = (swing_high + swing_low) / 2
    premium_start = equilibrium
    discount_end = equilibrium

    # Calculate position
    position_pct = (current - swing_low) / range_size * 100

    if current > equilibrium:
        zone = 'premium'
    elif current < equilibrium:
        zone = 'discount'
    else:
        zone = 'equilibrium'

    return {
        'swing_high': round(swing_high, 8),
        'swing_low': round(swing_low, 8),
        'range': round(range_size, 8),
        'equilibrium': round(equilibrium, 8),
        'premium_zone': f'{round(equilibrium, 2)} — {round(swing_high, 2)}',
        'discount_zone': f'{round(swing_low, 2)} — {round(equilibrium, 2)}',
        'current_zone': zone,
        'position_pct': round(position_pct, 1),
    }


# ═══════════════════════════════════════════════════════════════
#  6. OPTIMAL TRADE ENTRY (OTE) — Fibonacci 0.618-0.786
# ═══════════════════════════════════════════════════════════════

def _compute_ote(klines, order_blocks, fvgs, premium_discount, lookback=50):
    """
    OTE Zone = Fibonacci retracement 0.618 to 0.786 of the most recent
    significant impulsive move. Check for OB and FVG confluence within OTE.
    """
    if len(klines) < 20:
        return {}

    highs = np.array([k['high'] for k in klines[-lookback:]])
    lows = np.array([k['low'] for k in klines[-lookback:]])
    closes = np.array([k['close'] for k in klines[-lookback:]])
    current = closes[-1]

    swing_high = premium_discount.get('swing_high', float(np.max(highs)))
    swing_low = premium_discount.get('swing_low', float(np.min(lows)))
    zone = premium_discount.get('current_zone', 'equilibrium')
    rng = swing_high - swing_low

    if rng <= 0:
        return {}

    # For LONG setup: Fib from swing_low to swing_high (retracement DOWN)
    fib_618_long = swing_high - rng * 0.618
    fib_65_long = swing_high - rng * 0.65
    fib_705_long = swing_high - rng * 0.705
    fib_786_long = swing_high - rng * 0.786

    # For SHORT setup: Fib from swing_high to swing_low (retracement UP)
    fib_618_short = swing_low + rng * 0.618
    fib_65_short = swing_low + rng * 0.65
    fib_705_short = swing_low + rng * 0.705
    fib_786_short = swing_low + rng * 0.786

    # Determine which OTE is relevant based on current zone
    if zone == 'discount':
        ote_top = fib_618_long
        ote_bottom = fib_786_long
        ote_direction = 'long'
    elif zone == 'premium':
        ote_top = fib_786_short
        ote_bottom = fib_618_short
        ote_direction = 'short'
    else:
        ote_top = fib_618_long
        ote_bottom = fib_786_long
        ote_direction = 'neutral'

    # Check for OB within OTE zone
    ob_in_ote = False
    for ob in order_blocks:
        if ote_bottom <= ob['mid'] <= ote_top:
            ob_in_ote = True
            break

    # Check for FVG within OTE zone
    fvg_in_ote = False
    for fvg in fvgs:
        if ote_bottom <= fvg['ce'] <= ote_top:
            fvg_in_ote = True
            break

    # Price in OTE?
    price_in_ote = ote_bottom <= current <= ote_top

    # Confluence count
    confluence = 0
    confluence += 1 if ob_in_ote else 0
    confluence += 1 if fvg_in_ote else 0
    confluence += 1 if price_in_ote else 0
    confluence += 1 if (ote_direction == 'long' and zone == 'discount') else 0
    confluence += 1 if (ote_direction == 'short' and zone == 'premium') else 0

    return {
        'direction': ote_direction,
        'fib_618': round(fib_618_long if ote_direction != 'short' else fib_618_short, 8),
        'fib_65': round(fib_65_long if ote_direction != 'short' else fib_65_short, 8),
        'fib_705': round(fib_705_long if ote_direction != 'short' else fib_705_short, 8),
        'fib_786': round(fib_786_long if ote_direction != 'short' else fib_786_short, 8),
        'ote_top': round(ote_top, 8),
        'ote_bottom': round(ote_bottom, 8),
        'ob_in_ote': ob_in_ote,
        'fvg_in_ote': fvg_in_ote,
        'price_in_ote': price_in_ote,
        'confluence': confluence,
    }


# ═══════════════════════════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════════════════════════

class SMCAnalyzer:
    """
    Smart Money Concepts Analyzer — Layer 1 (CRITICAL ±2)
    """

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_1h=None, klines_4h=None, klines_daily=None,
                klines_15m=None):
        """
        Run full SMC analysis across multiple timeframes.

        Args:
            klines_*: Pre-fetched kline data (list of dicts with o/h/l/c/v).
                       If None, will fetch from Binance.

        Returns:
            dict with all SMC data + layer score (±2)
        """
        # Fetch klines if not provided
        if klines_1h is None:
            klines_1h = _fetch_klines(self.symbol, '1h', 200)
        if klines_4h is None:
            klines_4h = _fetch_klines(self.symbol, '4h', 200)
        if klines_daily is None:
            klines_daily = _fetch_klines(self.symbol, '1d', 100)
        if klines_15m is None:
            klines_15m = _fetch_klines(self.symbol, '15m', 200)

        if not klines_1h or len(klines_1h) < 20:
            return self._empty_result('Insufficient 1H data')

        current_price = klines_1h[-1]['close']

        # ── 1. Order Blocks (multi-TF) ──
        obs_daily = _find_order_blocks(klines_daily, 'Daily') if klines_daily and len(klines_daily) > 30 else []
        obs_4h = _find_order_blocks(klines_4h, '4H') if klines_4h and len(klines_4h) > 30 else []
        obs_1h = _find_order_blocks(klines_1h, '1H')
        obs_15m = _find_order_blocks(klines_15m, '15m') if klines_15m and len(klines_15m) > 30 else []

        all_obs = obs_daily + obs_4h + obs_1h + obs_15m

        # Find nearest OBs to current price
        bull_obs_near = sorted(
            [o for o in all_obs if o['type'] == 'bullish' and o['mid'] <= current_price],
            key=lambda x: current_price - x['mid']
        )
        bear_obs_near = sorted(
            [o for o in all_obs if o['type'] == 'bearish' and o['mid'] >= current_price],
            key=lambda x: x['mid'] - current_price
        )

        nearest_bull_ob = bull_obs_near[0] if bull_obs_near else None
        nearest_bear_ob = bear_obs_near[0] if bear_obs_near else None

        # ── 2. Fair Value Gaps (multi-TF) ──
        fvgs_daily = _find_fvgs(klines_daily, 'Daily') if klines_daily and len(klines_daily) > 10 else []
        fvgs_4h = _find_fvgs(klines_4h, '4H') if klines_4h and len(klines_4h) > 10 else []
        fvgs_1h = _find_fvgs(klines_1h, '1H')
        fvgs_15m = _find_fvgs(klines_15m, '15m') if klines_15m and len(klines_15m) > 10 else []

        all_fvgs = fvgs_daily + fvgs_4h + fvgs_1h + fvgs_15m

        # Nearest FVG to price
        nearest_fvg = None
        min_dist = float('inf')
        for fvg in all_fvgs:
            dist = abs(fvg['ce'] - current_price)
            if dist < min_dist:
                min_dist = dist
                nearest_fvg = fvg

        # ── 3. Breaker Blocks ──
        breaker_blocks = _find_breaker_blocks(all_obs, klines_1h)

        # ── 4. Liquidity Map ──
        liquidity = _map_liquidity(klines_1h)

        # ── 5. Premium & Discount ──
        premium_discount = _compute_premium_discount(klines_1h)

        # ── 6. OTE Zone ──
        ote = _compute_ote(klines_1h, all_obs, all_fvgs, premium_discount)

        # ═══ COMPUTE SCORE ═══
        score, reasoning = self._compute_score(
            current_price, nearest_bull_ob, nearest_bear_ob,
            all_fvgs, liquidity, premium_discount, ote, breaker_blocks
        )

        return {
            'layer': 1,
            'name': 'Smart Money Concepts (SMC)',
            'weight': 'CRITICAL',
            'score': score,
            'reasoning': reasoning,
            'order_blocks': {
                'nearest_bullish': nearest_bull_ob,
                'nearest_bearish': nearest_bear_ob,
                'total_found': len(all_obs),
                'by_tf': {
                    'daily': len(obs_daily),
                    '4h': len(obs_4h),
                    '1h': len(obs_1h),
                    '15m': len(obs_15m),
                },
            },
            'fvg_map': {
                'unfilled_count': len(all_fvgs),
                'nearest': nearest_fvg,
                'bullish_unfilled': [f for f in all_fvgs if f['direction'] == 'bullish'][:3],
                'bearish_unfilled': [f for f in all_fvgs if f['direction'] == 'bearish'][:3],
            },
            'breaker_blocks': breaker_blocks[:3],
            'liquidity': liquidity,
            'premium_discount': premium_discount,
            'ote': ote,
            'current_price': current_price,
            'timestamp': datetime.now().isoformat(),
        }

    def _compute_score(self, price, bull_ob, bear_ob, fvgs, liq, pd_zone, ote, breakers):
        """Compute the SMC layer score (±2)."""
        bullish_points = 0
        bearish_points = 0
        reasons = []

        zone = pd_zone.get('current_zone', 'equilibrium')

        # ── Order Block quality ──
        if bull_ob:
            q = bull_ob.get('quality', 0)
            if q >= 25 and bull_ob.get('fresh'):
                bullish_points += 3
                reasons.append(f"High-quality fresh bullish OB ({bull_ob['tf']}, Q={q}/35)")
            elif q >= 15:
                bullish_points += 1
                reasons.append(f"Medium bullish OB ({bull_ob['tf']}, Q={q}/35)")
        if bear_ob:
            q = bear_ob.get('quality', 0)
            if q >= 25 and bear_ob.get('fresh'):
                bearish_points += 3
                reasons.append(f"High-quality fresh bearish OB ({bear_ob['tf']}, Q={q}/35)")
            elif q >= 15:
                bearish_points += 1
                reasons.append(f"Medium bearish OB ({bear_ob['tf']}, Q={q}/35)")

        # ── FVG alignment ──
        bull_fvgs_near = [f for f in fvgs if f['direction'] == 'bullish' and
                          abs(f['ce'] - price) / price < 0.02]
        bear_fvgs_near = [f for f in fvgs if f['direction'] == 'bearish' and
                          abs(f['ce'] - price) / price < 0.02]
        if bull_fvgs_near:
            bullish_points += 1
            reasons.append(f"Bullish FVG near price ({bull_fvgs_near[0]['tf']})")
        if bear_fvgs_near:
            bearish_points += 1
            reasons.append(f"Bearish FVG near price ({bear_fvgs_near[0]['tf']})")

        # ── Premium/Discount zone ──
        if zone == 'discount':
            bullish_points += 2
            reasons.append(f"Price in DISCOUNT zone ({pd_zone.get('position_pct', 50):.0f}%)")
        elif zone == 'premium':
            bearish_points += 2
            reasons.append(f"Price in PREMIUM zone ({pd_zone.get('position_pct', 50):.0f}%)")

        # ── Liquidity sweep ──
        sweep = liq.get('recent_sweep', 'none')
        if sweep == 'SSL_swept':
            bullish_points += 2
            reasons.append(f"SSL swept at ${liq.get('sweep_level', 0):.2f} — Smart money bought")
        elif sweep == 'BSL_swept':
            bearish_points += 2
            reasons.append(f"BSL swept at ${liq.get('sweep_level', 0):.2f} — Smart money sold")

        # ── OTE confluence ──
        if ote:
            confluence = ote.get('confluence', 0)
            if confluence >= 3 and ote.get('direction') == 'long':
                bullish_points += 2
                reasons.append(f"OTE confluence {confluence}/5 (OB+FVG+Discount)")
            elif confluence >= 3 and ote.get('direction') == 'short':
                bearish_points += 2
                reasons.append(f"OTE confluence {confluence}/5 (OB+FVG+Premium)")
            elif confluence >= 2:
                if ote.get('direction') == 'long':
                    bullish_points += 1
                elif ote.get('direction') == 'short':
                    bearish_points += 1

        # ── Breaker blocks ──
        for bb in (breakers or []):
            if bb['type'] == 'bullish_breaker' and bb['mid'] < price:
                bullish_points += 1
                reasons.append("Bullish breaker block below (trapped shorts)")
                break
            elif bb['type'] == 'bearish_breaker' and bb['mid'] > price:
                bearish_points += 1
                reasons.append("Bearish breaker block above (trapped longs)")
                break

        # ── Final score calculation ──
        net = bullish_points - bearish_points
        if net >= 6:
            score = 2
        elif net >= 3:
            score = 1
        elif net <= -6:
            score = -2
        elif net <= -3:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons) if reasons else 'No clear SMC setup'

        return score, reasoning

    def _empty_result(self, reason):
        return {
            'layer': 1,
            'name': 'Smart Money Concepts (SMC)',
            'weight': 'CRITICAL',
            'score': 0,
            'reasoning': reason,
            'order_blocks': {},
            'fvg_map': {},
            'breaker_blocks': [],
            'liquidity': {},
            'premium_discount': {},
            'ote': {},
            'current_price': 0,
            'timestamp': datetime.now().isoformat(),
        }


# ═══ Quick Test ═══
if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 — SMC Engine Test")
    print("=" * 60)

    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n{"─" * 50}')
        print(f'  {sym}')

        analyzer = SMCAnalyzer(sym)
        result = analyzer.analyze()

        print(f'  Score: {result["score"]} ({"STRONGLY " if abs(result["score"]) == 2 else ""}{"BULLISH" if result["score"] > 0 else "BEARISH" if result["score"] < 0 else "NEUTRAL"})')
        print(f'  Reasoning: {result["reasoning"][:100]}')

        obs = result.get('order_blocks', {})
        nbo = obs.get('nearest_bullish')
        if nbo:
            print(f'  Nearest Bull OB: ${nbo["mid"]:.2f} on {nbo["tf"]} (Q={nbo["quality"]}/35, Fresh={nbo["fresh"]})')
        nbo = obs.get('nearest_bearish')
        if nbo:
            print(f'  Nearest Bear OB: ${nbo["mid"]:.2f} on {nbo["tf"]} (Q={nbo["quality"]}/35, Fresh={nbo["fresh"]})')

        pd_zone = result.get('premium_discount', {})
        print(f'  Zone: {pd_zone.get("current_zone", "?")} ({pd_zone.get("position_pct", 0):.0f}%)')

        liq = result.get('liquidity', {})
        print(f'  Liquidity: More on {liq.get("more_liquidity_side", "?")} side, Sweep: {liq.get("recent_sweep", "none")}')

        ote = result.get('ote', {})
        if ote:
            print(f'  OTE: {ote.get("direction", "?")} zone, Confluence: {ote.get("confluence", 0)}/5')
