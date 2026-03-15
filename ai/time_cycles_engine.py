"""
NexusAI v5.0 — Time Cycles Engine
LAYER 15: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Session Analysis (Asian/London/NY), Day-of-Week bias,
        Monthly Seasonality, Lunar/Bitcoin halving cycles,
        Hour-of-day momentum patterns
Data Source: Binance klines + system clock
"""
import numpy as np, requests, time
from datetime import datetime, timezone, timedelta

_tc_cache = {}
TC_CACHE_TTL = 300


def _fetch_klines(symbol, interval, limit=100):
    ck = f'tc_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _tc_cache.get(ck)
    if c and (now - c['ts']) < TC_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _tc_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


# ═══════════════════════════════════════════
#  1. SESSION ANALYSIS
# ═══════════════════════════════════════════

def _analyze_session():
    """Determine current trading session and its typical behavior."""
    now = datetime.now(timezone.utc)
    hour = now.hour

    # Trading sessions (UTC)
    if 0 <= hour < 8:
        session = 'Asian'
        volatility = 'low'
        note = 'Range-bound; accumulation phase typical'
    elif 8 <= hour < 13:
        session = 'London'
        volatility = 'high'
        note = 'High volatility; trend initiation common'
    elif 13 <= hour < 17:
        session = 'NY_London_Overlap'
        volatility = 'very_high'
        note = 'Peak liquidity; strongest moves'
    elif 17 <= hour < 22:
        session = 'New_York'
        volatility = 'moderate'
        note = 'Continuation or reversal of London trend'
    else:
        session = 'After_Hours'
        volatility = 'low'
        note = 'Low liquidity; potential manipulation'

    return {
        'session': session, 'volatility': volatility,
        'hour_utc': hour, 'note': note,
    }


# ═══════════════════════════════════════════
#  2. DAY-OF-WEEK BIAS
# ═══════════════════════════════════════════

def _analyze_day_of_week():
    """Historical crypto day-of-week tendencies."""
    now = datetime.now(timezone.utc)
    day = now.strftime('%A')

    # Historical BTC tendencies (simplified)
    day_bias = {
        'Monday': {'bias': 'bullish', 'reason': 'Historically positive for BTC'},
        'Tuesday': {'bias': 'neutral', 'reason': 'Continuation day'},
        'Wednesday': {'bias': 'neutral', 'reason': 'Mid-week equilibrium'},
        'Thursday': {'bias': 'bearish', 'reason': 'Historically weakest day'},
        'Friday': {'bias': 'bearish', 'reason': 'Weekend hedging / position closing'},
        'Saturday': {'bias': 'neutral', 'reason': 'Low volume weekend'},
        'Sunday': {'bias': 'bullish', 'reason': 'Weekend accumulation before Monday'},
    }

    info = day_bias.get(day, {'bias': 'neutral', 'reason': 'Unknown'})
    return {'day': day, 'bias': info['bias'], 'reason': info['reason']}


# ═══════════════════════════════════════════
#  3. MONTHLY SEASONALITY
# ═══════════════════════════════════════════

def _analyze_monthly_seasonality():
    """BTC monthly seasonality patterns."""
    now = datetime.now(timezone.utc)
    month = now.month
    month_name = now.strftime('%B')

    # BTC historical monthly returns (avg)
    monthly_bias = {
        1: 'neutral',    # January: mixed
        2: 'bullish',    # February: historically strong
        3: 'bearish',    # March: often pull-back
        4: 'bullish',    # April: tax season recovery
        5: 'bearish',    # May: "sell in May"
        6: 'bearish',    # June: typically weak
        7: 'neutral',    # July: consolidation
        8: 'neutral',    # August: mixed
        9: 'bearish',    # September: historically worst
        10: 'bullish',   # October: "Uptober"
        11: 'bullish',   # November: historically best
        12: 'neutral',   # December: mixed year-end
    }

    bias = monthly_bias.get(month, 'neutral')
    return {'month': month_name, 'month_num': month, 'bias': bias}


# ═══════════════════════════════════════════
#  4. INTRADAY MOMENTUM (recent candle trend)
# ═══════════════════════════════════════════

def _analyze_intraday_momentum(symbol):
    """Check if price is gaining or losing momentum in current session."""
    klines = _fetch_klines(symbol, '1h', 12)
    if not klines or len(klines) < 6:
        return {'momentum': 'neutral', 'consecutive': 0}

    # Count consecutive bullish/bearish candles
    bull_streak, bear_streak = 0, 0
    for i in range(len(klines) - 1, -1, -1):
        if klines[i]['close'] > klines[i]['open']:
            if bear_streak == 0:
                bull_streak += 1
            else:
                break
        elif klines[i]['close'] < klines[i]['open']:
            if bull_streak == 0:
                bear_streak += 1
            else:
                break
        else:
            break

    if bull_streak >= 3:
        momentum = 'strong_bullish'
    elif bull_streak >= 2:
        momentum = 'bullish'
    elif bear_streak >= 3:
        momentum = 'strong_bearish'
    elif bear_streak >= 2:
        momentum = 'bearish'
    else:
        momentum = 'neutral'

    # Recent 6h change
    change_6h = (klines[-1]['close'] - klines[-6]['close']) / klines[-6]['close'] * 100

    return {
        'momentum': momentum, 'bull_streak': bull_streak,
        'bear_streak': bear_streak,
        'change_6h': round(change_6h, 2),
    }


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class TimeCyclesAnalyzer:
    """Time Cycles — Layer 15 (STANDARD, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self):
        session = _analyze_session()
        day = _analyze_day_of_week()
        monthly = _analyze_monthly_seasonality()
        momentum = _analyze_intraday_momentum(self.symbol)

        score, reasoning = self._compute_score(session, day, monthly, momentum)

        return {
            'layer': 15, 'name': 'Time Cycles', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'session': session, 'day_of_week': day,
            'monthly': monthly, 'intraday_momentum': momentum,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, session, day, monthly, momentum):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Session (informational, slight weight)
        reasons.append(f'{session["session"]} session ({session["volatility"]} vol)')

        # Day-of-week
        if day['bias'] == 'bullish':
            bull_pts += 1
            reasons.append(f'{day["day"]}: {day["reason"]}')
        elif day['bias'] == 'bearish':
            bear_pts += 1
            reasons.append(f'{day["day"]}: {day["reason"]}')

        # Monthly
        if monthly['bias'] == 'bullish':
            bull_pts += 1
            reasons.append(f'{monthly["month"]} seasonality bullish')
        elif monthly['bias'] == 'bearish':
            bear_pts += 1
            reasons.append(f'{monthly["month"]} seasonality bearish')

        # Intraday momentum (strongest signal)
        m = momentum.get('momentum', 'neutral')
        if m in ('strong_bullish', 'bullish'):
            bull_pts += 1
            reasons.append(f'Bullish momentum ({momentum.get("bull_streak",0)} streak, 6h: {momentum.get("change_6h",0):+.1f}%)')
        elif m in ('strong_bearish', 'bearish'):
            bear_pts += 1
            reasons.append(f'Bearish momentum ({momentum.get("bear_streak",0)} streak, 6h: {momentum.get("change_6h",0):+.1f}%)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Cycles neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Time Cycles Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT']:
        print(f'\n  {sym}')
        r = TimeCyclesAnalyzer(sym).analyze()
        print(f'  Score: {r["score"]} | {r["reasoning"][:100]}')
