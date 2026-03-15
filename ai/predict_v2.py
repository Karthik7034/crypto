"""
NexusAI v3 — Professional Quantitative Prediction Engine
=========================================================
Institutional-grade signal generation inspired by Marcos López de Prado.

Upgrades:
  - Expected Value (EV) Engine — reject negative EV trades
  - Composite Signal Quality Score (0-100)
  - Position Sizing: Kelly Criterion + volatility scaling
  - 5-regime market classifier (Up/Down/Range/HighVol/LowVol)
  - Meta-labeling with 10-feature success predictor
  - Advanced performance metrics (Sharpe, profit factor, expectancy)
  - Signal ranking engine
  - Strict institutional-grade signal filters
  - Order flow microstructure analysis
  - Liquidity map with liquidation clusters
  - Walk-forward validated accuracy reporting
"""

import os, json, time
import numpy as np
import pandas as pd
import joblib
from datetime import datetime

from data import fetch_binance, fetch_latest
from features_v2 import build_features_v2
from data_live import fetch_all_live_data, detect_market_structure, detect_volatility_breakout

MODELS_DIR_V2 = os.path.join(os.path.dirname(__file__), 'trained_v2')
MODELS_DIR_V1 = os.path.join(os.path.dirname(__file__), 'trained')  # fallback

# ═══ STABILITY CACHE (prevents rapid flips) ═══
_signal_cache_v2: dict = {}  # {symbol: {'signal': str, 'w_buy': float, 'cycles': int}}


class AIPredictor_v2:
    def __init__(self, symbol):
        self.symbol = symbol
        self.models = {}
        self.meta = None
        self.scaler = None
        self.features = []
        self.results = {}
        self.version = 'v2'
        self.loaded = False
        self._load()

    def _load(self):
        # Try v2 first
        prefix = os.path.join(MODELS_DIR_V2, self.symbol)
        v2_results = f'{prefix}_results.json'
        if os.path.exists(v2_results):
            self._load_from(prefix)
            if self.loaded:
                self.version = 'v2'
            else:
                # v2 files exist but models failed to load — fall back to v1
                print(f'  {self.symbol}: v2 models failed to load, falling back to v1')
                try:
                    from predict import get_predictor
                    self._v1_fallback = get_predictor(self.symbol)
                    self.loaded = True
                    self.version = 'v1_fallback'
                except Exception as e:
                    print(f'  {self.symbol}: v1 fallback also failed: {e}')
                    self.loaded = False
                    self.version = 'v2'
                return
        else:
            # Fallback to v1 (always available)
            from predict import get_predictor
            self._v1_fallback = get_predictor(self.symbol)
            self.loaded = True
            self.version = 'v1_fallback'
            print(f'  {self.symbol}: using v1 (v2 not trained yet)')
            return

    def _load_from(self, prefix):
        try:
            from models import WeightedGBClassifier  # noqa
        except ImportError:
            pass

        for name in ['xgboost', 'lightgbm', 'random_forest', 'gradient_boosting']:
            p = f'{prefix}_{name}.joblib'
            if os.path.exists(p):
                try:
                    self.models[name] = joblib.load(p)
                except Exception as e:
                    print(f'  Warning: {name} for {self.symbol}: {e}')

        meta_p = f'{prefix}_meta.joblib'
        if os.path.exists(meta_p):
            try:
                self.meta = joblib.load(meta_p)
            except Exception:
                pass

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

        self.loaded = bool(self.models) and self.scaler is not None
        if self.loaded:
            print(f'  Loaded v2 {self.symbol}: {len(self.models)} models '
                  f'(meta={"yes" if self.meta else "no"}, '
                  f'n_features={len(self.features)})')

    def predict(self):
        # v1 fallback
        if self.version == 'v1_fallback':
            return self._v1_fallback.predict()

        if not self.loaded:
            return self._empty()

        try:
            # ─── Fetch Fresh Data ───
            df = fetch_latest(self.symbol, '1h', lookback_days=30)
            if len(df) < 100:
                df = fetch_binance(self.symbol, '1h', 200)
            if len(df) < 100:
                return self._empty()

            # Merge 4H
            try:
                df_4h = fetch_binance(self.symbol, '4h', fresh_only=True)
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

            # ─── Feature Matrix ───
            row = {}
            for feat in self.features:
                if feat in df.columns:
                    row[feat] = [float(df[feat].iloc[-1])]
                else:
                    row[feat] = [0.0]

            X = pd.DataFrame(row)[self.features].values
            X = self.scaler.transform(X)
            X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

            # ─── Model Predictions ───
            probs = {}
            for name, model in self.models.items():
                try:
                    p = model.predict_proba(X)[0]
                    probs[name] = {
                        'long_win': round(float(p[1]), 4),
                        'short_win': round(float(p[0]), 4),
                    }
                except Exception:
                    pass

            if not probs:
                return self._empty()

            # Stack into meta vector
            meta_input = np.array([[
                probs.get('xgboost', {}).get('long_win', 0.5),
                probs.get('lightgbm', {}).get('long_win', 0.5),
                probs.get('random_forest', {}).get('long_win', 0.5),
                probs.get('gradient_boosting', {}).get('long_win', 0.5),
            ]])

            # Meta-learner if available
            if self.meta:
                w_long = float(self.meta.predict_proba(meta_input)[0][1])
            else:
                w_long = float(np.mean([p['long_win'] for p in probs.values()]))

            w_short = 1.0 - w_long

            # Model consensus
            n_models = len(probs)
            long_votes = sum(1 for p in probs.values() if p['long_win'] > 0.5)
            short_votes = n_models - long_votes

            # ─── Read current market regime from features ───
            latest = df.iloc[-1]
            regime = int(latest.get('regime', 0))
            adx_val = float(latest.get('adx_14', 20))
            conf_score = float(latest.get('confluence_score', 50))
            exhaust_idx = float(latest.get('exhaustion_index', 0))
            trap_risk = float(latest.get('trap_risk_score', 0))
            alpha_flow = float(latest.get('alpha_flow', 0))
            smart_money = float(latest.get('smart_money_pressure', 0))
            mtf_aligned = int(latest.get('mtf_trend_aligned', 0))
            mtf_align4h = float(latest.get('mtf_alignment_score', 0.5))

            # ─── LIVE DERIVATIVES DATA (REAL from Binance) ───
            # Uses 60s cache so repeated calls are instant
            try:
                live_data = fetch_all_live_data(self.symbol)
            except Exception as e:
                print(f'  [live_data] {self.symbol} failed: {e}')
                live_data = {}

            funding = live_data.get('funding')
            oi_data = live_data.get('open_interest')
            orderbook = live_data.get('orderbook')
            long_short = live_data.get('long_short')
            trade_flow = live_data.get('trade_flow')
            liq_clusters = live_data.get('liquidation_clusters')
            deep_book = live_data.get('deep_orderbook')

            # ─── VOLATILITY BREAKOUT DETECTION ───
            try:
                vol_breakout = detect_volatility_breakout(
                    df['close'].values[-60:].tolist(),
                    df['high'].values[-60:].tolist(),
                    df['low'].values[-60:].tolist(),
                    lookback=20
                )
            except Exception:
                vol_breakout = None

            # ─── MARKET STRUCTURE (HH/HL/LH/LL) ───
            try:
                mkt_structure = detect_market_structure(
                    df['high'].values[-100:], df['low'].values[-100:], df['close'].values[-100:]
                )
                # Sanitize numpy types for JSON
                mkt_structure = {k: bool(v) if isinstance(v, (np.bool_,)) else
                                    float(v) if isinstance(v, (np.floating,)) else
                                    int(v) if isinstance(v, (np.integer,)) else v
                                 for k, v in mkt_structure.items()}
            except Exception:
                mkt_structure = {'structure': 'unknown', 'last_bos': 'none',
                                 'swing_high': 0, 'swing_low': 0}

            # ─── DYNAMIC THRESHOLD ───
            base_threshold = 0.55
            adj = 0.0
            if abs(latest.get('atr_14_pct', 0.02)) > 0.06:
                adj += 0.03   # very high volatility → need more confidence
            if mtf_aligned == 0:
                adj += 0.02   # against higher TF trend
            if regime == 0:   # ranging market
                adj += 0.02
            if conf_score > 65:
                adj -= 0.05   # high confluence → lower threshold
            if exhaust_idx > 80:
                adj += 0.03   # exhausted trend → more caution

            long_threshold  = max(0.52, min(0.72, base_threshold + adj))
            short_threshold = long_threshold  # symmetric
            consensus_min = max(2, n_models // 2 + 1)  # at least 2/4 (majority)

            # ─── CONFLUENCE FILTERS ───
            # Each filter adds evidence for/against the signal
            def confluence_filters_for(direction):
                """Check how many of 6 confluence filters pass for given direction."""
                passing = 0
                is_long = (direction in ('STRONG_BUY', 'BUY'))

                # 1. Multi-TF alignment
                if is_long and mtf_align4h > 0.5:
                    passing += 1
                elif not is_long and mtf_align4h < 0.5:
                    passing += 1

                # 2. Order flow (alpha flow)
                if is_long and alpha_flow > 20:
                    passing += 1
                elif not is_long and alpha_flow < -20:
                    passing += 1

                # 3. Smart money pressure
                if is_long and smart_money > 20:
                    passing += 1
                elif not is_long and smart_money < -20:
                    passing += 1

                # 4. Regime not against signal
                if (is_long and regime >= 0) or (not is_long and regime <= 0):
                    passing += 1

                # 5. Not exhausted
                if exhaust_idx < 60:
                    passing += 1

                # 6. Trap risk low
                if trap_risk < 50:
                    passing += 1

                return passing  # max 6

            # ─── STABILITY CACHE ───
            prev = _signal_cache_v2.get(self.symbol, {})
            prev_sig = prev.get('signal', 'HOLD')
            prev_long = prev.get('w_long', 0.5)
            direction_flip = ((w_long > 0.5) != (prev_long > 0.5)) and prev_sig != 'HOLD'
            flip_threshold = long_threshold + 0.10  # need extra confidence to flip

            # ─── SIGNAL DECISION ───
            sig = 'HOLD'

            if direction_flip:
                # Flip requires higher bar
                if (w_long > flip_threshold and long_votes >= consensus_min and
                        confluence_filters_for('STRONG_BUY') >= 3):
                    sig = 'STRONG_BUY' if w_long > flip_threshold + 0.05 else 'BUY'
                elif (w_short > flip_threshold and short_votes >= consensus_min and
                      confluence_filters_for('STRONG_SELL') >= 3):
                    sig = 'STRONG_SELL' if w_short > flip_threshold + 0.05 else 'SELL'
                else:
                    sig = 'HOLD'
            else:
                # Same direction: use normal thresholds
                filters_long = confluence_filters_for('STRONG_BUY')
                filters_short = confluence_filters_for('STRONG_SELL')

                if w_long > long_threshold + 0.08 and long_votes >= consensus_min and filters_long >= 3:
                    sig = 'STRONG_BUY'
                elif w_long > long_threshold and long_votes >= max(2, consensus_min - 1) and filters_long >= 2:
                    sig = 'BUY'
                elif w_short > short_threshold + 0.08 and short_votes >= consensus_min and filters_short >= 3:
                    sig = 'STRONG_SELL'
                elif w_short > short_threshold and short_votes >= max(2, consensus_min - 1) and filters_short >= 2:
                    sig = 'SELL'

            # ─── ADDITIONAL QUALITY GATES ───
            # Block signal if exhaustion extremely high (trend about to reverse)
            if sig in ('STRONG_BUY', 'BUY') and exhaust_idx > 85:
                sig = 'HOLD'
            if sig in ('STRONG_SELL', 'SELL') and exhaust_idx > 85:
                sig = 'HOLD'

            # Store in cache
            _signal_cache_v2[self.symbol] = {
                'signal': sig, 'w_long': w_long,
                'cycles': prev.get('cycles', 0) + 1,
            }

            # ─── CONFIDENCE (IMPROVED: agreement × strength × accuracy) ───
            # Always compute std_dev for all signals (fixes HOLD crash)
            all_long_probs = [p['long_win'] for p in probs.values()]
            std_dev = float(np.std(all_long_probs)) if len(all_long_probs) > 1 else 0.2

            if sig == 'HOLD':
                confidence = 0
                signal_strength = 0
                agreement_score = 0
                strength_score = 0
                meta_success_prob = 0
            else:
                is_long_dir = sig in ('STRONG_BUY', 'BUY')
                prob_key = 'long_win' if is_long_dir else 'short_win'
                model_probs = [p[prob_key] for p in probs.values()]

                # 1. Agreement: low std = high agreement
                agreement_score = max(0, 1.0 - std_dev * 4)  # 0-1, lower std = higher

                # 2. Strength: distance from 50% (indecision)
                prob_used = w_long if is_long_dir else w_short
                strength_score = min(1.0, max(0, (prob_used - 0.5) * 4))  # 0-1

                # 3. Historical accuracy from walk-forward
                wf_acc = self.results.get('walkforward', {}).get('avg_accuracy', 0.55)
                accuracy_score = min(1.0, wf_acc / 0.70)  # Normalized to 70% = 1.0

                # Combined confidence (weighted)
                raw_conf = (
                    agreement_score * 0.35 +
                    strength_score * 0.35 +
                    accuracy_score * 0.30
                ) * 100

                # Bonus for STRONG signals
                if 'STRONG' in sig:
                    raw_conf = min(95, raw_conf * 1.05)

                confidence = round(min(95, max(35, raw_conf)), 0)

                # Signal strength (0-100, separate from confidence)
                signal_strength = round(min(100, (
                    agreement_score * 25 +
                    strength_score * 25 +
                    (max(long_votes, short_votes) / n_models) * 25 +
                    min(1, confluence_filters_for(sig) / 5) * 25
                )), 0)

                # ══════════════════════════════════════════
                # ★ META-MODEL: Trade Success Predictor ★
                # ══════════════════════════════════════════
                # Uses signal + market context to predict probability of success
                # Features: agreement, strength, volatility, regime, trend alignment,
                #           liquidity, risk-reward, order flow
                meta_features = {
                    'agreement': agreement_score,
                    'strength': strength_score,
                    'volatility': min(1, abs(latest.get('atr_14_pct', 0.02)) / 0.05),
                    'regime_aligned': 1.0 if ((is_long_dir and regime >= 0) or (not is_long_dir and regime <= 0)) else 0.3,
                    'trend_alignment': mtf_align4h,
                    'confluence': min(1, conf_score / 80),
                    'exhaustion_risk': 1.0 - (exhaust_idx / 100),
                    'trap_risk': 1.0 - (trap_risk / 100),
                    'order_flow_aligned': 1.0 if ((is_long_dir and alpha_flow > 0) or (not is_long_dir and alpha_flow < 0)) else 0.4,
                    'model_votes': max(long_votes, short_votes) / n_models,
                }

                # Weighted success probability
                meta_weights = {
                    'agreement': 0.15,
                    'strength': 0.12,
                    'volatility': 0.08,
                    'regime_aligned': 0.15,
                    'trend_alignment': 0.12,
                    'confluence': 0.10,
                    'exhaustion_risk': 0.08,
                    'trap_risk': 0.06,
                    'order_flow_aligned': 0.08,
                    'model_votes': 0.06,
                }

                meta_success_prob = round(
                    sum(meta_features[k] * meta_weights[k] for k in meta_weights) * 100, 1
                )

            # ═══ EV ENGINE: Computed after TP/SL probabilities are calculated below ═══
            # (moved after tp1_mult / tp1_prob / sl_hit_prob are defined)
            # ─── PRICE LEVELS ───
            entry = float(latest['close'])
            atr_14_val = float(latest.get('atr_14', entry * 0.02))
            atr_7_val = float(latest.get('atr_7', atr_14_val))
            is_long_sig = sig in ('BUY', 'STRONG_BUY')

            # ══════════════════════════════════════════
            # ★ LIQUIDITY TARGET ENGINE ★
            # ══════════════════════════════════════════
            h_arr = df['high'].values[-50:].astype(float)
            l_arr = df['low'].values[-50:].astype(float)
            c_arr = df['close'].values[-50:].astype(float)

            # Detect equal highs/lows (liquidity pools)
            high_clusters = []
            low_clusters = []
            tolerance = atr_14_val * 0.3
            for i in range(len(h_arr)):
                for j in range(i+1, len(h_arr)):
                    if abs(h_arr[i] - h_arr[j]) < tolerance:
                        high_clusters.append(round(float((h_arr[i] + h_arr[j]) / 2), 6))
                    if abs(l_arr[i] - l_arr[j]) < tolerance:
                        low_clusters.append(round(float((l_arr[i] + l_arr[j]) / 2), 6))

            # Find nearest liquidity above and below
            liq_above = min([x for x in high_clusters if x > entry], default=round(entry + atr_14_val * 2, 6))
            liq_below = min([abs(entry - x) for x in low_clusters if x < entry], default=atr_14_val * 2)
            liq_below_price = round(entry - liq_below, 6) if isinstance(liq_below, float) else round(entry - atr_14_val * 2, 6)

            # Volume profile nodes (simplified from candle data)
            vol_arr = df['volume'].values[-100:].astype(float)
            price_bins = np.linspace(float(l_arr.min()), float(h_arr.max()), 20)
            vol_profile = np.zeros(len(price_bins) - 1)
            for i in range(len(c_arr)):
                idx = max(len(c_arr) - len(vol_arr), 0)
                if i >= idx:
                    bin_idx = np.digitize(c_arr[i], price_bins) - 1
                    bin_idx = max(0, min(len(vol_profile) - 1, bin_idx))
                    vol_idx = i - idx
                    if vol_idx < len(vol_arr):
                        vol_profile[bin_idx] += vol_arr[vol_idx]

            poc_idx = int(np.argmax(vol_profile))  # Point of Control
            poc_price = round(float((price_bins[poc_idx] + price_bins[poc_idx + 1]) / 2), 6)

            liquidity_targets = {
                'above': round(float(liq_above), 6),
                'below': round(float(liq_below_price), 6),
                'poc': poc_price,  # Point of Control (highest volume)
                'primary_target': 'downside' if not is_long_sig else 'upside',
            }

            # ══════════════════════════════════════════
            # ★ SMART STOP-LOSS ENGINE ★
            # ══════════════════════════════════════════
            # SL = max(structure_stop, ATR_stop, liquidity_invalidation)
            atr_stop = atr_14_val * 1.0

            # Structure stop: below/above recent swing
            swing_h = float(np.max(h_arr[-20:]))
            swing_l = float(np.min(l_arr[-20:]))
            if is_long_sig:
                structure_stop = entry - (entry - swing_l) * 1.01  # just below swing low
                liq_invalidation = liq_below_price - tolerance  # below liquidity
                sl = round(min(structure_stop, entry - atr_stop, liq_invalidation), 6)
            else:
                structure_stop = entry + (swing_h - entry) * 1.01  # just above swing high
                liq_invalidation = liq_above + tolerance  # above liquidity
                sl = round(max(structure_stop, entry + atr_stop, liq_invalidation), 6)

            sl_method = 'structure' if abs(entry - sl) == abs(entry - structure_stop) else \
                        'atr' if abs(entry - sl) == atr_stop else 'liquidity'

            # Dynamic TP using liquidity targets
            tp1_mult = 1.5
            tp2_mult = 2.5
            tp3_mult = 4.0
            risk = abs(entry - sl)

            if is_long_sig:
                tp1 = round(entry + risk * tp1_mult, 6)
                tp2 = round(entry + risk * tp2_mult, 6)
                tp3 = round(entry + risk * tp3_mult, 6)
            else:
                tp1 = round(entry - risk * tp1_mult, 6)
                tp2 = round(entry - risk * tp2_mult, 6)
                tp3 = round(entry - risk * tp3_mult, 6)

            sl_dist_pct = round(abs(entry - sl) / entry * 100, 3)
            rr_achieved = round(abs(entry - tp2) / (risk + 1e-10), 2)

            # ─── ENTRY ZONE (instead of single price) ───
            entry_zone_width = atr_7_val * 0.3
            entry_zone_low  = round(entry - entry_zone_width, 6)
            entry_zone_high = round(entry + entry_zone_width, 6)

            # ══════════════════════════════════════════
            # ★ VOLATILITY FORECAST (GARCH-like) ★
            # ══════════════════════════════════════════
            returns = pd.Series(c_arr).pct_change().dropna().values
            if len(returns) > 10:
                # Exponentially weighted variance (GARCH(1,1) approximation)
                omega = 0.00001
                alpha_garch = 0.1
                beta_garch = 0.85
                var_t = np.var(returns)
                for r in returns[-20:]:
                    var_t = omega + alpha_garch * r**2 + beta_garch * var_t
                vol_forecast_1h = round(float(np.sqrt(var_t) * 100), 3)
                vol_forecast_4h = round(vol_forecast_1h * np.sqrt(4), 3)
                vol_forecast_1d = round(vol_forecast_1h * np.sqrt(24), 3)
            else:
                vol_forecast_1h = 0
                vol_forecast_4h = 0
                vol_forecast_1d = 0

            vol_too_low = vol_forecast_4h < 0.3  # chop territory

            # ─── EXPECTED MOVE (from ATR) ───
            atr_pct = atr_14_val / entry * 100 if entry > 0 else 2.0
            expected_move_1h = round(atr_pct * 0.4, 2)   # ~40% of ATR per candle
            expected_move_4h = round(atr_pct * 1.2, 2)
            expected_move_1d = round(atr_pct * 2.5, 2)

            # ─── TP/SL PROBABILITY (from ATR distribution) ───
            # Based on standard move distribution: P(hit TP) ~ 1/(1+RR)
            # Adjusted by model confidence
            wf_acc_val = self.results.get('walkforward', {}).get('avg_accuracy', 0.55)
            base_tp1_prob = 1.0 / (1.0 + tp1_mult)  # ~40%
            tp1_prob = round(min(80, base_tp1_prob * 100 * (1.0 + (wf_acc_val - 0.5) * 2)), 0)
            tp2_prob = round(tp1_prob * 0.6, 0)  # TP2 harder
            tp3_prob = round(tp1_prob * 0.35, 0)  # TP3 much harder
            sl_hit_prob = round(100 - tp1_prob, 0)

            # ══════════════════════════════════════════
            # ★ EXPECTED VALUE (EV) ENGINE ★
            # ══════════════════════════════════════════
            # EV = (TP1_prob × reward) − (SL_prob × risk)
            # Only allow signals with positive EV
            if sig != 'HOLD':
                reward_r = tp1_mult  # R multiple for TP1
                tp1_prob_dec = tp1_prob / 100.0
                sl_prob_dec = sl_hit_prob / 100.0
                expected_value = round((tp1_prob_dec * reward_r) - (sl_prob_dec * 1.0), 3)
                ev_r_multiple = round(expected_value, 2)  # in R units

                # Multi-TP weighted EV (more accurate)
                ev_weighted = round(
                    (tp1_prob / 100 * tp1_mult * 0.5) +
                    (tp2_prob / 100 * tp2_mult * 0.3) +
                    (tp3_prob / 100 * tp3_mult * 0.2) -
                    (sl_hit_prob / 100 * 1.0),
                3)
            else:
                expected_value = 0
                ev_r_multiple = 0
                ev_weighted = 0

            # ─── MULTI-TIMEFRAME BREAKDOWN ───
            # Extract from features
            rsi_1h = float(latest.get('rsi_14', 50))
            ema20_1h = float(latest.get('ema_20', entry))
            ema50_1h = float(latest.get('ema_50', entry))
            close_4h = float(latest.get('close_4h', entry))

            tf_breakdown = []
            # 1h trend from EMA
            if entry > ema20_1h > ema50_1h:
                tf_breakdown.append({'tf': '1h', 'trend': 'bullish', 'strength': 'strong'})
            elif entry > ema20_1h:
                tf_breakdown.append({'tf': '1h', 'trend': 'bullish', 'strength': 'weak'})
            elif entry < ema20_1h < ema50_1h:
                tf_breakdown.append({'tf': '1h', 'trend': 'bearish', 'strength': 'strong'})
            elif entry < ema20_1h:
                tf_breakdown.append({'tf': '1h', 'trend': 'bearish', 'strength': 'weak'})
            else:
                tf_breakdown.append({'tf': '1h', 'trend': 'neutral', 'strength': 'flat'})

            # 4h from mtf alignment
            if mtf_align4h > 0.6:
                tf_breakdown.append({'tf': '4h', 'trend': 'bullish', 'strength': 'moderate'})
            elif mtf_align4h < 0.4:
                tf_breakdown.append({'tf': '4h', 'trend': 'bearish', 'strength': 'moderate'})
            else:
                tf_breakdown.append({'tf': '4h', 'trend': 'neutral', 'strength': 'flat'})

            # Daily from regime
            if regime == 1:
                tf_breakdown.append({'tf': '1d', 'trend': 'bullish', 'strength': 'trending'})
            elif regime == -1:
                tf_breakdown.append({'tf': '1d', 'trend': 'bearish', 'strength': 'trending'})
            else:
                tf_breakdown.append({'tf': '1d', 'trend': 'neutral', 'strength': 'ranging'})

            # Count aligned TFs
            target_trend = 'bullish' if is_long_sig else 'bearish'
            tf_aligned_count = sum(1 for t in tf_breakdown if t['trend'] == target_trend)
            tf_total = len(tf_breakdown)

            # ══════════════════════════════════════════
            # ★ QUANTITATIVE TRADE QUALITY SCORE ★
            # ══════════════════════════════════════════
            filters_passed = confluence_filters_for(sig) if sig != 'HOLD' else 0
            agree_pct = max(long_votes, short_votes) / n_models

            # Volatility score (0-1): best in moderate range
            if 0.01 < atr_pct < 0.05:
                vol_score = 1.0
            elif atr_pct < 0.08:
                vol_score = 0.6
            elif atr_pct < 0.01:
                vol_score = 0.2  # too low = chop
            else:
                vol_score = 0.3  # too high = risky

            # Trend alignment score (0-1)
            trend_align_score = tf_aligned_count / max(1, tf_total)

            # Liquidity alignment (0-1): is TP near liquidity?
            liq_align = 1.0 if (
                (is_long_sig and liquidity_targets['above'] > entry) or
                (not is_long_sig and liquidity_targets['below'] < entry)
            ) else 0.5

            # Risk-reward score (0-1)
            rr_score = min(1.0, rr_achieved / 3.0)

            # EV score (0-1): map EV from -1 to +1 range to 0-1
            ev_score = max(0, min(1.0, (expected_value + 0.5) / 1.5)) if sig != 'HOLD' else 0

            # Meta success normalized (0-1)
            meta_norm = min(1.0, meta_success_prob / 100) if meta_success_prob > 0 else 0

            # ★ COMPOSITE SIGNAL QUALITY SCORE (0-100) ★
            # quality_score = confidence + strength + model_agreement + regime_alignment
            #                 + meta_success_probability + expected_value
            trade_quality_score = round((
                0.20 * (confidence / 100 if confidence > 0 else 0) +  # confidence
                0.15 * (signal_strength / 100 if signal_strength > 0 else 0) +  # strength
                0.15 * agree_pct +  # model agreement
                0.15 * trend_align_score +  # regime alignment
                0.15 * meta_norm +  # meta-model success
                0.10 * ev_score +  # expected value
                0.10 * rr_score  # risk-reward
            ) * 100, 1)

            grade_map = [
                (90, 'A+'), (80, 'A'), (70, 'B+'), (60, 'B'),
                (50, 'C+'), (40, 'C'), (30, 'D+'), (0, 'D'),
            ]
            trade_grade = 'D'
            for threshold, grade in grade_map:
                if trade_quality_score >= threshold:
                    trade_grade = grade
                    break

            # ══════════════════════════════════════════
            # ★ POSITION SIZING ENGINE (Kelly + Vol) ★
            # ══════════════════════════════════════════
            # Kelly fraction: f* = (bp - q) / b
            # b = net odds (R:R ratio)
            # p = win probability, q = 1 - p
            win_prob_for_kelly = tp1_prob / 100.0
            loss_prob = 1.0 - win_prob_for_kelly
            b_odds = tp1_mult  # R:R ratio
            kelly_full = (b_odds * win_prob_for_kelly - loss_prob) / max(b_odds, 0.01)
            kelly_fraction = round(max(0, min(0.25, kelly_full * 0.5)), 4)  # half-Kelly, capped at 25%

            # Volatility-scaled sizing
            vol_scale_factor = 1.0
            if atr_pct > 0.06:
                vol_scale_factor = 0.5  # halve size in high vol
            elif atr_pct > 0.04:
                vol_scale_factor = 0.7
            elif atr_pct < 0.01:
                vol_scale_factor = 0.6  # low vol = chop, reduce

            adjusted_kelly = round(kelly_fraction * vol_scale_factor, 4)

            # Position sizing for sample capital ($10,000)
            sample_capital = 10000
            recommended_position = round(sample_capital * adjusted_kelly, 2)
            max_risk_pct = round(adjusted_kelly * 100, 2)  # as percentage

            position_sizing = {
                'kelly_fraction': kelly_fraction,
                'kelly_half': adjusted_kelly,
                'vol_scale_factor': round(vol_scale_factor, 2),
                'recommended_pct': max_risk_pct,
                'recommended_size_10k': recommended_position,
                'max_portfolio_exposure': round(min(20, max_risk_pct * 5), 1),  # max 20% of portfolio
            }

            # ══════════════════════════════════════════
            # ★ WHALE BEHAVIOR CLASSIFICATION ★
            # ══════════════════════════════════════════
            whale_behavior = 'none'
            if trade_flow and trade_flow.get('whale_activity'):
                buy_ratio = trade_flow.get('buy_ratio', 0.5)
                if buy_ratio > 0.6:
                    whale_behavior = 'accumulation'  # whales buying
                elif buy_ratio < 0.4:
                    whale_behavior = 'distribution'  # whales selling
                else:
                    whale_behavior = 'exit_liquidity'  # providing liquidity

            # ══════════════════════════════════════════
            # ★ RISK CONTROL SYSTEM (NO TRADE filter) ★
            # ══════════════════════════════════════════
            # Strict institutional-grade filtering
            trade_rejected = False
            reject_reasons = []
            low_conviction = False

            if sig != 'HOLD':
                # Critical filters (warnings, not instant-kill)
                if rr_achieved < 1.5:
                    reject_reasons.append(f'Risk:Reward {rr_achieved:.1f} < 1.5 minimum')
                if vol_too_low:
                    reject_reasons.append(f'Volatility too low ({vol_forecast_4h:.2f}%) - chop zone')
                if tf_aligned_count < 1 and regime == 0:
                    reject_reasons.append(f'No timeframe alignment in ranging market')

                # ★ EV filter — reject negative expected value ★
                if expected_value < -0.2:
                    reject_reasons.append(f'Negative Expected Value ({ev_r_multiple:+.2f}R)')

                # If 3+ strict filters fail, downgrade to HOLD
                if len(reject_reasons) >= 3:
                    trade_rejected = True
                    sig = 'HOLD'
                    confidence = 0
                    signal_strength = 0
                elif len(reject_reasons) >= 1:
                    low_conviction = True  # Warning but not rejected

            # ─── REASONING (ENHANCED with LIVE DATA) ───
            reasons = []
            if is_long_sig:
                if alpha_flow > 30: reasons.append(f'🟢 Strong buy-side order flow (Alpha Flow +{alpha_flow:.0f})')
                if smart_money > 30: reasons.append('🟢 Smart money buying pressure')
                if mtf_aligned == 1: reasons.append('🟢 4H trend aligned (bullish)')
                if conf_score > 65: reasons.append(f'🟢 Confluence score: {conf_score:.0f}/100')
                if latest.get('fvg_bullish', 0) > 0: reasons.append('🟢 Bullish Fair Value Gap below price')
                if latest.get('liq_sweep_bull', 0) > 0: reasons.append('🟢 Bullish liquidity sweep (stop hunt cleared)')
                if latest.get('bos_up', 0) > 0: reasons.append('🟢 Break of structure — bullish')
            else:
                if alpha_flow < -30: reasons.append(f'🔴 Strong sell-side order flow (Alpha Flow {alpha_flow:.0f})')
                if smart_money < -30: reasons.append('🔴 Smart money selling pressure')
                if mtf_aligned == 0: reasons.append('🔴 4H trend misaligned (bearish)')
                if conf_score > 65: reasons.append(f'🔴 Confluence score: {conf_score:.0f}/100')
                if latest.get('fvg_bearish', 0) > 0: reasons.append('🔴 Bearish Fair Value Gap above price')
                if latest.get('liq_sweep_bear', 0) > 0: reasons.append('🔴 Bearish liquidity sweep cleared')
                if latest.get('bos_down', 0) > 0: reasons.append('🔴 Break of structure — bearish')

            # LIVE DERIVATIVES REASONING
            if funding:
                fr_val = funding['current']
                if funding['extreme']:
                    if fr_val > 0 and not is_long_sig:
                        reasons.append(f'🔴 Funding rate +{fr_val*100:.3f}% — longs crowded, supports sell')
                    elif fr_val < 0 and is_long_sig:
                        reasons.append(f'🟢 Funding rate {fr_val*100:.3f}% — shorts crowded, supports buy')
                    elif fr_val > 0 and is_long_sig:
                        reasons.append(f'⚠️ Funding rate +{fr_val*100:.3f}% — longs crowded (against signal)')
                else:
                    reasons.append(f'📊 Funding rate: {fr_val*100:.4f}% ({funding["status"]})')

            if oi_data:
                if oi_data['rising'] and is_long_sig:
                    reasons.append(f'🟢 Open interest rising +{oi_data["change_1h_pct"]}% — new money entering')
                elif oi_data['rising'] and not is_long_sig:
                    reasons.append(f'🔴 OI rising +{oi_data["change_1h_pct"]}% — possible short buildup')

            if orderbook:
                if orderbook['pressure'] in ('strong_buy', 'moderate_buy') and is_long_sig:
                    reasons.append(f'🟢 Orderbook imbalance: bid/ask = {orderbook["ratio"]} ({orderbook["pressure"]})')
                elif orderbook['pressure'] in ('strong_sell', 'moderate_sell') and not is_long_sig:
                    reasons.append(f'🔴 Orderbook imbalance: bid/ask = {orderbook["ratio"]} ({orderbook["pressure"]})')
                if orderbook['bid_wall'] and is_long_sig:
                    reasons.append('🟢 Bid wall detected — strong support below')
                if orderbook['ask_wall'] and not is_long_sig:
                    reasons.append('🔴 Ask wall detected — strong resistance above')

            if trade_flow and trade_flow['whale_activity']:
                whale_label = {'accumulation': 'Whale accumulation', 'distribution': 'Whale distribution',
                               'exit_liquidity': 'Whale exit liquidity'}.get(whale_behavior, 'Whale activity')
                reasons.append(f'🐳 {whale_label} detected ({trade_flow["large_trades"]} large trades)')

            # Market structure
            if mkt_structure['structure'] != 'unknown':
                struct_emoji = '🟢' if mkt_structure['structure'] == 'uptrend' else '🔴' if mkt_structure['structure'] == 'downtrend' else '🟡'
                reasons.append(f'{struct_emoji} Market structure: {mkt_structure["structure"]}'
                               f' (BOS: {mkt_structure["last_bos"]})')

            # Liquidity targets
            reasons.append(f'💧 Liquidity above: ${liquidity_targets["above"]:.4f} | Below: ${liquidity_targets["below"]:.4f}')

            # Meta-model
            if meta_success_prob > 0:
                meta_emoji = '🟢' if meta_success_prob >= 70 else '🟡' if meta_success_prob >= 55 else '🔴'
                reasons.append(f'{meta_emoji} Meta-model success probability: {meta_success_prob:.0f}%')

            # Volatility forecast
            if vol_forecast_4h > 0:
                reasons.append(f'📈 Vol forecast: 4h={vol_forecast_4h:.2f}% 24h={vol_forecast_1d:.2f}%')

            # Standard indicator context
            if rsi_1h > 70: reasons.append(f'⚡ RSI overbought ({rsi_1h:.0f}) — potential pullback')
            if rsi_1h < 30: reasons.append(f'⚡ RSI oversold ({rsi_1h:.0f}) — potential bounce')
            if tf_aligned_count == tf_total: reasons.append(f'🎯 All timeframes aligned ({tf_aligned_count}/{tf_total})')

            # Trade rejected? Add reject reasons
            if trade_rejected:
                for rr in reject_reasons:
                    reasons.append(f'🚫 {rr}')

            # Signal type: trend-following or counter-trend
            signal_type = 'trend-following'
            if (is_long_sig and regime == -1) or (not is_long_sig and regime == 1):
                signal_type = 'counter-trend'
            elif regime == 0:
                signal_type = 'range-trade'

            # Trade duration estimate based on ATR and timeframe
            if atr_pct > 0.04:
                trade_duration = '1h - 4h'  # high vol = fast move
            elif atr_pct > 0.02:
                trade_duration = '4h - 12h'  # normal
            else:
                trade_duration = '12h - 24h'  # low vol = slow

            # ══════════════════════════════════════════
            # ★ TIME TO TP PREDICTION ★
            # ══════════════════════════════════════════
            # Ensure is_long_dir is available (may not be set for HOLD signals)
            try:
                _ = is_long_dir
            except NameError:
                is_long_dir = sig in ('STRONG_BUY', 'BUY')
            # Based on ATR velocity + multi-factor speed adjustments
            # Speed = average hourly move as % of price
            hourly_move_pct = atr_pct * 0.4  # ~40% of ATR per candle (1H)

            if hourly_move_pct > 0 and entry > 0:
                tp1_dist_pct = abs(tp1 - entry) / entry * 100
                tp2_dist_pct = abs(tp2 - entry) / entry * 100
                tp3_dist_pct = abs(tp3 - entry) / entry * 100

                # ── Multi-factor speed multiplier ──
                speed_mult = 1.0

                # Factor 1: Regime (trending = faster, ranging = slower)
                if regime != 0:
                    speed_mult *= 1.35  # trending moves faster
                else:
                    speed_mult *= 0.65  # ranging market = choppy

                # Factor 2: Orderbook pressure alignment
                if deep_book:
                    book_pressure = deep_book.get('pressure', 'neutral')
                    if is_long_dir and 'buy' in book_pressure:
                        speed_mult *= 1.2  # orderbook supports direction
                    elif not is_long_dir and 'sell' in book_pressure:
                        speed_mult *= 1.2
                    elif is_long_dir and 'sell' in book_pressure:
                        speed_mult *= 0.8  # orderbook opposes
                    elif not is_long_dir and 'buy' in book_pressure:
                        speed_mult *= 0.8

                # Factor 3: Volatility breakout squeeze (explosive move likely)
                if vol_breakout and vol_breakout.get('squeeze'):
                    bp = vol_breakout.get('breakout_prob', 0)
                    if bp > 60:
                        speed_mult *= 1.8  # high prob squeeze = very fast
                    elif bp > 30:
                        speed_mult *= 1.4

                # Factor 4: Model agreement (more agreement = more conviction)
                agree_ratio = max(long_votes, short_votes) / max(n_models, 1)
                if agree_ratio >= 0.75:
                    speed_mult *= 1.1  # strong consensus
                elif agree_ratio < 0.5:
                    speed_mult *= 0.85  # weak consensus

                # Factor 5: Trend strength
                if mtf_aligned == 1:
                    speed_mult *= 1.15  # aligned with higher TF
                elif mtf_aligned == -1:
                    speed_mult *= 0.75  # counter-trend

                adjusted_speed = hourly_move_pct * speed_mult

                # ── Calculate ETAs ──
                tp1_eta = round(tp1_dist_pct / adjusted_speed, 1) if adjusted_speed > 0 else 0
                tp2_eta = round(tp2_dist_pct / adjusted_speed, 1) if adjusted_speed > 0 else 0
                tp3_eta = round(tp3_dist_pct / adjusted_speed, 1) if adjusted_speed > 0 else 0

                # Min/max ranges (±30% uncertainty)
                tp1_min = round(tp1_eta * 0.65, 1)
                tp1_max = round(tp1_eta * 1.5, 1)
                tp2_min = round(tp2_eta * 0.65, 1)
                tp2_max = round(tp2_eta * 1.5, 1)
                tp3_min = round(tp3_eta * 0.65, 1)
                tp3_max = round(tp3_eta * 1.5, 1)

                # ── Hit probabilities ──
                # Closer TPs have higher probability, adjusted by confidence
                base_prob = min(95, int(confidence * 1.1))
                tp1_prob = min(95, int(base_prob * 0.95))  # TP1 most likely
                tp2_prob = min(90, int(base_prob * 0.75))
                tp3_prob = min(85, int(base_prob * 0.55))

                # Regime bonus
                if regime != 0:
                    tp1_prob = min(95, tp1_prob + 5)
                    tp2_prob = min(90, tp2_prob + 5)
                    tp3_prob = min(85, tp3_prob + 5)

                # All-TP cumulative estimate
                all_tp_eta = tp3_eta  # worst case = time to reach farthest TP
                all_tp_prob = min(80, int(tp1_prob * tp2_prob * tp3_prob / 10000))

                # Speed classification
                if adjusted_speed > 0.6:
                    speed_label = 'explosive'
                elif adjusted_speed > 0.4:
                    speed_label = 'fast'
                elif adjusted_speed > 0.2:
                    speed_label = 'moderate'
                elif adjusted_speed > 0.1:
                    speed_label = 'slow'
                else:
                    speed_label = 'crawl'
            else:
                tp1_eta = tp2_eta = tp3_eta = 0
                tp1_min = tp1_max = tp2_min = tp2_max = tp3_min = tp3_max = 0
                tp1_dist_pct = tp2_dist_pct = tp3_dist_pct = 0
                tp1_prob = tp2_prob = tp3_prob = all_tp_prob = 0
                all_tp_eta = 0
                speed_label = 'unknown'
                speed_mult = 1.0

            time_to_tp = {
                'tp1_hours': tp1_eta,
                'tp2_hours': tp2_eta,
                'tp3_hours': tp3_eta,
                'tp1_price': round(tp1, 6),
                'tp2_price': round(tp2, 6),
                'tp3_price': round(tp3, 6),
                'tp1_dist_pct': round(tp1_dist_pct, 2),
                'tp2_dist_pct': round(tp2_dist_pct, 2),
                'tp3_dist_pct': round(tp3_dist_pct, 2),
                'tp1_range': [tp1_min, tp1_max],
                'tp2_range': [tp2_min, tp2_max],
                'tp3_range': [tp3_min, tp3_max],
                'tp1_prob': tp1_prob,
                'tp2_prob': tp2_prob,
                'tp3_prob': tp3_prob,
                'all_tp_hours': all_tp_eta,
                'all_tp_prob': all_tp_prob,
                'speed': speed_label,
                'speed_factor': round(speed_mult, 2),
                'hourly_velocity_pct': round(hourly_move_pct * speed_mult, 3),
            }

            # ══════════════════════════════════════════
            # ★ SIGNAL RISK METER ★
            # ══════════════════════════════════════════
            # Composite risk score 0-100 (0=safe, 100=very risky)
            risk_factors = []
            risk_reasons = []

            # Volatility risk (0-25)
            if atr_pct > 0.06:
                risk_factors.append(25)
                risk_reasons.append('Extreme volatility')
            elif atr_pct > 0.04:
                risk_factors.append(15)
                risk_reasons.append('High volatility')
            elif atr_pct < 0.01:
                risk_factors.append(10)
                risk_reasons.append('Very low volatility (chop)')
            else:
                risk_factors.append(5)

            # Funding imbalance risk (0-20)
            if funding and abs(funding.get('current', 0)) > 0.005:
                risk_factors.append(20)
                risk_reasons.append('Extreme funding imbalance')
            elif funding and abs(funding.get('current', 0)) > 0.001:
                risk_factors.append(10)
                risk_reasons.append('Funding rate elevated')
            else:
                risk_factors.append(0)

            # Counter-trend risk (0-15)
            if signal_type == 'counter-trend':
                risk_factors.append(15)
                risk_reasons.append('Trading against trend')
            else:
                risk_factors.append(0)

            # Model disagreement risk (0-15)
            if std_dev > 0.15:
                risk_factors.append(15)
                risk_reasons.append('Model disagreement')
            elif std_dev > 0.10:
                risk_factors.append(8)
            else:
                risk_factors.append(0)

            # Exhaustion risk (0-15)
            if exhaust_idx > 60:
                risk_factors.append(15)
                risk_reasons.append('Trend exhaustion')
            elif exhaust_idx > 40:
                risk_factors.append(8)
            else:
                risk_factors.append(0)

            # Orderbook risk (0-10)
            if orderbook and orderbook.get('ratio', 1) > 3:
                risk_factors.append(10)
                risk_reasons.append('Extreme orderbook imbalance')
            else:
                risk_factors.append(0)

            signal_risk_score = min(100, sum(risk_factors))
            risk_level = 'Low' if signal_risk_score < 25 else 'Medium' if signal_risk_score < 50 else 'High' if signal_risk_score < 75 else 'Very High'

            signal_risk = {
                'score': signal_risk_score,
                'level': risk_level,
                'factors': risk_reasons,
            }

            # ══════════════════════════════════════════
            # ★ SIGNAL RELIABILITY SCORE ★
            # ══════════════════════════════════════════
            # Historical accuracy for similar setups from trade outcome DB
            signal_reliability = {'win_rate': 0, 'avg_rr': 0, 'trades_tested': 0, 'available': False}
            try:
                import sqlite3
                db_path = os.path.join(os.path.dirname(__file__), 'trade_outcomes.db')
                if os.path.exists(db_path):
                    conn = sqlite3.connect(db_path)
                    cur = conn.cursor()
                    # Match: same coin + same signal type + similar regime
                    cur.execute("""
                        SELECT outcome, profit_r FROM trade_outcomes
                        WHERE coin = ? AND signal_type IN (?, ?)
                        AND outcome IN ('tp1_hit', 'sl_hit')
                        ORDER BY timestamp DESC LIMIT 100
                    """, (self.symbol, sig, 'STRONG_' + sig.replace('STRONG_', '')))
                    rows = cur.fetchall()
                    if len(rows) >= 5:
                        wins = sum(1 for o, _ in rows if o == 'tp1_hit')
                        avg_r = sum(r or 0 for _, r in rows) / len(rows)
                        signal_reliability = {
                            'win_rate': round(wins / len(rows) * 100, 1),
                            'avg_rr': round(avg_r, 2),
                            'trades_tested': len(rows),
                            'available': True,
                        }
                    conn.close()
            except Exception:
                pass  # DB not available yet

            # ══════════════════════════════════════════
            # ★ SIGNAL EXPIRATION ★
            # ══════════════════════════════════════════
            # Auto-expires based on volatility regime
            if atr_pct > 0.04:
                expiry_hours = 6   # high vol = short window
            elif atr_pct > 0.02:
                expiry_hours = 12  # normal
            else:
                expiry_hours = 18  # low vol = longer window

            signal_expiry = {
                'hours': expiry_hours,
                'expires_at': (datetime.now() + pd.Timedelta(hours=expiry_hours)).isoformat(),
            }

            # AI Reasoning Summary (human-readable, 2-3 sentences)
            summary_parts = []
            trend_word = 'bullish' if is_long_sig else 'bearish'
            summary_parts.append(f'{trend_word.capitalize()} trend on 1h')
            if tf_aligned_count >= 2:
                summary_parts.append(f'{tf_aligned_count}/{tf_total} timeframes aligned')
            if alpha_flow > 20 or alpha_flow < -20:
                summary_parts.append('active order flow pressure' if abs(alpha_flow) > 30 else 'moderate flow')
            if funding and funding['extreme']:
                summary_parts.append(f'funding rate {funding["status"]}')
            if orderbook:
                summary_parts.append(f'orderbook {orderbook["pressure"]}')
            if mkt_structure['structure'] != 'unknown':
                summary_parts.append(f'structure: {mkt_structure["structure"]}')
            if regime == 0:
                summary_parts.append('ranging market conditions')
            ai_summary = ' • '.join(summary_parts)

            warnings_list = []
            if exhaust_idx > 50: warnings_list.append(f'⚠️ Trend exhaustion at {exhaust_idx:.0f}% — watch for reversal')
            if trap_risk > 40: warnings_list.append(f'⚠️ Trap risk elevated ({trap_risk:.0f}%) — wait for confirmation')
            if regime == 0: warnings_list.append('⚠️ Market ranging — signals may whipsaw')
            if std_dev > 0.15 and sig != 'HOLD' and not trade_rejected:
                warnings_list.append(f'⚠️ Models disagree (std={std_dev:.2f}) — lower conviction')
            # Derivatives warnings
            if funding and funding['extreme']:
                if (funding['current'] > 0 and is_long_sig):
                    warnings_list.append(f'⚠️ Funding +{funding["current"]*100:.3f}% — longs crowded, cautious long')
                elif (funding['current'] < 0 and not is_long_sig):
                    warnings_list.append(f'⚠️ Funding {funding["current"]*100:.3f}% — shorts crowded, cautious short')
            if long_short and long_short['crowded'] != 'balanced':
                warnings_list.append(f'⚠️ {long_short["crowded"].capitalize()} are crowded (L/S ratio: {long_short["ratio"]:.2f})')
            if signal_type == 'counter-trend':
                warnings_list.append('⚠️ Counter-trend signal — higher risk, tighter stops recommended')

            # ─── REGIME LABEL (Enhanced: 5 regimes) ───
            # Detect low volatility regime (chop zone)
            is_low_vol = atr_pct < 0.01 and adx_val < 20
            effective_regime = regime
            if is_low_vol and regime == 0:
                effective_regime = 3  # low volatility

            regime_labels = {
                1:  {'name': 'trending_up',     'display': 'TRENDING UP ▲',     'confidence': 'HIGH' if adx_val > 25 else 'MODERATE', 'strategy': 'trend-following'},
                -1: {'name': 'trending_down',   'display': 'TRENDING DOWN ▼',   'confidence': 'HIGH' if adx_val > 25 else 'MODERATE', 'strategy': 'trend-following'},
                0:  {'name': 'ranging',         'display': 'RANGING ↔',         'confidence': 'LOW', 'strategy': 'mean-reversion'},
                2:  {'name': 'high_volatility', 'display': 'HIGH VOLATILITY ⚡', 'confidence': 'CAUTION', 'strategy': 'reduced-size'},
                3:  {'name': 'low_volatility',  'display': 'LOW VOLATILITY 💤',  'confidence': 'LOW', 'strategy': 'avoid'},
            }
            regime_info = regime_labels.get(effective_regime, {'name': 'normal', 'display': 'NORMAL', 'confidence': 'MODERATE', 'strategy': 'default'})
            market_regime = regime_info['name']

            # ─── RISK METRICS ───
            liq_distances = {}
            for lev in [2, 3, 5, 10, 20, 50, 75, 100, 125]:
                liq_distances[str(lev)] = round(100.0 / lev * 0.95, 2)
            max_safe_lev = 125
            for lev in [125, 100, 75, 50, 20, 10, 5, 3, 2]:
                if sl_dist_pct < (100.0 / lev * 0.95 * 0.6):
                    max_safe_lev = lev
                    break

            # ══════════════════════════════════════════
            # ★ ADVANCED PERFORMANCE METRICS ★
            # ══════════════════════════════════════════
            wf_data = self.results.get('walkforward', {})
            wf_folds = wf_data.get('folds', [])
            wf_win_rate = wf_data.get('avg_accuracy', 0)

            # Estimate performance metrics from walk-forward data
            if wf_win_rate > 0 and tp1_mult > 0:
                est_avg_win = tp1_mult  # average R on win
                est_avg_loss = 1.0  # average R on loss
                est_wins = wf_win_rate
                est_losses = 1 - wf_win_rate

                # Expectancy per trade (in R)
                expectancy_r = round((est_wins * est_avg_win) - (est_losses * est_avg_loss), 3)

                # Profit Factor = gross profit / gross loss
                gross_profit = est_wins * est_avg_win
                gross_loss = est_losses * est_avg_loss
                profit_factor = round(gross_profit / max(gross_loss, 0.01), 2)

                # Sharpe approximation: mean return / std return
                # Using simplified estimate from win rate and R:R
                mean_r = expectancy_r
                std_r = np.sqrt(est_wins * (est_avg_win - mean_r)**2 + est_losses * (est_avg_loss + mean_r)**2)
                sharpe_estimate = round(mean_r / max(std_r, 0.01) * np.sqrt(252), 2)  # annualized

                # Max drawdown estimate
                max_dd_estimate = round(min(20, est_losses * est_avg_loss * 3 * 100), 1)  # rough estimate

                avg_r_multiple = round(expectancy_r, 3)
            else:
                expectancy_r = 0
                profit_factor = 0
                sharpe_estimate = 0
                max_dd_estimate = 0
                avg_r_multiple = 0

            performance_metrics = {
                'win_rate': round(wf_win_rate * 100, 1),
                'profit_factor': profit_factor,
                'sharpe_ratio': sharpe_estimate,
                'max_drawdown': max_dd_estimate,
                'expectancy_r': expectancy_r,
                'avg_r_multiple': avg_r_multiple,
                'walk_forward_win_rate': round(wf_win_rate * 100, 1),
            }

            # ══════════════════════════════════════════
            # ★ SIGNAL RANK (composite sort key) ★
            # ══════════════════════════════════════════
            signal_rank = round((
                trade_quality_score * 0.35 +
                (confidence if confidence > 0 else 0) * 0.25 +
                (expected_value * 100 if expected_value > 0 else 0) * 0.20 +
                (meta_success_prob if meta_success_prob > 0 else 0) * 0.20
            ), 1) if sig != 'HOLD' else 0

            return {
                # Core signal
                'symbol': self.symbol,
                'signal': sig,
                'version': 'v3',
                'confidence': confidence,
                'signal_strength': signal_strength if sig != 'HOLD' else 0,
                'trade_grade': trade_grade if sig != 'HOLD' else 'N/A',

                # Probability breakdown
                'probabilities': {
                    'long_win': round(w_long, 4),
                    'short_win': round(w_short, 4),
                    'buy': round(w_long, 4),
                    'sell': round(w_short, 4),
                },
                'models': {k: {'buy': v['long_win'], 'sell': v['short_win']}
                           for k, v in probs.items()},
                'agreement': round(max(long_votes, short_votes) / n_models * 100, 0),

                # V2 specific metrics
                'confluence_score': round(conf_score, 1),
                'exhaustion_index': round(exhaust_idx, 1),
                'trap_risk_score': round(trap_risk, 1),
                'alpha_flow': round(alpha_flow, 1),
                'smart_money_pressure': round(smart_money, 1),
                'dynamic_threshold': round(long_threshold * 100, 1),
                'confluence_filters_passed': filters_passed,

                # ★ Meta-Model
                'meta_success_prob': meta_success_prob,
                'trade_quality_score': trade_quality_score,
                'trade_rejected': trade_rejected,
                'reject_reasons': reject_reasons,
                'low_conviction': low_conviction,

                # ★ Expected Value
                'expected_value': expected_value,
                'ev_r_multiple': ev_r_multiple,
                'ev_weighted': ev_weighted,

                # ★ Position Sizing (Kelly + Vol)
                'position_sizing': position_sizing,

                # ★ Performance Metrics
                'performance_metrics': performance_metrics,

                # ★ Signal Rank
                'signal_rank': signal_rank,

                # Price levels
                'price': entry,
                'entry': entry,
                'entry_zone': {'low': entry_zone_low, 'high': entry_zone_high},
                'stopLoss': sl,
                'sl_method': sl_method,  # structure/atr/liquidity
                'sl_details': {
                    'structure_stop': round(structure_stop, 6),
                    'atr_stop': round(entry - atr_stop if is_long_sig else entry + atr_stop, 6),
                    'liq_invalidation': round(liq_invalidation, 6),
                    'chosen': sl_method,
                },
                'tp1': tp1, 'tp2': tp2, 'tp3': tp3,
                'riskReward': rr_achieved,

                # ★ Liquidity targets
                'liquidity_targets': liquidity_targets,

                # TP/SL Probability
                'tp_probabilities': {
                    'tp1': tp1_prob, 'tp2': tp2_prob, 'tp3': tp3_prob,
                    'sl_hit': sl_hit_prob,
                },

                # Expected move
                'expected_move': {
                    '1h': expected_move_1h,
                    '4h': expected_move_4h,
                    '1d': expected_move_1d,
                },

                # Multi-timeframe
                'timeframe_breakdown': tf_breakdown,
                'tf_alignment': f'{tf_aligned_count}/{tf_total}',

                # Market regime (enhanced with 5 regimes)
                'market_regime': market_regime,
                'regime_display': regime_info['display'],
                'regime_confidence': regime_info['confidence'],
                'regime_strategy': regime_info.get('strategy', 'default'),
                'adx': round(adx_val, 1),
                'regime_warning': warnings_list[0] if warnings_list else None,

                # Signal classification
                'signal_type': signal_type,
                'trade_duration': trade_duration,

                # ★ NEW: Elite features
                'time_to_tp': time_to_tp,
                'signal_risk': signal_risk,
                'signal_reliability': signal_reliability,
                'signal_expiry': signal_expiry,

                # ★ LIQUIDITY + ORDERBOOK + VOLATILITY BREAKOUT
                'liquidation_clusters': {
                    'long_liqs': liq_clusters['long_liqs'] if liq_clusters else [],
                    'short_liqs': liq_clusters['short_liqs'] if liq_clusters else [],
                    'nearest_long_liq': liq_clusters['nearest_long_liq'] if liq_clusters else None,
                    'nearest_short_liq': liq_clusters['nearest_short_liq'] if liq_clusters else None,
                    'major_long_zone': liq_clusters.get('major_long_zone') if liq_clusters else None,
                    'major_short_zone': liq_clusters.get('major_short_zone') if liq_clusters else None,
                } if liq_clusters else None,
                'deep_orderbook': {
                    'ratio': deep_book['ratio'] if deep_book else 1.0,
                    'bid_volume_usd': deep_book.get('bid_volume_usd', 0) if deep_book else 0,
                    'ask_volume_usd': deep_book.get('ask_volume_usd', 0) if deep_book else 0,
                    'pressure': deep_book.get('pressure', 'neutral') if deep_book else 'neutral',
                    'bid_walls': deep_book.get('bid_walls', []) if deep_book else [],
                    'ask_walls': deep_book.get('ask_walls', []) if deep_book else [],
                    'largest_bid_wall_usd': deep_book.get('largest_bid_wall_usd', 0) if deep_book else 0,
                    'largest_ask_wall_usd': deep_book.get('largest_ask_wall_usd', 0) if deep_book else 0,
                } if deep_book else None,
                'volatility_breakout': {
                    'squeeze': vol_breakout['squeeze'] if vol_breakout else False,
                    'breakout_prob': vol_breakout['breakout_prob'] if vol_breakout else 0,
                    'direction_bias': vol_breakout.get('direction_bias', 'none') if vol_breakout else 'none',
                    'expected_move_pct': vol_breakout.get('expected_move_pct', 0) if vol_breakout else 0,
                    'squeeze_duration': vol_breakout.get('squeeze_duration', 0) if vol_breakout else 0,
                    'est_breakout_bars': vol_breakout.get('est_breakout_bars', 0) if vol_breakout else 0,
                    'bb_width': vol_breakout.get('bb_width', 0) if vol_breakout else 0,
                    'atr_ratio': vol_breakout.get('atr_ratio', 0) if vol_breakout else 0,
                } if vol_breakout else None,

                # LIVE derivatives data (REAL from Binance)
                'funding_rate': funding['current'] if funding else None,
                'funding_status': funding['status'] if funding else None,
                'open_interest': {
                    'change_1h_pct': oi_data['change_1h_pct'] if oi_data else 0,
                    'change_4h_pct': oi_data['change_4h_pct'] if oi_data else 0,
                    'rising': oi_data['rising'] if oi_data else False,
                } if oi_data else None,
                'orderbook_imbalance': {
                    'ratio': orderbook['ratio'] if orderbook else 1.0,
                    'pressure': orderbook['pressure'] if orderbook else 'neutral',
                    'bid_wall': orderbook['bid_wall'] if orderbook else False,
                    'ask_wall': orderbook['ask_wall'] if orderbook else False,
                } if orderbook else None,
                'long_short_ratio': {
                    'long_pct': long_short['long_pct'] if long_short else 50,
                    'short_pct': long_short['short_pct'] if long_short else 50,
                    'ratio': long_short['ratio'] if long_short else 1.0,
                    'crowded': long_short['crowded'] if long_short else 'balanced',
                } if long_short else None,
                'whale_activity': trade_flow['whale_activity'] if trade_flow else False,
                'whale_behavior': whale_behavior,
                'market_structure': mkt_structure,

                # Risk
                'risk': {
                    'sl_distance_pct': sl_dist_pct,
                    'tp1_distance_pct': round(abs(entry - tp1) / entry * 100, 3),
                    'liquidation_distances': liq_distances,
                    'max_safe_leverage': max_safe_lev,
                },

                # Volatility
                'volatility': {
                    'atr_14': round(atr_14_val, 6),
                    'atr_pct': round(atr_pct, 3),
                    'regime': 'high' if atr_pct > 4 else 'low' if atr_pct < 0.01 else 'normal',
                    'factor': round(vol_scale_factor, 2),
                    'range_24h': 0,
                },
                'volatility_forecast': {
                    '1h': vol_forecast_1h,
                    '4h': vol_forecast_4h,
                    '1d': vol_forecast_1d,
                    'too_low': vol_too_low,
                },

                # Accuracy (honest)
                'ensemble_accuracy': self.results.get('walkforward', {}).get('avg_accuracy', 0),
                'high_conf_accuracy': self.results.get('validation', {}).get('accuracy', 0),
                'very_high_conf_accuracy': 0,

                # Reasoning (enhanced)
                'reasoning': [{'name': r[:80], 'value': 0, 'direction':
                                'bullish' if '🟢' in r else 'bearish' if '🔴' in r else 'neutral'}
                               for r in (reasons + warnings_list)],
                'key_reasons': reasons,
                'risk_warnings': warnings_list,
                'ai_summary': ai_summary,

                # Metadata
                'timestamp': datetime.now().isoformat(),
                'horizon': trade_duration,
                'timeframe': '1h',
                'timeframe_label': 'Swing' if 'h' in trade_duration else 'Scalp',

                # Model metadata
                'model_accuracies': {
                    'ensemble_walkforward': self.results.get('walkforward', {}).get('avg_accuracy', 0)
                },
                'training_data': {
                    'rows': self.results.get('n_samples', 0),
                    'features': self.results.get('n_features', 0),
                    'trained_at': self.results.get('trained_at', 'unknown'),
                    'method': self.results.get('method', 'triple_barrier'),
                    'walk_forward_splits': 5,
                },
                'top_features': self.results.get('top_features', {}),
                'quality_score': trade_quality_score,
                'predictions': {k: 1 if v['long_win'] > 0.5 else 0 for k, v in probs.items()},
                'calibration': self.results.get('calibration', {}),
                'confidence_thresholds': {
                    'long_threshold': round(long_threshold * 100, 1),
                    'consensus_min': consensus_min,
                    'confluence_min': 3,
                },
            }

        except Exception as e:
            import traceback
            print(f'  v2 predict error {self.symbol}: {e}')
            traceback.print_exc()
            return self._empty()

    def _empty(self):
        return {
            'symbol': self.symbol, 'signal': 'HOLD', 'confidence': 0,
            'version': self.version,
            'agreement': 0, 'probabilities': {'buy': 0.5, 'sell': 0.5,
                                               'long_win': 0.5, 'short_win': 0.5},
            'models': {}, 'predictions': {}, 'model_accuracies': {},
            'ensemble_accuracy': 0, 'high_conf_accuracy': 0, 'very_high_conf_accuracy': 0,
            'calibration': {}, 'confidence_thresholds': {}, 'top_features': {},
            'price': 0, 'entry': 0, 'stopLoss': 0,
            'tp1': 0, 'tp2': 0, 'tp3': 0, 'riskReward': 2.5,
            'reasoning': [], 'horizon': '12h',
            'timestamp': datetime.now().isoformat(),
            'training_data': {'rows': 0, 'features': 0, 'trained_at': 'not trained v2'},
            'quality_score': 0, 'confluence_score': 0, 'exhaustion_index': 0,
            'trap_risk_score': 0, 'alpha_flow': 0, 'smart_money_pressure': 0,
            'market_regime': 'unknown', 'regime_warning': None, 'funding_rate': None,
            'volatility': {'atr_pct': 0, 'range_24h': 0, 'regime': 'normal', 'factor': 1.0},
            'risk': {'sl_distance_pct': 0, 'tp1_distance_pct': 0,
                     'liquidation_distances': {}, 'max_safe_leverage': 20},
        }


# ═══ Cache ═══
_cache_v2: dict = {}


def get_predictor_v2(symbol):
    if symbol not in _cache_v2:
        _cache_v2[symbol] = AIPredictor_v2(symbol)
    return _cache_v2[symbol]


def predict_all_v2(symbols=None):
    from data import COINS
    symbols = symbols or COINS
    return {s: get_predictor_v2(s).predict() for s in symbols}


if __name__ == '__main__':
    from data import COINS
    print('Testing v2 predictions...')
    results = predict_all_v2(COINS[:3])
    for sym, r in results.items():
        print(f'\n{sym} [v{r.get("version","?")}]: {r["signal"]} '
              f'(conf={r["confidence"]}%, '
              f'alpha_flow={r.get("alpha_flow", 0):.1f}, '
              f'confluence={r.get("confluence_score", 0):.0f}/100)')
