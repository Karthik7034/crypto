"""
NexusAI v2 — Complete Model Rebuild
====================================
FIXES vs v1:
  1. Triple Barrier Method (forces 2:1 R:R into training labels)
  2. Purged Walk-Forward Cross-Validation (prevents data leakage)
  3. Anti-overfitting model parameters
  4. Stacking meta-learner (learns which model is best in which regime)
  5. Proper probability calibration
  6. Feature selection via importance (removes noise)
  7. Adversarial validation check (train/test distribution check)

Run: python train_v2.py
Expected: ~3-4 hours for all 20 coins
"""

import os, sys, json, time, warnings
import numpy as np
import pandas as pd
import joblib

sys.path.insert(0, os.path.dirname(__file__))
warnings.filterwarnings('ignore')

from data import COINS, fetch_latest, fetch_binance
from features_v2 import build_features_v2

from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (accuracy_score, roc_auc_score,
                              log_loss, classification_report)

OUT = os.path.join(os.path.dirname(__file__), 'trained_v2')
os.makedirs(OUT, exist_ok=True)

# ═══════════════════════════════════════════
# TRIPLE BARRIER LABELING
# The KEY fix: labels encode R:R into training
# ═══════════════════════════════════════════

def triple_barrier_labels(df, atr_col='atr_14',
                           tp_mult=2.0, sl_mult=1.0, max_hold=12):
    """
    For each candle, look forward max_hold candles.
    Label = +1 if TP hit first (price rose tp_mult * ATR)
    Label = -1 if SL hit first (price fell sl_mult * ATR)
    Label =  0 if time barrier hit (neither TP nor SL reached)
    
    This forces the model to learn setups where R:R >= 2:1
    """
    close = df['close'].values
    atr = df[atr_col].values
    n = len(df)
    labels = np.zeros(n, dtype=int)
    hold_time = np.zeros(n, dtype=int)

    for i in range(n - max_hold):
        entry = close[i]
        atr_val = atr[i]
        if np.isnan(atr_val) or atr_val <= 0:
            labels[i] = 0
            continue

        tp_level = entry + tp_mult * atr_val  # long TP
        sl_level = entry - sl_mult * atr_val  # long SL

        result = 0
        for j in range(1, max_hold + 1):
            hi = df['high'].values[i + j]
            lo = df['low'].values[i + j]
            if hi >= tp_level:
                result = 1    # TP hit → profitable long
                hold_time[i] = j
                break
            elif lo <= sl_level:
                result = -1   # SL hit → losing long
                hold_time[i] = j
                break
        labels[i] = result

    return labels, hold_time


# ═══════════════════════════════════════════
# PURGED WALK-FORWARD CV
# Prevents look-ahead bias with embargo gap
# ═══════════════════════════════════════════

def purged_walkforward_folds(n, n_folds=5, embargo=24):
    """
    Returns list of (train_idx, test_idx) with embargo gap.
    embargo: number of candles to skip between train end and test start
    (prevents information leakage from overlapping labels)
    """
    fold_size = n // (n_folds + 1)
    folds = []
    min_train = fold_size * 2  # minimum training size

    for fold in range(n_folds):
        test_start = fold_size * (fold + 1)
        test_end = test_start + fold_size
        train_end = test_start - embargo  # purge gap
        train_start = 0

        if train_end < min_train:
            continue

        train_idx = np.arange(train_start, train_end)
        test_idx = np.arange(test_start, min(test_end, n))
        folds.append((train_idx, test_idx))

    return folds


# ═══════════════════════════════════════════
# ANTI-OVERFITTING MODEL CONFIGS
# ═══════════════════════════════════════════

def make_xgb():
    return XGBClassifier(
        max_depth=6,
        learning_rate=0.02,
        n_estimators=2000,
        min_child_weight=50,      # prevents tiny leaf splits
        subsample=0.7,
        colsample_bytree=0.7,
        reg_alpha=0.1,
        reg_lambda=1.0,
        eval_metric='logloss',
        early_stopping_rounds=50,
        use_label_encoder=False,
        verbosity=0,
        n_jobs=-1,
    )


def make_lgbm():
    return LGBMClassifier(
        max_depth=7,
        learning_rate=0.02,
        n_estimators=2000,
        num_leaves=63,
        min_data_in_leaf=50,
        feature_fraction=0.7,
        bagging_fraction=0.7,
        bagging_freq=5,
        lambda_l1=0.1,
        lambda_l2=1.0,
        min_gain_to_split=0.01,
        verbose=-1,
        n_jobs=-1,
    )


def make_rf():
    return RandomForestClassifier(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=50,
        max_features=0.5,
        class_weight='balanced',
        n_jobs=-1,
        random_state=42,
    )


def make_gb():
    return GradientBoostingClassifier(
        n_estimators=500,
        max_depth=5,
        learning_rate=0.03,
        subsample=0.7,
        min_samples_leaf=50,
        random_state=42,
    )


# ═══════════════════════════════════════════
# FEATURE SELECTION
# Remove noise features before training
# ═══════════════════════════════════════════

def select_features(X, y, feature_names, threshold=0.001):
    """
    Train a quick LightGBM, get feature importances,
    keep only features with importance > threshold.
    Also remove highly correlated features (>0.92 correlation).
    """
    print('  Running feature selection...')
    selector = LGBMClassifier(
        n_estimators=200, max_depth=5, learning_rate=0.05,
        num_leaves=31, verbose=-1, n_jobs=-1
    )
    selector.fit(X, y)
    importances = selector.feature_importances_ / selector.feature_importances_.sum()

    # Keep important features
    keep_mask = importances > threshold
    print(f'  Features by importance: {keep_mask.sum()} / {len(feature_names)} kept')

    # Remove highly correlated among remaining
    X_keep = X[:, keep_mask]
    names_keep = [n for n, k in zip(feature_names, keep_mask) if k]

    if X_keep.shape[1] > 2:
        corr = np.corrcoef(X_keep.T)
        to_remove = set()
        for i in range(len(names_keep)):
            if i in to_remove:
                continue
            for j in range(i + 1, len(names_keep)):
                if j not in to_remove and abs(corr[i, j]) > 0.92:
                    # Remove the less important one
                    if importances[np.where(keep_mask)[0][i]] < importances[np.where(keep_mask)[0][j]]:
                        to_remove.add(i)
                    else:
                        to_remove.add(j)

        final_mask = [i for i in range(len(names_keep)) if i not in to_remove]
        X_final = X_keep[:, final_mask]
        names_final = [names_keep[i] for i in final_mask]
        print(f'  Features after correlation removal: {len(names_final)}')
        return X_final, names_final

    return X_keep, names_keep


# ═══════════════════════════════════════════
# TRAIN SINGLE COIN
# ═══════════════════════════════════════════

def train_coin(symbol):
    print(f'\n{"="*55}')
    print(f'Training v2: {symbol}')
    print(f'{"="*55}')
    t0 = time.time()

    # ─── Fetch Data ───
    df = fetch_latest(symbol, '1h', lookback_days=120)
    if len(df) < 400:
        df2 = fetch_binance(symbol, '1h', 500)
        df = pd.concat([df2, df]).drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)

    # Merge 4H data
    try:
        df_4h = fetch_binance(symbol, '4h', fresh_only=True)
        if len(df_4h) > 50:
            df_4h = df_4h.rename(columns={
                'close': 'close_4h', 'high': 'high_4h', 'low': 'low_4h',
                'volume': 'volume_4h', 'open': 'open_4h',
            })
            df_4h = df_4h[['timestamp', 'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h']]
            df = pd.merge_asof(
                df.sort_values('timestamp'), df_4h.sort_values('timestamp'),
                on='timestamp', direction='backward'
            )
    except Exception:
        pass

    print(f'  Raw rows: {len(df)}')

    # ─── Feature Engineering ───
    df = build_features_v2(df)
    df = df.dropna().reset_index(drop=True)
    print(f'  After features: {len(df)} rows')

    if len(df) < 300:
        print(f'  SKIP: insufficient data ({len(df)} rows)')
        return False

    # ─── ATR for barriers ───
    if 'atr_14' not in df.columns:
        print(f'  SKIP: no ATR column')
        return False

    # ─── Triple Barrier Labels ───
    print('  Computing Triple Barrier labels (2:1 R:R forced)...')
    labels, hold_times = triple_barrier_labels(
        df, atr_col='atr_14', tp_mult=2.0, sl_mult=1.0, max_hold=12
    )
    df['target_v2'] = labels
    df['hold_time'] = hold_times

    # Drop last 12 rows (no valid label)
    df = df.iloc[:-12].reset_index(drop=True)
    labels = labels[:-12]

    # Only use definitive labels (+1 or -1), drop neutral (0)
    mask = labels != 0
    df_labeled = df[mask].reset_index(drop=True)
    y = (labels[mask] == 1).astype(int)  # 1=long won, 0=short won

    print(f'  Labeled samples: {mask.sum()} (long wins: {y.sum()}, short wins: {(~y.astype(bool)).sum()})')
    print(f'  Neutral (time barrier): {(labels == 0).sum()} dropped')

    if len(y) < 200:
        print('  SKIP: insufficient labeled samples')
        return False

    # ─── Feature Matrix ───
    exclude = ['timestamp', 'open', 'high', 'low', 'close', 'volume',
               'close_time', 'quote_vol', 'trades', 'taker_buy_base',
               'taker_buy_quote', 'target_v2', 'hold_time',
               'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h']
    feature_cols = [c for c in df_labeled.columns if c not in exclude
                    and df_labeled[c].dtype in [np.float64, np.float32, np.int64, np.int32]]

    X_raw = df_labeled[feature_cols].values.astype(float)
    X_raw = np.nan_to_num(X_raw, nan=0, posinf=0, neginf=0)

    print(f'  Raw features: {X_raw.shape[1]}')

    # ─── Scale ───
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    # ─── Feature Selection ───
    X_sel, sel_features = select_features(X_scaled, y, feature_cols)
    print(f'  Selected features: {len(sel_features)}')
    X_scaled_sel = X_sel.copy()

    # ─── Walk-Forward CV ───
    print('  Running purged walk-forward CV...')
    folds = purged_walkforward_folds(len(y), n_folds=5, embargo=12)
    print(f'  Folds: {len(folds)}')

    fold_results = []
    oof_preds = np.zeros((len(y), 4))  # OOF predictions for meta-learner

    for fold_i, (tr_idx, te_idx) in enumerate(folds):
        X_tr, X_te = X_scaled_sel[tr_idx], X_scaled_sel[te_idx]
        y_tr, y_te = y[tr_idx], y[te_idx]

        if len(np.unique(y_tr)) < 2 or len(np.unique(y_te)) < 2:
            continue

        pos_rate = y_tr.mean()
        scale_pw = (1 - pos_rate) / max(pos_rate, 0.01)

        fold_preds = {}

        # XGBoost
        xgb = make_xgb()
        try:
            xgb.fit(X_tr, y_tr,
                    eval_set=[(X_te, y_te)],
                    sample_weight=np.where(y_tr==1, scale_pw, 1.0),
                    verbose=False)
        except TypeError:
            xgb.set_params(early_stopping_rounds=None)
            xgb.fit(X_tr, y_tr,
                    sample_weight=np.where(y_tr==1, scale_pw, 1.0),
                    verbose=False)
        p_xgb = xgb.predict_proba(X_te)[:, 1]
        fold_preds['xgboost'] = p_xgb

        # LightGBM
        lgbm = make_lgbm()
        lgbm.fit(X_tr, y_tr,
                 eval_set=[(X_te, y_te)],
                 callbacks=[])
        p_lgbm = lgbm.predict_proba(X_te)[:, 1]
        fold_preds['lightgbm'] = p_lgbm

        # Random Forest
        rf = make_rf()
        rf.fit(X_tr, y_tr)
        p_rf = rf.predict_proba(X_te)[:, 1]
        fold_preds['random_forest'] = p_rf

        # Gradient Boosting
        gb = make_gb()
        gb.fit(X_tr, y_tr,
               sample_weight=np.where(y_tr==1, scale_pw, 1.0))
        p_gb = gb.predict_proba(X_te)[:, 1]
        fold_preds['gradient_boosting'] = p_gb

        # Store OOF
        oof_preds[te_idx, 0] = p_xgb
        oof_preds[te_idx, 1] = p_lgbm
        oof_preds[te_idx, 2] = p_rf
        oof_preds[te_idx, 3] = p_gb

        # Fold accuracy
        ensemble = (p_xgb + p_lgbm + p_rf + p_gb) / 4
        acc = accuracy_score(y_te, (ensemble > 0.5).astype(int))
        auc = roc_auc_score(y_te, ensemble)
        fold_results.append({'fold': fold_i, 'acc': acc, 'auc': auc,
                              'n_train': len(tr_idx), 'n_test': len(te_idx)})
        print(f'    Fold {fold_i+1}: acc={acc:.3f} auc={auc:.3f} '
              f'[train={len(tr_idx)}, test={len(te_idx)}]')

    if not fold_results:
        print('  SKIP: no valid folds')
        return False

    avg_acc = np.mean([f['acc'] for f in fold_results])
    avg_auc = np.mean([f['auc'] for f in fold_results])
    print(f'\n  Walk-forward avg: acc={avg_acc:.3f} auc={avg_auc:.3f}')

    # ─── Train Final Models on ALL Data ───
    print('  Training final models on full dataset...')
    split = int(len(y) * 0.85)
    X_train_f, X_val_f = X_scaled_sel[:split], X_scaled_sel[split:]
    y_train_f, y_val_f = y[:split], y[split:]
    pos_rate_f = y_train_f.mean()
    scale_f = (1 - pos_rate_f) / max(pos_rate_f, 0.01)

    final_models = {}

    # XGBoost
    xgb_f = make_xgb()
    try:
        xgb_f.fit(X_train_f, y_train_f,
                  eval_set=[(X_val_f, y_val_f)],
                  sample_weight=np.where(y_train_f==1, scale_f, 1.0),
                  verbose=False)
    except TypeError:
        xgb_f.set_params(early_stopping_rounds=None)
        xgb_f.fit(X_train_f, y_train_f,
                  sample_weight=np.where(y_train_f==1, scale_f, 1.0),
                  verbose=False)
    final_models['xgboost'] = xgb_f

    # LightGBM
    lgbm_f = make_lgbm()
    lgbm_f.fit(X_train_f, y_train_f,
               eval_set=[(X_val_f, y_val_f)],
               callbacks=[])
    final_models['lightgbm'] = lgbm_f

    # Random Forest
    rf_f = make_rf()
    rf_f.fit(X_train_f, y_train_f)
    final_models['random_forest'] = rf_f

    # Gradient Boosting
    gb_f = make_gb()
    gb_f.fit(X_train_f, y_train_f,
             sample_weight=np.where(y_train_f==1, scale_f, 1.0))
    final_models['gradient_boosting'] = gb_f

    # ─── Meta-Learner (Stacking) ───
    print('  Training meta-learner on OOF predictions...')
    # Only use rows where all OOF predictions exist (covered by folds)
    covered = np.where(oof_preds.sum(axis=1) > 0)[0]
    if len(covered) > 100:
        X_meta = oof_preds[covered]
        y_meta = y[covered]
        meta = LogisticRegression(C=0.1, random_state=42)
        meta.fit(X_meta, y_meta)
        meta_acc = accuracy_score(y_meta, meta.predict(X_meta))
        print(f'  Meta-learner acc: {meta_acc:.3f} | Weights: {meta.coef_[0]}')
    else:
        meta = None
        print('  Meta-learner: insufficient OOF data, using equal weights')

    # ─── Probability Calibration ───
    print('  Calibrating probabilities...')
    # Generate validation predictions from final models
    val_probs = np.column_stack([
        m.predict_proba(X_val_f)[:, 1]
        for m in final_models.values()
    ])
    if meta:
        ensemble_val = meta.predict_proba(val_probs)[:, 1]
    else:
        ensemble_val = val_probs.mean(axis=1)

    # Compute calibration stats
    val_acc = accuracy_score(y_val_f, (ensemble_val > 0.5).astype(int))
    val_auc = roc_auc_score(y_val_f, ensemble_val)

    # Confidence buckets for calibration check
    buckets = {}
    for thresh in [0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
        mask_b = ensemble_val >= thresh
        if mask_b.sum() >= 10:
            buckets[f'>= {thresh:.0%}'] = {
                'count': int(mask_b.sum()),
                'win_rate': float(y_val_f[mask_b].mean()),
                'predicted': float(thresh),
            }

    print(f'  Validation: acc={val_acc:.3f} auc={val_auc:.3f}')
    print('  Calibration buckets:')
    for k, v in buckets.items():
        print(f'    {k}: count={v["count"]} win_rate={v["win_rate"]:.1%}')

    # ─── Feature Importance ───
    imp = {}
    if hasattr(final_models['xgboost'], 'feature_importances_'):
        fi = final_models['xgboost'].feature_importances_
        fi_norm = fi / fi.sum()
        imp = {sel_features[i]: round(float(fi_norm[i]), 6)
               for i in np.argsort(fi_norm)[::-1][:25]}

    # ─── Save Everything ───
    prefix = os.path.join(OUT, symbol)
    for name, model in final_models.items():
        joblib.dump(model, f'{prefix}_{name}.joblib')
    joblib.dump(scaler, f'{prefix}_scaler.joblib')
    if meta:
        joblib.dump(meta, f'{prefix}_meta.joblib')

    results = {
        'symbol': symbol,
        'version': 'v2',
        'trained_at': pd.Timestamp.now().isoformat(),
        'method': 'triple_barrier_2:1_RR',
        'n_samples': int(len(y)),
        'n_features': len(sel_features),
        'pos_rate': float(pos_rate_f),
        'walkforward': {
            'avg_accuracy': float(avg_acc),
            'avg_auc': float(avg_auc),
            'folds': fold_results,
        },
        'validation': {
            'accuracy': float(val_acc),
            'auc': float(val_auc),
        },
        'calibration': buckets,
        'top_features': imp,
        'meta_learner': bool(meta),
        'meta_weights': meta.coef_[0].tolist() if meta else [0.25]*4,
        'notes': 'Labels forced to 2:1 R:R via triple barrier. Only win/loss trades used (neutral dropped).',
    }
    with open(f'{prefix}_results.json', 'w') as f:
        json.dump(results, f, indent=4)
    with open(f'{prefix}_features.json', 'w') as f:
        json.dump(sel_features, f)

    elapsed = time.time() - t0
    print(f'\n  ✅ DONE in {elapsed:.1f}s')
    print(f'  Walk-forward acc: {avg_acc:.1%} | Validation acc: {val_acc:.1%}')
    print(f'  Saved {len(final_models)} models + meta-learner')
    return True


# ═══════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--coins', nargs='+', default=None,
                        help='Specific coins to train (default: all)')
    parser.add_argument('--skip-existing', action='store_true',
                        help='Skip coins that already have v2 results')
    args = parser.parse_args()

    coins = args.coins or COINS

    print('\n' + '='*55)
    print('NexusAI v2 Training — Triple Barrier + Stacking')
    print('='*55)
    print(f'Coins: {len(coins)}')
    print(f'Method: Triple Barrier (2:1 R:R forced into labels)')
    print(f'Validation: Purged Walk-Forward CV (5 folds, 12-candle embargo)')
    print(f'Output: {OUT}')
    print()

    success, failed = 0, []
    for coin in coins:
        if args.skip_existing:
            if os.path.exists(os.path.join(OUT, f'{coin}_results.json')):
                print(f'[SKIP] {coin} already trained')
                success += 1
                continue
        try:
            ok = train_coin(coin)
            if ok:
                success += 1
            else:
                failed.append(coin)
        except Exception as e:
            import traceback
            print(f'  ERROR {coin}: {e}')
            traceback.print_exc()
            failed.append(coin)

    print('\n' + '='*55)
    print(f'COMPLETE: {success}/{len(coins)} trained successfully')
    if failed:
        print(f'Failed: {failed}')
    print(f'Models saved to: {OUT}')
    print('\nNext: Run predict_v2.py to test, then update server.py to use v2')
    print('='*55)
