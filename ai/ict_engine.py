"""
NexusAI v5.0 — ICT (Inner Circle Trader) Concepts Engine
==========================================================
LAYER 2: CRITICAL WEIGHT (Score: +2 / +1 / 0 / -1 / -2)

Institutional-grade ICT analysis covering:
  1. Kill Zone Timing Analysis (Asian, London, NY, London Close)
  2. Judas Swing / Fake Move Detection (Asian range sweep)
  3. Power of 3 (PO3) / AMD (Accumulation → Manipulation → Distribution)
  4. Market Maker Buy/Sell Model (4-phase institutional pattern)

Data Source: Binance klines + system clock (UTC)
"""

import numpy as np
import requests
import time
from datetime import datetime, timezone, timedelta

# ═══ CACHE ═══
_ict_cache: dict = {}
ICT_CACHE_TTL = 120  # 2 minutes


def _fetch_klines(symbol, interval, limit=200):
    """Fetch klines from Binance."""
    cache_key = f'ict_klines_{symbol}_{interval}_{limit}'
    now = time.time()
    cached = _ict_cache.get(cache_key)
    if cached and (now - cached['ts']) < ICT_CACHE_TTL:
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
                'ts': int(k[0]),
                'open': float(k[1]),
                'high': float(k[2]),
                'low': float(k[3]),
                'close': float(k[4]),
                'volume': float(k[5]),
                'datetime': datetime.fromtimestamp(int(k[0]) / 1000, tz=timezone.utc),
            })
        _ict_cache[cache_key] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [ict] kline fetch error {symbol} {interval}: {e}')
        return []


# ═══════════════════════════════════════════════════════════════
#  1. KILL ZONE TIMING ANALYSIS
# ═══════════════════════════════════════════════════════════════

KILL_ZONES = {
    'asian': {'start': 0, 'end': 8, 'name': 'Asian Session',
              'quality': 'low', 'description': 'Range building, liquidity accumulates'},
    'london': {'start': 7, 'end': 10, 'name': 'London Kill Zone',
               'quality': 'high', 'description': 'First big move, often fakes direction'},
    'ny': {'start': 12, 'end': 15, 'name': 'NY Kill Zone (PRIMARY)',
           'quality': 'highest', 'description': 'Highest probability window, highest volume'},
    'london_close': {'start': 15, 'end': 17, 'name': 'London Close Kill Zone',
                     'quality': 'moderate', 'description': 'Reversals, manipulation, profit-taking'},
    'late_ny': {'start': 19, 'end': 21, 'name': 'Late NY / Asian Prep',
                'quality': 'low', 'description': 'Final positioning, lower probability'},
}


def _check_kill_zone():
    """
    Determine current kill zone and trading session quality.
    """
    now_utc = datetime.now(timezone.utc)
    hour = now_utc.hour
    minute = now_utc.minute
    day_of_week = now_utc.weekday()  # 0=Mon, 6=Sun

    current_session = 'between_sessions'
    current_kz = None
    signal_timing = 'avoid'

    for kz_name, kz_info in KILL_ZONES.items():
        if kz_info['start'] <= hour < kz_info['end']:
            current_session = kz_info['name']
            current_kz = kz_name
            break

    # Signal timing assessment
    if current_kz == 'ny':
        signal_timing = 'optimal'
    elif current_kz == 'london':
        signal_timing = 'acceptable'
    elif current_kz == 'london_close':
        signal_timing = 'caution'
    elif current_kz == 'asian':
        signal_timing = 'avoid'
    elif current_kz == 'late_ny':
        signal_timing = 'caution'
    else:
        signal_timing = 'between_zones'

    # Weekend check
    is_weekend = day_of_week >= 5  # Saturday or Sunday
    if is_weekend:
        signal_timing = 'avoid'

    # Important crypto times
    crypto_events = []
    if day_of_week == 6 and hour >= 23:
        crypto_events.append('CME BTC Futures opening soon')
    if day_of_week == 4 and hour >= 20:
        crypto_events.append('CME BTC Futures closed or closing')
    if hour == 13 and minute <= 30:
        crypto_events.append('US Stock Market opening (13:30 UTC)')
    if hour == 0 and minute <= 5:
        crypto_events.append('Daily candle open')
    if day_of_week == 0 and hour == 0:
        crypto_events.append('Weekly candle open')

    return {
        'current_session': current_session,
        'kill_zone': current_kz or 'none',
        'kz_active': current_kz is not None,
        'signal_timing': signal_timing,
        'hour_utc': hour,
        'day_of_week': ['Monday', 'Tuesday', 'Wednesday', 'Thursday',
                        'Friday', 'Saturday', 'Sunday'][day_of_week],
        'is_weekend': is_weekend,
        'crypto_events': crypto_events,
        'timestamp': now_utc.isoformat(),
    }


# ═══════════════════════════════════════════════════════════════
#  2. JUDAS SWING / FAKE MOVE DETECTION
# ═══════════════════════════════════════════════════════════════

def _detect_judas_swing(klines_5m, klines_1h):
    """
    Detect Judas Swing: A fake breakout of the Asian session range
    at London or NY open that reverses.

    Steps:
    1. Define Asian session range (00:00-08:00 UTC)
    2. At London/NY open, did price break above Asian high or below Asian low?
    3. Did the breakout FAIL and reverse? → Judas Swing confirmed
    """
    if not klines_5m or len(klines_5m) < 50:
        return {'status': 'insufficient_data', 'asian_high': 0, 'asian_low': 0}

    now_utc = datetime.now(timezone.utc)
    today_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)

    # Find today's Asian session candles (00:00-08:00 UTC)
    asian_candles = []
    for k in klines_5m:
        if 'datetime' not in k:
            continue
        dt = k['datetime']
        if dt.date() == now_utc.date() and 0 <= dt.hour < 8:
            asian_candles.append(k)

    # Fallback: if no today candles, use yesterday
    if not asian_candles:
        yesterday = now_utc - timedelta(days=1)
        for k in klines_5m:
            if 'datetime' not in k:
                continue
            dt = k['datetime']
            if dt.date() == yesterday.date() and 0 <= dt.hour < 8:
                asian_candles.append(k)

    if not asian_candles:
        return {'status': 'no_asian_data', 'asian_high': 0, 'asian_low': 0}

    asian_high = max(k['high'] for k in asian_candles)
    asian_low = min(k['low'] for k in asian_candles)
    asian_range = asian_high - asian_low

    # Find post-Asian candles (London and/or NY)
    post_asian = []
    for k in klines_5m:
        if 'datetime' not in k:
            continue
        dt = k['datetime']
        if dt.date() == now_utc.date() and dt.hour >= 7:
            post_asian.append(k)

    if not post_asian:
        return {
            'status': 'not_yet',
            'asian_high': round(asian_high, 8),
            'asian_low': round(asian_low, 8),
            'asian_range': round(asian_range, 8),
        }

    # Check for fake breakout above Asian High
    broke_above = False
    reversed_from_above = False
    above_wick_price = 0

    for k in post_asian:
        if k['high'] > asian_high:
            broke_above = True
            above_wick_price = max(above_wick_price, k['high'])
        if broke_above and k['close'] < asian_high:
            reversed_from_above = True

    # Check for fake breakout below Asian Low
    broke_below = False
    reversed_from_below = False
    below_wick_price = 0

    for k in post_asian:
        if k['low'] < asian_low:
            broke_below = True
            below_wick_price = min(below_wick_price, k['low']) if below_wick_price > 0 else k['low']
        if broke_below and k['close'] > asian_low:
            reversed_from_below = True

    # Determine Judas Swing status
    current_price = post_asian[-1]['close'] if post_asian else klines_5m[-1]['close']
    status = 'no_judas_today'
    fake_direction = 'none'
    real_direction = 'unclear'

    if broke_above and reversed_from_above and current_price < asian_high:
        status = 'bullish_judas'  # Faked UP → real direction is DOWN
        fake_direction = 'up'
        real_direction = 'down'
    elif broke_below and reversed_from_below and current_price > asian_low:
        status = 'bearish_judas'  # Faked DOWN → real direction is UP
        fake_direction = 'down'
        real_direction = 'up'
    elif broke_above and not reversed_from_above:
        status = 'breakout_above_holding'
        real_direction = 'up'
    elif broke_below and not reversed_from_below:
        status = 'breakout_below_holding'
        real_direction = 'down'
    elif not broke_above and not broke_below:
        status = 'ranging_in_asian'

    return {
        'status': status,
        'asian_high': round(asian_high, 8),
        'asian_low': round(asian_low, 8),
        'asian_range': round(asian_range, 8),
        'broke_above': broke_above,
        'broke_below': broke_below,
        'reversed_from_above': reversed_from_above,
        'reversed_from_below': reversed_from_below,
        'fake_direction': fake_direction,
        'real_direction': real_direction,
        'sweep_level': round(above_wick_price if fake_direction == 'up' else
                             below_wick_price if fake_direction == 'down' else 0, 8),
    }


# ═══════════════════════════════════════════════════════════════
#  3. POWER OF 3 (PO3) / AMD ANALYSIS
# ═══════════════════════════════════════════════════════════════

def _analyze_po3(klines_1h, klines_daily):
    """
    Analyze Power of 3 (AMD):
    A = Accumulation phase (range building)
    M = Manipulation phase (fake move / stop hunt)
    D = Distribution phase (real move)

    Applied to: Daily candle, Weekly candle, and Monthly perspective.
    """
    if not klines_daily or len(klines_daily) < 5:
        return {'daily_bias': 'unclear', 'weekly_phase': 'unknown'}

    now_utc = datetime.now(timezone.utc)

    # ── DAILY PO3 ──
    today = klines_daily[-1]
    daily_open = today['open']
    current_price = today['close']
    daily_high = today['high']
    daily_low = today['low']

    above_open = current_price > daily_open

    # Check wick direction: did it wick down first (bullish PO3) or up first (bearish PO3)
    # Bullish PO3: candle opened, wicked DOWN (manipulation), then went UP (distribution)
    # Bearish PO3: candle opened, wicked UP (manipulation), then went DOWN (distribution)
    wick_down_first = daily_low < daily_open and current_price > daily_open
    wick_up_first = daily_high > daily_open and current_price < daily_open

    daily_bias = 'unclear'
    if wick_down_first and above_open:
        daily_bias = 'bullish'
    elif wick_up_first and not above_open:
        daily_bias = 'bearish'
    elif above_open:
        daily_bias = 'slightly_bullish'
    elif not above_open:
        daily_bias = 'slightly_bearish'

    # ── WEEKLY PO3 ──
    day_of_week = now_utc.weekday()
    if day_of_week in (0, 1):  # Mon-Tue
        weekly_phase = 'accumulation'
    elif day_of_week == 2:  # Wednesday
        weekly_phase = 'manipulation'
    elif day_of_week in (3, 4):  # Thu-Fri
        weekly_phase = 'distribution'
    else:
        weekly_phase = 'weekend'

    # Determine weekly direction by checking Mon-Tue vs Wed-Fri
    week_candles = klines_daily[-5:] if len(klines_daily) >= 5 else klines_daily
    if len(week_candles) >= 3:
        week_open = week_candles[0]['open']
        week_mid_close = week_candles[min(2, len(week_candles) - 1)]['close']
        week_current = week_candles[-1]['close']

        # Mid-week reversal check
        mid_week_reversal = False
        if len(week_candles) >= 3:
            first_half_dir = week_mid_close - week_open
            second_half_dir = week_current - week_mid_close
            if first_half_dir > 0 and second_half_dir < 0:
                mid_week_reversal = True  # Went up then reversed down
            elif first_half_dir < 0 and second_half_dir > 0:
                mid_week_reversal = True  # Went down then reversed up

        weekly_bias = 'bullish' if week_current > week_open else 'bearish' if week_current < week_open else 'neutral'
    else:
        weekly_bias = 'unknown'
        mid_week_reversal = False

    # ── MONTHLY PO3 ──
    day_of_month = now_utc.day
    if day_of_month <= 7:
        monthly_phase = 'accumulation'
    elif day_of_month <= 12:
        monthly_phase = 'manipulation'
    else:
        monthly_phase = 'distribution'

    # ── Combined bias ──
    combined = 'unclear'
    if daily_bias in ('bullish', 'slightly_bullish') and weekly_phase == 'distribution':
        combined = 'bullish'
    elif daily_bias in ('bearish', 'slightly_bearish') and weekly_phase == 'distribution':
        combined = 'bearish'
    elif daily_bias in ('bullish', 'slightly_bullish'):
        combined = 'slightly_bullish'
    elif daily_bias in ('bearish', 'slightly_bearish'):
        combined = 'slightly_bearish'

    return {
        'daily_open': round(daily_open, 8),
        'current_price': round(current_price, 8),
        'above_daily_open': above_open,
        'wick_down_first': wick_down_first,
        'wick_up_first': wick_up_first,
        'daily_bias': daily_bias,
        'weekly_phase': weekly_phase,
        'weekly_bias': weekly_bias if 'weekly_bias' in dir() else 'unknown',
        'mid_week_reversal': mid_week_reversal,
        'monthly_phase': monthly_phase,
        'day_of_week': ['Monday', 'Tuesday', 'Wednesday', 'Thursday',
                        'Friday', 'Saturday', 'Sunday'][day_of_week],
        'day_of_month': day_of_month,
        'combined_bias': combined,
    }


# ═══════════════════════════════════════════════════════════════
#  4. MARKET MAKER MODEL IDENTIFICATION
# ═══════════════════════════════════════════════════════════════

def _detect_mm_model(klines_1h):
    """
    Detect Market Maker Buy Model or Sell Model.

    BUY MODEL:
    Phase 1: Smart money pushes price DOWN
    Phase 2: Stop hunt / liquidity sweep below key low
    Phase 3: Sharp reversal with BOS upward
    Phase 4: Pullback to OB/FVG for entry
    Phase 5: Markup (price goes up)

    SELL MODEL:
    Phase 1: Smart money pushes price UP
    Phase 2: Stop hunt / liquidity sweep above key high
    Phase 3: Sharp reversal with BOS downward
    Phase 4: Pullback to OB/FVG for entry
    Phase 5: Markdown (price goes down)
    """
    if not klines_1h or len(klines_1h) < 30:
        return {'model': 'none', 'phase': 0}

    highs = np.array([k['high'] for k in klines_1h])
    lows = np.array([k['low'] for k in klines_1h])
    closes = np.array([k['close'] for k in klines_1h])
    opens = np.array([k['open'] for k in klines_1h])
    n = len(closes)

    # Find recent swing points
    swing_look = 5
    swing_highs = []
    swing_lows = []
    for i in range(swing_look, n - swing_look):
        if highs[i] == np.max(highs[max(0, i - swing_look):i + swing_look + 1]):
            swing_highs.append((i, float(highs[i])))
        if lows[i] == np.min(lows[max(0, i - swing_look):i + swing_look + 1]):
            swing_lows.append((i, float(lows[i])))

    current_price = float(closes[-1])

    # ── CHECK BUY MODEL ──
    buy_model_phases = 0
    buy_sweep_level = 0
    buy_entry_zone = None

    # Phase 1: Recent down move (price pushed down recently)
    recent_move = (closes[-1] - closes[-20]) / closes[-20] * 100 if n >= 20 else 0
    lookback_low = float(np.min(lows[-20:])) if n >= 20 else float(np.min(lows))

    if swing_lows and len(swing_lows) >= 2:
        prev_swing_low = swing_lows[-2][1] if len(swing_lows) >= 2 else swing_lows[-1][1]

        # Phase 1: Push down
        if closes[-10:].min() < prev_swing_low * 1.01:
            buy_model_phases += 1

        # Phase 2: Liquidity sweep below key low
        for i in range(max(0, n - 15), n):
            if lows[i] < prev_swing_low and closes[i] > prev_swing_low:
                buy_model_phases += 1
                buy_sweep_level = float(lows[i])
                break

        # Phase 3: Sharp reversal with BOS upward
        if buy_model_phases >= 2:
            # Look for BOS after sweep
            if swing_highs:
                recent_sh = swing_highs[-1][1]
                if closes[-1] > recent_sh:
                    buy_model_phases += 1

        # Phase 4: Pullback to OB/FVG
        if buy_model_phases >= 3:
            # Check if we're in a pullback
            recent_high = float(np.max(closes[-10:]))
            if closes[-1] < recent_high * 0.99:  # Pulled back at least 1%
                buy_model_phases += 1
                buy_entry_zone = f"${closes[-1]:.2f} area"

    # ── CHECK SELL MODEL ──
    sell_model_phases = 0
    sell_sweep_level = 0
    sell_entry_zone = None

    if swing_highs and len(swing_highs) >= 2:
        prev_swing_high = swing_highs[-2][1] if len(swing_highs) >= 2 else swing_highs[-1][1]

        # Phase 1: Push up
        if closes[-10:].max() > prev_swing_high * 0.99:
            sell_model_phases += 1

        # Phase 2: Liquidity sweep above key high
        for i in range(max(0, n - 15), n):
            if highs[i] > prev_swing_high and closes[i] < prev_swing_high:
                sell_model_phases += 1
                sell_sweep_level = float(highs[i])
                break

        # Phase 3: Sharp reversal with BOS downward
        if sell_model_phases >= 2:
            if swing_lows:
                recent_sl = swing_lows[-1][1]
                if closes[-1] < recent_sl:
                    sell_model_phases += 1

        # Phase 4: Pullback to OB/FVG
        if sell_model_phases >= 3:
            recent_low = float(np.min(closes[-10:]))
            if closes[-1] > recent_low * 1.01:
                sell_model_phases += 1
                sell_entry_zone = f"${closes[-1]:.2f} area"

    # Determine active model
    model = 'none'
    phase = 0
    sweep_level = 0
    entry_zone = None

    if buy_model_phases >= sell_model_phases and buy_model_phases >= 2:
        model = 'buy_model'
        phase = buy_model_phases
        sweep_level = buy_sweep_level
        entry_zone = buy_entry_zone
    elif sell_model_phases > buy_model_phases and sell_model_phases >= 2:
        model = 'sell_model'
        phase = sell_model_phases
        sweep_level = sell_sweep_level
        entry_zone = sell_entry_zone

    return {
        'model': model,
        'phase': phase,
        'total_phases': 5,
        'sweep_level': round(sweep_level, 8),
        'entry_zone': entry_zone,
        'buy_model_phases': buy_model_phases,
        'sell_model_phases': sell_model_phases,
        'description': _mm_model_description(model, phase),
    }


def _mm_model_description(model, phase):
    if model == 'none':
        return 'No clear Market Maker model detected'
    if model == 'buy_model':
        names = {
            1: 'Phase 1: Price pushed down (preliminary support test)',
            2: 'Phase 2: Stop hunt below swing low (liquidity swept)',
            3: 'Phase 3: Reversal confirmed with BOS upward',
            4: 'Phase 4: Pullback to entry zone (OB/FVG)',
            5: 'Phase 5: Markup — target BSL above',
        }
    else:
        names = {
            1: 'Phase 1: Price pushed up (preliminary resistance test)',
            2: 'Phase 2: Stop hunt above swing high (liquidity swept)',
            3: 'Phase 3: Reversal confirmed with BOS downward',
            4: 'Phase 4: Pullback to entry zone (OB/FVG)',
            5: 'Phase 5: Markdown — target SSL below',
        }
    return names.get(phase, f'Phase {phase} of {model}')


# ═══════════════════════════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════════════════════════

class ICTAnalyzer:
    """
    ICT (Inner Circle Trader) Concepts Analyzer — Layer 2 (CRITICAL ±2)
    """

    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_5m=None, klines_1h=None, klines_daily=None):
        """
        Run full ICT analysis.

        Returns dict with all ICT data + layer score (±2)
        """
        # Fetch klines if not provided
        if klines_5m is None:
            klines_5m = _fetch_klines(self.symbol, '5m', 200)
        if klines_1h is None:
            klines_1h = _fetch_klines(self.symbol, '1h', 200)
        if klines_daily is None:
            klines_daily = _fetch_klines(self.symbol, '1d', 30)

        if not klines_1h or len(klines_1h) < 10:
            return self._empty_result('Insufficient data')

        # ── 1. Kill Zone ──
        kill_zone = _check_kill_zone()

        # ── 2. Judas Swing ──
        judas = _detect_judas_swing(klines_5m, klines_1h)

        # ── 3. Power of 3 ──
        po3 = _analyze_po3(klines_1h, klines_daily)

        # ── 4. Market Maker Model ──
        mm_model = _detect_mm_model(klines_1h)

        # ═══ COMPUTE SCORE ═══
        score, reasoning = self._compute_score(kill_zone, judas, po3, mm_model)

        return {
            'layer': 2,
            'name': 'ICT Concepts',
            'weight': 'CRITICAL',
            'score': score,
            'reasoning': reasoning,
            'kill_zone': kill_zone,
            'judas_swing': judas,
            'po3': po3,
            'mm_model': mm_model,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, kz, judas, po3, mm):
        """Compute ICT layer score (±2)."""
        bullish_points = 0
        bearish_points = 0
        reasons = []

        # ── Kill Zone timing ──
        timing_multiplier = 1.0
        if kz['signal_timing'] == 'optimal':
            timing_multiplier = 1.0
            reasons.append('NY Kill Zone active (optimal timing)')
        elif kz['signal_timing'] == 'acceptable':
            timing_multiplier = 0.8
            reasons.append('London Kill Zone (acceptable timing)')
        elif kz['signal_timing'] == 'caution':
            timing_multiplier = 0.6
            reasons.append('Caution timing window')
        elif kz['signal_timing'] in ('avoid', 'between_zones'):
            timing_multiplier = 0.4
            if kz['is_weekend']:
                reasons.append('Weekend — low liquidity, easy manipulation')
            else:
                reasons.append('Between kill zones — lower probability')

        # ── Judas Swing ──
        judas_status = judas.get('status', 'no_data')
        if judas_status == 'bearish_judas':  # Faked down → going UP
            bullish_points += 3
            reasons.append(f"Bearish Judas completed: faked down to ${judas.get('sweep_level', 0):.2f}, real direction UP")
        elif judas_status == 'bullish_judas':  # Faked up → going DOWN
            bearish_points += 3
            reasons.append(f"Bullish Judas completed: faked up to ${judas.get('sweep_level', 0):.2f}, real direction DOWN")
        elif judas_status == 'breakout_above_holding':
            bullish_points += 1
            reasons.append('Asian high breakout holding — potential true breakout')
        elif judas_status == 'breakout_below_holding':
            bearish_points += 1
            reasons.append('Asian low breakout holding — potential true breakdown')

        # ── Power of 3 (PO3/AMD) ──
        combined = po3.get('combined_bias', 'unclear')
        if combined == 'bullish':
            bullish_points += 2
            reasons.append(f"Bullish PO3: above daily open, {po3.get('weekly_phase', '?')} phase")
        elif combined == 'bearish':
            bearish_points += 2
            reasons.append(f"Bearish PO3: below daily open, {po3.get('weekly_phase', '?')} phase")
        elif combined == 'slightly_bullish':
            bullish_points += 1
            reasons.append('Slightly bullish PO3 bias')
        elif combined == 'slightly_bearish':
            bearish_points += 1
            reasons.append('Slightly bearish PO3 bias')

        # Mid-week reversal signal
        if po3.get('mid_week_reversal'):
            reasons.append('Mid-week reversal detected (Wednesday manipulation)')

        # ── Market Maker Model ──
        model = mm.get('model', 'none')
        phase = mm.get('phase', 0)
        if model == 'buy_model' and phase >= 3:
            bullish_points += 3
            reasons.append(f"MM Buy Model active — Phase {phase}/5, liquidity swept at ${mm.get('sweep_level', 0):.2f}")
        elif model == 'buy_model' and phase >= 2:
            bullish_points += 1
            reasons.append(f"MM Buy Model forming — Phase {phase}/5")
        elif model == 'sell_model' and phase >= 3:
            bearish_points += 3
            reasons.append(f"MM Sell Model active — Phase {phase}/5, liquidity swept at ${mm.get('sweep_level', 0):.2f}")
        elif model == 'sell_model' and phase >= 2:
            bearish_points += 1
            reasons.append(f"MM Sell Model forming — Phase {phase}/5")

        # ── Apply timing multiplier ──
        bullish_points = int(bullish_points * timing_multiplier)
        bearish_points = int(bearish_points * timing_multiplier)

        # ── Final score ──
        net = bullish_points - bearish_points
        if net >= 5:
            score = 2
        elif net >= 2:
            score = 1
        elif net <= -5:
            score = -2
        elif net <= -2:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons) if reasons else 'No clear ICT setup'
        return score, reasoning

    def _empty_result(self, reason):
        return {
            'layer': 2,
            'name': 'ICT Concepts',
            'weight': 'CRITICAL',
            'score': 0,
            'reasoning': reason,
            'kill_zone': {},
            'judas_swing': {},
            'po3': {},
            'mm_model': {},
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }


# ═══ Quick Test ═══
if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 — ICT Engine Test")
    print("=" * 60)

    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n{"─" * 50}')
        print(f'  {sym}')

        analyzer = ICTAnalyzer(sym)
        result = analyzer.analyze()

        score = result['score']
        label = 'STRONGLY ' if abs(score) == 2 else ''
        label += 'BULLISH' if score > 0 else 'BEARISH' if score < 0 else 'NEUTRAL'
        print(f'  Score: {score} ({label})')
        print(f'  Reasoning: {result["reasoning"][:120]}')

        kz = result.get('kill_zone', {})
        print(f'  Session: {kz.get("current_session", "?")} | Timing: {kz.get("signal_timing", "?")}')
        print(f'  Day: {kz.get("day_of_week", "?")} | Weekend: {kz.get("is_weekend", "?")}')

        judas = result.get('judas_swing', {})
        print(f'  Judas: {judas.get("status", "?")} | Asian: ${judas.get("asian_high", 0):.2f}-${judas.get("asian_low", 0):.2f}')

        po3 = result.get('po3', {})
        print(f'  PO3: Daily={po3.get("daily_bias", "?")} | Weekly Phase={po3.get("weekly_phase", "?")} | Combined={po3.get("combined_bias", "?")}')

        mm = result.get('mm_model', {})
        print(f'  MM Model: {mm.get("model", "?")} Phase {mm.get("phase", 0)}/5')
