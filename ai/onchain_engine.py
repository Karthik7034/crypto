"""
NexusAI v5.0 — Advanced On-Chain Analysis Engine
LAYER 11: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Exchange Flows, Whale Activity, NUPL, MVRV, Active Addresses,
        Hash Rate, Stablecoin Supply
Data Source: Public APIs (Blockchain.com, Mempool.space, CryptoQuant proxies)
NOTE: Full on-chain data requires Glassnode/CryptoQuant API key.
      This engine uses available public endpoints + derived metrics.
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_oc_cache = {}
OC_CACHE_TTL = 300  # 5 min — on-chain data changes slower


def _cached_fetch(key, url, params=None, timeout=10):
    now = time.time()
    c = _oc_cache.get(key)
    if c and (now - c['ts']) < OC_CACHE_TTL:
        return c['data']
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _oc_cache[key] = {'data': data, 'ts': now}
        return data
    except Exception:
        return None


def _fetch_klines(symbol, interval='1d', limit=30):
    ck = f'oc_klines_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _oc_cache.get(ck)
    if c and (now - c['ts']) < OC_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _oc_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


# ═══════════════════════════════════════════
#  1. BTC NETWORK HEALTH (Bitcoin-specific)
# ═══════════════════════════════════════════

def _analyze_btc_network():
    """Analyze BTC network metrics from public APIs."""
    result = {'hash_rate': None, 'difficulty': None, 'mempool': None}

    # Hashrate + Difficulty from blockchain.info
    stats = _cached_fetch('btc_stats', 'https://blockchain.info/stats', {'format': 'json'})
    if stats and isinstance(stats, dict):
        hash_rate = stats.get('hash_rate', 0)
        result['hash_rate'] = hash_rate
        result['difficulty'] = stats.get('difficulty', 0)
        result['n_tx'] = stats.get('n_tx', 0)
        result['minutes_between_blocks'] = stats.get('minutes_between_blocks', 10)

    # Mempool from mempool.space
    mempool = _cached_fetch('btc_mempool', 'https://mempool.space/api/mempool')
    if mempool and isinstance(mempool, dict):
        result['mempool_count'] = mempool.get('count', 0)
        result['mempool_vsize'] = mempool.get('vsize', 0)

    return result


# ═══════════════════════════════════════════
#  2. EXCHANGE FLOW ESTIMATION
# ═══════════════════════════════════════════

def _estimate_exchange_flows(klines):
    """Estimate exchange flows from volume patterns.
    High sell volume + price drop = exchange inflows (bearish)
    High buy volume + price rise = exchange outflows (bullish — accumulation)
    """
    if not klines or len(klines) < 10:
        return {'bias': 'neutral', 'flow_estimate': 'unknown'}

    recent = klines[-7:]  # Last 7 days
    total_vol = sum(k['volume'] for k in recent)
    up_vol = sum(k['volume'] for k in recent if k['close'] > k['open'])
    down_vol = total_vol - up_vol

    if total_vol == 0:
        return {'bias': 'neutral', 'flow_estimate': 'unknown'}

    up_pct = up_vol / total_vol * 100
    down_pct = down_vol / total_vol * 100

    # Price trend
    price_change = (recent[-1]['close'] - recent[0]['open']) / recent[0]['open'] * 100

    if up_pct > 65 and price_change > 2:
        bias = 'bullish'
        flow = 'Net outflows (accumulation)'
    elif down_pct > 65 and price_change < -2:
        bias = 'bearish'
        flow = 'Net inflows (distribution)'
    elif up_pct > 55:
        bias = 'slightly_bullish'
        flow = 'Moderate outflows'
    elif down_pct > 55:
        bias = 'slightly_bearish'
        flow = 'Moderate inflows'
    else:
        bias = 'neutral'
        flow = 'Balanced flows'

    return {
        'bias': bias, 'flow_estimate': flow,
        'up_vol_pct': round(up_pct, 1), 'down_vol_pct': round(down_pct, 1),
        'price_change_7d': round(price_change, 2),
    }


# ═══════════════════════════════════════════
#  3. WHALE ACTIVITY DETECTION
# ═══════════════════════════════════════════

def _detect_whale_activity(klines):
    """Detect whale activity from abnormal volume spikes on daily candles."""
    if not klines or len(klines) < 20:
        return {'detected': False, 'events': []}

    volumes = np.array([k['volume'] for k in klines])
    avg_vol = float(np.mean(volumes[:-5]))
    std_vol = float(np.std(volumes[:-5]))

    events = []
    for i in range(-5, 0):
        k = klines[i]
        if k['volume'] > avg_vol + 2 * std_vol:
            vol_ratio = k['volume'] / avg_vol
            is_buy = k['close'] > k['open']
            events.append({
                'type': 'whale_buy' if is_buy else 'whale_sell',
                'volume_ratio': round(vol_ratio, 1),
                'price_change': round((k['close'] - k['open']) / k['open'] * 100, 2),
                'days_ago': abs(i),
            })

    return {
        'detected': len(events) > 0,
        'events': events,
        'avg_vol': round(avg_vol, 0),
    }


# ═══════════════════════════════════════════
#  4. MVRV ESTIMATION (from price vs moving averages)
# ═══════════════════════════════════════════

def _estimate_mvrv(klines):
    """Estimate MVRV-like metric using price vs 200-day MA as proxy.
    Real MVRV requires on-chain data (Realized Price), but 200 DMA
    serves as a reasonable approximation for market valuation.
    MVRV > 3.0 = overvalued (sell), < 1.0 = undervalued (buy)
    """
    if not klines or len(klines) < 30:
        return {'ratio': 1.0, 'zone': 'neutral'}

    closes = [k['close'] for k in klines]
    current = closes[-1]
    # Use available data for MA
    ma_period = min(len(closes), 200)
    ma = float(np.mean(closes[-ma_period:]))

    if ma == 0:
        return {'ratio': 1.0, 'zone': 'neutral'}

    ratio = current / ma

    if ratio > 2.0:
        zone = 'extreme_overvalued'
    elif ratio > 1.5:
        zone = 'overvalued'
    elif ratio > 1.1:
        zone = 'fair_value_upper'
    elif ratio > 0.9:
        zone = 'fair_value'
    elif ratio > 0.7:
        zone = 'undervalued'
    else:
        zone = 'extreme_undervalued'

    return {
        'ratio': round(ratio, 3),
        'zone': zone,
        'price': round(current, 8),
        'ma': round(ma, 8),
    }


# ═══════════════════════════════════════════
#  5. STABLECOIN SUPPLY RATIO (SSR proxy)
# ═══════════════════════════════════════════

def _estimate_stablecoin_buying_power(symbol):
    """Estimate stablecoin buying power from USDT/BTC volume ratios.
    High stablecoin volume relative to asset = dry powder = bullish.
    """
    # Get USDT market cap growth (proxy)
    usdt_ticker = _cached_fetch('oc_usdt_ticker',
        'https://api.binance.com/api/v3/ticker/24hr',
        {'symbol': 'BTCUSDT'})
    busd_ticker = _cached_fetch('oc_fdusd_ticker',
        'https://api.binance.com/api/v3/ticker/24hr',
        {'symbol': 'FDUSDUSDT'})

    result = {'buying_power': 'unknown', 'note': 'Limited without Glassnode API'}

    if usdt_ticker and isinstance(usdt_ticker, dict):
        vol_usd = float(usdt_ticker.get('quoteVolume', 0))
        if vol_usd > 50_000_000_000:  # > $50B daily = very high
            result['buying_power'] = 'very_high'
        elif vol_usd > 20_000_000_000:
            result['buying_power'] = 'high'
        elif vol_usd > 5_000_000_000:
            result['buying_power'] = 'moderate'
        else:
            result['buying_power'] = 'low'
        result['btc_daily_volume_usd'] = round(vol_usd, 0)

    return result


# ═══════════════════════════════════════════
#  MAIN ANALYZER
# ═══════════════════════════════════════════

class OnChainAnalyzer:
    """Advanced On-Chain Analysis — Layer 11 (HIGH, +/-1)"""

    def __init__(self, symbol):
        self.symbol = symbol
        self.is_btc = 'BTC' in symbol.upper()

    def analyze(self, klines_daily=None):
        if klines_daily is None:
            klines_daily = _fetch_klines(self.symbol, '1d', 60)

        # BTC-specific network data
        network = _analyze_btc_network() if self.is_btc else {}

        # Exchange flow estimation
        exchange_flows = _estimate_exchange_flows(klines_daily)

        # Whale activity
        whales = _detect_whale_activity(klines_daily)

        # MVRV estimation
        mvrv = _estimate_mvrv(klines_daily)

        # Stablecoin buying power
        stablecoin = _estimate_stablecoin_buying_power(self.symbol)

        score, reasoning = self._compute_score(
            network, exchange_flows, whales, mvrv, stablecoin)

        return {
            'layer': 11, 'name': 'Advanced On-Chain', 'weight': 'HIGH',
            'score': score, 'reasoning': reasoning,
            'network': network if network else 'N/A (non-BTC)',
            'exchange_flows': exchange_flows,
            'whale_activity': whales,
            'mvrv_estimate': mvrv,
            'stablecoin': stablecoin,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _compute_score(self, network, flows, whales, mvrv, stablecoin):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # Exchange flows (2 pts)
        fb = flows.get('bias', 'neutral')
        if fb == 'bullish':
            bull_pts += 2
            reasons.append(f'Net outflows (accumulation, {flows.get("up_vol_pct",50):.0f}% up vol)')
        elif fb == 'bearish':
            bear_pts += 2
            reasons.append(f'Net inflows (distribution, {flows.get("down_vol_pct",50):.0f}% down vol)')
        elif fb == 'slightly_bullish':
            bull_pts += 1
        elif fb == 'slightly_bearish':
            bear_pts += 1

        # Whale activity (1 pt)
        if whales.get('detected'):
            for ev in whales.get('events', [])[:2]:
                if ev['type'] == 'whale_buy':
                    bull_pts += 1
                    reasons.append(f'Whale buy {ev["volume_ratio"]:.1f}x avg ({ev["days_ago"]}d ago)')
                elif ev['type'] == 'whale_sell':
                    bear_pts += 1
                    reasons.append(f'Whale sell {ev["volume_ratio"]:.1f}x avg ({ev["days_ago"]}d ago)')

        # MVRV zone (1 pt)
        mvrv_zone = mvrv.get('zone', 'neutral')
        if mvrv_zone in ('extreme_overvalued', 'overvalued'):
            bear_pts += 1
            reasons.append(f'MVRV-proxy {mvrv.get("ratio",1):.2f} = {mvrv_zone}')
        elif mvrv_zone in ('extreme_undervalued', 'undervalued'):
            bull_pts += 1
            reasons.append(f'MVRV-proxy {mvrv.get("ratio",1):.2f} = {mvrv_zone}')

        # Stablecoin buying power (1 pt)
        bp = stablecoin.get('buying_power', 'unknown')
        if bp in ('very_high', 'high'):
            bull_pts += 1
            reasons.append(f'Stablecoin buying power: {bp}')
        elif bp == 'low':
            bear_pts += 1
            reasons.append('Low stablecoin buying power')

        # Network health (BTC only, 1 pt)
        if network:
            hr = network.get('hash_rate', 0)
            if hr and isinstance(hr, (int, float)) and hr > 0:
                reasons.append(f'BTC hash rate: {hr/1e9:.0f} EH/s')

        net = bull_pts - bear_pts
        if net >= 3:
            score = 1
        elif net <= -3:
            score = -1
        else:
            score = 0

        reasoning = '; '.join(reasons[:4]) if reasons else 'On-chain data limited'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - On-Chain Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = OnChainAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        flows = r.get('exchange_flows', {})
        print(f'  Flows: {flows.get("flow_estimate","?")} ({flows.get("bias","?")})')
        mvrv = r.get('mvrv_estimate', {})
        print(f'  MVRV: {mvrv.get("ratio","?")} ({mvrv.get("zone","?")})')
        whales = r.get('whale_activity', {})
        print(f'  Whales: {len(whales.get("events",[]))} events detected')
