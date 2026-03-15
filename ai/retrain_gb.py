"""
Retrain ONLY the gradient_boosting model for all coins.
Uses saved features.json + scaler to ensure exact feature match.
Takes ~2 hours. Run once, never need to run again.
"""
import os, sys, json, time, warnings
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
warnings.filterwarnings('ignore')

import joblib
from data import COINS, fetch_latest, fetch_binance
from features import build_features
from models import WeightedGBClassifier

OUT = os.path.join(os.path.dirname(__file__), 'trained')
HORIZON = 3
THRESHOLD = 0.002


def create_target(df):
    df = df.copy()
    df['future_ret'] = df['close'].shift(-HORIZON) / df['close'] - 1
    df['target'] = (df['future_ret'] > THRESHOLD).astype(int)
    return df.dropna(subset=['future_ret'])


def retrain_gb(symbol):
    print(f'\n{"="*40}')
    print(f'Retraining GB: {symbol}')
    print(f'{"="*40}')

    scaler_path = os.path.join(OUT, f'{symbol}_scaler.joblib')
    features_path = os.path.join(OUT, f'{symbol}_features.json')

    if not os.path.exists(scaler_path) or not os.path.exists(features_path):
        print(f'  Missing scaler or features for {symbol}, skipping')
        return False

    scaler = joblib.load(scaler_path)
    with open(features_path) as f:
        feature_cols = json.load(f)

    print(f'  Feature count: {len(feature_cols)}')

    # Fetch fresh data
    df = fetch_latest(symbol, '1h', lookback_days=60)
    if len(df) < 200:
        df = fetch_binance(symbol, '1h', 400)

    # Add 4h data
    try:
        df_4h = fetch_binance(symbol, '4h', fresh_only=True)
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

    df = build_features(df)
    df = create_target(df)
    df = df.iloc[200:].reset_index(drop=True)

    # Use ONLY the saved feature columns, pad missing with 0
    row_data = {}
    for f in feature_cols:
        if f in df.columns:
            row_data[f] = df[f].values
        else:
            row_data[f] = np.zeros(len(df))

    X = pd.DataFrame(row_data)[feature_cols].values
    y = df['target'].values

    X = scaler.transform(X)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    pos_rate = y.mean()
    print(f'  Rows: {len(X)} | Positive rate: {pos_rate:.1%}')

    t0 = time.time()
    print(f'  Training WeightedGBClassifier...')

    gb = WeightedGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.03,
        subsample=0.8, min_samples_split=8, random_state=42,
    )
    # Use 80% for training, 20% for calibration
    split = int(len(X) * 0.8)
    gb.fit(X[:split], y[:split])

    elapsed = time.time() - t0

    # Quick accuracy check  
    from sklearn.metrics import accuracy_score
    try:
        y_pred = gb.predict(X[split:])
        acc = accuracy_score(y[split:], y_pred)
        print(f'  Done in {elapsed:.1f}s | Holdout accuracy: {acc:.2%}')
    except Exception:
        print(f'  Done in {elapsed:.1f}s')


    # Save
    gb_path = os.path.join(OUT, f'{symbol}_gradient_boosting.joblib')
    joblib.dump(gb, gb_path)
    print(f'  Saved: {gb_path}')
    return True


if __name__ == '__main__':
    print('\n' + '='*50)
    print('GRADIENT BOOSTING RETRAIN (fix WeightedGBClassifier)')
    print('='*50)
    print(f'Coins: {len(COINS)}')
    print('Expected time: ~2 hours\n')

    success = 0
    failed = []
    for i, coin in enumerate(COINS):
        try:
            ok = retrain_gb(coin)
            if ok:
                success += 1
        except Exception as e:
            print(f'  ERROR for {coin}: {e}')
            import traceback
            traceback.print_exc()
            failed.append(coin)

    print('\n' + '='*50)
    print(f'DONE: {success}/{len(COINS)} succeeded')
    if failed:
        print(f'Failed: {failed}')
    print('Restart server to load new models.')
    print('='*50)
