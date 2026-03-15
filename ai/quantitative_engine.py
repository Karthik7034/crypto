"""
NexusAI v5.0 — Quantitative & Statistical Engine
LAYER 18: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Z-Score Analysis, Return Distribution, Volatility Regime,
        Autocorrelation, Historical Percentile Rank
Data Source: Binance klines
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_qs_cache = {}
QS_CACHE_TTL = 300


def _fetch_klines(symbol, interval, limit=200):
    ck = f'qs_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _qs_cache.get(ck)
    if c and (now - c['ts']) < QS_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _qs_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


# ═══════════════════════════════════════════
#  1. Z-SCORE ANALYSIS
# ═══════════════════════════════════════════

def _compute_zscore(closes, lookback=50):
    """Price Z-Score: how many std devs from mean."""
    if len(closes) < lookback:
        return {'zscore': 0, 'signal': 'neutral'}
    window = closes[-lookback:]
    mean = float(np.mean(window))
    std = float(np.std(window))
    if std == 0:
        return {'zscore': 0, 'signal': 'neutral'}
    zscore = (closes[-1] - mean) / std

    if zscore > 2.0:
        signal = 'extreme_high'
    elif zscore > 1.5:
        signal = 'high'
    elif zscore < -2.0:
        signal = 'extreme_low'
    elif zscore < -1.5:
        signal = 'low'
    else:
        signal = 'neutral'

    return {'zscore': round(zscore, 2), 'signal': signal, 'mean': round(mean, 2)}


# ═══════════════════════════════════════════
#  2. RETURN DISTRIBUTION
# ═══════════════════════════════════════════

def _analyze_return_distribution(closes):
    """Analyze the distribution of recent returns."""
    if len(closes) < 30:
        return {'skew': 0, 'kurtosis': 0, 'signal': 'neutral'}

    returns = np.diff(np.log(closes[-50:]))  # Log returns
    if len(returns) < 20:
        return {'skew': 0, 'kurtosis': 0, 'signal': 'neutral'}

    mean_ret = float(np.mean(returns))
    std_ret = float(np.std(returns))
    if std_ret == 0:
        return {'skew': 0, 'kurtosis': 0, 'signal': 'neutral'}

    # Skewness
    skew = float(np.mean(((returns - mean_ret) / std_ret) ** 3))
    # Kurtosis (excess)
    kurt = float(np.mean(((returns - mean_ret) / std_ret) ** 4)) - 3

    if skew > 0.5:
        signal = 'positive_skew'  # Right tail heavy = bullish
    elif skew < -0.5:
        signal = 'negative_skew'  # Left tail heavy = bearish
    else:
        signal = 'normal'

    return {
        'skew': round(skew, 3), 'kurtosis': round(kurt, 3),
        'mean_return': round(mean_ret * 100, 4),
        'volatility': round(std_ret * 100, 4),
        'signal': signal,
    }


# ═══════════════════════════════════════════
#  3. VOLATILITY REGIME
# ═══════════════════════════════════════════

def _analyze_volatility_regime(closes):
    """Detect current volatility regime relative to historical."""
    if len(closes) < 50:
        return {'regime': 'normal', 'percentile': 50}

    returns = np.diff(np.log(closes))
    # Rolling 14-period realized vol
    recent_vol = float(np.std(returns[-14:]))
    all_vols = [float(np.std(returns[i-14:i])) for i in range(14, len(returns))]

    if not all_vols:
        return {'regime': 'normal', 'percentile': 50}

    percentile = float(np.sum(np.array(all_vols) < recent_vol) / len(all_vols) * 100)

    if percentile > 90:
        regime = 'extreme_high'
    elif percentile > 70:
        regime = 'high'
    elif percentile < 10:
        regime = 'extreme_low'
    elif percentile < 30:
        regime = 'low'
    else:
        regime = 'normal'

    return {
        'regime': regime, 'percentile': round(percentile, 0),
        'recent_vol': round(recent_vol * 100, 4),
    }


# ═══════════════════════════════════════════
#  4. HISTORICAL PERCENTILE RANK
# ═══════════════════════════════════════════

def _compute_percentile_rank(closes, lookback=100):
    """Where is current price in the historical distribution."""
    if len(closes) < lookback:
        lookback = len(closes)
    if lookback < 10:
        return {'percentile': 50, 'signal': 'neutral'}

    window = closes[-lookback:]
    current = closes[-1]
    rank = float(np.sum(np.array(window) < current) / len(window) * 100)

    if rank > 90:
        signal = 'top_decile'
    elif rank > 75:
        signal = 'upper_quartile'
    elif rank < 10:
        signal = 'bottom_decile'
    elif rank < 25:
        signal = 'lower_quartile'
    else:
        signal = 'mid_range'

    return {'percentile': round(rank, 0), 'signal': signal}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class QuantitativeAnalyzer:
    """Quantitative & Statistical — Layer 18 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        klines = _fetch_klines(self.symbol, '4h', 200)
        if not klines or len(klines) < 30:
            return {
                'layer': 18, 'name': 'Quantitative & Statistical',
                'weight': 'STANDARD', 'score': 0,
                'reasoning': 'Insufficient data',
                'timestamp': datetime.now(timezone.utc).isoformat(),
            }

        closes = np.array([k['close'] for k in klines])
        zscore = _compute_zscore(closes)
        distribution = _analyze_return_distribution(closes)
        vol_regime = _analyze_volatility_regime(closes)
        percentile = _compute_percentile_rank(closes)

        score, reasoning = self._compute_score(zscore, distribution, vol_regime, percentile)

        return {
            'layer': 18, 'name': 'Quantitative & Statistical', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'zscore': zscore, 'distribution': distribution,
            'volatility_regime': vol_regime, 'percentile_rank': percentile,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, zscore, dist, vol, pct):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Z-Score (mean reversion, 2 pts)
        zs = zscore.get('signal', 'neutral')
        if zs in ('extreme_low', 'low'):
            bull_pts += 2
            reasons.append(f'Z-score {zscore["zscore"]:+.1f} (oversold)')
        elif zs in ('extreme_high', 'high'):
            bear_pts += 2
            reasons.append(f'Z-score {zscore["zscore"]:+.1f} (overbought)')

        # Return distribution
        if dist.get('signal') == 'positive_skew':
            bull_pts += 1
            reasons.append(f'Positive skew ({dist["skew"]:.2f})')
        elif dist.get('signal') == 'negative_skew':
            bear_pts += 1
            reasons.append(f'Negative skew ({dist["skew"]:.2f})')

        # Volatility regime
        vr = vol.get('regime', 'normal')
        if vr in ('extreme_low', 'low'):
            reasons.append(f'Low vol regime ({vol.get("percentile",50):.0f}th pctl) — breakout pending')
        elif vr in ('extreme_high', 'high'):
            reasons.append(f'High vol regime ({vol.get("percentile",50):.0f}th pctl)')

        # Percentile
        ps = pct.get('signal', 'mid_range')
        if ps in ('bottom_decile', 'lower_quartile'):
            bull_pts += 1
            reasons.append(f'Price at {pct["percentile"]:.0f}th percentile (low)')
        elif ps in ('top_decile',):
            bear_pts += 1
            reasons.append(f'Price at {pct["percentile"]:.0f}th percentile (high)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Quant neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Quantitative Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT']:
        print(f'\n  {sym}')
        r = QuantitativeAnalyzer(sym).analyze()
        print(f'  Score: {r["score"]} | {r["reasoning"][:100]}')
        z = r.get('zscore', {})
        print(f'  Z={z.get("zscore",0):+.2f} | Vol={r.get("volatility_regime",{}).get("regime","?")}')
