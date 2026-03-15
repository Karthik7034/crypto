"""
Fetch REAL historical data from Binance — FREE, no API key needed
"""

import requests
import pandas as pd
import numpy as np
import time
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DATA_DIR, exist_ok=True)


def fetch_klines(symbol='BTCUSDT', interval='1h', limit=1000):
    """Fetch candlestick data from Binance"""
    url = 'https://api.binance.com/api/v3/klines'
    params = {'symbol': symbol, 'interval': interval, 'limit': limit}

    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()

        df = pd.DataFrame(data, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base',
            'taker_buy_quote', 'ignore'
        ])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        for col in ['open', 'high', 'low', 'close', 'volume', 'quote_volume',
                     'taker_buy_base', 'taker_buy_quote']:
            df[col] = df[col].astype(float)
        df['trades'] = df['trades'].astype(int)

        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume',
                  'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote']]

        return df
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        return pd.DataFrame()


def fetch_full_history(symbol='BTCUSDT', interval='1h', days=365):
    """Fetch extended history by making multiple API calls"""
    all_data = []

    interval_ms = {
        '1m': 60000, '3m': 180000, '5m': 300000, '15m': 900000,
        '30m': 1800000, '1h': 3600000, '2h': 7200000, '4h': 14400000,
        '6h': 21600000, '12h': 43200000, '1d': 86400000, '1w': 604800000,
    }

    ms_per_candle = interval_ms.get(interval, 3600000)
    total_candles = int((days * 86400000) / ms_per_candle)

    end_time = int(time.time() * 1000)
    fetched = 0

    print(f"Fetching {total_candles} candles for {symbol} ({interval})...")

    while fetched < total_candles:
        batch = min(1000, total_candles - fetched)

        url = 'https://api.binance.com/api/v3/klines'
        params = {
            'symbol': symbol,
            'interval': interval,
            'limit': batch,
            'endTime': end_time
        }

        try:
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            data = r.json()

            if not data:
                break

            all_data = data + all_data
            end_time = data[0][0] - 1
            fetched += len(data)

            print(f"  Fetched {fetched}/{total_candles} candles")
            time.sleep(0.2)  # Rate limit

        except Exception as e:
            print(f"  Error: {e}, retrying...")
            time.sleep(1)

    if not all_data:
        return pd.DataFrame()

    df = pd.DataFrame(all_data, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])

    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    for col in ['open', 'high', 'low', 'close', 'volume', 'quote_volume',
                 'taker_buy_base', 'taker_buy_quote']:
        df[col] = df[col].astype(float)
    df['trades'] = df['trades'].astype(int)
    df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume',
              'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote']]
    df = df.drop_duplicates(subset='timestamp').sort_values('timestamp').reset_index(drop=True)

    # Save to cache
    cache_file = os.path.join(DATA_DIR, f'{symbol}_{interval}_{days}d.csv')
    df.to_csv(cache_file, index=False)
    print(f"Saved {len(df)} candles to {cache_file}")

    return df


def load_or_fetch(symbol='BTCUSDT', interval='1h', days=365):
    """Load from cache or fetch fresh"""
    cache_file = os.path.join(DATA_DIR, f'{symbol}_{interval}_{days}d.csv')

    if os.path.exists(cache_file):
        mod_time = os.path.getmtime(cache_file)
        age_hours = (time.time() - mod_time) / 3600

        if age_hours < 6:  # Use cache if less than 6 hours old
            print(f"Loading cached data: {cache_file}")
            df = pd.read_csv(cache_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df

    return fetch_full_history(symbol, interval, days)


if __name__ == '__main__':
    df = load_or_fetch('BTCUSDT', '1h', 365)
    print(f"\nFetched {len(df)} rows")
    print(df.head())
    print(df.tail())
