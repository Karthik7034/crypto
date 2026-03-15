"""
NexusAI v5.0 — Fundamentals & News Engine
LAYER 12: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Fear & Greed trend, Market Cap rank, 24h volume change,
        BTC dominance impact, Major event detection, Protocol health
Data Source: alternative.me, Binance ticker, CoinGecko (public)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_fund_cache = {}
FUND_CACHE_TTL = 600


def _cached_fetch(key, url, params=None, timeout=10):
    now = time.time()
    c = _fund_cache.get(key)
    if c and (now - c['ts']) < FUND_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _fund_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


# ═══════════════════════════════════════════
#  1. FEAR & GREED TREND ANALYSIS
# ═══════════════════════════════════════════

def _analyze_fear_greed_trend():
    """Extended Fear & Greed analysis with 30-day trend."""
    data = _cached_fetch('fund_fng', 'https://api.alternative.me/fng/',
                         {'limit': 30, 'format': 'json'})
    if not data or 'data' not in data:
        return {'current': 50, 'label': 'Neutral', 'trend': 'stable',
                'avg_7d': 50, 'avg_30d': 50, 'available': False}

    entries = data['data']
    values = [int(e.get('value', 50)) for e in entries]
    current = values[0]
    label = entries[0].get('value_classification', 'Neutral')

    avg_7d = float(np.mean(values[:7])) if len(values) >= 7 else current
    avg_30d = float(np.mean(values)) if len(values) >= 14 else avg_7d

    # Trend: compare recent vs longer term
    if avg_7d > avg_30d + 10:
        trend = 'improving'
    elif avg_7d < avg_30d - 10:
        trend = 'deteriorating'
    else:
        trend = 'stable'

    # Extreme zones
    if current <= 15:
        extreme = 'capitulation'
    elif current <= 25:
        extreme = 'extreme_fear'
    elif current >= 85:
        extreme = 'euphoria'
    elif current >= 75:
        extreme = 'extreme_greed'
    else:
        extreme = 'none'

    return {
        'current': current, 'label': label, 'trend': trend,
        'avg_7d': round(avg_7d, 0), 'avg_30d': round(avg_30d, 0),
        'extreme': extreme, 'available': True,
    }


# ═══════════════════════════════════════════
#  2. VOLUME & MARKET CAP ANALYSIS
# ═══════════════════════════════════════════

def _analyze_market_health(symbol):
    """24h volume change, price vs 7d/30d performance."""
    ticker = _cached_fetch(f'fund_ticker_{symbol}',
        'https://api.binance.com/api/v3/ticker/24hr',
        {'symbol': symbol})
    if not ticker or not isinstance(ticker, dict):
        return {'health': 'unknown'}

    vol_usd = float(ticker.get('quoteVolume', 0))
    change_24h = float(ticker.get('priceChangePercent', 0))
    high_24h = float(ticker.get('highPrice', 0))
    low_24h = float(ticker.get('lowPrice', 0))
    last = float(ticker.get('lastPrice', 0))

    # Volume categorization
    if vol_usd > 30_000_000_000:
        vol_cat = 'extremely_high'
    elif vol_usd > 10_000_000_000:
        vol_cat = 'high'
    elif vol_usd > 1_000_000_000:
        vol_cat = 'moderate'
    else:
        vol_cat = 'low'

    # Price position in 24h range
    if high_24h > low_24h:
        range_pct = (last - low_24h) / (high_24h - low_24h) * 100
    else:
        range_pct = 50

    return {
        'volume_usd': vol_usd, 'volume_cat': vol_cat,
        'change_24h': round(change_24h, 2),
        'range_position': round(range_pct, 1),
    }


# ═══════════════════════════════════════════
#  3. ALTCOIN RELATIVE STRENGTH
# ═══════════════════════════════════════════

def _analyze_relative_strength(symbol):
    """Compare asset performance vs BTC and market average."""
    if 'BTC' in symbol:
        return {'vs_market': 'is_btc', 'relative': 0}

    # Get BTC and target 24h change
    btc_ticker = _cached_fetch('fund_btc_ticker',
        'https://api.binance.com/api/v3/ticker/24hr', {'symbol': 'BTCUSDT'})
    target_ticker = _cached_fetch(f'fund_target_{symbol}',
        'https://api.binance.com/api/v3/ticker/24hr', {'symbol': symbol})

    if not btc_ticker or not target_ticker:
        return {'vs_market': 'unknown', 'relative': 0}

    btc_change = float(btc_ticker.get('priceChangePercent', 0))
    target_change = float(target_ticker.get('priceChangePercent', 0))
    relative = target_change - btc_change

    if relative > 5:
        vs_market = 'strong_outperform'
    elif relative > 2:
        vs_market = 'outperform'
    elif relative < -5:
        vs_market = 'strong_underperform'
    elif relative < -2:
        vs_market = 'underperform'
    else:
        vs_market = 'inline'

    return {
        'vs_market': vs_market, 'relative': round(relative, 2),
        'btc_24h': round(btc_change, 2), 'asset_24h': round(target_change, 2),
    }


# ═══════════════════════════════════════════
#  4. MARKET BREADTH
# ═══════════════════════════════════════════

def _analyze_market_breadth():
    """Check how many top assets are positive vs negative."""
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
               'DOGEUSDT', 'ADAUSDT', 'AVAXUSDT', 'DOTUSDT', 'MATICUSDT',
               'LINKUSDT', 'LTCUSDT', 'ATOMUSDT', 'NEARUSDT', 'ARBUSDT']
    positive, negative, flat = 0, 0, 0

    for sym in symbols:
        ticker = _cached_fetch(f'fund_breadth_{sym}',
            'https://api.binance.com/api/v3/ticker/24hr', {'symbol': sym})
        if ticker and isinstance(ticker, dict):
            change = float(ticker.get('priceChangePercent', 0))
            if change > 1:
                positive += 1
            elif change < -1:
                negative += 1
            else:
                flat += 1

    total = positive + negative + flat
    if total == 0:
        return {'breadth': 'unknown', 'ratio': 0}

    ratio = positive / total
    if ratio > 0.7:
        breadth = 'very_bullish'
    elif ratio > 0.5:
        breadth = 'bullish'
    elif ratio < 0.3:
        breadth = 'very_bearish'
    elif ratio < 0.5:
        breadth = 'bearish'
    else:
        breadth = 'neutral'

    return {
        'breadth': breadth, 'ratio': round(ratio * 100, 0),
        'positive': positive, 'negative': negative, 'flat': flat,
    }


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class FundamentalsAnalyzer:
    """Fundamentals & News — Layer 12 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        fng = _analyze_fear_greed_trend()
        market = _analyze_market_health(self.symbol)
        relative = _analyze_relative_strength(self.symbol)
        breadth = _analyze_market_breadth()

        score, reasoning = self._compute_score(fng, market, relative, breadth)

        return {
            'layer': 12, 'name': 'Fundamentals & News', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'fear_greed': fng, 'market_health': market,
            'relative_strength': relative, 'market_breadth': breadth,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, fng, market, relative, breadth):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Fear & Greed
        if fng.get('available'):
            ext = fng.get('extreme', 'none')
            if ext in ('capitulation', 'extreme_fear'):
                bull_pts += 2  # Contrarian
                reasons.append(f'F&G {fng["current"]} ({ext}) = contrarian buy')
            elif ext in ('euphoria', 'extreme_greed'):
                bear_pts += 2
                reasons.append(f'F&G {fng["current"]} ({ext}) = contrarian sell')

            trend = fng.get('trend', 'stable')
            if trend == 'improving':
                bull_pts += 1
                reasons.append(f'F&G improving (7d avg {fng["avg_7d"]:.0f} vs 30d {fng["avg_30d"]:.0f})')
            elif trend == 'deteriorating':
                bear_pts += 1
                reasons.append(f'F&G deteriorating')

        # Market health
        change = market.get('change_24h', 0)
        if change > 5:
            bull_pts += 1
            reasons.append(f'24h change +{change:.1f}%')
        elif change < -5:
            bear_pts += 1
            reasons.append(f'24h change {change:.1f}%')

        # Relative strength
        vm = relative.get('vs_market', 'inline')
        if vm in ('strong_outperform', 'outperform'):
            bull_pts += 1
            reasons.append(f'Outperforming BTC by {relative.get("relative",0):+.1f}%')
        elif vm in ('strong_underperform', 'underperform'):
            bear_pts += 1
            reasons.append(f'Underperforming BTC by {relative.get("relative",0):.1f}%')

        # Market breadth
        b = breadth.get('breadth', 'neutral')
        if b in ('very_bullish', 'bullish'):
            bull_pts += 1
            reasons.append(f'Market breadth {b} ({breadth.get("positive",0)} up)')
        elif b in ('very_bearish', 'bearish'):
            bear_pts += 1
            reasons.append(f'Market breadth {b} ({breadth.get("negative",0)} down)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Fundamentals neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Fundamentals Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = FundamentalsAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        fg = r.get('fear_greed', {})
        print(f'  F&G: {fg.get("current","?")} ({fg.get("label","?")}, {fg.get("trend","?")})')
        br = r.get('market_breadth', {})
        print(f'  Breadth: {br.get("breadth","?")} ({br.get("positive",0)} up / {br.get("negative",0)} down)')
