"""
NexusAI v5.0 — Support/Resistance & Supply-Demand Engine
LAYER 5: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Dynamic S&R, Supply/Demand Zones, Fibonacci Levels, Pivot Points,
        Liquidity Pools, Multi-Timeframe Confluence
Data Source: Binance klines (no API key needed)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_sr_cache = {}
SR_CACHE_TTL = 180


def _fetch_klines(symbol, interval, limit=200):
    ck = f'sr_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _sr_cache.get(ck)
    if c and (now - c['ts']) < SR_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _sr_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [sr] fetch err {symbol} {interval}: {e}')
        return []


# ═══════════════════════════════════════════
#  1. SWING-BASED SUPPORT & RESISTANCE
# ═══════════════════════════════════════════

def _find_swing_levels(highs, lows, lookback=5):
    """Find swing highs and lows as S&R levels."""
    n = len(highs)
    resistances, supports = [], []
    for i in range(lookback, n - lookback):
        if highs[i] == np.max(highs[max(0, i - lookback):i + lookback + 1]):
            resistances.append({'price': float(highs[i]), 'index': i, 'touches': 1})
        if lows[i] == np.min(lows[max(0, i - lookback):i + lookback + 1]):
            supports.append({'price': float(lows[i]), 'index': i, 'touches': 1})
    return resistances, supports


def _cluster_levels(levels, tolerance_pct=0.5):
    """Cluster nearby levels — levels that are within tolerance% of each other."""
    if not levels:
        return []
    sorted_lvls = sorted(levels, key=lambda x: x['price'])
    clusters = []
    current_cluster = [sorted_lvls[0]]
    for i in range(1, len(sorted_lvls)):
        if abs(sorted_lvls[i]['price'] - current_cluster[-1]['price']) / current_cluster[-1]['price'] * 100 < tolerance_pct:
            current_cluster.append(sorted_lvls[i])
        else:
            avg_price = np.mean([l['price'] for l in current_cluster])
            clusters.append({
                'price': round(float(avg_price), 8),
                'touches': len(current_cluster),
                'strength': 'strong' if len(current_cluster) >= 3 else 'moderate' if len(current_cluster) >= 2 else 'weak',
            })
            current_cluster = [sorted_lvls[i]]
    if current_cluster:
        avg_price = np.mean([l['price'] for l in current_cluster])
        clusters.append({
            'price': round(float(avg_price), 8),
            'touches': len(current_cluster),
            'strength': 'strong' if len(current_cluster) >= 3 else 'moderate' if len(current_cluster) >= 2 else 'weak',
        })
    return clusters


# ═══════════════════════════════════════════
#  2. SUPPLY & DEMAND ZONES
# ═══════════════════════════════════════════

def _detect_supply_demand_zones(opens, highs, lows, closes, volumes):
    """Detect supply and demand zones from strong moves with volume."""
    n = len(closes)
    zones = {'demand': [], 'supply': []}
    if n < 10:
        return zones
    avg_vol = float(np.mean(volumes))
    for i in range(2, n - 1):
        body = abs(closes[i] - opens[i])
        rng = highs[i] - lows[i]
        if rng == 0:
            continue
        body_pct = body / rng
        # Strong bullish candle with volume = demand zone below
        if closes[i] > opens[i] and body_pct > 0.6 and volumes[i] > avg_vol * 1.5:
            zone_top = min(opens[i], closes[i])
            zone_bot = lows[i]
            if zone_top - zone_bot > 0:
                zones['demand'].append({
                    'top': round(float(zone_top), 8),
                    'bottom': round(float(zone_bot), 8),
                    'volume_ratio': round(float(volumes[i] / avg_vol), 1),
                    'index': i,
                })
        # Strong bearish candle with volume = supply zone above
        elif closes[i] < opens[i] and body_pct > 0.6 and volumes[i] > avg_vol * 1.5:
            zone_top = highs[i]
            zone_bot = max(opens[i], closes[i])
            if zone_top - zone_bot > 0:
                zones['supply'].append({
                    'top': round(float(zone_top), 8),
                    'bottom': round(float(zone_bot), 8),
                    'volume_ratio': round(float(volumes[i] / avg_vol), 1),
                    'index': i,
                })
    # Keep only the 5 most recent of each
    zones['demand'] = zones['demand'][-5:]
    zones['supply'] = zones['supply'][-5:]
    return zones


# ═══════════════════════════════════════════
#  3. FIBONACCI RETRACEMENTS
# ═══════════════════════════════════════════

FIB_LEVELS = [0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0]

def _compute_fibonacci(highs, lows, closes, lookback=50):
    """Compute Fibonacci retracement levels from recent swing high/low."""
    if len(highs) < lookback:
        return {'levels': [], 'nearest': None, 'distance_pct': 0}
    recent_h = highs[-lookback:]
    recent_l = lows[-lookback:]
    swing_high = float(np.max(recent_h))
    swing_low = float(np.min(recent_l))
    diff = swing_high - swing_low
    if diff == 0:
        return {'levels': [], 'nearest': None, 'distance_pct': 0}
    current = float(closes[-1])
    # Determine direction: if price is closer to low → uptrend retracement
    is_uptrend = current > (swing_high + swing_low) / 2
    levels = []
    for fib in FIB_LEVELS:
        if is_uptrend:
            price = swing_high - diff * fib  # Retracement from high
        else:
            price = swing_low + diff * fib  # Retracement from low
        levels.append({'fib': fib, 'price': round(price, 8)})
    # Find nearest Fib level
    nearest = min(levels, key=lambda l: abs(l['price'] - current))
    dist_pct = (current - nearest['price']) / nearest['price'] * 100 if nearest['price'] > 0 else 0
    return {
        'levels': levels,
        'swing_high': round(swing_high, 8),
        'swing_low': round(swing_low, 8),
        'nearest': nearest,
        'distance_pct': round(dist_pct, 3),
        'trend': 'up' if is_uptrend else 'down',
    }


# ═══════════════════════════════════════════
#  4. PIVOT POINTS (Traditional)
# ═══════════════════════════════════════════

def _compute_pivots(highs, lows, closes):
    """Compute traditional pivot points from the previous period."""
    if len(highs) < 2:
        return {'pp': 0, 'r1': 0, 'r2': 0, 'r3': 0, 's1': 0, 's2': 0, 's3': 0}
    h = float(highs[-2])
    l = float(lows[-2])
    c = float(closes[-2])
    pp = (h + l + c) / 3
    r1 = 2 * pp - l
    s1 = 2 * pp - h
    r2 = pp + (h - l)
    s2 = pp - (h - l)
    r3 = h + 2 * (pp - l)
    s3 = l - 2 * (h - pp)
    current = float(closes[-1])
    if current > r1:
        position = 'above_R1'
    elif current > pp:
        position = 'above_PP'
    elif current > s1:
        position = 'below_PP'
    else:
        position = 'below_S1'
    return {
        'pp': round(pp, 8), 'r1': round(r1, 8), 'r2': round(r2, 8), 'r3': round(r3, 8),
        's1': round(s1, 8), 's2': round(s2, 8), 's3': round(s3, 8),
        'position': position,
    }


# ═══════════════════════════════════════════
#  5. MULTI-TF CONFLUENCE
# ═══════════════════════════════════════════

def _check_confluence(price, sr_1h, sr_4h, fib, pivots, sd_zones, tolerance_pct=0.5):
    """Check how many S&R sources converge near current price."""
    confluence = 0
    near_levels = []
    tol = price * tolerance_pct / 100

    # Check 1H S&R
    for lvl in sr_1h.get('resistances', []) + sr_1h.get('supports', []):
        if abs(lvl['price'] - price) < tol:
            confluence += 1
            near_levels.append(f"1H S/R @ {lvl['price']:.2f}")

    # Check 4H S&R
    for lvl in sr_4h.get('resistances', []) + sr_4h.get('supports', []):
        if abs(lvl['price'] - price) < tol:
            confluence += 1
            near_levels.append(f"4H S/R @ {lvl['price']:.2f}")

    # Check Fibonacci
    if fib.get('nearest') and abs(fib['nearest']['price'] - price) < tol:
        confluence += 1
        near_levels.append(f"Fib {fib['nearest']['fib']:.3f}")

    # Check Pivot
    pp = pivots.get('pp', 0)
    if pp and abs(pp - price) < tol:
        confluence += 1
        near_levels.append(f"Pivot PP")

    # Check S&D zones
    for z in sd_zones.get('demand', []):
        if z['bottom'] <= price <= z['top'] * 1.005:
            confluence += 1
            near_levels.append(f"Demand zone")
    for z in sd_zones.get('supply', []):
        if z['bottom'] * 0.995 <= price <= z['top']:
            confluence += 1
            near_levels.append(f"Supply zone")

    return confluence, near_levels[:5]


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class SupportResistanceAnalyzer:
    """S&R / Supply-Demand / Fibonacci — Layer 5 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_1h=None, klines_4h=None):
        if klines_1h is None:
            klines_1h = _fetch_klines(self.symbol, '1h', 200)
        if klines_4h is None:
            klines_4h = _fetch_klines(self.symbol, '4h', 100)

        results = {'1H': {}, '4H': {}}
        for label, klines in [('1H', klines_1h), ('4H', klines_4h)]:
            if not klines or len(klines) < 20:
                continue
            opens = np.array([k['open'] for k in klines])
            highs = np.array([k['high'] for k in klines])
            lows = np.array([k['low'] for k in klines])
            closes = np.array([k['close'] for k in klines])
            vols = np.array([k['volume'] for k in klines])

            raw_res, raw_sup = _find_swing_levels(highs, lows)
            res_clustered = _cluster_levels(raw_res)
            sup_clustered = _cluster_levels(raw_sup)
            sd_zones = _detect_supply_demand_zones(opens, highs, lows, closes, vols)
            fib = _compute_fibonacci(highs, lows, closes)
            pivots = _compute_pivots(highs, lows, closes)

            results[label] = {
                'resistances': res_clustered, 'supports': sup_clustered,
                'sd_zones': sd_zones, 'fibonacci': fib, 'pivots': pivots,
            }

        # Current price
        price = float(klines_1h[-1]['close']) if klines_1h else 0

        # Confluence check
        confl_count, confl_levels = _check_confluence(
            price,
            results.get('1H', {}), results.get('4H', {}),
            results.get('1H', {}).get('fibonacci', {}),
            results.get('1H', {}).get('pivots', {}),
            results.get('1H', {}).get('sd_zones', {}),
        )

        score, reasoning = self._compute_score(price, results, confl_count, confl_levels)

        return {
            'layer': 5, 'name': 'S&R / Supply-Demand / Fib', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'price': round(price, 8),
            'resistances_1h': results.get('1H', {}).get('resistances', [])[:5],
            'supports_1h': results.get('1H', {}).get('supports', [])[:5],
            'resistances_4h': results.get('4H', {}).get('resistances', [])[:5],
            'supports_4h': results.get('4H', {}).get('supports', [])[:5],
            'supply_zones': results.get('1H', {}).get('sd_zones', {}).get('supply', []),
            'demand_zones': results.get('1H', {}).get('sd_zones', {}).get('demand', []),
            'fibonacci': results.get('4H', {}).get('fibonacci', {}),
            'pivots': results.get('1H', {}).get('pivots', {}),
            'confluence_count': confl_count,
            'confluence_levels': confl_levels,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, price, results, confl_count, confl_levels):
        bull_pts, bear_pts = 0, 0
        reasons = []

        for tf_label in ['1H', '4H']:
            data = results.get(tf_label, {})
            if not data:
                continue
            w = 1.5 if tf_label == '4H' else 1.0

            # Near support = bullish bounce opportunity
            supports = data.get('supports', [])
            for s in supports:
                dist = (price - s['price']) / price * 100
                if 0 < dist < 1.0:  # Within 1% above support
                    pts = 2 if s['strength'] == 'strong' else 1
                    bull_pts += int(pts * w)
                    reasons.append(f'Near {tf_label} support @ {s["price"]:.2f} ({s["strength"]})')
                    break

            # Near resistance = bearish rejection risk
            resistances = data.get('resistances', [])
            for r in resistances:
                dist = (r['price'] - price) / price * 100
                if 0 < dist < 1.0:  # Within 1% below resistance
                    pts = 2 if r['strength'] == 'strong' else 1
                    bear_pts += int(pts * w)
                    reasons.append(f'Near {tf_label} resistance @ {r["price"]:.2f} ({r["strength"]})')
                    break

            # Fibonacci level proximity
            fib = data.get('fibonacci', {})
            if fib.get('nearest'):
                fib_dist = abs(fib.get('distance_pct', 999))
                if fib_dist < 0.3:
                    fib_val = fib['nearest']['fib']
                    if fib_val in (0.618, 0.5):  # Golden zone
                        if fib.get('trend') == 'up':
                            bull_pts += 2
                            reasons.append(f'{tf_label} at Fib {fib_val} golden zone (uptrend)')
                        else:
                            bear_pts += 2
                            reasons.append(f'{tf_label} at Fib {fib_val} golden zone (downtrend)')
                    elif fib_val == 0.382:
                        bull_pts += 1
                        reasons.append(f'{tf_label} at Fib 0.382 support')

            # Demand zone = bullish
            for dz in data.get('sd_zones', {}).get('demand', []):
                if dz['bottom'] <= price <= dz['top'] * 1.005:
                    bull_pts += 2
                    reasons.append(f'{tf_label} in demand zone ({dz["volume_ratio"]:.1f}x vol)')
                    break

            # Supply zone = bearish
            for sz in data.get('sd_zones', {}).get('supply', []):
                if sz['bottom'] * 0.995 <= price <= sz['top']:
                    bear_pts += 2
                    reasons.append(f'{tf_label} in supply zone ({sz["volume_ratio"]:.1f}x vol)')
                    break

            # Pivot position
            pivots = data.get('pivots', {})
            pos = pivots.get('position', '')
            if pos == 'above_R1':
                bull_pts += 1
                reasons.append(f'{tf_label} above R1 pivot (bullish)')
            elif pos == 'below_S1':
                bear_pts += 1
                reasons.append(f'{tf_label} below S1 pivot (bearish)')

        # Confluence bonus
        if confl_count >= 3:
            reasons.append(f'High confluence ({confl_count} levels)')

        net = bull_pts - bear_pts
        if net >= 3:
            score = 1
        elif net <= -3:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons[:4]) if reasons else 'No clear S&R signal'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - S&R Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = SupportResistanceAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        print(f'  Price: {r["price"]:.2f}')
        print(f'  Supports (1H): {[s["price"] for s in r.get("supports_1h",[])[:3]]}')
        print(f'  Resistances (1H): {[r_["price"] for r_ in r.get("resistances_1h",[])[:3]]}')
        print(f'  Confluence: {r["confluence_count"]} levels')
