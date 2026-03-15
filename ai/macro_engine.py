"""
NexusAI v5.0 — Macro & Correlations Engine
LAYER 13: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: DXY (Dollar Index) proxy, Gold correlation, S&P500 correlation,
        BTC Dominance, Crypto Total Market Cap trend, Cross-asset flows
Data Source: Binance pairs as proxies + public ticker data
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_macro_cache = {}
MACRO_CACHE_TTL = 300


def _cached_fetch(key, url, params=None):
    now = time.time()
    c = _macro_cache.get(key)
    if c and (now - c['ts']) < MACRO_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        _macro_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


def _fetch_klines(symbol, interval='1d', limit=30):
    ck = f'macro_klines_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _macro_cache.get(ck)
    if c and (now - c['ts']) < MACRO_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4])} for k in r.json()]
        _macro_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


# ═══════════════════════════════════════════
#  1. BTC DOMINANCE
# ═══════════════════════════════════════════

def _analyze_btc_dominance(symbol):
    """BTC dominance proxy — BTC vs ETH performance.
    Rising BTC dominance = risk-off in crypto (bearish for alts).
    Falling BTC dominance = risk-on (bullish for alts).
    """
    btc = _fetch_klines('BTCUSDT', '1d', 14)
    eth = _fetch_klines('ETHUSDT', '1d', 14)
    if not btc or not eth or len(btc) < 7 or len(eth) < 7:
        return {'trend': 'neutral', 'note': 'Insufficient data'}

    btc_perf_7d = (btc[-1]['close'] - btc[-7]['close']) / btc[-7]['close'] * 100
    eth_perf_7d = (eth[-1]['close'] - eth[-7]['close']) / eth[-7]['close'] * 100

    # If BTC outperforms ETH significantly = rising dominance
    dom_delta = btc_perf_7d - eth_perf_7d
    is_btc = 'BTC' in symbol.upper()

    if dom_delta > 3:
        trend = 'rising'
        impact = 'bullish' if is_btc else 'bearish'
    elif dom_delta < -3:
        trend = 'falling'
        impact = 'bearish' if is_btc else 'bullish'
    else:
        trend = 'stable'
        impact = 'neutral'

    return {
        'trend': trend, 'impact': impact,
        'btc_7d': round(btc_perf_7d, 2), 'eth_7d': round(eth_perf_7d, 2),
        'dom_delta': round(dom_delta, 2),
    }


# ═══════════════════════════════════════════
#  2. GOLD CORRELATION (PAXG proxy)
# ═══════════════════════════════════════════

def _analyze_gold_correlation():
    """Use PAXG/USDT as Gold proxy on Binance."""
    paxg = _fetch_klines('PAXGUSDT', '1d', 14)
    btc = _fetch_klines('BTCUSDT', '1d', 14)
    if not paxg or not btc or len(paxg) < 7 or len(btc) < 7:
        return {'gold_trend': 'unknown', 'correlation': 'unknown'}

    gold_perf = (paxg[-1]['close'] - paxg[-7]['close']) / paxg[-7]['close'] * 100
    btc_perf = (btc[-1]['close'] - btc[-7]['close']) / btc[-7]['close'] * 100

    # Simple correlation: both up or both down
    if gold_perf > 1 and btc_perf > 1:
        corr = 'positive'
    elif gold_perf < -1 and btc_perf < -1:
        corr = 'positive'
    elif (gold_perf > 1 and btc_perf < -1) or (gold_perf < -1 and btc_perf > 1):
        corr = 'negative'
    else:
        corr = 'neutral'

    gold_trend = 'rising' if gold_perf > 1 else 'falling' if gold_perf < -1 else 'flat'
    # Gold rising = inflation hedge = can be bullish for BTC
    return {
        'gold_trend': gold_trend, 'gold_7d': round(gold_perf, 2),
        'correlation': corr, 'btc_7d': round(btc_perf, 2),
    }


# ═══════════════════════════════════════════
#  3. CROSS-ASSET RISK SENTIMENT
# ═══════════════════════════════════════════

def _analyze_risk_sentiment():
    """Estimate risk-on/risk-off from multiple crypto pairs."""
    pairs = {
        'BTCUSDT': 0, 'ETHUSDT': 0, 'BNBUSDT': 0,
        'SOLUSDT': 0, 'DOGEUSDT': 0,
    }
    for pair in pairs:
        ticker = _cached_fetch(f'macro_ticker_{pair}',
            'https://api.binance.com/api/v3/ticker/24hr',
            {'symbol': pair})
        if ticker and isinstance(ticker, dict):
            change = float(ticker.get('priceChangePercent', 0))
            pairs[pair] = change

    positive = sum(1 for v in pairs.values() if v > 1)
    negative = sum(1 for v in pairs.values() if v < -1)
    avg_change = float(np.mean(list(pairs.values())))

    if positive >= 4:
        sentiment = 'risk_on'
    elif negative >= 4:
        sentiment = 'risk_off'
    elif avg_change > 2:
        sentiment = 'bullish'
    elif avg_change < -2:
        sentiment = 'bearish'
    else:
        sentiment = 'neutral'

    return {
        'sentiment': sentiment, 'avg_24h_change': round(avg_change, 2),
        'positive_count': positive, 'negative_count': negative,
        'pairs': {k: round(v, 2) for k, v in pairs.items()},
    }


# ═══════════════════════════════════════════
#  4. MACRO TREND (longer-term momentum)
# ═══════════════════════════════════════════

def _analyze_macro_trend(symbol):
    """Analyze longer-term price trend using daily data."""
    klines = _fetch_klines(symbol, '1d', 30)
    if not klines or len(klines) < 14:
        return {'trend': 'neutral', 'momentum': 0}

    closes = [k['close'] for k in klines]
    c7d = (closes[-1] - closes[-7]) / closes[-7] * 100
    c14d = (closes[-1] - closes[-14]) / closes[-14] * 100 if len(closes) >= 14 else 0
    c30d = (closes[-1] - closes[0]) / closes[0] * 100 if len(closes) >= 30 else 0

    # Momentum score
    momentum = 0
    if c7d > 3: momentum += 1
    elif c7d < -3: momentum -= 1
    if c14d > 5: momentum += 1
    elif c14d < -5: momentum -= 1
    if c30d > 10: momentum += 1
    elif c30d < -10: momentum -= 1

    if momentum >= 2:
        trend = 'strong_bullish'
    elif momentum >= 1:
        trend = 'bullish'
    elif momentum <= -2:
        trend = 'strong_bearish'
    elif momentum <= -1:
        trend = 'bearish'
    else:
        trend = 'neutral'

    return {
        'trend': trend, 'momentum': momentum,
        'change_7d': round(c7d, 2), 'change_14d': round(c14d, 2),
        'change_30d': round(c30d, 2),
    }


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class MacroCorrelationsAnalyzer:
    """Macro & Correlations — Layer 13 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        dominance = _analyze_btc_dominance(self.symbol)
        gold = _analyze_gold_correlation()
        risk = _analyze_risk_sentiment()
        macro = _analyze_macro_trend(self.symbol)

        score, reasoning = self._compute_score(dominance, gold, risk, macro)

        return {
            'layer': 13, 'name': 'Macro & Correlations', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'btc_dominance': dominance, 'gold': gold,
            'risk_sentiment': risk, 'macro_trend': macro,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, dom, gold, risk, macro):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # BTC Dominance impact (1 pt)
        if dom.get('impact') == 'bullish':
            bull_pts += 1
            reasons.append(f'BTC dom rising (+{dom.get("dom_delta",0):.1f}% vs ETH)')
        elif dom.get('impact') == 'bearish':
            bear_pts += 1
            reasons.append(f'BTC dom falling ({dom.get("dom_delta",0):.1f}% vs ETH)')

        # Gold correlation (1 pt)
        gt = gold.get('gold_trend', 'flat')
        if gt == 'rising' and gold.get('correlation') == 'positive':
            bull_pts += 1
            reasons.append(f'Gold rising +{gold.get("gold_7d",0):.1f}% (positive corr)')
        elif gt == 'falling' and gold.get('correlation') == 'positive':
            bear_pts += 1
            reasons.append(f'Gold falling {gold.get("gold_7d",0):.1f}%')

        # Risk sentiment (2 pts)
        rs = risk.get('sentiment', 'neutral')
        if rs in ('risk_on', 'bullish'):
            bull_pts += 2
            reasons.append(f'Risk-on ({risk.get("positive_count",0)}/5 positive, avg {risk.get("avg_24h_change",0):+.1f}%)')
        elif rs in ('risk_off', 'bearish'):
            bear_pts += 2
            reasons.append(f'Risk-off ({risk.get("negative_count",0)}/5 negative, avg {risk.get("avg_24h_change",0):+.1f}%)')

        # Macro momentum (2 pts)
        mt = macro.get('trend', 'neutral')
        if mt in ('strong_bullish', 'bullish'):
            bull_pts += 2
            reasons.append(f'Macro bullish (7d: {macro.get("change_7d",0):+.1f}%, 30d: {macro.get("change_30d",0):+.1f}%)')
        elif mt in ('strong_bearish', 'bearish'):
            bear_pts += 2
            reasons.append(f'Macro bearish (7d: {macro.get("change_7d",0):+.1f}%, 30d: {macro.get("change_30d",0):+.1f}%)')

        net = bull_pts - bear_pts
        score = 1 if net >= 3 else -1 if net <= -3 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Macro neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Macro & Correlations Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = MacroCorrelationsAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        mt = r.get('macro_trend', {})
        print(f'  Macro: {mt.get("trend","?")} (7d={mt.get("change_7d",0):+.1f}% 30d={mt.get("change_30d",0):+.1f}%)')
        risk = r.get('risk_sentiment', {})
        print(f'  Risk: {risk.get("sentiment","?")} (avg 24h: {risk.get("avg_24h_change",0):+.1f}%)')
