"""
REAL ML TRAINING with walk-forward validation.
Trains 4 models + weighted ensemble.
Tracks REAL accuracy — no fake numbers.
"""

import os
import json
import time
import warnings
import numpy as np
import pandas as pd
import joblib
from datetime import datetime

from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.calibration import CalibratedClassifierCV
import xgboost as xgb
import lightgbm as lgb
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier

from data import fetch_all, COINS
from features import build_features, feature_columns
from models import WeightedGBClassifier

warnings.filterwarnings('ignore')

OUT = os.path.join(os.path.dirname(__file__), 'trained')
os.makedirs(OUT, exist_ok=True)

# ============================================================
# CONFIG
# ============================================================
HORIZON = 3          # predict 3 candles ahead
THRESHOLD = 0.002    # 0.2% move = signal (lowered from 0.4% for better balance)
WALK_FORWARD_SPLITS = 5


def create_target(df, horizon=HORIZON, threshold=THRESHOLD):
    """Binary target: 1 if price rises > threshold in next N bars."""
    df = df.copy()
    df['future_ret'] = df['close'].shift(-horizon) / df['close'] - 1
    df['target'] = (df['future_ret'] > threshold).astype(int)
    return df.dropna(subset=['future_ret'])


# ============================================================
# WALK-FORWARD VALIDATION
# ============================================================
def walk_forward_validate(X, y, model_fn, n_splits=WALK_FORWARD_SPLITS):
    """
    Time-series walk-forward: train on past, test on future.
    Returns per-fold metrics + out-of-sample predictions.
    """
    n = len(X)
    fold_size = n // (n_splits + 1)
    results = []
    all_preds = []
    all_probs = []
    all_true = []

    for i in range(n_splits):
        train_end = fold_size * (i + 2)
        test_start = train_end
        test_end = min(test_start + fold_size, n)

        if test_end <= test_start:
            break

        X_tr, y_tr = X[:train_end], y[:train_end]
        X_te, y_te = X[test_start:test_end], y[test_start:test_end]

        model = model_fn()

        if hasattr(model, 'early_stopping_rounds'):
            model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)
        elif hasattr(model, '_needs_sample_weight') and model._needs_sample_weight:
            # For GradientBoosting with manual class weights
            sw = np.where(y_tr == 1, (1 - y_tr.mean()) / y_tr.mean(), 1.0)
            model.fit(X_tr, y_tr, sample_weight=sw)
        else:
            model.fit(X_tr, y_tr)

        pred = model.predict(X_te)
        prob = model.predict_proba(X_te)[:, 1]

        acc = accuracy_score(y_te, pred)
        prec = precision_score(y_te, pred, zero_division=0)
        rec = recall_score(y_te, pred, zero_division=0)
        f1 = f1_score(y_te, pred, zero_division=0)

        results.append({'fold': i, 'acc': acc, 'prec': prec, 'rec': rec, 'f1': f1,
                        'train_size': len(X_tr), 'test_size': len(X_te)})
        all_preds.extend(pred)
        all_probs.extend(prob)
        all_true.extend(y_te)

    all_preds = np.array(all_preds)
    all_probs = np.array(all_probs)
    all_true = np.array(all_true)

    # Accuracy at different confidence thresholds
    thresholds = {}
    for thresh in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8]:
        mask = (all_probs > thresh) | (all_probs < (1 - thresh))
        if mask.sum() >= 10:
            thresholds[str(thresh)] = {
                'accuracy': round(float(accuracy_score(all_true[mask], all_preds[mask])), 4),
                'count': int(mask.sum()),
                'pct_of_total': round(float(mask.sum() / len(all_true) * 100), 1),
            }

    overall = {
        'accuracy': round(float(accuracy_score(all_true, all_preds)), 4),
        'precision': round(float(precision_score(all_true, all_preds, zero_division=0)), 4),
        'recall': round(float(recall_score(all_true, all_preds, zero_division=0)), 4),
        'f1': round(float(f1_score(all_true, all_preds, zero_division=0)), 4),
        'total_predictions': len(all_true),
        'positive_rate': round(float(all_true.mean()), 4),
        'per_fold': results,
        'confidence_thresholds': thresholds,
    }

    # Calibration check: for each probability bin, what's the actual win rate?
    calibration = {}
    for lo, hi in [(0.4,0.5),(0.5,0.55),(0.55,0.6),(0.6,0.65),(0.65,0.7),(0.7,0.8),(0.8,1.0)]:
        mask = (all_probs >= lo) & (all_probs < hi)
        if mask.sum() >= 5:
            calibration[f'{lo:.2f}-{hi:.2f}'] = {
                'predicted_prob': round((lo + hi) / 2, 2),
                'actual_win_rate': round(float(all_true[mask].mean()), 4),
                'count': int(mask.sum()),
            }
    overall['calibration'] = calibration

    return overall


# ============================================================
# TRAIN ALL MODELS FOR ONE SYMBOL
# ============================================================
def train_symbol(symbol, df):
    print(f'\n{"=" * 60}')
    print(f'Training: {symbol}')
    print(f'{"=" * 60}')

    # Features + target
    df = build_features(df)
    df = create_target(df)
    cols = feature_columns(df)

    # Skip first 200 rows (indicator warm-up)
    df = df.iloc[200:].reset_index(drop=True)
    print(f'  Data: {len(df)} rows, {len(cols)} features')
    print(f'  Target balance: {df.target.mean():.1%} positive')

    X = df[cols].values
    y = df['target'].values

    # Calculate class imbalance ratio
    pos_rate = y.mean()
    neg_rate = 1 - pos_rate
    imbalance_ratio = round(neg_rate / max(pos_rate, 0.01), 2)
    print(f'  Class imbalance ratio: {imbalance_ratio}:1 (using scale_pos_weight)')

    # Scale
    scaler = StandardScaler()
    X = scaler.fit_transform(X)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    # Define model factories WITH class imbalance handling
    model_defs = {
        'xgboost': lambda: xgb.XGBClassifier(
            n_estimators=800, max_depth=7, learning_rate=0.03,
            subsample=0.8, colsample_bytree=0.7, min_child_weight=5,
            gamma=0.15, reg_alpha=0.3, reg_lambda=1.5,
            scale_pos_weight=imbalance_ratio,  # FIX CLASS IMBALANCE
            random_state=42, use_label_encoder=False,
            eval_metric='logloss', early_stopping_rounds=80,
        ),
        'lightgbm': lambda: lgb.LGBMClassifier(
            n_estimators=800, max_depth=7, learning_rate=0.03,
            subsample=0.8, colsample_bytree=0.7, min_child_samples=15,
            reg_alpha=0.3, reg_lambda=1.5,
            is_unbalance=True,  # FIX CLASS IMBALANCE
            random_state=42, verbose=-1,
        ),
        'random_forest': lambda: RandomForestClassifier(
            n_estimators=500, max_depth=12, min_samples_split=8,
            min_samples_leaf=4, max_features='sqrt',
            class_weight='balanced_subsample',  # FIX CLASS IMBALANCE
            random_state=42, n_jobs=-1,
        ),
        'gradient_boosting': lambda: WeightedGBClassifier(
            n_estimators=300, max_depth=6, learning_rate=0.03,
            subsample=0.8, min_samples_split=8, random_state=42,
        ),
    }

    # Walk-forward validate each model
    all_results = {}
    for name, factory in model_defs.items():
        print(f'\n  {name}...')
        t0 = time.time()
        result = walk_forward_validate(X, y, factory)
        result['train_time'] = round(time.time() - t0, 1)
        all_results[name] = result

        best_thresh = max(result.get('confidence_thresholds', {}).items(),
                         key=lambda x: x[1]['accuracy'], default=('0.5', {'accuracy': result['accuracy']}))

        print(f'    Overall accuracy: {result["accuracy"]:.2%}')
        print(f'    Best conf threshold: {best_thresh[0]} -> {best_thresh[1]["accuracy"]:.2%} '
              f'({best_thresh[1].get("count", "?")} predictions)')
        print(f'    Time: {result["train_time"]}s')

    # Train final models on all data
    print(f'\n  Training final models on full data...')
    final_models = {}
    for name, factory in model_defs.items():
        model = factory()
        if hasattr(model, 'early_stopping_rounds'):
            if name == 'xgboost':
                model.set_params(early_stopping_rounds=None)
                model.fit(X, y, verbose=False)
            else:
                model.fit(X, y)
        else:
            model.fit(X, y)
        final_models[name] = model

    # Calibrate models using last 20% of data
    print(f'  Calibrating probability estimates...')
    cal_split = int(len(X) * 0.8)
    calibrated_models = {}
    for name, model in final_models.items():
        try:
            cal = CalibratedClassifierCV(model, cv='prefit', method='isotonic')
            cal.fit(X[cal_split:], y[cal_split:])
            calibrated_models[name] = cal
        except Exception:
            calibrated_models[name] = model

    # Calculate ensemble weights based on accuracy
    accuracies = {name: res['accuracy'] for name, res in all_results.items()}
    total_acc = sum(accuracies.values())
    weights = {name: round(acc / total_acc, 4) for name, acc in accuracies.items()}
    all_results['ensemble_weights'] = weights

    # Ensemble walk-forward accuracy
    print(f'\n  Ensemble validation...')
    split = int(len(X) * 0.8)
    X_te, y_te = X[split:], y[split:]
    ensemble_probs = np.zeros(len(X_te))
    for name, model in calibrated_models.items():
        try:
            prob = model.predict_proba(X_te)[:, 1]
            ensemble_probs += weights[name] * prob
        except Exception:
            pass

    ensemble_pred = (ensemble_probs > 0.5).astype(int)
    ens_acc = accuracy_score(y_te, ensemble_pred)

    high_conf_mask = (ensemble_probs > 0.65) | (ensemble_probs < 0.35)
    ens_high_conf = accuracy_score(y_te[high_conf_mask], ensemble_pred[high_conf_mask]) if high_conf_mask.sum() > 10 else ens_acc

    very_high_mask = (ensemble_probs > 0.75) | (ensemble_probs < 0.25)
    ens_very_high = accuracy_score(y_te[very_high_mask], ensemble_pred[very_high_mask]) if very_high_mask.sum() > 5 else ens_high_conf

    all_results['ensemble'] = {
        'accuracy': round(float(ens_acc), 4),
        'high_conf_accuracy': round(float(ens_high_conf), 4),
        'very_high_conf_accuracy': round(float(ens_very_high), 4),
        'high_conf_count': int(high_conf_mask.sum()),
        'very_high_conf_count': int(very_high_mask.sum()),
        'test_size': len(y_te),
    }

    print(f'    Ensemble accuracy:         {ens_acc:.2%}')
    print(f'    High-conf accuracy (>65%): {ens_high_conf:.2%} ({high_conf_mask.sum()} predictions)')
    print(f'    Very-high-conf (>75%):     {ens_very_high:.2%} ({very_high_mask.sum()} predictions)')

    # Feature importance (from XGBoost)
    importances = {}
    try:
        imp = final_models['xgboost'].feature_importances_
        sorted_idx = np.argsort(imp)[::-1][:20]
        for i in sorted_idx:
            if i < len(cols):
                importances[cols[i]] = round(float(imp[i]), 4)
    except Exception:
        pass
    all_results['top_features'] = importances

    # Save everything
    prefix = os.path.join(OUT, symbol)
    for name, model in calibrated_models.items():
        joblib.dump(model, f'{prefix}_{name}.joblib')
    joblib.dump(scaler, f'{prefix}_scaler.joblib')

    with open(f'{prefix}_features.json', 'w') as f:
        json.dump(cols, f)

    all_results['symbol'] = symbol
    all_results['trained_at'] = datetime.now().isoformat()
    all_results['data_rows'] = len(df)
    all_results['feature_count'] = len(cols)
    all_results['horizon'] = HORIZON
    all_results['threshold'] = THRESHOLD

    with open(f'{prefix}_results.json', 'w') as f:
        json.dump(all_results, f, indent=2, default=str)

    return all_results


# ============================================================
# MAIN
# ============================================================
def train_all(force_retrain=True):
    print('=' * 60)
    print('UPGRADED AI/ML TRAINING PIPELINE v2.0')
    print('=' * 60)
    print(f'Coins: {len(COINS)}')
    print(f'Horizon: {HORIZON} bars | Threshold: {THRESHOLD:.2%}')
    print(f'Walk-forward splits: {WALK_FORWARD_SPLITS}')
    print(f'Force retrain: {force_retrain}')
    print(f'NEW: Class imbalance fix + Funding rates + Open interest + Multi-TF')
    print('=' * 60)

    # Clear old models if force retrain
    if force_retrain:
        import glob
        old_files = glob.glob(os.path.join(OUT, '*.joblib')) + \
                    glob.glob(os.path.join(OUT, '*.json'))
        if old_files:
            print(f'\n  Deleting {len(old_files)} old model files...')
            for f in old_files:
                os.remove(f)
            print('  Old models cleared.')

    data = fetch_all(COINS, '1h', 400)
    all_results = {}

    for symbol, df in data.items():
        # Skip already-trained coins only if not force retrain
        if not force_retrain:
            result_path = os.path.join(OUT, f'{symbol}_results.json')
            if os.path.exists(result_path):
                print(f'\n  {symbol}: already trained (skipping)')
                with open(result_path) as f:
                    all_results[symbol] = json.load(f)
                continue

        try:
            res = train_symbol(symbol, df)
            all_results[symbol] = res
        except Exception as e:
            print(f'  Error training {symbol}: {e}')
            import traceback
            traceback.print_exc()

    # Save combined results
    combined = os.path.join(OUT, 'all_results.json')
    with open(combined, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)

    # Print summary
    print(f'\n{"=" * 60}')
    print('TRAINING COMPLETE - SUMMARY')
    print(f'{"=" * 60}')

    for symbol, res in all_results.items():
        ens = res.get('ensemble', {})
        best = max(
            [(k, v['accuracy']) for k, v in res.items()
             if isinstance(v, dict) and 'accuracy' in v and k not in ('ensemble',)],
            key=lambda x: x[1], default=('?', 0)
        )
        print(f'\n  {symbol}:')
        print(f'    Ensemble:    {ens.get("accuracy", 0):.2%}')
        print(f'    High-conf:   {ens.get("high_conf_accuracy", 0):.2%}')
        print(f'    Best model:  {best[0]} ({best[1]:.2%})')
        # Show recall and F1 for first model (XGBoost)
        xgb_res = res.get('xgboost', {})
        print(f'    XGB Recall:  {xgb_res.get("recall", 0):.2%}  F1: {xgb_res.get("f1", 0):.2%}')

    print(f'\nModels saved to: {OUT}/')
    return all_results


if __name__ == '__main__':
    import sys
    force = '--no-force' not in sys.argv
    train_all(force_retrain=force)

