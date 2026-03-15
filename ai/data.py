"""
Downloads REAL market data from Binance (free, no API key).
Gets up to 1 year of hourly candles per coin.
Also fetches news sentiment and Fear & Greed index.
"""

import os
import time
import requests
import pandas as pd

CACHE = os.path.join(os.path.dirname(__file__), 'cache')
os.makedirs(CACHE, exist_ok=True)

COINS = [
    'BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT',
    'DOGEUSDT','ADAUSDT','AVAXUSDT','DOTUSDT','LINKUSDT',
    'MATICUSDT','UNIUSDT','ATOMUSDT','NEARUSDT','LTCUSDT',
    'APTUSDT','ARBUSDT','OPUSDT','INJUSDT','SUIUSDT',
]


def fetch_binance(symbol, interval='1h', days=400, fresh_only=False):
    """Fetch historical candles from Binance REST API.
    fresh_only=True: skip cache, fetch only last 200 candles (fast, for live predictions).
    """
    cache_path = os.path.join(CACHE, f'{symbol}_{interval}_{days}d.csv')

    # For live predictions: skip cache, just get fresh recent candles
    if fresh_only:
        try:
            r = requests.get('https://api.binance.com/api/v3/klines', params={
                'symbol': symbol, 'interval': interval, 'limit': 200,
            }, timeout=10)
            r.raise_for_status()
            batch = r.json()
            if batch:
                df = pd.DataFrame(batch, columns=[
                    'timestamp','open','high','low','close','volume',
                    'close_time','quote_vol','trades','taker_buy_base',
                    'taker_buy_quote','ignore',
                ])
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                for c in ['open','high','low','close','volume','quote_vol',
                          'taker_buy_base','taker_buy_quote']:
                    df[c] = df[c].astype(float)
                df['trades'] = df['trades'].astype(int)
                return df[['timestamp','open','high','low','close','volume',
                           'quote_vol','trades','taker_buy_base','taker_buy_quote']]
        except Exception as e:
            print(f'  fresh fetch failed for {symbol}: {e}')
        # Fall through to cache on error

    # Normal cache logic for training
    if os.path.exists(cache_path):
        age_h = (time.time() - os.path.getmtime(cache_path)) / 3600
        if age_h < 4:
            df = pd.read_csv(cache_path, parse_dates=['timestamp'])
            print(f'  [cache] {symbol}: {len(df)} rows')
            return df

    ms_map = {
        '1m':60000,'5m':300000,'15m':900000,'30m':1800000,
        '1h':3600000,'4h':14400000,'1d':86400000,
    }
    step = ms_map.get(interval, 3600000)
    total = int(days * 86400000 / step)
    end = int(time.time() * 1000)
    rows = []

    print(f'  Downloading {symbol} ({interval}, {days}d) ...')
    while len(rows) < total:
        try:
            r = requests.get('https://api.binance.com/api/v3/klines', params={
                'symbol': symbol, 'interval': interval,
                'limit': 1000, 'endTime': end,
            }, timeout=10)
            r.raise_for_status()
            batch = r.json()
            if not batch:
                break
            rows = batch + rows
            end = batch[0][0] - 1
            time.sleep(0.15)
        except Exception as e:
            print(f'    error: {e}')
            time.sleep(1)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows, columns=[
        'timestamp','open','high','low','close','volume',
        'close_time','quote_vol','trades','taker_buy_base',
        'taker_buy_quote','ignore',
    ])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    for c in ['open','high','low','close','volume','quote_vol',
              'taker_buy_base','taker_buy_quote']:
        df[c] = df[c].astype(float)
    df['trades'] = df['trades'].astype(int)
    df = df[['timestamp','open','high','low','close','volume',
             'quote_vol','trades','taker_buy_base','taker_buy_quote']]
    df = df.drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
    df.to_csv(cache_path, index=False)
    print(f'  Saved {len(df)} rows -> {cache_path}')
    return df


def fetch_latest(symbol, interval='1h', lookback_days=30):
    """Fast: load historical CSV then append only new candles since last row.
    Used for live predictions — gives fresh prices in < 1s per coin.
    """
    cache_path = os.path.join(CACHE, f'{symbol}_{interval}_400d.csv')

    # Load existing historical data if available
    if os.path.exists(cache_path):
        df_hist = pd.read_csv(cache_path, parse_dates=['timestamp'])
    else:
        # No historical data — fall back to fresh_only fetch
        return fetch_binance(symbol, interval, fresh_only=True)

    # Only keep recent data for prediction (last 30 days + new candles)
    cutoff = pd.Timestamp.now() - pd.Timedelta(days=lookback_days)
    df_hist = df_hist[df_hist['timestamp'] >= cutoff].copy()

    # Fetch new candles since last known timestamp
    last_ts = df_hist['timestamp'].max()
    if pd.isna(last_ts):
        return fetch_binance(symbol, interval, fresh_only=True)
    last_ms = int(last_ts.timestamp() * 1000)

    try:
        r = requests.get('https://api.binance.com/api/v3/klines', params={
            'symbol': symbol, 'interval': interval,
            'startTime': last_ms + 1, 'limit': 200,
        }, timeout=10)
        r.raise_for_status()
        batch = r.json()
        if batch:
            df_new = pd.DataFrame(batch, columns=[
                'timestamp','open','high','low','close','volume',
                'close_time','quote_vol','trades','taker_buy_base',
                'taker_buy_quote','ignore',
            ])
            df_new['timestamp'] = pd.to_datetime(df_new['timestamp'], unit='ms')
            for c in ['open','high','low','close','volume','quote_vol',
                      'taker_buy_base','taker_buy_quote']:
                df_new[c] = df_new[c].astype(float)
            df_new['trades'] = df_new['trades'].astype(int)
            df_new = df_new[['timestamp','open','high','low','close','volume',
                             'quote_vol','trades','taker_buy_base','taker_buy_quote']]
            df_hist = pd.concat([df_hist, df_new], ignore_index=True)
            df_hist = df_hist.drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
    except Exception as e:
        print(f'  fetch_latest error for {symbol}: {e}')

    return df_hist


def fetch_funding_rate(symbol, days=90):
    """Fetch funding rate history from Binance Futures."""
    cache_path = os.path.join(CACHE, f'{symbol}_funding_{days}d.csv')
    if os.path.exists(cache_path):
        age_h = (time.time() - os.path.getmtime(cache_path)) / 3600
        if age_h < 1:  # funding rates update every 8h, 1h cache is fine
            return pd.read_csv(cache_path, parse_dates=['timestamp'])

    print(f'  Downloading {symbol} funding rates ({days}d)...')
    rows = []
    end = int(time.time() * 1000)
    try:
        for _ in range(days // 30 + 1):
            r = requests.get('https://fapi.binance.com/fapi/v1/fundingRate', params={
                'symbol': symbol, 'limit': 1000, 'endTime': end,
            }, timeout=10)
            if r.status_code != 200:
                break
            batch = r.json()
            if not batch:
                break
            rows = batch + rows
            end = batch[0]['fundingTime'] - 1
            time.sleep(0.2)
    except Exception as e:
        print(f'    funding rate error: {e}')

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df['timestamp'] = pd.to_datetime(df['fundingTime'], unit='ms')
    df['funding_rate'] = df['fundingRate'].astype(float)
    df = df[['timestamp', 'funding_rate']].drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
    df.to_csv(cache_path, index=False)
    return df


def fetch_open_interest(symbol, days=90):
    """Fetch open interest history from Binance Futures (5min granularity aggregated to 1h)."""
    cache_path = os.path.join(CACHE, f'{symbol}_oi_{days}d.csv')
    if os.path.exists(cache_path):
        age_h = (time.time() - os.path.getmtime(cache_path)) / 3600
        if age_h < 1:  # refresh OI every hour
            return pd.read_csv(cache_path, parse_dates=['timestamp'])

    print(f'  Downloading {symbol} open interest ({days}d)...')
    rows = []
    end = int(time.time() * 1000)
    # Use 1h period for OI history
    try:
        for _ in range(days // 7 + 1):
            r = requests.get('https://fapi.binance.com/futures/data/openInterestHist', params={
                'symbol': symbol, 'period': '1h', 'limit': 500, 'endTime': end,
            }, timeout=10)
            if r.status_code != 200:
                break
            batch = r.json()
            if not batch:
                break
            rows = batch + rows
            end = batch[0]['timestamp'] - 1
            time.sleep(0.3)
    except Exception as e:
        print(f'    OI error: {e}')

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df['open_interest'] = df['sumOpenInterest'].astype(float)
    df['oi_value'] = df['sumOpenInterestValue'].astype(float)
    df = df[['timestamp', 'open_interest', 'oi_value']].drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
    df.to_csv(cache_path, index=False)
    return df


def fetch_all(coins=None, interval='1h', days=400, live=False):
    """Fetch data for all coins with enriched futures data.
    live=True: use fetch_latest() for fast fresh prices (prediction mode).
    live=False: use full historical download (training mode).
    """
    coins = coins or COINS
    data = {}
    for sym in coins:
        # Use fast incremental fetch for live predictions
        if live:
            df = fetch_latest(sym, interval, lookback_days=30)
        else:
            df = fetch_binance(sym, interval, days)

        if len(df) < 200:
            continue

        # Fetch 4h candles
        try:
            if live:
                df_4h = fetch_binance(sym, '4h', fresh_only=True)
            else:
                df_4h = fetch_binance(sym, '4h', min(days, 200))
            if len(df_4h) > 50:
                df_4h = df_4h.rename(columns={
                    'close': 'close_4h', 'high': 'high_4h', 'low': 'low_4h',
                    'volume': 'volume_4h', 'open': 'open_4h',
                })
                df_4h = df_4h[['timestamp', 'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h']]
                df = pd.merge_asof(df.sort_values('timestamp'), df_4h.sort_values('timestamp'),
                                   on='timestamp', direction='backward')
        except Exception:
            pass

        # Fetch funding rates (always use fresh-ish data)
        try:
            fr = fetch_funding_rate(sym, min(days, 90))
            if len(fr) > 10:
                df = pd.merge_asof(df.sort_values('timestamp'), fr.sort_values('timestamp'),
                                   on='timestamp', direction='backward')
        except Exception:
            pass

        # Fetch open interest
        try:
            oi = fetch_open_interest(sym, min(days, 90))
            if len(oi) > 10:
                df = pd.merge_asof(df.sort_values('timestamp'), oi.sort_values('timestamp'),
                                   on='timestamp', direction='backward')
        except Exception:
            pass

        if len(df) > 200:
            data[sym] = df
    return data


def fetch_news_sentiment():
    """Fetch latest crypto news with basic sentiment."""
    try:
        r = requests.get(
            'https://min-api.cryptocompare.com/data/v2/news/?lang=EN',
            timeout=10
        )
        if r.status_code != 200:
            return []
        articles = r.json().get('Data', [])[:30]
        results = []
        for a in articles:
            title = a.get('title', '')
            bullish_words = ['surge','rally','bullish','soar','breakout','pump',
                           'adoption','approved','record','high','gain','launch',
                           'partnership','upgrade','milestone']
            bearish_words = ['crash','plunge','bearish','dump','hack','scam',
                           'ban','lawsuit','sec','warning','collapse','fraud',
                           'liquidat','fear','sell-off','decline']
            lower = title.lower()
            bull = sum(1 for w in bullish_words if w in lower)
            bear = sum(1 for w in bearish_words if w in lower)
            if bull > bear:
                sent = 'positive'
                score = min(bull * 0.3, 1.0)
            elif bear > bull:
                sent = 'negative'
                score = -min(bear * 0.3, 1.0)
            else:
                sent = 'neutral'
                score = 0.0
            results.append({
                'title': title,
                'source': a.get('source_info', {}).get('name', a.get('source', '')),
                'time': a.get('published_on', 0) * 1000,
                'sentiment': sent,
                'score': round(score, 3),
                'url': a.get('url', ''),
                'coins': [c.upper() for c in (a.get('categories', '') or '').split('|') if c],
            })
        return results
    except Exception:
        return []


def fetch_fear_greed():
    """Fetch Fear & Greed Index."""
    try:
        r = requests.get('https://api.alternative.me/fng/?limit=30', timeout=5)
        if r.status_code != 200:
            return None
        data = r.json().get('data', [])
        if not data:
            return None
        return {
            'value': int(data[0]['value']),
            'label': data[0]['value_classification'],
            'history': [{'value': int(d['value']), 'ts': int(d['timestamp'])} for d in data],
        }
    except Exception:
        return None


if __name__ == '__main__':
    print('Fetching all coin data...')
    data = fetch_all()
    print(f'\nFetched {len(data)} coins')
    for sym, df in data.items():
        print(f'  {sym}: {len(df)} candles ({df.timestamp.min()} -> {df.timestamp.max()})')
