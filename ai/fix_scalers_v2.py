"""
Quick fix: Rebuild scalers for all trained_v2 coins.
The old scaler was fit on 106 features but models expect ~60-68 selected features.
This script refits the scaler on ONLY the selected features saved in _features.json.
Run: python fix_scalers_v2.py
Takes ~5 minutes total.
"""
import os, sys, json
import numpy as np
import pandas as pd
import joblib

sys.path.insert(0, os.path.dirname(__file__))

from data import COINS, fetch_latest, fetch_binance
from features_v2 import build_features_v2
from sklearn.preprocessing import StandardScaler

OUT = os.path.join(os.path.dirname(__file__), 'trained_v2')


def fix_scaler(symbol):
    prefix = os.path.join(OUT, symbol)
    feat_path = f'{prefix}_features.json'
    scaler_path = f'{prefix}_scaler.joblib'

    if not os.path.exists(feat_path):
        print(f'  {symbol}: no features.json, skip')
        return False

    with open(feat_path) as f:
        sel_features = json.load(f)

    print(f'  {symbol}: {len(sel_features)} selected features — rebuilding scaler...')

    # Fetch data
    try:
        df = fetch_latest(symbol, '1h', lookback_days=120)
        if len(df) < 300:
            df2 = fetch_binance(symbol, '1h', 500)
            df = pd.concat([df2, df]).drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)

        # Merge 4H
        try:
            df_4h = fetch_binance(symbol, '4h', fresh_only=True)
            if len(df_4h) > 50:
                df_4h = df_4h.rename(columns={
                    'close': 'close_4h', 'high': 'high_4h', 'low': 'low_4h',
                    'volume': 'volume_4h', 'open': 'open_4h',
                })
                df_4h = df_4h[['timestamp', 'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h']]
                df = pd.merge_asof(df.sort_values('timestamp'),
                                   df_4h.sort_values('timestamp'),
                                   on='timestamp', direction='backward')
        except Exception:
            pass

        df = build_features_v2(df)
        df = df.dropna().reset_index(drop=True)

        if len(df) < 100:
            print(f'    {symbol}: insufficient data after features')
            return False

        # Build matrix with ONLY the selected features
        X = np.zeros((len(df), len(sel_features)), dtype=float)
        for i, feat in enumerate(sel_features):
            if feat in df.columns:
                X[:, i] = df[feat].values.astype(float)
            # else stays 0

        X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

        # Fit new scaler on selected features only
        new_scaler = StandardScaler()
        new_scaler.fit(X)

        # Save
        joblib.dump(new_scaler, scaler_path)
        print(f'    {symbol}: scaler rebuilt ({len(sel_features)} features, {len(df)} rows) [OK]')
        return True

    except Exception as e:
        import traceback
        print(f'    {symbol}: ERROR — {e}')
        traceback.print_exc()
        return False


if __name__ == '__main__':
    trained = [f.replace('_results.json', '') for f in os.listdir(OUT) if f.endswith('_results.json')]
    trained_symbols = [os.path.basename(t) for t in trained]

    print(f'Fixing scalers for {len(trained_symbols)} trained coins...')
    ok, fail = 0, []
    for sym in trained_symbols:
        if fix_scaler(sym):
            ok += 1
        else:
            fail.append(sym)

    print(f'\nDone: {ok}/{len(trained_symbols)} scalers rebuilt')
    if fail:
        print(f'Failed: {fail}')
    print('Now restart server.py to use the corrected scalers.')
