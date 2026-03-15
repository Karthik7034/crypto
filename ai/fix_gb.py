"""
Quick fix: retrain only the gradient_boosting model for all coins 
to fix the WeightedGBClassifier pickle issue.
"""
import os, sys, json, time, warnings
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV

sys.path.insert(0, os.path.dirname(__file__))
warnings.filterwarnings('ignore')

import joblib
from data import COINS
from features import build_features, feature_columns
from models import WeightedGBClassifier

HORIZON = 3
THRESHOLD = 0.002
OUT = os.path.join(os.path.dirname(__file__), 'trained')


def create_target(df):
    df = df.copy()
    df['future_ret'] = df['close'].shift(-HORIZON) / df['close'] - 1
    df['target'] = (df['future_ret'] > THRESHOLD).astype(int)
    return df.dropna(subset=['future_ret'])


def fix_gb_for_symbol(symbol):
    result_path = os.path.join(OUT, f'{symbol}_results.json')
    if not os.path.exists(result_path):
        print(f'  {symbol}: no results, skipping')
        return

    # Load existing results
    with open(result_path) as f:
        results = json.load(f)

    # Load existing scaler
    scaler_path = os.path.join(OUT, f'{symbol}_scaler.joblib')
    if not os.path.exists(scaler_path):
        print(f'  {symbol}: no scaler, skipping')
        return

    scaler = joblib.load(scaler_path)

    # Load existing feature columns from results
    # We need the original DataFrame — load from cache
    from data import fetch_binance
    import pandas as pd
    cache_path = os.path.join(os.path.dirname(__file__), 'cache', f'{symbol}_1h_400d.csv')
    if not os.path.exists(cache_path):
        print(f'  {symbol}: no cache, skipping')
        return

    df = pd.read_csv(cache_path, parse_dates=['timestamp'])

    # Try to load 4h data
    try:
        cache_4h = os.path.join(os.path.dirname(__file__), 'cache', f'{symbol}_4h_200d.csv')
        if os.path.exists(cache_4h):
            df4 = pd.read_csv(cache_4h, parse_dates=['timestamp'])
            df4 = df4.rename(columns={'close': 'close_4h', 'high': 'high_4h', 'low': 'low_4h',
                                       'volume': 'volume_4h', 'open': 'open_4h'})
            df4 = df4[['timestamp', 'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h']]
            df = pd.merge_asof(df.sort_values('timestamp'), df4.sort_values('timestamp'),
                               on='timestamp', direction='backward')
    except Exception:
        pass

    df = build_features(df)
    df = create_target(df)
    cols = feature_columns(df)
    df = df.iloc[200:].reset_index(drop=True)

    X = df[cols].values
    y = df['target'].values

    # Scale using existing scaler (consistent with other models)
    X_scaled = scaler.transform(X)
    X_scaled = np.nan_to_num(X_scaled, nan=0, posinf=0, neginf=0)

    pos_rate = y.mean()
    imbalance_ratio = round((1 - pos_rate) / max(pos_rate, 0.01), 2)

    print(f'  Training WeightedGB for {symbol} ({len(X_scaled)} rows, ratio={imbalance_ratio})')
    t0 = time.time()

    gb = WeightedGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.03,
        subsample=0.8, min_samples_split=8, random_state=42,
    )
    gb.fit(X_scaled, y)

    # Calibrate
    cal = CalibratedClassifierCV(gb, cv='prefit', method='isotonic')
    split = int(len(X_scaled) * 0.8)
    cal.fit(X_scaled[split:], y[split:])

    # Save
    gb_path = os.path.join(OUT, f'{symbol}_gradient_boosting.joblib')
    cal_path = os.path.join(OUT, f'{symbol}_gradient_boosting_cal.joblib')
    joblib.dump(gb, gb_path)
    joblib.dump(cal, cal_path)

    print(f'    Done in {time.time()-t0:.1f}s -> saved {symbol}_gradient_boosting.joblib')


if __name__ == '__main__':
    print('=' * 50)
    print('QUICK FIX: Retraining GradientBoosting with proper import')
    print('=' * 50)
    for coin in COINS:
        fix_gb_for_symbol(coin)
    print('\nDone! All gradient_boosting models fixed.')
