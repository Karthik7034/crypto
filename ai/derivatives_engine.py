"""
NexusAI v5.0 — Derivatives & Funding Engine
LAYER 9: CRITICAL (Score: +2 / +1 / 0 / -1 / -2)
Covers: Funding Rate, Open Interest, Long/Short Ratio, Liquidations, Basis
Data Source: Binance Futures API (no API key needed for public endpoints)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_deriv_cache = {}
DERIV_CACHE_TTL = 120

def _fetch_json(url, params=None):
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return None

def _cached_fetch(key, url, params=None):
    now = time.time()
    c = _deriv_cache.get(key)
    if c and (now - c['ts']) < DERIV_CACHE_TTL:
        return c['data']
    data = _fetch_json(url, params)
    if data is not None:
        _deriv_cache[key] = {'data': data, 'ts': now}
    return data


# ═══════════════════════════════════════════
#  1. FUNDING RATE ANALYSIS
# ═══════════════════════════════════════════

def _analyze_funding(symbol):
    """Analyze current and historical funding rates."""
    # Current funding
    data = _cached_fetch(f'fund_{symbol}',
        'https://fapi.binance.com/fapi/v1/premiumIndex',
        {'symbol': symbol})
    if not data:
        return {'rate': 0, 'bias': 'neutral', 'extreme': False}

    rate = float(data.get('lastFundingRate', 0))
    mark = float(data.get('markPrice', 0))

    # Historical funding (last 10)
    hist = _cached_fetch(f'fund_hist_{symbol}',
        'https://fapi.binance.com/fapi/v1/fundingRate',
        {'symbol': symbol, 'limit': 10})
    avg_rate = rate
    if hist and isinstance(hist, list) and len(hist) > 0:
        rates = [float(h.get('fundingRate', 0)) for h in hist]
        avg_rate = np.mean(rates)

    # Interpret
    extreme_positive = rate > 0.001  # >0.1% = very greedy longs
    extreme_negative = rate < -0.001  # <-0.1% = very greedy shorts
    if extreme_positive:
        bias = 'bearish'  # Contrarian: extreme longs = reversal risk
    elif extreme_negative:
        bias = 'bullish'  # Contrarian: extreme shorts = squeeze risk
    elif rate > 0.0003:
        bias = 'slightly_bearish'
    elif rate < -0.0003:
        bias = 'slightly_bullish'
    else:
        bias = 'neutral'

    return {
        'rate': round(rate * 100, 4),  # as percentage
        'rate_raw': rate,
        'avg_rate': round(float(avg_rate) * 100, 4),
        'bias': bias,
        'extreme': extreme_positive or extreme_negative,
        'mark_price': mark,
    }


# ═══════════════════════════════════════════
#  2. OPEN INTEREST ANALYSIS
# ═══════════════════════════════════════════

def _analyze_open_interest(symbol):
    """Analyze OI changes — rising OI + rising price = trend confirmation."""
    data = _cached_fetch(f'oi_{symbol}',
        'https://fapi.binance.com/fapi/v1/openInterest',
        {'symbol': symbol})
    if not data:
        return {'oi': 0, 'trend': 'neutral'}

    current_oi = float(data.get('openInterest', 0))

    # OI history (use klines as proxy — no direct OI history without key)
    # We'll use the current OI value and mark price for USD value
    funding = _deriv_cache.get(f'fund_{symbol}', {}).get('data', {})
    mark = float(funding.get('markPrice', 0)) if isinstance(funding, dict) else 0
    oi_usd = current_oi * mark if mark > 0 else 0

    return {
        'oi': current_oi,
        'oi_usd': round(oi_usd, 0),
        'trend': 'neutral',  # Would need historical OI to determine trend
    }


# ═══════════════════════════════════════════
#  3. LONG/SHORT RATIO
# ═══════════════════════════════════════════

def _analyze_ls_ratio(symbol):
    """Top trader long/short ratio — crowded positioning = reversal risk."""
    # Top trader accounts
    acct = _cached_fetch(f'ls_acct_{symbol}',
        'https://fapi.binance.com/futures/data/topLongShortAccountRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 5})
    # Top trader positions
    pos = _cached_fetch(f'ls_pos_{symbol}',
        'https://fapi.binance.com/futures/data/topLongShortPositionRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 5})
    # Global accounts
    glob = _cached_fetch(f'ls_glob_{symbol}',
        'https://fapi.binance.com/futures/data/globalLongShortAccountRatio',
        {'symbol': symbol, 'period': '1h', 'limit': 5})

    result = {'account_ratio': 1.0, 'position_ratio': 1.0, 'global_ratio': 1.0,
              'crowded': 'balanced', 'bias': 'neutral'}

    ratios = []
    if acct and isinstance(acct, list) and len(acct) > 0:
        r = float(acct[-1].get('longShortRatio', 1.0))
        result['account_ratio'] = round(r, 3)
        ratios.append(r)
    if pos and isinstance(pos, list) and len(pos) > 0:
        r = float(pos[-1].get('longShortRatio', 1.0))
        result['position_ratio'] = round(r, 3)
        ratios.append(r)
    if glob and isinstance(glob, list) and len(glob) > 0:
        r = float(glob[-1].get('longShortRatio', 1.0))
        result['global_ratio'] = round(r, 3)
        ratios.append(r)

    if ratios:
        avg_ratio = float(np.mean(ratios))
        if avg_ratio > 2.0:
            result['crowded'] = 'extreme_longs'
            result['bias'] = 'bearish'
        elif avg_ratio > 1.5:
            result['crowded'] = 'longs'
            result['bias'] = 'slightly_bearish'
        elif avg_ratio < 0.5:
            result['crowded'] = 'extreme_shorts'
            result['bias'] = 'bullish'
        elif avg_ratio < 0.67:
            result['crowded'] = 'shorts'
            result['bias'] = 'slightly_bullish'
        result['avg_ratio'] = round(avg_ratio, 3)

    return result


# ═══════════════════════════════════════════
#  4. LIQUIDATION ANALYSIS
# ═══════════════════════════════════════════

def _analyze_liquidations(symbol):
    """Estimate liquidation pressure from funding + OI."""
    funding = _deriv_cache.get(f'fund_{symbol}', {}).get('data', {})
    if not isinstance(funding, dict):
        return {'pressure': 'neutral', 'side': 'none'}

    rate = float(funding.get('lastFundingRate', 0))
    # High positive funding + rising price = long liquidation risk on reversal
    # High negative funding + falling price = short squeeze risk
    if rate > 0.001:
        return {'pressure': 'high', 'side': 'longs_at_risk',
                'note': 'High funding = longs paying shorts. Reversal = cascade liquidations'}
    elif rate < -0.001:
        return {'pressure': 'high', 'side': 'shorts_at_risk',
                'note': 'Negative funding = shorts paying longs. Rally = short squeeze'}
    return {'pressure': 'low', 'side': 'none'}


# ═══════════════════════════════════════════
#  5. BASIS / PREMIUM ANALYSIS
# ═══════════════════════════════════════════

def _analyze_basis(symbol):
    """Futures premium/discount to spot — institutional demand indicator."""
    funding = _deriv_cache.get(f'fund_{symbol}', {}).get('data', {})
    if not isinstance(funding, dict):
        return {'basis_pct': 0, 'interpretation': 'N/A'}
    mark = float(funding.get('markPrice', 0))
    index = float(funding.get('indexPrice', 0))
    if index <= 0:
        return {'basis_pct': 0, 'interpretation': 'N/A'}
    basis_pct = (mark - index) / index * 100
    if basis_pct > 0.5:
        interp = 'Strong premium = institutional demand (bullish)'
    elif basis_pct > 0.1:
        interp = 'Mild premium = healthy demand'
    elif basis_pct < -0.5:
        interp = 'Strong discount = fear/selling (bearish)'
    elif basis_pct < -0.1:
        interp = 'Mild discount = cautious positioning'
    else:
        interp = 'Flat basis = no strong directional bias'
    return {'basis_pct': round(basis_pct, 4), 'interpretation': interp,
            'mark': round(mark, 8), 'index': round(index, 8)}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class DerivativesAnalyzer:
    """Derivatives & Funding — Layer 9 (CRITICAL, +/-2)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        funding = _analyze_funding(self.symbol)
        oi = _analyze_open_interest(self.symbol)
        ls_ratio = _analyze_ls_ratio(self.symbol)
        liquidations = _analyze_liquidations(self.symbol)
        basis = _analyze_basis(self.symbol)

        score, reasoning = self._compute_score(funding, oi, ls_ratio,
                                                liquidations, basis)
        return {
            'layer': 9, 'name': 'Derivatives & Funding', 'weight': 'CRITICAL',
            'score': score, 'reasoning': reasoning,
            'funding': funding, 'open_interest': oi,
            'long_short_ratio': ls_ratio, 'liquidations': liquidations,
            'basis': basis,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, funding, oi, ls, liq, basis):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Funding rate (2 pts — contrarian)
        fb = funding.get('bias', 'neutral')
        if fb == 'bullish':
            bull_pts += 2; reasons.append(f'Negative funding {funding["rate"]:.3f}% = short squeeze setup')
        elif fb == 'bearish':
            bear_pts += 2; reasons.append(f'High funding {funding["rate"]:.3f}% = overleveraged longs')
        elif fb == 'slightly_bullish':
            bull_pts += 1; reasons.append(f'Mildly negative funding {funding["rate"]:.3f}%')
        elif fb == 'slightly_bearish':
            bear_pts += 1; reasons.append(f'Elevated funding {funding["rate"]:.3f}%')

        # L/S ratio (2 pts — contrarian)
        lsb = ls.get('bias', 'neutral')
        if lsb == 'bullish':
            bull_pts += 2; reasons.append(f'Shorts crowded (L/S={ls.get("avg_ratio",1):.2f}) = squeeze')
        elif lsb == 'bearish':
            bear_pts += 2; reasons.append(f'Longs crowded (L/S={ls.get("avg_ratio",1):.2f}) = dump risk')
        elif lsb == 'slightly_bullish':
            bull_pts += 1
        elif lsb == 'slightly_bearish':
            bear_pts += 1

        # Liquidation pressure (1 pt)
        if liq['side'] == 'shorts_at_risk':
            bull_pts += 1; reasons.append('Short liquidation risk')
        elif liq['side'] == 'longs_at_risk':
            bear_pts += 1; reasons.append('Long liquidation risk')

        # Basis (1 pt)
        bp = basis.get('basis_pct', 0)
        if bp > 0.3:
            bull_pts += 1; reasons.append(f'Futures premium +{bp:.2f}%')
        elif bp < -0.3:
            bear_pts += 1; reasons.append(f'Futures discount {bp:.2f}%')

        # Map to ±2
        net = bull_pts - bear_pts
        if net >= 4:
            score = 2
        elif net >= 2:
            score = 1
        elif net <= -4:
            score = -2
        elif net <= -2:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons[:5]) if reasons else 'Derivatives neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Derivatives Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = DerivativesAnalyzer(sym).analyze()
        s = r['score']
        label = {2:'STRONG BULL', 1:'BULLISH', 0:'NEUTRAL', -1:'BEARISH', -2:'STRONG BEAR'}.get(s, '?')
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        f = r.get('funding', {})
        print(f'  Funding: {f.get("rate",0):.4f}% ({f.get("bias","?")})')
        ls = r.get('long_short_ratio', {})
        print(f'  L/S: acct={ls.get("account_ratio","?")} pos={ls.get("position_ratio","?")} ({ls.get("crowded","?")})')
        b = r.get('basis', {})
        print(f'  Basis: {b.get("basis_pct",0):.4f}%')
