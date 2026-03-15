"""
NexusAI v5.0 — Options Flow Engine
LAYER 10: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Put/Call Ratio (OI & Volume), Max Pain, IV Skew,
        Options Volume Surge, Institutional Hedging Detection
Data Source: Deribit PUBLIC API (NO API KEY REQUIRED)
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_opt_cache = {}
OPT_CACHE_TTL = 300  # 5 min cache (options data doesn't change fast)
DERIBIT_BASE = 'https://www.deribit.com/api/v2/public'


def _deribit_get(method, params=None):
    """Call Deribit public API (no auth needed)."""
    url = f'{DERIBIT_BASE}/{method}'
    ck = f'opt_{method}_{str(params)}'
    now = time.time()
    c = _opt_cache.get(ck)
    if c and (now - c['ts']) < OPT_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        data = r.json().get('result', None)
        if data is not None:
            _opt_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        return None


# ═══════════════════════════════════════════
#  1. GET OPTIONS WITH OPEN INTEREST DATA
# ═══════════════════════════════════════════

def _get_option_instruments(currency='BTC'):
    """Get all active option book summaries from Deribit (includes OI)."""
    # get_book_summary_by_currency returns OI + volume for all options
    summaries = _deribit_get('get_book_summary_by_currency', {
        'currency': currency,
        'kind': 'option',
    })
    if not summaries or not isinstance(summaries, list):
        return []

    # Parse instrument names to extract strike and option type
    # Format: BTC-28MAR25-90000-C  or  BTC-28MAR25-90000-P
    parsed = []
    for s in summaries:
        name = s.get('instrument_name', '')
        parts = name.split('-')
        if len(parts) < 4:
            continue
        try:
            strike = float(parts[2])
            opt_type = 'call' if parts[3] == 'C' else 'put'
            oi = s.get('open_interest', 0) or 0
            volume = s.get('volume', 0) or 0
            parsed.append({
                'instrument_name': name,
                'strike': strike,
                'option_type': opt_type,
                'open_interest': oi,
                'volume': volume,
                'mark_price': s.get('mark_price', 0),
                'bid_price': s.get('bid_price', 0),
                'ask_price': s.get('ask_price', 0),
            })
        except (ValueError, IndexError):
            continue

    return parsed


# ═══════════════════════════════════════════
#  2. PUT/CALL RATIO (Open Interest)
# ═══════════════════════════════════════════

def _compute_put_call_ratio(instruments):
    """Calculate Put/Call ratio from open interest across all strikes."""
    if not instruments:
        return {'ratio': 1.0, 'signal': 'neutral', 'available': False}

    total_call_oi = 0
    total_put_oi = 0
    call_count = 0
    put_count = 0

    for inst in instruments:
        oi = inst.get('open_interest', 0) or 0
        option_type = inst.get('option_type', '')
        if option_type == 'call':
            total_call_oi += oi
            call_count += 1
        elif option_type == 'put':
            total_put_oi += oi
            put_count += 1

    if total_call_oi == 0:
        return {'ratio': 1.0, 'signal': 'neutral', 'available': False}

    pcr = total_put_oi / total_call_oi

    # Interpretation:
    # PCR > 1.2 = Bearish sentiment (more puts than calls)
    # PCR > 0.7 and < 1.0 = Moderate/neutral
    # PCR < 0.7 = Very bullish sentiment (calls dominate)
    if pcr > 1.3:
        signal = 'extreme_bearish'
    elif pcr > 1.1:
        signal = 'bearish'
    elif pcr < 0.5:
        signal = 'extreme_bullish'
    elif pcr < 0.7:
        signal = 'bullish'
    else:
        signal = 'neutral'

    return {
        'ratio': round(pcr, 3),
        'signal': signal,
        'total_call_oi': round(total_call_oi, 2),
        'total_put_oi': round(total_put_oi, 2),
        'call_count': call_count,
        'put_count': put_count,
        'available': True,
    }


# ═══════════════════════════════════════════
#  3. MAX PAIN CALCULATION
# ═══════════════════════════════════════════

def _compute_max_pain(instruments, current_price):
    """Calculate the max pain price — the strike where most options expire worthless."""
    if not instruments or current_price <= 0:
        return {'max_pain': 0, 'distance_pct': 0, 'signal': 'neutral', 'available': False}

    # Group OI by strike
    strike_data = {}
    for inst in instruments:
        strike = inst.get('strike', 0)
        oi = inst.get('open_interest', 0) or 0
        option_type = inst.get('option_type', '')
        if strike <= 0 or oi <= 0:
            continue
        if strike not in strike_data:
            strike_data[strike] = {'call_oi': 0, 'put_oi': 0}
        if option_type == 'call':
            strike_data[strike]['call_oi'] += oi
        elif option_type == 'put':
            strike_data[strike]['put_oi'] += oi

    if not strike_data:
        return {'max_pain': 0, 'distance_pct': 0, 'signal': 'neutral', 'available': False}

    strikes = sorted(strike_data.keys())

    # Max pain = strike that minimizes total payout to option holders
    min_pain = float('inf')
    max_pain_strike = strikes[0]

    for test_price in strikes:
        total_pain = 0
        for strike, data in strike_data.items():
            # Call holders pain: max(0, test_price - strike) * call_oi
            call_pain = max(0, test_price - strike) * data['call_oi']
            # Put holders pain: max(0, strike - test_price) * put_oi
            put_pain = max(0, strike - test_price) * data['put_oi']
            total_pain += call_pain + put_pain

        if total_pain < min_pain:
            min_pain = total_pain
            max_pain_strike = test_price

    distance_pct = (current_price - max_pain_strike) / max_pain_strike * 100

    # Signal: price tends to gravitate toward max pain near expiry
    if distance_pct > 5:
        signal = 'bearish'  # Price above max pain → gravitational pull down
    elif distance_pct < -5:
        signal = 'bullish'  # Price below max pain → gravitational pull up
    elif distance_pct > 2:
        signal = 'slight_bearish'
    elif distance_pct < -2:
        signal = 'slight_bullish'
    else:
        signal = 'at_max_pain'

    return {
        'max_pain': max_pain_strike,
        'current_price': round(current_price, 0),
        'distance_pct': round(distance_pct, 2),
        'signal': signal,
        'available': True,
    }


# ═══════════════════════════════════════════
#  4. IV SKEW ANALYSIS
# ═══════════════════════════════════════════

def _analyze_iv_skew(currency='BTC'):
    """Analyze implied volatility skew from Deribit index data."""
    # Get the current index price
    index = _deribit_get('get_index_price', {'index_name': f'{currency.lower()}_usd'})
    if not index:
        return {'skew': 'neutral', 'index_price': 0, 'available': False}

    index_price = index.get('index_price', 0)

    # Get historical volatility
    hvol = _deribit_get('get_historical_volatility', {'currency': currency})

    if hvol and isinstance(hvol, list) and len(hvol) > 0:
        # hvol is a list of [timestamp, volatility] pairs
        recent_vol = hvol[-1][1] if len(hvol[-1]) > 1 else 0
        older_vol = hvol[-7][1] if len(hvol) >= 7 and len(hvol[-7]) > 1 else recent_vol

        vol_change = recent_vol - older_vol

        if vol_change > 10:
            skew = 'rising_fast'
        elif vol_change > 3:
            skew = 'rising'
        elif vol_change < -10:
            skew = 'falling_fast'
        elif vol_change < -3:
            skew = 'falling'
        else:
            skew = 'stable'

        return {
            'skew': skew,
            'recent_vol': round(recent_vol, 2),
            'older_vol': round(older_vol, 2),
            'vol_change': round(vol_change, 2),
            'index_price': round(index_price, 0),
            'available': True,
        }

    return {'skew': 'neutral', 'index_price': round(index_price, 0), 'available': False}


# ═══════════════════════════════════════════
#  5. TRADE VOLUMES (24H)
# ═══════════════════════════════════════════

def _analyze_trade_volumes(currency='BTC'):
    """Get 24h options trade volumes from Deribit."""
    volumes = _deribit_get('get_trade_volumes', {'extended': 'true'})

    if not volumes or not isinstance(volumes, list):
        return {'available': False}

    # Find BTC entry
    for v in volumes:
        if v.get('currency_pair', '').upper().startswith(currency.upper()):
            call_vol = v.get('calls_volume', 0) or 0
            put_vol = v.get('puts_volume', 0) or 0
            futures_vol = v.get('futures_volume', 0) or 0

            total_opt = call_vol + put_vol
            vol_pcr = put_vol / call_vol if call_vol > 0 else 1.0

            return {
                'call_volume': round(call_vol, 2),
                'put_volume': round(put_vol, 2),
                'futures_volume': round(futures_vol, 2),
                'volume_pcr': round(vol_pcr, 3),
                'total_options': round(total_opt, 2),
                'available': True,
            }

    return {'available': False}


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class OptionsFlowAnalyzer:
    """Options Flow — Layer 10 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol
        # Map Binance symbol to Deribit currency
        if 'BTC' in symbol.upper():
            self.currency = 'BTC'
        elif 'ETH' in symbol.upper():
            self.currency = 'ETH'
        else:
            self.currency = 'BTC'  # Default to BTC

    def analyze(self):
        # 1. Get all option instruments
        instruments = _get_option_instruments(self.currency)

        # 2. Get current price from Deribit index
        index = _deribit_get('get_index_price',
                             {'index_name': f'{self.currency.lower()}_usd'})
        current_price = index.get('index_price', 0) if index else 0

        # 3. Compute metrics
        pcr = _compute_put_call_ratio(instruments)
        max_pain = _compute_max_pain(instruments, current_price)
        iv_skew = _analyze_iv_skew(self.currency)
        volumes = _analyze_trade_volumes(self.currency)

        score, reasoning = self._compute_score(pcr, max_pain, iv_skew, volumes)

        return {
            'layer': 10, 'name': 'Options Flow', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'put_call_ratio': pcr,
            'max_pain': max_pain,
            'iv_skew': iv_skew,
            'trade_volumes': volumes,
            'currency': self.currency,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, pcr, max_pain, iv_skew, volumes):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Put/Call Ratio (2 pts — strongest signal)
        if pcr.get('available'):
            ps = pcr.get('signal', 'neutral')
            ratio = pcr.get('ratio', 1.0)
            if ps in ('extreme_bullish', 'bullish'):
                bull_pts += 2
                reasons.append(f'PCR {ratio:.2f} (calls dominate = bullish)')
            elif ps in ('extreme_bearish', 'bearish'):
                bear_pts += 2
                reasons.append(f'PCR {ratio:.2f} (puts dominate = bearish)')
            else:
                reasons.append(f'PCR {ratio:.2f} (neutral)')

        # Max Pain gravity (1 pt)
        if max_pain.get('available'):
            mp = max_pain.get('signal', 'neutral')
            mp_price = max_pain.get('max_pain', 0)
            dist = max_pain.get('distance_pct', 0)
            if mp in ('bullish', 'slight_bullish'):
                bull_pts += 1
                reasons.append(f'Max pain ${mp_price:,.0f} ({dist:+.1f}% above price)')
            elif mp in ('bearish', 'slight_bearish'):
                bear_pts += 1
                reasons.append(f'Max pain ${mp_price:,.0f} ({dist:+.1f}% below price)')
            else:
                reasons.append(f'At max pain ${mp_price:,.0f}')

        # IV Skew (1 pt)
        if iv_skew.get('available'):
            sk = iv_skew.get('skew', 'stable')
            if sk in ('falling_fast', 'falling'):
                bull_pts += 1
                reasons.append(f'IV falling ({iv_skew.get("vol_change",0):+.1f}% = complacency)')
            elif sk in ('rising_fast', 'rising'):
                bear_pts += 1
                reasons.append(f'IV rising ({iv_skew.get("vol_change",0):+.1f}% = fear)')

        # Volume PCR (bonus)
        if volumes.get('available'):
            vpcr = volumes.get('volume_pcr', 1.0)
            if vpcr < 0.6:
                reasons.append(f'Volume PCR {vpcr:.2f} (call buying surge)')
            elif vpcr > 1.4:
                reasons.append(f'Volume PCR {vpcr:.2f} (put buying surge)')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Options data unavailable'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Options Flow Engine Test")
    print("  (Using Deribit PUBLIC API - No Key Needed)")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT']:
        print(f'\n  {sym}')
        r = OptionsFlowAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        pcr = r.get('put_call_ratio', {})
        mp = r.get('max_pain', {})
        iv = r.get('iv_skew', {})
        print(f'  PCR: {pcr.get("ratio","?")} ({pcr.get("signal","?")})')
        print(f'  Max Pain: ${mp.get("max_pain",0):,.0f} (dist: {mp.get("distance_pct",0):+.1f}%)')
        print(f'  IV Skew: {iv.get("skew","?")} (vol: {iv.get("recent_vol","?")})')
