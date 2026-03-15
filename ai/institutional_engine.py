"""
NexusAI v5.0 — Institutional Flows Engine
LAYER 19: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Large OI changes, Whale Volume Detection, Institutional Positioning,
        Liquidation Cascade Risk, Smart Money Flow
Data Source: Binance Futures API
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_inst_cache = {}
INST_CACHE_TTL = 120


def _cached_fetch(key, url, params=None, timeout=10):
    now = time.time()
    c = _inst_cache.get(key)
    if c and (now - c['ts']) < INST_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _inst_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


# ═══════════════════════════════════════════
#  1. OPEN INTEREST FLOW
# ═══════════════════════════════════════════

def _analyze_oi_flow(symbol):
    """Institutional positioning via OI changes."""
    oi_data = _cached_fetch(f'inst_oi_{symbol}',
        'https://fapi.binance.com/futures/data/openInterestHist',
        {'symbol': symbol, 'period': '1h', 'limit': 24})

    if not oi_data or not isinstance(oi_data, list) or len(oi_data) < 6:
        return {'trend': 'unknown', 'change_pct': 0}

    oi_values = [float(o.get('sumOpenInterestValue', 0)) for o in oi_data]
    recent = oi_values[-1]
    prev_6h = oi_values[-6] if len(oi_values) >= 6 else oi_values[0]
    prev_24h = oi_values[0]

    change_6h = (recent - prev_6h) / (prev_6h + 1e-10) * 100
    change_24h = (recent - prev_24h) / (prev_24h + 1e-10) * 100

    if change_6h > 5:
        trend = 'strong_inflow'
    elif change_6h > 2:
        trend = 'inflow'
    elif change_6h < -5:
        trend = 'strong_outflow'
    elif change_6h < -2:
        trend = 'outflow'
    else:
        trend = 'stable'

    return {
        'trend': trend, 'change_6h': round(change_6h, 2),
        'change_24h': round(change_24h, 2),
        'current_oi': round(recent / 1e6, 1),  # In millions
    }


# ═══════════════════════════════════════════
#  2. TOP TRADER POSITIONING
# ═══════════════════════════════════════════

def _analyze_top_trader_positioning(symbol):
    """Top trader long/short ratio — proxy for institutional sentiment."""
    data = _cached_fetch(f'inst_top_{symbol}',
        'https://fapi.binance.com/futures/data/topLongShortPositionRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 12})

    if not data or not isinstance(data, list) or len(data) < 3:
        return {'ratio': 1.0, 'bias': 'neutral'}

    current = float(data[-1].get('longShortRatio', 1.0))
    prev = float(data[-3].get('longShortRatio', 1.0))

    if current > 1.5:
        bias = 'strong_long'
    elif current > 1.1:
        bias = 'long'
    elif current < 0.67:
        bias = 'strong_short'
    elif current < 0.9:
        bias = 'short'
    else:
        bias = 'neutral'

    change = current - prev
    if change > 0.1:
        shift = 'shifting_long'
    elif change < -0.1:
        shift = 'shifting_short'
    else:
        shift = 'stable'

    return {
        'ratio': round(current, 3), 'bias': bias,
        'shift': shift, 'change': round(change, 3),
    }


# ═══════════════════════════════════════════
#  3. TAKER BUY/SELL VOLUME
# ═══════════════════════════════════════════

def _analyze_taker_volume(symbol):
    """Taker buy vs sell volume — who is aggressive."""
    data = _cached_fetch(f'inst_taker_{symbol}',
        'https://fapi.binance.com/futures/data/takerlongshortRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 12})

    if not data or not isinstance(data, list) or len(data) < 3:
        return {'ratio': 1.0, 'aggressor': 'neutral'}

    current = float(data[-1].get('buySellRatio', 1.0))
    avg = float(np.mean([float(d.get('buySellRatio', 1.0)) for d in data]))

    if current > 1.3:
        aggressor = 'aggressive_buyers'
    elif current > 1.05:
        aggressor = 'buyers'
    elif current < 0.77:
        aggressor = 'aggressive_sellers'
    elif current < 0.95:
        aggressor = 'sellers'
    else:
        aggressor = 'balanced'

    return {
        'ratio': round(current, 3), 'avg_ratio': round(avg, 3),
        'aggressor': aggressor,
    }


# ═══════════════════════════════════════════
#  4. LIQUIDATION CASCADE RISK
# ═══════════════════════════════════════════

def _assess_liquidation_risk(symbol):
    """Estimate liquidation risk from position concentration + price proximity."""
    oi = _analyze_oi_flow(symbol)
    top = _analyze_top_trader_positioning(symbol)

    # Simple heuristic: high OI + extreme positioning = cascade risk
    oi_trend = oi.get('trend', 'stable')
    bias = top.get('bias', 'neutral')

    if oi_trend in ('strong_inflow', 'inflow') and bias in ('strong_long',):
        risk = 'high_long_liquidation'
        direction = 'bearish'  # If price drops, longs get liquidated
    elif oi_trend in ('strong_inflow', 'inflow') and bias in ('strong_short',):
        risk = 'high_short_squeeze'
        direction = 'bullish'  # If price pumps, shorts get squeezed
    else:
        risk = 'normal'
        direction = 'neutral'

    return {'risk': risk, 'direction': direction}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class InstitutionalFlowsAnalyzer:
    """Institutional Flows — Layer 19 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        oi = _analyze_oi_flow(self.symbol)
        top_traders = _analyze_top_trader_positioning(self.symbol)
        taker = _analyze_taker_volume(self.symbol)
        liq_risk = _assess_liquidation_risk(self.symbol)

        score, reasoning = self._compute_score(oi, top_traders, taker, liq_risk)

        return {
            'layer': 19, 'name': 'Institutional Flows', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'oi_flow': oi, 'top_traders': top_traders,
            'taker_volume': taker, 'liquidation_risk': liq_risk,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, oi, top, taker, liq):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # OI flow
        oi_t = oi.get('trend', 'stable')
        if oi_t in ('strong_inflow', 'inflow'):
            reasons.append(f'OI inflow +{oi.get("change_6h",0):.1f}% (6h)')

        # Top trader positioning
        tb = top.get('bias', 'neutral')
        if tb in ('strong_long', 'long'):
            bull_pts += 1
            reasons.append(f'Top traders long (ratio {top.get("ratio",1):.2f})')
        elif tb in ('strong_short', 'short'):
            bear_pts += 1
            reasons.append(f'Top traders short (ratio {top.get("ratio",1):.2f})')

        # Shift direction
        if top.get('shift') == 'shifting_long':
            bull_pts += 1
            reasons.append(f'Institutions shifting long ({top.get("change",0):+.3f})')
        elif top.get('shift') == 'shifting_short':
            bear_pts += 1
            reasons.append(f'Institutions shifting short ({top.get("change",0):+.3f})')

        # Taker volume
        ag = taker.get('aggressor', 'balanced')
        if ag in ('aggressive_buyers', 'buyers'):
            bull_pts += 1
            reasons.append(f'Taker buy pressure (ratio {taker.get("ratio",1):.2f})')
        elif ag in ('aggressive_sellers', 'sellers'):
            bear_pts += 1
            reasons.append(f'Taker sell pressure (ratio {taker.get("ratio",1):.2f})')

        # Liquidation risk
        ld = liq.get('direction', 'neutral')
        if ld == 'bullish':
            bull_pts += 1
            reasons.append(f'Short squeeze risk')
        elif ld == 'bearish':
            bear_pts += 1
            reasons.append(f'Long liquidation risk')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Institutional neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Institutional Flows Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT']:
        print(f'\n  {sym}')
        r = InstitutionalFlowsAnalyzer(sym).analyze()
        print(f'  Score: {r["score"]} | {r["reasoning"][:100]}')
