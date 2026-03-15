"""
Market Heatmap Engine
=====================
Generates real-time market heatmaps including:
- Sector performance (DeFi, L1, L2, Meme, AI, etc.)
- Coin strength matrix (1h/4h/24h/7d changes)
- Volume anomaly detection
- Correlation analysis between coins

All data from Binance Futures real-time API.
"""

import requests
import time
import math

# ═══════════════════════════════════════════════════════
# SECTOR DEFINITIONS
# ═══════════════════════════════════════════════════════
SECTORS = {
    'Layer 1': {
        'coins': ['BTC', 'ETH', 'SOL', 'ADA', 'AVAX', 'NEAR', 'ATOM', 'DOT'],
        'color': '#6366f1',
        'icon': '🔗',
    },
    'Layer 2': {
        'coins': ['MATIC', 'ARB', 'OP'],
        'color': '#8b5cf6',
        'icon': '⚡',
    },
    'DeFi': {
        'coins': ['UNI', 'LINK', 'AAVE', 'MKR', 'SNX'],
        'color': '#06b6d4',
        'icon': '🏦',
    },
    'Meme': {
        'coins': ['DOGE', 'SHIB', 'PEPE', 'FLOKI', 'WIF'],
        'color': '#f59e0b',
        'icon': '🐕',
    },
    'Exchange': {
        'coins': ['BNB'],
        'color': '#f7931a',
        'icon': '🏛️',
    },
    'Payment': {
        'coins': ['XRP', 'XLM'],
        'color': '#10b981',
        'icon': '💳',
    },
}

# All tracked coins for the heatmap
ALL_COINS = ['BTC', 'ETH', 'SOL', 'BNB', 'XRP', 'DOGE', 'ADA', 'AVAX',
             'DOT', 'LINK', 'MATIC', 'UNI', 'ATOM', 'NEAR']


def _safe_float(val, default=0.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def fetch_market_tickers() -> dict:
    """Fetch 24h ticker data for all coins from Binance Futures."""
    try:
        r = requests.get(
            'https://fapi.binance.com/fapi/v1/ticker/24hr',
            timeout=10
        )
        if r.status_code != 200:
            return {}

        tickers = {}
        for t in r.json():
            symbol = t.get('symbol', '')
            if symbol.endswith('USDT'):
                coin = symbol.replace('USDT', '')
                if coin in ALL_COINS:
                    tickers[coin] = {
                        'price': _safe_float(t.get('lastPrice')),
                        'change_24h': _safe_float(t.get('priceChangePercent')),
                        'high_24h': _safe_float(t.get('highPrice')),
                        'low_24h': _safe_float(t.get('lowPrice')),
                        'volume_usd': _safe_float(t.get('quoteVolume')),
                        'trades': int(_safe_float(t.get('count', 0))),
                        'weighted_avg': _safe_float(t.get('weightedAvgPrice')),
                    }
        return tickers
    except Exception as e:
        print(f"  [Heatmap] Ticker fetch error: {e}")
        return {}


def fetch_multi_timeframe_changes() -> dict:
    """Fetch price changes across multiple timeframes using kline data."""
    changes = {}
    for coin in ALL_COINS:
        symbol = f"{coin}USDT"
        coin_changes = {'1h': 0, '4h': 0, '24h': 0, '7d': 0}
        try:
            # 1h change (from last 2 1h candles)
            r = requests.get(
                f'https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval=1h&limit=2',
                timeout=5
            )
            if r.status_code == 200:
                klines = r.json()
                if len(klines) >= 2:
                    open_p = _safe_float(klines[0][1])
                    close_p = _safe_float(klines[-1][4])
                    if open_p > 0:
                        coin_changes['1h'] = round((close_p - open_p) / open_p * 100, 2)

            # 4h change
            r = requests.get(
                f'https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval=4h&limit=2',
                timeout=5
            )
            if r.status_code == 200:
                klines = r.json()
                if len(klines) >= 2:
                    open_p = _safe_float(klines[0][1])
                    close_p = _safe_float(klines[-1][4])
                    if open_p > 0:
                        coin_changes['4h'] = round((close_p - open_p) / open_p * 100, 2)

            # 7d change (from daily candles)
            r = requests.get(
                f'https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval=1d&limit=7',
                timeout=5
            )
            if r.status_code == 200:
                klines = r.json()
                if len(klines) >= 2:
                    open_p = _safe_float(klines[0][1])
                    close_p = _safe_float(klines[-1][4])
                    if open_p > 0:
                        coin_changes['7d'] = round((close_p - open_p) / open_p * 100, 2)

        except Exception:
            pass
        changes[coin] = coin_changes
        time.sleep(0.05)  # Rate limiting

    return changes


def _calc_volume_anomaly(tickers: dict) -> dict:
    """Detect abnormal volume by comparing to 20-day average."""
    anomalies = {}
    for coin in ALL_COINS:
        symbol = f"{coin}USDT"
        try:
            r = requests.get(
                f'https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval=1d&limit=20',
                timeout=5
            )
            if r.status_code != 200:
                anomalies[coin] = {'ratio': 1.0, 'label': 'normal'}
                continue

            klines = r.json()
            volumes = [_safe_float(k[7]) for k in klines[:-1]]  # Quote vol, exclude today
            avg_vol = sum(volumes) / max(len(volumes), 1)

            today_vol = tickers.get(coin, {}).get('volume_usd', 0)
            ratio = today_vol / max(avg_vol, 1)

            if ratio > 3.0:
                label = 'extreme'
            elif ratio > 2.0:
                label = 'very_high'
            elif ratio > 1.5:
                label = 'high'
            elif ratio > 0.7:
                label = 'normal'
            else:
                label = 'low'

            anomalies[coin] = {
                'ratio': round(ratio, 2),
                'today_vol': round(today_vol),
                'avg_vol': round(avg_vol),
                'label': label,
            }
        except Exception:
            anomalies[coin] = {'ratio': 1.0, 'label': 'normal'}
        time.sleep(0.05)

    return anomalies


def _calc_correlation_matrix(coins: list = None) -> dict:
    """Calculate price correlation between coins using 7-day hourly data."""
    if coins is None:
        coins = ['BTC', 'ETH', 'SOL', 'BNB', 'XRP', 'DOGE', 'ADA', 'AVAX']

    # Fetch hourly closes for each coin
    price_data = {}
    for coin in coins:
        try:
            r = requests.get(
                f'https://fapi.binance.com/fapi/v1/klines?symbol={coin}USDT&interval=1h&limit=168',
                timeout=5
            )
            if r.status_code == 200:
                closes = [_safe_float(k[4]) for k in r.json()]
                # Convert to returns
                returns = []
                for i in range(1, len(closes)):
                    if closes[i - 1] > 0:
                        returns.append((closes[i] - closes[i - 1]) / closes[i - 1])
                price_data[coin] = returns
        except Exception:
            pass
        time.sleep(0.05)

    # Calculate pairwise correlation
    matrix = {}
    for c1 in coins:
        matrix[c1] = {}
        for c2 in coins:
            if c1 == c2:
                matrix[c1][c2] = 1.0
            elif c1 in price_data and c2 in price_data:
                r1 = price_data[c1]
                r2 = price_data[c2]
                min_len = min(len(r1), len(r2))
                if min_len > 10:
                    r1 = r1[:min_len]
                    r2 = r2[:min_len]
                    # Pearson correlation
                    mean1 = sum(r1) / len(r1)
                    mean2 = sum(r2) / len(r2)
                    cov = sum((a - mean1) * (b - mean2) for a, b in zip(r1, r2)) / len(r1)
                    std1 = math.sqrt(sum((x - mean1) ** 2 for x in r1) / len(r1))
                    std2 = math.sqrt(sum((x - mean2) ** 2 for x in r2) / len(r2))
                    if std1 > 0 and std2 > 0:
                        corr = cov / (std1 * std2)
                        matrix[c1][c2] = round(max(-1, min(1, corr)), 3)
                    else:
                        matrix[c1][c2] = 0.0
                else:
                    matrix[c1][c2] = 0.0
            else:
                matrix[c1][c2] = 0.0

    return matrix


def generate_sector_performance(tickers: dict, mtf_changes: dict) -> list:
    """Calculate aggregated sector performance."""
    sectors_data = []
    for sector_name, sector_info in SECTORS.items():
        coins_in_sector = []
        total_change = 0
        count = 0
        for coin in sector_info['coins']:
            if coin in tickers:
                change = tickers[coin].get('change_24h', 0)
                vol = tickers[coin].get('volume_usd', 0)
                mtf = mtf_changes.get(coin, {})
                coins_in_sector.append({
                    'symbol': coin,
                    'price': tickers[coin].get('price', 0),
                    'change_24h': change,
                    'change_1h': mtf.get('1h', 0),
                    'change_7d': mtf.get('7d', 0),
                    'volume_usd': vol,
                })
                total_change += change
                count += 1

        avg_change = total_change / max(count, 1)
        # Sort by 24h change
        coins_in_sector.sort(key=lambda x: x['change_24h'], reverse=True)

        sectors_data.append({
            'name': sector_name,
            'icon': sector_info['icon'],
            'color': sector_info['color'],
            'avg_change_24h': round(avg_change, 2),
            'coins': coins_in_sector,
            'best_performer': coins_in_sector[0]['symbol'] if coins_in_sector else '',
            'worst_performer': coins_in_sector[-1]['symbol'] if coins_in_sector else '',
        })

    # Sort by performance
    sectors_data.sort(key=lambda x: x['avg_change_24h'], reverse=True)
    return sectors_data


def generate_strength_matrix(tickers: dict, mtf_changes: dict) -> list:
    """Generate coin strength matrix across all timeframes."""
    matrix = []
    for coin in ALL_COINS:
        if coin not in tickers:
            continue
        t = tickers[coin]
        mtf = mtf_changes.get(coin, {})

        # Strength score (0-100) based on all timeframes
        c1h = mtf.get('1h', 0)
        c4h = mtf.get('4h', 0)
        c24h = t.get('change_24h', 0)
        c7d = mtf.get('7d', 0)

        # Weighted composite
        strength = 50 + (c1h * 5 + c4h * 3 + c24h * 2 + c7d * 1)
        strength = max(0, min(100, strength))

        # Trend consistency
        changes = [c1h, c4h, c24h, c7d]
        positive = sum(1 for c in changes if c > 0)
        if positive == 4:
            trend = 'strong_up'
        elif positive == 3:
            trend = 'up'
        elif positive == 1:
            trend = 'down'
        elif positive == 0:
            trend = 'strong_down'
        else:
            trend = 'mixed'

        matrix.append({
            'symbol': coin,
            'price': t.get('price', 0),
            'change_1h': c1h,
            'change_4h': c4h,
            'change_24h': c24h,
            'change_7d': c7d,
            'volume_usd': t.get('volume_usd', 0),
            'strength': round(strength, 1),
            'trend': trend,
        })

    # Sort by strength
    matrix.sort(key=lambda x: x['strength'], reverse=True)
    return matrix


def generate_full_heatmap() -> dict:
    """Generate complete market heatmap data."""
    print("  [Heatmap] Fetching market tickers...")
    tickers = fetch_market_tickers()
    if not tickers:
        return {'error': 'Failed to fetch market data'}

    print("  [Heatmap] Calculating multi-timeframe changes...")
    mtf_changes = fetch_multi_timeframe_changes()
    # Merge 24h from tickers
    for coin in tickers:
        if coin in mtf_changes:
            mtf_changes[coin]['24h'] = tickers[coin].get('change_24h', 0)

    print("  [Heatmap] Detecting volume anomalies...")
    volume_anomalies = _calc_volume_anomaly(tickers)

    print("  [Heatmap] Computing correlation matrix...")
    correlation = _calc_correlation_matrix()

    print("  [Heatmap] Building sector performance...")
    sectors = generate_sector_performance(tickers, mtf_changes)

    print("  [Heatmap] Generating strength matrix...")
    strength = generate_strength_matrix(tickers, mtf_changes)

    # Market breadth
    gainers = sum(1 for c in tickers.values() if c.get('change_24h', 0) > 0)
    losers = sum(1 for c in tickers.values() if c.get('change_24h', 0) < 0)
    total_volume = sum(c.get('volume_usd', 0) for c in tickers.values())

    return {
        'sectors': sectors,
        'strength_matrix': strength,
        'volume_anomalies': volume_anomalies,
        'correlation': correlation,
        'market_breadth': {
            'gainers': gainers,
            'losers': losers,
            'unchanged': len(tickers) - gainers - losers,
            'total_volume_usd': round(total_volume),
            'btc_dominance_proxy': round(
                tickers.get('BTC', {}).get('volume_usd', 0) / max(total_volume, 1) * 100, 1
            ),
        },
        'updated_at': int(time.time() * 1000),
    }


if __name__ == '__main__':
    print("Generating full market heatmap...")
    data = generate_full_heatmap()
    print(f"\nSectors: {len(data.get('sectors', []))}")
    for s in data.get('sectors', []):
        print(f"  {s['icon']} {s['name']}: {s['avg_change_24h']}%")
    print(f"\nStrength matrix: {len(data.get('strength_matrix', []))} coins")
    for c in data.get('strength_matrix', [])[:5]:
        print(f"  {c['symbol']}: strength={c['strength']}, trend={c['trend']}")
