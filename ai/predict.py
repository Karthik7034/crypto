"""
Loads trained models and generates REAL predictions
with calibrated confidence scores.
"""

import os
import json
import numpy as np
import pandas as pd
import joblib
from datetime import datetime

from data import fetch_binance, fetch_latest, fetch_news_sentiment, fetch_fear_greed
from features import build_features, feature_columns

MODELS_DIR = os.path.join(os.path.dirname(__file__), 'trained')

# ═══ SIGNAL STABILITY CACHE ═══
# Stores last signal per symbol to prevent rapid flipping
# Format: {symbol: {'signal': 'STRONG_BUY', 'w_buy': 0.74, 'cycle': 1}}
_signal_cache: dict = {}


class AIPredictor:
    def __init__(self, symbol):
        self.symbol = symbol
        self.models = {}
        self.scaler = None
        self.features = []
        self.results = {}
        self.weights = {}
        self.loaded = False
        self._load()

    def _load(self):
        # Import WeightedGBClassifier so joblib can find it for new models
        try:
            from models import WeightedGBClassifier  # noqa: F401
        except ImportError:
            pass

        prefix = os.path.join(MODELS_DIR, self.symbol)
        names = ['xgboost', 'lightgbm', 'random_forest', 'gradient_boosting']
        for n in names:
            p = f'{prefix}_{n}.joblib'
            if os.path.exists(p):
                try:
                    self.models[n] = joblib.load(p)
                except Exception as e:
                    print(f'  Warning: could not load {n} for {self.symbol}: {e}')
                    # Skip this model — ensemble will work with remaining models
        sp = f'{prefix}_scaler.joblib'
        if os.path.exists(sp):
            self.scaler = joblib.load(sp)
        fp = f'{prefix}_features.json'
        if os.path.exists(fp):
            with open(fp) as f:
                self.features = json.load(f)
        rp = f'{prefix}_results.json'
        if os.path.exists(rp):
            with open(rp) as f:
                self.results = json.load(f)
            self.weights = self.results.get('ensemble_weights', {})
        self.loaded = bool(self.models) and self.scaler is not None
        if self.loaded:
            print(f'  Loaded {self.symbol}: {len(self.models)} models ({list(self.models.keys())})')

    def predict(self):
        if not self.loaded:
            return self._empty()

        try:
            # LIVE data: fetch historical + append latest candles (fresh prices every cycle)
            df = fetch_latest(self.symbol, '1h', lookback_days=30)
            if len(df) < 100:
                # Fallback to cache
                df = fetch_binance(self.symbol, '1h', 250)
            if len(df) < 100:
                return self._empty()

            # Fetch fresh 4h candles for multi-timeframe features
            try:
                df_4h = fetch_binance(self.symbol, '4h', fresh_only=True)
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
            avail = [f for f in self.features if f in df.columns]
            if len(avail) < 20:
                return self._empty()

            # Build feature matrix for only available features, pad missing with 0
            row_data = {}
            for f in self.features:
                if f in df.columns:
                    row_data[f] = [float(df[f].iloc[-1])]
                else:
                    row_data[f] = [0.0]

            X = pd.DataFrame(row_data)[self.features].values
            X = self.scaler.transform(X)
            X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

            preds = {}
            probs = {}
            for name, model in self.models.items():
                try:
                    p = model.predict_proba(X)[0]
                    preds[name] = int(p[1] > 0.5)
                    probs[name] = {'sell': round(float(p[0]), 4), 'buy': round(float(p[1]), 4)}
                except Exception:
                    pass

            if not probs:
                return self._empty()

            # ═══ WEIGHTED ENSEMBLE ═══
            w_buy = sum(self.weights.get(n, 0.25) * p['buy'] for n, p in probs.items())
            w_sell = 1 - w_buy

            # ═══ MODEL CONSENSUS — count how many models vote each way ═══
            n_models = len(probs)
            buy_votes = sum(1 for p in probs.values() if p['buy'] > 0.5)
            sell_votes = n_models - buy_votes

            # ═══ STRICT SIGNAL THRESHOLDS ═══
            # STRONG signal: needs 72%+ ensemble buy prob AND 3+ models agree
            # BUY/SELL:      needs 65%+ AND 3+ models agree
            # HOLD:          everything else (the safe default)
            prev = _signal_cache.get(self.symbol, {})
            prev_signal = prev.get('signal', 'HOLD')
            prev_w_buy  = prev.get('w_buy', 0.5)

            # Direction alignment: does current signal match previous?
            cur_is_buy  = w_buy > 0.5
            prev_is_buy = prev_w_buy > 0.5
            direction_flip = (cur_is_buy != prev_is_buy) and prev_signal != 'HOLD'

            # Determine raw signal from thresholds
            # For a flip (BUY→SELL or SELL→BUY), require EXTRA confirmation (75%+)
            flip_threshold  = 0.75   # Need 75% to FLIP direction
            strong_threshold = 0.72  # Need 72% for STRONG signal (same direction)
            normal_threshold = 0.65  # Need 65% for BUY/SELL (same direction)
            consensus_needed = max(3, n_models - 1)  # Need 3/4 or all models to agree

            if direction_flip:
                # Only flip if very confident AND near-unanimous
                if w_buy > flip_threshold and buy_votes >= consensus_needed:
                    sig = 'STRONG_BUY' if w_buy > 0.78 else 'BUY'
                elif w_sell > flip_threshold and sell_votes >= consensus_needed:
                    sig = 'STRONG_SELL' if w_sell > 0.78 else 'SELL'
                else:
                    sig = 'HOLD'  # Not confident enough to flip — hold steady
            else:
                # Same direction: use normal thresholds
                if w_buy > strong_threshold and buy_votes >= consensus_needed:
                    sig = 'STRONG_BUY'
                elif w_buy > normal_threshold and buy_votes >= max(2, consensus_needed - 1):
                    sig = 'BUY'
                elif w_sell > strong_threshold and sell_votes >= consensus_needed:
                    sig = 'STRONG_SELL'
                elif w_sell > normal_threshold and sell_votes >= max(2, consensus_needed - 1):
                    sig = 'SELL'
                else:
                    sig = 'HOLD'

            # ═══ TREND CONFIRMATION — must align with higher timeframe ═══
            # If we have 4h data, check that signal direction matches 4h trend
            if sig not in ('HOLD',) and 'mtf_trend_aligned' in df.columns:
                mtf_aligned = float(df['mtf_trend_aligned'].iloc[-1])
                if sig in ('STRONG_BUY', 'BUY') and mtf_aligned < 0.3:
                    # Trying to buy against 4h downtrend — downgrade
                    sig = 'HOLD'
                elif sig in ('STRONG_SELL', 'SELL') and mtf_aligned > 0.7:
                    # Trying to sell against 4h uptrend — downgrade
                    sig = 'HOLD'

            # ═══ STORE IN CACHE for next cycle's stability check ═══
            _signal_cache[self.symbol] = {'signal': sig, 'w_buy': w_buy, 'cycle': prev.get('cycle', 0) + 1}

            # Model votes string
            agreement = round(max(buy_votes, sell_votes) / n_models * 100, 0)

            # ═══ CONFIDENCE — calibrated to actual ensemble accuracy ═══
            # Measures how far the ensemble probability is from the decision threshold
            if sig == 'HOLD':
                confidence = 0  # No signal = no confidence shown
            else:
                raw_conf = abs(w_buy - 0.5) * 200  # 0–100 scale
                calibration = self.results.get('ensemble', {})
                if raw_conf > 44:  # > 72% weighted prob
                    calib_acc = calibration.get('very_high_conf_accuracy',
                                 calibration.get('high_conf_accuracy',
                                  calibration.get('accuracy', 0.5)))
                elif raw_conf > 30:  # > 65% weighted prob
                    calib_acc = calibration.get('high_conf_accuracy',
                                 calibration.get('accuracy', 0.5))
                else:
                    calib_acc = calibration.get('accuracy', 0.5)
                # Scale confidence: ranges from ~65% (threshold) to ~92% (very strong)
                confidence = round(min(max(calib_acc * 100 * (0.75 + raw_conf / 200 * 0.25), 60), 92), 1)

            latest = df.iloc[-1]

            # Key indicator values for reasoning
            reasoning = []
            for col, label, bull_cond, bear_cond in [
                ('rsi_14', 'RSI(14)', lambda v: v < 35, lambda v: v > 65),
                ('macd_hist', 'MACD Histogram', lambda v: v > 0, lambda v: v < 0),
                ('dist_sma_50', 'Price vs SMA50', lambda v: v > 0.01, lambda v: v < -0.01),
                ('bb_pct', 'Bollinger Position', lambda v: v < 0.2, lambda v: v > 0.8),
                ('vol_ratio_20', 'Volume vs 20MA', lambda v: v > 1.5, lambda v: v < 0.5),
                ('mfi', 'Money Flow Index', lambda v: v < 25, lambda v: v > 75),
                ('stoch_k', 'Stochastic %K', lambda v: v < 25, lambda v: v > 75),
                ('cmf', 'Chaikin Money Flow', lambda v: v > 0.1, lambda v: v < -0.1),
                ('buy_pressure', 'Buy Pressure', lambda v: v > 0.55, lambda v: v < 0.45),
                ('hurst', 'Hurst Exponent', lambda v: v > 0.55, lambda v: v < 0.45),
                # NEW: Funding rate
                ('fr_current', 'Funding Rate', lambda v: v < -0.0005, lambda v: v > 0.0005),
                # NEW: Open interest change
                ('oi_change_4h', 'OI Change (4h)', lambda v: v > 0.02, lambda v: v < -0.02),
                # NEW: 4h trend alignment
                ('mtf_trend_aligned', '4h Trend Aligned', lambda v: v > 0.5, lambda v: v < 0.5),
                # NEW: 4h RSI
                ('mtf_4h_rsi', '4h RSI', lambda v: v < 35, lambda v: v > 65),
            ]:
                if col in df.columns:
                    val = float(latest.get(col, 0))
                    if bull_cond(val):
                        direction = 'bullish'
                    elif bear_cond(val):
                        direction = 'bearish'
                    else:
                        direction = 'neutral'
                    reasoning.append({
                        'name': label,
                        'value': round(val, 4),
                        'direction': direction,
                    })

            # Market regime detection
            rsi_val = float(latest.get('rsi_14', 50))
            ret_vol = float(latest.get('ret_vol_20', 0.02))
            adx_proxy = abs(float(latest.get('dist_sma_50', 0))) * 100  # trend strength
            regime_warning = None

            if rsi_val < 25 and ret_vol > 0.03:
                market_regime = 'crash'
                regime_warning = 'Market in CRASH mode — BUY signals unreliable'
            elif rsi_val > 80 and ret_vol > 0.03:
                market_regime = 'euphoria'
                regime_warning = 'Market in EUPHORIA — SELL signals may be early'
            elif ret_vol > 0.04:
                market_regime = 'extreme_volatility'
                regime_warning = 'Extreme volatility — reduce position size'
            elif adx_proxy > 3:
                market_regime = 'strong_trend'
            elif adx_proxy < 0.5:
                market_regime = 'ranging'
                regime_warning = 'Market ranging — signals may whipsaw'
            else:
                market_regime = 'normal'

            # Funding rate warning
            fr_val = float(latest.get('fr_current', 0)) if 'fr_current' in df.columns else 0
            if fr_val > 0.001:
                if regime_warning is None:
                    regime_warning = f'High funding rate ({fr_val:.4f}) — longs overleveraged'
            elif fr_val < -0.001:
                if regime_warning is None:
                    regime_warning = f'Negative funding ({fr_val:.4f}) — shorts overleveraged, squeeze possible'

            # Model accuracies from training
            model_accs = {}
            for n in self.models:
                r = self.results.get(n, {})
                if isinstance(r, dict) and 'accuracy' in r:
                    model_accs[n] = r['accuracy']

            # ATR & volatility metrics
            atr_14 = float(latest.get('atr_14', latest['close'] * 0.02))
            atr_7 = float(latest.get('atr_7', atr_14))
            entry = float(latest['close'])
            is_buy = sig in ('BUY', 'STRONG_BUY')
            atr_pct = round(atr_14 / entry * 100, 3) if entry > 0 else 2.0

            # Volatility regime
            if atr_pct > 4:
                vol_regime = 'extreme'
                vol_factor = 0.7
            elif atr_pct > 2.5:
                vol_regime = 'high'
                vol_factor = 0.85
            elif atr_pct > 1.2:
                vol_regime = 'normal'
                vol_factor = 1.0
            else:
                vol_regime = 'low'
                vol_factor = 1.1

            # Proper SL/TP with high R:R (minimum 2.5)
            sl_atr_mult = 1.2  # Tight SL at 1.2× ATR
            risk = atr_14 * sl_atr_mult
            sl = round(entry - risk if is_buy else entry + risk, 6)
            tp1 = round(entry + risk * 2.5 if is_buy else entry - risk * 2.5, 6)  # R:R = 2.5
            tp2 = round(entry + risk * 3.5 if is_buy else entry - risk * 3.5, 6)  # R:R = 3.5
            tp3 = round(entry + risk * 5.0 if is_buy else entry - risk * 5.0, 6)  # R:R = 5.0
            rr = 2.5  # Primary R:R ratio

            # Signal quality score = confidence × R:R × vol_factor (max ~230)
            quality_score = round(confidence * (rr / 2.0) * vol_factor, 1)

            # Timeframe classification based on ATR
            if atr_pct > 3:
                timeframe = '5m'
                tf_label = 'Scalp'
            elif atr_pct > 1.8:
                timeframe = '15m'
                tf_label = 'Short-term'
            elif atr_pct > 0.8:
                timeframe = '1h'
                tf_label = 'Intraday'
            else:
                timeframe = '4h'
                tf_label = 'Swing'

            # 24h price range
            high_24h = float(df['high'].tail(24).max()) if len(df) >= 24 else entry * 1.02
            low_24h = float(df['low'].tail(24).min()) if len(df) >= 24 else entry * 0.98
            range_24h = round((high_24h - low_24h) / entry * 100, 2)

            # Position sizing helpers (for frontend calculation)
            sl_distance_pct = round(abs(entry - sl) / entry * 100, 3)

            # Liquidation distances at various leverages
            liq_distances = {}
            for lev in [2, 3, 5, 10, 20, 50, 75, 100, 125]:
                liq_dist = round(100.0 / lev * 0.95, 2)  # 95% of theoretical (fees/funding)
                liq_distances[str(lev)] = liq_dist

            # Max safe leverage (SL must be < 60% of liquidation distance)
            max_safe_lev = 125
            for lev in [125, 100, 75, 50, 20, 10, 5, 3, 2]:
                liq_d = 100.0 / lev * 0.95
                if sl_distance_pct < liq_d * 0.6:
                    max_safe_lev = lev
                    break

            return {
                'symbol': self.symbol,
                'signal': sig,
                'confidence': confidence,
                'agreement': agreement,
                'probabilities': {'buy': round(float(w_buy), 4), 'sell': round(float(w_sell), 4)},
                'models': probs,
                'predictions': preds,
                'model_accuracies': model_accs,
                'ensemble_accuracy': self.results.get('ensemble', {}).get('accuracy', 0),
                'high_conf_accuracy': self.results.get('ensemble', {}).get('high_conf_accuracy', 0),
                'very_high_conf_accuracy': self.results.get('ensemble', {}).get('very_high_conf_accuracy', 0),
                'calibration': self.results.get(
                    list(self.models.keys())[0] if self.models else 'xgboost', {}
                ).get('calibration', {}),
                'confidence_thresholds': self.results.get(
                    list(self.models.keys())[0] if self.models else 'xgboost', {}
                ).get('confidence_thresholds', {}),
                'top_features': self.results.get('top_features', {}),
                'price': entry,
                'entry': entry,
                'stopLoss': sl,
                'tp1': tp1,
                'tp2': tp2,
                'tp3': tp3,
                'riskReward': rr,
                'reasoning': reasoning,
                'horizon': '3 hours',
                'timestamp': datetime.now().isoformat(),
                'training_data': {
                    'rows': self.results.get('data_rows', 0),
                    'features': self.results.get('feature_count', 0),
                    'trained_at': self.results.get('trained_at', 'unknown'),
                    'walk_forward_splits': 5,
                },
                # NEW: Trading-grade data
                'quality_score': quality_score,
                'timeframe': timeframe,
                'timeframe_label': tf_label,
                'volatility': {
                    'atr_14': round(atr_14, 6),
                    'atr_7': round(atr_7, 6),
                    'atr_pct': atr_pct,
                    'range_24h': range_24h,
                    'regime': vol_regime,
                    'factor': vol_factor,
                },
                'risk': {
                    'sl_distance_pct': sl_distance_pct,
                    'tp1_distance_pct': round(abs(entry - tp1) / entry * 100, 3),
                    'liquidation_distances': liq_distances,
                    'max_safe_leverage': max_safe_lev,
                },
                # NEW: Market intelligence
                'market_regime': market_regime,
                'regime_warning': regime_warning,
                'funding_rate': round(fr_val, 6) if fr_val else None,
            }
        except Exception as e:
            print(f'  Predict error {self.symbol}: {e}')
            import traceback
            traceback.print_exc()
            return self._empty()

    def _empty(self):
        return {
            'symbol': self.symbol, 'signal': 'HOLD', 'confidence': 0,
            'agreement': 0, 'probabilities': {'buy': 0.5, 'sell': 0.5},
            'models': {}, 'predictions': {}, 'model_accuracies': {},
            'ensemble_accuracy': 0, 'high_conf_accuracy': 0,
            'very_high_conf_accuracy': 0, 'calibration': {},
            'confidence_thresholds': {}, 'top_features': {},
            'price': 0, 'entry': 0, 'stopLoss': 0,
            'tp1': 0, 'tp2': 0, 'tp3': 0, 'riskReward': 0,
            'reasoning': [], 'horizon': '3h',
            'timestamp': datetime.now().isoformat(),
            'training_data': {'rows': 0, 'features': 0, 'trained_at': 'not trained'},
            'error': 'No trained models. Run: python train.py',
        }


# Cache
_cache = {}


def get_predictor(symbol):
    if symbol not in _cache:
        _cache[symbol] = AIPredictor(symbol)
    return _cache[symbol]


def predict_all(symbols=None):
    symbols = symbols or COINS
    return {s: get_predictor(s).predict() for s in symbols}


if __name__ == '__main__':
    results = predict_all()
    for sym, r in results.items():
        print(f'\n{sym}: {r["signal"]} (conf={r["confidence"]}%)')
        print(f'  Ensemble acc: {r["ensemble_accuracy"]:.2%} | High-conf: {r["high_conf_accuracy"]:.2%}')
        print(f'  Buy={r["probabilities"]["buy"]:.1%} Sell={r["probabilities"]["sell"]:.1%}')
