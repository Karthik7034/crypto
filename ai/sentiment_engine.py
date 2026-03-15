"""
NexusAI v5.0 — Sentiment Analysis Engine
LAYER 14: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Fear & Greed Index, Social Volume proxy, Market Momentum Sentiment,
        Volatility-based Sentiment, Contrarian Indicators
Data Source: alternative.me Fear & Greed + Binance ticker data
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_sent_cache = {}
SENT_CACHE_TTL = 600  # 10 min — sentiment data changes slowly


def _cached_fetch(key, url, params=None):
    now = time.time()
    c = _sent_cache.get(key)
    if c and (now - c['ts']) < SENT_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        _sent_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


# ═══════════════════════════════════════════
#  1. FEAR & GREED INDEX
# ═══════════════════════════════════════════

def _fetch_fear_greed():
    """Fetch crypto Fear & Greed Index from alternative.me."""
    data = _cached_fetch('fear_greed', 'https://api.alternative.me/fng/',
                          {'limit': 7, 'format': 'json'})
    if not data or 'data' not in data:
        return {'value': 50, 'label': 'Neutral', 'trend': 'stable', 'available': False}

    entries = data['data']
    current = int(entries[0].get('value', 50))
    label = entries[0].get('value_classification', 'Neutral')

    # 7-day trend
    if len(entries) >= 7:
        old = int(entries[-1].get('value', 50))
        change = current - old
        if change > 10:
            trend = 'rising'
        elif change < -10:
            trend = 'falling'
        else:
            trend = 'stable'
    else:
        trend = 'stable'
        change = 0

    # Contrarian signal
    # Extreme Fear (<20) = contrarian bullish (buy when others are fearful)
    # Extreme Greed (>80) = contrarian bearish (sell when others are greedy)
    if current <= 20:
        contrarian = 'strong_buy'
    elif current <= 35:
        contrarian = 'buy'
    elif current >= 80:
        contrarian = 'strong_sell'
    elif current >= 65:
        contrarian = 'sell'
    else:
        contrarian = 'neutral'

    return {
        'value': current, 'label': label, 'trend': trend,
        'change_7d': change if len(entries) >= 7 else 0,
        'contrarian': contrarian, 'available': True,
    }


# ═══════════════════════════════════════════
#  2. MARKET MOMENTUM SENTIMENT
# ═══════════════════════════════════════════

def _analyze_market_momentum():
    """Gauge overall market momentum from top coins' 24h changes."""
    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
               'DOGEUSDT', 'ADAUSDT', 'AVAXUSDT', 'DOTUSDT', 'LINKUSDT']
    changes = []
    for sym in symbols:
        ticker = _cached_fetch(f'sent_ticker_{sym}',
            'https://api.binance.com/api/v3/ticker/24hr',
            {'symbol': sym})
        if ticker and isinstance(ticker, dict):
            changes.append(float(ticker.get('priceChangePercent', 0)))

    if not changes:
        return {'sentiment': 'neutral', 'avg_change': 0}

    avg = float(np.mean(changes))
    positive = sum(1 for c in changes if c > 0)
    n = len(changes)

    if avg > 5:
        sentiment = 'euphoric'
    elif avg > 2:
        sentiment = 'bullish'
    elif avg > 0:
        sentiment = 'slightly_bullish'
    elif avg > -2:
        sentiment = 'slightly_bearish'
    elif avg > -5:
        sentiment = 'bearish'
    else:
        sentiment = 'panic'

    return {
        'sentiment': sentiment, 'avg_change': round(avg, 2),
        'positive_ratio': f'{positive}/{n}',
        'positive_count': positive, 'total': n,
    }


# ═══════════════════════════════════════════
#  3. VOLATILITY SENTIMENT
# ═══════════════════════════════════════════

def _analyze_volatility_sentiment(symbol):
    """High volatility + falling = fear, high vol + rising = FOMO."""
    try:
        klines = _cached_fetch(f'sent_klines_{symbol}',
            'https://api.binance.com/api/v3/klines',
            {'symbol': symbol, 'interval': '1h', 'limit': 48})
        if not klines or not isinstance(klines, list) or len(klines) < 24:
            return {'regime': 'normal', 'atr_pct': 0}

        closes = [float(k[4]) for k in klines]
        highs = [float(k[2]) for k in klines]
        lows = [float(k[3]) for k in klines]

        # ATR percentage
        trs = []
        for i in range(1, len(closes)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]),
                     abs(lows[i] - closes[i-1]))
            trs.append(tr / closes[i] * 100)

        atr_pct = float(np.mean(trs[-14:]))
        recent_change = (closes[-1] - closes[-24]) / closes[-24] * 100

        if atr_pct > 3 and recent_change < -3:
            regime = 'fear'  # High vol + crash = fear
        elif atr_pct > 3 and recent_change > 3:
            regime = 'fomo'  # High vol + rally = FOMO
        elif atr_pct < 0.5:
            regime = 'complacency'  # Very low vol = complacency
        else:
            regime = 'normal'

        return {'regime': regime, 'atr_pct': round(atr_pct, 2),
                'change_24h': round(recent_change, 2)}
    except Exception:
        return {'regime': 'normal', 'atr_pct': 0}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class SentimentAnalyzer:
    """Sentiment Analysis — Layer 14 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        fear_greed = _fetch_fear_greed()
        momentum = _analyze_market_momentum()
        volatility = _analyze_volatility_sentiment(self.symbol)

        score, reasoning = self._compute_score(fear_greed, momentum, volatility)

        return {
            'layer': 14, 'name': 'Sentiment', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'fear_greed': fear_greed,
            'market_momentum': momentum,
            'volatility_sentiment': volatility,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, fg, momentum, vol):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Fear & Greed (contrarian, 2 pts)
        if fg.get('available'):
            c = fg.get('contrarian', 'neutral')
            if c == 'strong_buy':
                bull_pts += 2
                reasons.append(f'Extreme Fear ({fg["value"]}) = contrarian BUY')
            elif c == 'buy':
                bull_pts += 1
                reasons.append(f'Fear ({fg["value"]}) = contrarian bullish')
            elif c == 'strong_sell':
                bear_pts += 2
                reasons.append(f'Extreme Greed ({fg["value"]}) = contrarian SELL')
            elif c == 'sell':
                bear_pts += 1
                reasons.append(f'Greed ({fg["value"]}) = contrarian bearish')
            else:
                reasons.append(f'F&G: {fg["value"]} ({fg["label"]})')

        # Market momentum (1 pt)
        ms = momentum.get('sentiment', 'neutral')
        if ms in ('euphoric', 'bullish'):
            # Trend-following: market momentum is bullish
            bull_pts += 1
            reasons.append(f'Market bullish ({momentum.get("positive_ratio","?")}, avg {momentum.get("avg_change",0):+.1f}%)')
        elif ms in ('panic', 'bearish'):
            bear_pts += 1
            reasons.append(f'Market bearish (avg {momentum.get("avg_change",0):+.1f}%)')

        # Volatility regime (1 pt)
        vr = vol.get('regime', 'normal')
        if vr == 'fear':
            bull_pts += 1  # Contrarian: fear = opportunity
            reasons.append(f'Vol fear regime (ATR {vol.get("atr_pct",0):.1f}%, 24h {vol.get("change_24h",0):+.1f}%)')
        elif vr == 'fomo':
            bear_pts += 1  # Contrarian: FOMO = top risk
            reasons.append(f'FOMO regime (ATR {vol.get("atr_pct",0):.1f}%, 24h {vol.get("change_24h",0):+.1f}%)')
        elif vr == 'complacency':
            reasons.append(f'Low vol complacency (ATR {vol.get("atr_pct",0):.1f}%)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Sentiment neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Sentiment Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = SentimentAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        fg = r.get('fear_greed', {})
        print(f'  F&G: {fg.get("value","?")} ({fg.get("label","?")}), contrarian={fg.get("contrarian","?")}')
        mom = r.get('market_momentum', {})
        print(f'  Momentum: {mom.get("sentiment","?")} ({mom.get("positive_ratio","?")}, avg {mom.get("avg_change",0):+.1f}%)')
        vol = r.get('volatility_sentiment', {})
        print(f'  Vol regime: {vol.get("regime","?")} (ATR {vol.get("atr_pct",0):.1f}%)')
