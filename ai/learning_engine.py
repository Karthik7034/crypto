"""
Adaptive AI Learning Engine v1.0
================================
Self-improving signal system that learns from every trade outcome.

Features:
- Trade outcome database (SQLite)
- Full feature snapshot storage
- Triple barrier outcome labeling
- Meta-model retraining on real outcomes
- Model drift detection
- Signal type performance tracking
- Feature importance learning
- Automatic retraining triggers
"""

import os
import json
import time
import sqlite3
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict
import threading

DB_PATH = os.path.join(os.path.dirname(__file__), 'trade_outcomes.db')
LEARNING_STATS_PATH = os.path.join(os.path.dirname(__file__), 'learning_stats.json')
FEATURE_IMPORTANCE_PATH = os.path.join(os.path.dirname(__file__), 'feature_importance.json')

# ═══════════════════════════════════════════════════
# TRADE OUTCOME DATABASE
# ═══════════════════════════════════════════════════

def init_db():
    """Initialize SQLite database for trade outcomes."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Main trade outcomes table
    c.execute('''CREATE TABLE IF NOT EXISTS trade_outcomes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        signal_id TEXT UNIQUE,
        timestamp TEXT,
        coin TEXT,
        signal_type TEXT,
        confidence REAL,
        quality_score REAL,
        trade_grade TEXT,

        -- Price levels
        entry_price REAL,
        tp1_price REAL,
        tp2_price REAL,
        tp3_price REAL,
        sl_price REAL,
        risk_reward REAL,

        -- Market conditions at signal time
        market_regime TEXT,
        regime_confidence TEXT,
        adx REAL,
        rsi REAL,
        volatility_regime TEXT,
        atr_pct REAL,
        funding_rate REAL,
        open_interest_change REAL,
        orderbook_imbalance REAL,
        whale_activity INTEGER,
        long_short_ratio REAL,
        fear_greed INTEGER,

        -- Model data
        model_agreement REAL,
        confluence_score REAL,
        meta_success_prob REAL,
        expected_value REAL,
        ev_weighted REAL,
        signal_strength REAL,
        dynamic_threshold REAL,

        -- Feature snapshot (JSON blob)
        features_snapshot TEXT,
        model_probabilities TEXT,
        top_features TEXT,
        reasoning TEXT,

        -- V5.0: Layer scores snapshot
        layer_scores_snapshot TEXT,
        validation_result TEXT,

        -- Outcome data (filled later)
        outcome TEXT DEFAULT 'pending',
        outcome_time TEXT,
        exit_price REAL,
        profit_r REAL,
        time_to_outcome_hours REAL,
        max_favorable_excursion REAL,
        max_adverse_excursion REAL,

        -- Learning metadata
        model_version TEXT,
        training_rows INTEGER,
        walk_forward_accuracy REAL,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Model performance tracking table
    c.execute('''CREATE TABLE IF NOT EXISTS model_performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        coin TEXT,
        model_version TEXT,
        window_size INTEGER,
        total_signals INTEGER,
        wins INTEGER,
        losses INTEGER,
        expired INTEGER,
        win_rate REAL,
        avg_profit_r REAL,
        profit_factor REAL,
        sharpe_ratio REAL,
        max_drawdown REAL,
        expectancy_r REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Model drift detection table
    c.execute('''CREATE TABLE IF NOT EXISTS drift_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        coin TEXT,
        drift_type TEXT,
        severity TEXT,
        details TEXT,
        action_taken TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Feature importance tracking
    c.execute('''CREATE TABLE IF NOT EXISTS feature_importance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        coin TEXT,
        feature_name TEXT,
        importance_score REAL,
        model_type TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Retraining history
    c.execute('''CREATE TABLE IF NOT EXISTS retrain_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        coin TEXT,
        trigger_reason TEXT,
        training_rows INTEGER,
        new_accuracy REAL,
        old_accuracy REAL,
        improvement REAL,
        model_version TEXT,
        duration_seconds REAL,
        status TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Signal type performance
    c.execute('''CREATE TABLE IF NOT EXISTS signal_type_performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        signal_type TEXT,
        market_regime TEXT,
        total INTEGER,
        wins INTEGER,
        losses INTEGER,
        win_rate REAL,
        avg_r REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # V5.0: Per-layer accuracy tracking
    c.execute('''CREATE TABLE IF NOT EXISTS layer_accuracy (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        layer_num INTEGER,
        layer_name TEXT,
        layer_score INTEGER,
        signal_direction TEXT,
        outcome TEXT,
        profit_r REAL,
        correct INTEGER,
        coin TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # V5.0: Dynamic layer weights (learned from outcomes)
    c.execute('''CREATE TABLE IF NOT EXISTS dynamic_layer_weights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        layer_num INTEGER,
        layer_name TEXT,
        base_weight REAL,
        accuracy_30d REAL,
        adjusted_weight REAL,
        total_signals INTEGER,
        wins INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    conn.commit()
    conn.close()
    print('  [Learning] Database initialized (v5.0 tables included)')


# ═══════════════════════════════════════════════════
# TRADE OUTCOME RECORDING
# ═══════════════════════════════════════════════════

class TradeOutcomeRecorder:
    """Records every signal with full feature snapshot for learning."""

    def __init__(self):
        init_db()
        self._lock = threading.Lock()

    def record_signal(self, coin, prediction, fear_greed_value=None):
        """Store a new signal with full feature snapshot."""
        if prediction.get('signal', 'HOLD') == 'HOLD':
            return None

        signal_id = f"{coin}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        record = {
            'signal_id': signal_id,
            'timestamp': datetime.now().isoformat(),
            'coin': coin,
            'signal_type': prediction.get('signal', 'HOLD'),
            'confidence': prediction.get('confidence', 0),
            'quality_score': prediction.get('quality_score', 0),
            'trade_grade': prediction.get('trade_grade', 'N/A'),

            # Price levels
            'entry_price': prediction.get('entry', 0),
            'tp1_price': prediction.get('tp1', 0),
            'tp2_price': prediction.get('tp2', 0),
            'tp3_price': prediction.get('tp3', 0),
            'sl_price': prediction.get('stopLoss', 0),
            'risk_reward': prediction.get('riskReward', 0),

            # Market conditions
            'market_regime': prediction.get('market_regime', 'unknown'),
            'regime_confidence': prediction.get('regime_confidence', 'LOW'),
            'adx': prediction.get('adx', 0),
            'rsi': 0,  # from timeframe_breakdown
            'volatility_regime': prediction.get('volatility', {}).get('regime', 'normal'),
            'atr_pct': prediction.get('volatility', {}).get('atr_pct', 0),
            'funding_rate': prediction.get('funding_rate', 0) or 0,
            'open_interest_change': prediction.get('open_interest', {}).get('change_1h_pct', 0),
            'orderbook_imbalance': prediction.get('orderbook_imbalance', {}).get('ratio', 1.0),
            'whale_activity': 1 if prediction.get('whale_activity', False) else 0,
            'long_short_ratio': prediction.get('long_short_ratio', {}).get('ratio', 1.0),
            'fear_greed': fear_greed_value or 0,

            # Model data
            'model_agreement': prediction.get('agreement', 0),
            'confluence_score': prediction.get('confluence_score', 0),
            'meta_success_prob': prediction.get('meta_success_prob', 0),
            'expected_value': prediction.get('expected_value', 0),
            'ev_weighted': prediction.get('ev_weighted', 0),
            'signal_strength': prediction.get('signal_strength', 0),
            'dynamic_threshold': prediction.get('dynamic_threshold', 0),

            # Feature snapshot (JSON)
            'features_snapshot': json.dumps(prediction.get('top_features', {})),
            'model_probabilities': json.dumps(prediction.get('probabilities', {})),
            'top_features': json.dumps(prediction.get('top_features', {})),
            'reasoning': json.dumps(prediction.get('key_reasons', [])),

            # V5.0: Layer scores for per-layer accuracy tracking
            'layer_scores_snapshot': json.dumps(prediction.get('layer_scores_v2', {})),
            'validation_result': json.dumps(prediction.get('validation', {})),

            # Model metadata
            'model_version': prediction.get('version', 'v3'),
            'training_rows': prediction.get('training_data', {}).get('rows', 0),
            'walk_forward_accuracy': prediction.get('performance_metrics', {}).get('walk_forward_win_rate', 0),
        }

        with self._lock:
            try:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                cols = ', '.join(record.keys())
                placeholders = ', '.join(['?'] * len(record))
                c.execute(f'INSERT OR REPLACE INTO trade_outcomes ({cols}) VALUES ({placeholders})',
                         list(record.values()))
                conn.commit()
                conn.close()
                return signal_id
            except Exception as e:
                print(f'  [Learning] Record error: {e}')
                return None

    def check_outcomes(self, current_prices):
        """Check pending signals against current prices using triple barrier."""
        with self._lock:
            try:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()

                # Get pending signals older than 1 hour
                cutoff = (datetime.now() - timedelta(hours=1)).isoformat()
                c.execute('''SELECT id, coin, signal_type, entry_price, tp1_price, tp2_price,
                            tp3_price, sl_price, timestamp
                            FROM trade_outcomes
                            WHERE outcome = 'pending' AND timestamp < ?''', (cutoff,))

                pending = c.fetchall()
                updated = 0

                for row in pending:
                    id_, coin, sig_type, entry, tp1, tp2, tp3, sl, ts = row
                    current = current_prices.get(coin, 0)
                    if not current or not entry:
                        continue

                    is_long = sig_type in ('BUY', 'STRONG_BUY')
                    sig_time = datetime.fromisoformat(ts)
                    hours_elapsed = (datetime.now() - sig_time).total_seconds() / 3600

                    outcome = None
                    profit_r = 0
                    exit_price = current

                    # ── V5.0 TRIPLE BARRIER LABELING ──
                    # Dynamic time barrier: scalps 6h, intraday 12h, swing 24h
                    max_hours = 12  # default intraday
                    if tp1 and entry and sl:
                        risk = abs(entry - sl)
                        reward = abs(tp1 - entry)
                        if risk > 0 and reward / risk > 2.5:
                            max_hours = 24  # swing trade
                        elif reward / risk < 1.0:
                            max_hours = 6   # scalp

                    if is_long:
                        # Check TP barriers
                        if current >= tp1:
                            outcome = 'tp1_hit'
                            profit_r = (current - entry) / max(entry - sl, entry * 0.01)
                        elif current <= sl:
                            outcome = 'sl_hit'
                            profit_r = -1.0
                        elif hours_elapsed > max_hours:
                            outcome = 'expired'
                            # V5.0: Expired = ALWAYS -0.5R penalty
                            # Rationale: signal that doesn't hit TP within time = failed conviction
                            raw_r = (current - entry) / max(entry - sl, entry * 0.01)
                            profit_r = min(raw_r, -0.5)  # Cap at -0.5R even if price moved favorably
                    else:  # Short
                        if current <= tp1:
                            outcome = 'tp1_hit'
                            profit_r = (entry - current) / max(sl - entry, entry * 0.01)
                        elif current >= sl:
                            outcome = 'sl_hit'
                            profit_r = -1.0
                        elif hours_elapsed > max_hours:
                            outcome = 'expired'
                            # V5.0: Expired = ALWAYS -0.5R penalty
                            raw_r = (entry - current) / max(sl - entry, entry * 0.01)
                            profit_r = min(raw_r, -0.5)

                    if outcome:
                        c.execute('''UPDATE trade_outcomes SET
                                    outcome = ?, outcome_time = ?, exit_price = ?,
                                    profit_r = ?, time_to_outcome_hours = ?,
                                    updated_at = ?
                                    WHERE id = ?''',
                                 (outcome, datetime.now().isoformat(), exit_price,
                                  round(profit_r, 4), round(hours_elapsed, 2),
                                  datetime.now().isoformat(), id_))
                        updated += 1

                        # V5.0: Record per-layer accuracy
                        self._record_layer_accuracy(c, id_, coin, sig_type, outcome, profit_r)

                conn.commit()
                conn.close()
                if updated:
                    print(f'  [Learning] Updated {updated} trade outcomes (v5.0 expired=-0.5R)')
                return updated
            except Exception as e:
                print(f'  [Learning] Outcome check error: {e}')
                return 0

    def _record_layer_accuracy(self, cursor, signal_id, coin, sig_type, outcome, profit_r):
        """V5.0: Record per-layer accuracy from the layer_scores_snapshot."""
        try:
            cursor.execute('SELECT layer_scores_snapshot FROM trade_outcomes WHERE id = ?',
                          (signal_id,))
            row = cursor.fetchone()
            if not row or not row[0]:
                return

            snapshot = json.loads(row[0])
            layers = snapshot.get('layers', [])
            is_long = sig_type in ('BUY', 'STRONG_BUY')
            is_win = outcome == 'tp1_hit'

            for layer in layers:
                layer_num = layer.get('layer', 0)
                layer_name = layer.get('name', '')
                layer_score = layer.get('score', 0)

                if layer_score == 0:
                    continue  # Neutral layers don't count

                # Layer was correct if:
                # - Score > 0 (bullish) AND signal was LONG AND outcome was win
                # - Score < 0 (bearish) AND signal was SHORT AND outcome was win
                # - Score > 0 (bullish) AND signal was SHORT AND outcome was loss
                # - Score < 0 (bearish) AND signal was LONG AND outcome was loss
                layer_agreed_with_signal = (layer_score > 0 and is_long) or (layer_score < 0 and not is_long)
                correct = 1 if (layer_agreed_with_signal and is_win) or (not layer_agreed_with_signal and not is_win) else 0

                cursor.execute('''INSERT INTO layer_accuracy
                    (timestamp, layer_num, layer_name, layer_score, signal_direction,
                     outcome, profit_r, correct, coin)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    (datetime.now().isoformat(), layer_num, layer_name, layer_score,
                     sig_type, outcome, round(profit_r, 4), correct, coin))
        except Exception as e:
            print(f'  [Learning] Layer accuracy recording error: {e}')


# ═══════════════════════════════════════════════════
# PERFORMANCE ANALYTICS ENGINE
# ═══════════════════════════════════════════════════

class PerformanceAnalytics:
    """Calculates and tracks system performance metrics."""

    def __init__(self):
        init_db()

    def get_overall_stats(self):
        """Get comprehensive system performance statistics."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            # Overall counts
            c.execute('SELECT COUNT(*) FROM trade_outcomes')
            total = c.fetchone()[0]

            c.execute("SELECT COUNT(*) FROM trade_outcomes WHERE outcome != 'pending'")
            decided = c.fetchone()[0]

            c.execute("SELECT COUNT(*) FROM trade_outcomes WHERE outcome = 'tp1_hit'")
            wins = c.fetchone()[0]

            c.execute("SELECT COUNT(*) FROM trade_outcomes WHERE outcome = 'sl_hit'")
            losses = c.fetchone()[0]

            c.execute("SELECT COUNT(*) FROM trade_outcomes WHERE outcome = 'expired'")
            expired = c.fetchone()[0]

            c.execute("SELECT COUNT(*) FROM trade_outcomes WHERE outcome = 'pending'")
            pending = c.fetchone()[0]

            # Profit metrics
            c.execute("SELECT profit_r FROM trade_outcomes WHERE outcome != 'pending' AND profit_r IS NOT NULL")
            profit_rs = [row[0] for row in c.fetchall()]

            win_rate = round(wins / max(wins + losses, 1) * 100, 1)
            avg_r = round(sum(profit_rs) / max(len(profit_rs), 1), 3) if profit_rs else 0
            total_r = round(sum(profit_rs), 2) if profit_rs else 0

            # Profit factor
            gross_profit = sum(r for r in profit_rs if r > 0)
            gross_loss = abs(sum(r for r in profit_rs if r < 0))
            profit_factor = round(gross_profit / max(gross_loss, 0.01), 2)

            # Sharpe ratio (annualized, assuming ~3 signals/day)
            if len(profit_rs) > 10:
                returns = np.array(profit_rs)
                sharpe = round(np.mean(returns) / max(np.std(returns), 0.001) * np.sqrt(252 * 3), 2)
            else:
                sharpe = 0

            # Max drawdown
            if profit_rs:
                cumulative = np.cumsum(profit_rs)
                peak = np.maximum.accumulate(cumulative)
                drawdown = peak - cumulative
                max_dd = round(float(np.max(drawdown)), 2) if len(drawdown) > 0 else 0
            else:
                max_dd = 0

            # Expectancy
            expectancy = round(
                (win_rate / 100 * (avg_r if avg_r > 0 else 0)) -
                ((100 - win_rate) / 100 * 1.0), 3
            )

            # Win/loss streaks
            c.execute("""SELECT outcome FROM trade_outcomes
                        WHERE outcome IN ('tp1_hit', 'sl_hit')
                        ORDER BY timestamp""")
            outcomes_list = [row[0] for row in c.fetchall()]
            best_streak = worst_streak = current_streak = 0
            last = None
            for o in outcomes_list:
                if o == last:
                    current_streak += 1
                else:
                    current_streak = 1
                    last = o
                if o == 'tp1_hit':
                    best_streak = max(best_streak, current_streak)
                else:
                    worst_streak = max(worst_streak, current_streak)

            # Recent performance (last 50 signals)
            c.execute("""SELECT outcome, profit_r FROM trade_outcomes
                        WHERE outcome != 'pending'
                        ORDER BY timestamp DESC LIMIT 50""")
            recent = c.fetchall()
            recent_wins = sum(1 for r in recent if r[0] == 'tp1_hit')
            recent_total = sum(1 for r in recent if r[0] in ('tp1_hit', 'sl_hit'))
            recent_win_rate = round(recent_wins / max(recent_total, 1) * 100, 1)

            # Average time to outcome
            c.execute("""SELECT AVG(time_to_outcome_hours) FROM trade_outcomes
                        WHERE outcome != 'pending' AND time_to_outcome_hours IS NOT NULL""")
            avg_time = c.fetchone()[0] or 0

            conn.close()

            return {
                'total_signals': total,
                'decided': decided,
                'pending': pending,
                'wins': wins,
                'losses': losses,
                'expired': expired,
                'win_rate': win_rate,
                'avg_profit_r': avg_r,
                'total_profit_r': total_r,
                'profit_factor': profit_factor,
                'sharpe_ratio': sharpe,
                'max_drawdown_r': max_dd,
                'expectancy_r': expectancy,
                'best_win_streak': best_streak,
                'worst_loss_streak': worst_streak,
                'recent_50_win_rate': recent_win_rate,
                'avg_time_to_outcome_h': round(avg_time, 1),
                'last_updated': datetime.now().isoformat(),
            }
        except Exception as e:
            print(f'  [Learning] Stats error: {e}')
            return self._empty_stats()

    def get_coin_performance(self):
        """Get performance breakdown per coin."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT coin,
                        COUNT(*) as total,
                        SUM(CASE WHEN outcome = 'tp1_hit' THEN 1 ELSE 0 END) as wins,
                        SUM(CASE WHEN outcome = 'sl_hit' THEN 1 ELSE 0 END) as losses,
                        AVG(CASE WHEN profit_r IS NOT NULL THEN profit_r ELSE 0 END) as avg_r,
                        AVG(confidence) as avg_conf
                        FROM trade_outcomes
                        WHERE outcome != 'pending'
                        GROUP BY coin ORDER BY total DESC""")
            rows = c.fetchall()
            conn.close()

            result = {}
            for coin, total, wins, losses, avg_r, avg_conf in rows:
                decided = wins + losses
                result[coin] = {
                    'total': total,
                    'wins': wins,
                    'losses': losses,
                    'win_rate': round(wins / max(decided, 1) * 100, 1),
                    'avg_r': round(avg_r, 3),
                    'avg_confidence': round(avg_conf, 1),
                }
            return result
        except Exception:
            return {}

    def get_signal_type_performance(self):
        """Performance by signal type + market regime."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT signal_type, market_regime,
                        COUNT(*) as total,
                        SUM(CASE WHEN outcome = 'tp1_hit' THEN 1 ELSE 0 END) as wins,
                        SUM(CASE WHEN outcome = 'sl_hit' THEN 1 ELSE 0 END) as losses,
                        AVG(profit_r) as avg_r
                        FROM trade_outcomes
                        WHERE outcome != 'pending'
                        GROUP BY signal_type, market_regime""")
            rows = c.fetchall()
            conn.close()

            result = []
            for sig_type, regime, total, wins, losses, avg_r in rows:
                decided = wins + losses
                result.append({
                    'signal_type': sig_type,
                    'market_regime': regime,
                    'total': total,
                    'wins': wins,
                    'losses': losses,
                    'win_rate': round(wins / max(decided, 1) * 100, 1),
                    'avg_r': round(avg_r or 0, 3),
                })
            return result
        except Exception:
            return []

    def get_regime_performance(self):
        """Performance by market regime."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT market_regime,
                        COUNT(*) as total,
                        SUM(CASE WHEN outcome = 'tp1_hit' THEN 1 ELSE 0 END) as wins,
                        SUM(CASE WHEN outcome = 'sl_hit' THEN 1 ELSE 0 END) as losses,
                        AVG(profit_r) as avg_r
                        FROM trade_outcomes
                        WHERE outcome != 'pending'
                        GROUP BY market_regime ORDER BY total DESC""")
            rows = c.fetchall()
            conn.close()

            result = {}
            for regime, total, wins, losses, avg_r in rows:
                decided = wins + losses
                result[regime] = {
                    'total': total,
                    'wins': wins,
                    'losses': losses,
                    'win_rate': round(wins / max(decided, 1) * 100, 1),
                    'avg_r': round(avg_r or 0, 3),
                }
            return result
        except Exception:
            return {}

    def get_confidence_accuracy(self):
        """How accuracy varies by confidence level."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT
                        CASE
                            WHEN confidence >= 80 THEN '80-100%'
                            WHEN confidence >= 70 THEN '70-80%'
                            WHEN confidence >= 60 THEN '60-70%'
                            ELSE 'Below 60%'
                        END as conf_bucket,
                        COUNT(*) as total,
                        SUM(CASE WHEN outcome = 'tp1_hit' THEN 1 ELSE 0 END) as wins,
                        SUM(CASE WHEN outcome = 'sl_hit' THEN 1 ELSE 0 END) as losses,
                        AVG(profit_r) as avg_r
                        FROM trade_outcomes
                        WHERE outcome != 'pending'
                        GROUP BY conf_bucket ORDER BY conf_bucket""")
            rows = c.fetchall()
            conn.close()

            result = []
            for bucket, total, wins, losses, avg_r in rows:
                decided = wins + losses
                result.append({
                    'confidence_range': bucket,
                    'total': total,
                    'wins': wins,
                    'losses': losses,
                    'win_rate': round(wins / max(decided, 1) * 100, 1),
                    'avg_r': round(avg_r or 0, 3),
                })
            return result
        except Exception:
            return []

    def get_learning_curve(self, window=20):
        """Win rate over time to show learning progress."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT timestamp, outcome, profit_r FROM trade_outcomes
                        WHERE outcome IN ('tp1_hit', 'sl_hit')
                        ORDER BY timestamp""")
            rows = c.fetchall()
            conn.close()

            if len(rows) < window:
                return []

            curve = []
            for i in range(window, len(rows) + 1):
                batch = rows[i - window:i]
                wins = sum(1 for _, o, _ in batch if o == 'tp1_hit')
                wr = round(wins / len(batch) * 100, 1)
                avg_r = round(sum(r or 0 for _, _, r in batch) / len(batch), 3)
                curve.append({
                    'index': i,
                    'timestamp': batch[-1][0],
                    'win_rate': wr,
                    'avg_r': avg_r,
                })
            return curve
        except Exception:
            return []

    def _empty_stats(self):
        return {
            'total_signals': 0, 'decided': 0, 'pending': 0,
            'wins': 0, 'losses': 0, 'expired': 0,
            'win_rate': 0, 'avg_profit_r': 0, 'total_profit_r': 0,
            'profit_factor': 0, 'sharpe_ratio': 0, 'max_drawdown_r': 0,
            'expectancy_r': 0, 'best_win_streak': 0, 'worst_loss_streak': 0,
            'recent_50_win_rate': 0, 'avg_time_to_outcome_h': 0,
            'last_updated': datetime.now().isoformat(),
        }


# ═══════════════════════════════════════════════════
# MODEL DRIFT DETECTION
# ═══════════════════════════════════════════════════

class DriftDetector:
    """Detects when AI models become outdated."""

    def __init__(self, accuracy_threshold=0.45, window_size=50):
        self.accuracy_threshold = accuracy_threshold
        self.window_size = window_size

    def check_drift(self,  coin=None):
        """Check for model drift across various dimensions."""
        drift_events = []

        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            # 1. Accuracy Drift — win rate dropping
            query = """SELECT outcome FROM trade_outcomes
                      WHERE outcome IN ('tp1_hit', 'sl_hit')"""
            params = []
            if coin:
                query += " AND coin = ?"
                params.append(coin)
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(self.window_size)

            c.execute(query, params)
            recent = c.fetchall()

            if len(recent) >= 20:
                wins = sum(1 for r in recent if r[0] == 'tp1_hit')
                recent_wr = wins / len(recent)

                if recent_wr < self.accuracy_threshold:
                    drift_events.append({
                        'type': 'accuracy_drift',
                        'severity': 'high' if recent_wr < 0.35 else 'medium',
                        'details': f'Win rate dropped to {recent_wr*100:.1f}% (last {len(recent)} signals)',
                        'coin': coin or 'all',
                        'value': round(recent_wr * 100, 1),
                    })

            # 2. Confidence Calibration Drift
            c.execute("""SELECT confidence, outcome FROM trade_outcomes
                        WHERE outcome IN ('tp1_hit', 'sl_hit')
                        ORDER BY timestamp DESC LIMIT 100""")
            cal_data = c.fetchall()

            if len(cal_data) >= 30:
                high_conf = [(c, o) for c, o in cal_data if c >= 75]
                if len(high_conf) >= 10:
                    high_wr = sum(1 for _, o in high_conf if o == 'tp1_hit') / len(high_conf)
                    if high_wr < 0.50:  # High confidence signals should win > 50%
                        drift_events.append({
                            'type': 'calibration_drift',
                            'severity': 'high',
                            'details': f'High-confidence signals only winning {high_wr*100:.1f}%',
                            'coin': coin or 'all',
                            'value': round(high_wr * 100, 1),
                        })

            # 3. Regime Change Detection
            c.execute("""SELECT market_regime, COUNT(*) as cnt FROM trade_outcomes
                        WHERE timestamp > ? GROUP BY market_regime
                        ORDER BY cnt DESC LIMIT 1""",
                     ((datetime.now() - timedelta(hours=6)).isoformat(),))
            current_regime = c.fetchone()

            c.execute("""SELECT market_regime, COUNT(*) as cnt FROM trade_outcomes
                        WHERE timestamp BETWEEN ? AND ?
                        GROUP BY market_regime ORDER BY cnt DESC LIMIT 1""",
                     ((datetime.now() - timedelta(hours=24)).isoformat(),
                      (datetime.now() - timedelta(hours=6)).isoformat()))
            prev_regime = c.fetchone()

            if current_regime and prev_regime and current_regime[0] != prev_regime[0]:
                drift_events.append({
                    'type': 'regime_change',
                    'severity': 'medium',
                    'details': f'Market regime changed: {prev_regime[0]} → {current_regime[0]}',
                    'coin': coin or 'all',
                    'value': 0,
                })

            # 4. Expectancy Drift (EV going negative)
            c.execute("""SELECT AVG(profit_r) FROM trade_outcomes
                        WHERE outcome != 'pending' AND profit_r IS NOT NULL
                        ORDER BY timestamp DESC LIMIT 30""")
            recent_ev = c.fetchone()[0]
            if recent_ev is not None and recent_ev < -0.1:
                drift_events.append({
                    'type': 'ev_drift',
                    'severity': 'high',
                    'details': f'Recent expectancy negative: {recent_ev:.3f}R',
                    'coin': coin or 'all',
                    'value': round(recent_ev, 3),
                })

            # Store drift events
            for event in drift_events:
                c.execute('''INSERT INTO drift_events (timestamp, coin, drift_type, severity, details)
                           VALUES (?, ?, ?, ?, ?)''',
                         (datetime.now().isoformat(), event['coin'],
                          event['type'], event['severity'], event['details']))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f'  [Learning] Drift check error: {e}')

        return drift_events

    def should_retrain(self, coin=None):
        """Determine if retraining is recommended."""
        drift_events = self.check_drift(coin)

        high_severity = sum(1 for e in drift_events if e['severity'] == 'high')
        medium_severity = sum(1 for e in drift_events if e['severity'] == 'medium')

        # Retrain if 2+ high severity or 3+ medium
        should = high_severity >= 2 or (high_severity >= 1 and medium_severity >= 2)

        return {
            'should_retrain': should,
            'drift_events': drift_events,
            'high_severity_count': high_severity,
            'medium_severity_count': medium_severity,
        }


# ═══════════════════════════════════════════════════
# RETRAIN TRIGGER MANAGER
# ═══════════════════════════════════════════════════

class RetrainManager:
    """Manages automatic retraining triggers and scheduling."""

    RETRAIN_INTERVAL_HOURS = 24
    MIN_NEW_SIGNALS = 50  # Minimum new signals before retraining

    def __init__(self):
        init_db()
        self._last_check = {}

    def check_retrain_needed(self, coin=None):
        """Check if retraining is needed for a coin or all coins."""
        reasons = []

        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            # 1. Time-based trigger
            c.execute("""SELECT MAX(timestamp) FROM retrain_history
                        WHERE status = 'success'""")
            last_train = c.fetchone()[0]
            if last_train:
                hours_since = (datetime.now() - datetime.fromisoformat(last_train)).total_seconds() / 3600
                if hours_since > self.RETRAIN_INTERVAL_HOURS:
                    reasons.append(f'Time-based: {hours_since:.0f}h since last retrain')
            else:
                reasons.append('No previous retrain found')

            # 2. New signals trigger
            since_time = last_train or (datetime.now() - timedelta(days=7)).isoformat()
            c.execute("""SELECT COUNT(*) FROM trade_outcomes
                        WHERE outcome != 'pending' AND timestamp > ?""",
                     (since_time,))
            new_signals = c.fetchone()[0]
            if new_signals >= self.MIN_NEW_SIGNALS:
                reasons.append(f'New signals: {new_signals} outcomes since last train')

            # 3. Drift-based trigger
            detector = DriftDetector()
            drift = detector.should_retrain(coin)
            if drift['should_retrain']:
                reasons.append(f'Model drift detected: {drift["high_severity_count"]} high, {drift["medium_severity_count"]} medium')

            conn.close()

        except Exception as e:
            print(f'  [Learning] Retrain check error: {e}')

        return {
            'retrain_needed': len(reasons) > 0,
            'reasons': reasons,
        }

    def record_retrain(self, coin, trigger_reason, training_rows, new_accuracy, old_accuracy, duration_s):
        """Record a retraining event."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""INSERT INTO retrain_history
                        (timestamp, coin, trigger_reason, training_rows, new_accuracy,
                         old_accuracy, improvement, model_version, duration_seconds, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                     (datetime.now().isoformat(), coin, trigger_reason, training_rows,
                      new_accuracy, old_accuracy, round(new_accuracy - old_accuracy, 4),
                      'v3', duration_s, 'success'))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f'  [Learning] Record retrain error: {e}')


# ═══════════════════════════════════════════════════
# FEATURE IMPORTANCE TRACKER
# ═══════════════════════════════════════════════════

class FeatureImportanceTracker:
    """Tracks which features are most predictive of wins/losses."""

    def update_importance(self, coin, feature_importances, model_type='ensemble'):
        """Store feature importance from model training."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            ts = datetime.now().isoformat()

            for feature, score in feature_importances.items():
                c.execute("""INSERT INTO feature_importance
                           (timestamp, coin, feature_name, importance_score, model_type)
                           VALUES (?, ?, ?, ?, ?)""",
                         (ts, coin, feature, float(score), model_type))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f'  [Learning] Feature importance error: {e}')

    def get_top_features(self, coin=None, limit=20):
        """Get top predictive features."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            if coin:
                c.execute("""SELECT feature_name, AVG(importance_score) as avg_score
                           FROM feature_importance WHERE coin = ?
                           GROUP BY feature_name ORDER BY avg_score DESC LIMIT ?""",
                         (coin, limit))
            else:
                c.execute("""SELECT feature_name, AVG(importance_score) as avg_score
                           FROM feature_importance
                           GROUP BY feature_name ORDER BY avg_score DESC LIMIT ?""",
                         (limit,))

            rows = c.fetchall()
            conn.close()

            return [{'feature': name, 'importance': round(score, 6)} for name, score in rows]
        except Exception:
            return []


# ═══════════════════════════════════════════════════
# SIGNAL QUALITY LEARNING
# ═══════════════════════════════════════════════════

class SignalQualityLearner:
    """Learns optimal signal quality thresholds from outcomes."""

    def get_optimal_thresholds(self):
        """Analyze outcomes to find optimal confidence/quality thresholds."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()

            # Analyze win rate at different confidence thresholds
            c.execute("""SELECT confidence, quality_score, outcome, profit_r
                        FROM trade_outcomes
                        WHERE outcome IN ('tp1_hit', 'sl_hit')""")
            rows = c.fetchall()
            conn.close()

            if len(rows) < 30:
                return {'status': 'insufficient_data', 'min_signals': 30, 'current': len(rows)}

            # Find optimal confidence threshold
            best_threshold = 60
            best_score = 0
            for threshold in range(55, 90, 5):
                above = [r for r in rows if r[0] >= threshold]
                if len(above) < 10:
                    continue
                wr = sum(1 for r in above if r[2] == 'tp1_hit') / len(above)
                avg_r = sum(r[3] or 0 for r in above) / len(above)
                score = wr * len(above) * max(avg_r, 0)  # Balance accuracy with volume
                if score > best_score:
                    best_score = score
                    best_threshold = threshold

            # Find optimal quality score threshold
            best_quality = 50
            best_q_score = 0
            for q_thresh in range(40, 80, 5):
                above = [r for r in rows if r[1] >= q_thresh]
                if len(above) < 10:
                    continue
                wr = sum(1 for r in above if r[2] == 'tp1_hit') / len(above)
                if wr * len(above) > best_q_score:
                    best_q_score = wr * len(above)
                    best_quality = q_thresh

            return {
                'status': 'ready',
                'optimal_confidence': best_threshold,
                'optimal_quality_score': best_quality,
                'sample_size': len(rows),
                'last_updated': datetime.now().isoformat(),
            }
        except Exception:
            return {'status': 'error'}


# ═══════════════════════════════════════════════════
# COMBINED LEARNING SYSTEM
# ═══════════════════════════════════════════════════

class AdaptiveLearningSystem:
    """Main orchestrator for the entire learning system."""

    def __init__(self):
        self.recorder = TradeOutcomeRecorder()
        self.analytics = PerformanceAnalytics()
        self.drift_detector = DriftDetector()
        self.retrain_manager = RetrainManager()
        self.feature_tracker = FeatureImportanceTracker()
        self.quality_learner = SignalQualityLearner()
        self._initialized = False
        print('  [Learning] Adaptive AI Learning System initialized')

    def on_new_predictions(self, predictions, fear_greed_value=None):
        """Called when new predictions are generated. Records signals."""
        recorded = 0
        for coin, pred in predictions.items():
            if pred.get('signal', 'HOLD') != 'HOLD':
                sig_id = self.recorder.record_signal(coin, pred, fear_greed_value)
                if sig_id:
                    recorded += 1

                    # Also record feature importance from this prediction
                    top_feats = pred.get('top_features', {})
                    if top_feats:
                        self.feature_tracker.update_importance(coin, top_feats)

        if recorded:
            print(f'  [Learning] Recorded {recorded} active signals for learning')
        return recorded

    def on_price_update(self, current_prices):
        """Called on price updates. Checks trade outcomes."""
        updated = self.recorder.check_outcomes(current_prices)
        return updated

    def get_full_analytics(self):
        """Get complete learning system analytics."""
        stats = self.analytics.get_overall_stats()
        coin_perf = self.analytics.get_coin_performance()
        signal_types = self.analytics.get_signal_type_performance()
        regime_perf = self.analytics.get_regime_performance()
        conf_accuracy = self.analytics.get_confidence_accuracy()
        learning_curve = self.analytics.get_learning_curve()
        drift_status = self.drift_detector.check_drift()
        retrain_status = self.retrain_manager.check_retrain_needed()
        top_features = self.feature_tracker.get_top_features()
        optimal = self.quality_learner.get_optimal_thresholds()

        return {
            'overall': stats,
            'by_coin': coin_perf,
            'by_signal_type': signal_types,
            'by_regime': regime_perf,
            'confidence_calibration': conf_accuracy,
            'learning_curve': learning_curve,
            'drift_events': drift_status,
            'retrain_status': retrain_status,
            'top_features': top_features,
            'optimal_thresholds': optimal,
            'system_version': 'adaptive_v1',
            'last_updated': datetime.now().isoformat(),
        }

    def get_layer_accuracy(self):
        """V5.0: Get per-layer accuracy stats (which layers are most predictive?)."""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""SELECT layer_num, layer_name,
                        COUNT(*) as total,
                        SUM(correct) as correct_count,
                        AVG(correct) * 100 as accuracy,
                        AVG(CASE WHEN correct = 1 THEN profit_r ELSE 0 END) as avg_correct_r,
                        AVG(CASE WHEN correct = 0 THEN profit_r ELSE 0 END) as avg_wrong_r
                        FROM layer_accuracy
                        GROUP BY layer_num, layer_name
                        ORDER BY layer_num""")
            rows = c.fetchall()
            conn.close()

            result = {}
            for layer_num, name, total, correct, accuracy, avg_correct_r, avg_wrong_r in rows:
                result[layer_num] = {
                    'name': name,
                    'total': total,
                    'correct': correct,
                    'accuracy': round(accuracy or 0, 1),
                    'avg_correct_r': round(avg_correct_r or 0, 3),
                    'avg_wrong_r': round(avg_wrong_r or 0, 3),
                    'grade': 'A' if (accuracy or 0) >= 65 else 'B' if (accuracy or 0) >= 55 else 'C' if (accuracy or 0) >= 45 else 'D',
                }
            return result
        except Exception as e:
            print(f'  [Learning] Layer accuracy stats error: {e}')
            return {}

    def compute_dynamic_layer_weights(self):
        """
        V5.0: Compute dynamic layer weights based on actual performance.

        Default weights:
          CRITICAL = 2.0, HIGH = 1.5, STANDARD = 1.0

        Adjustment:
          - Layer accuracy > 65% → multiply weight by 1.2
          - Layer accuracy > 55% → keep weight as is
          - Layer accuracy < 45% → multiply weight by 0.7
          - Layer accuracy < 35% → multiply weight by 0.4

        Requires >= 20 outcomes per layer before adjusting.
        """
        BASE_WEIGHTS = {
            1: 2.0, 2: 2.0,   # CRITICAL (SMC, ICT)
            3: 1.5,            # HIGH (Wyckoff)
            4: 1.5, 5: 1.5,   # HIGH (Market Structure, S&R)
            6: 1.0, 7: 1.0,   # STANDARD (Indicators, Patterns)
            8: 2.0, 9: 2.0,   # CRITICAL (Volume, Derivatives)
            10: 1.5,           # HIGH (Options)
            11: 1.5,           # HIGH (On-Chain)
            12: 1.0,           # STANDARD (Fundamentals)
            13: 1.5,           # HIGH (Macro)
            14: 1.0,           # STANDARD (Sentiment)
            15: 1.0,           # STANDARD (Cycles)
            16: 1.5,           # HIGH (Manipulation)
            17: 1.0, 18: 1.0,  # STANDARD (Game Theory, Quantitative)
            19: 1.0, 20: 1.0,  # STANDARD (Institutional, Synthesis)
        }

        layer_accuracy = self.get_layer_accuracy()
        dynamic_weights = {}

        for layer_num, base_weight in BASE_WEIGHTS.items():
            acc_data = layer_accuracy.get(layer_num)

            if acc_data and acc_data['total'] >= 20:
                accuracy = acc_data['accuracy']
                if accuracy >= 65:
                    multiplier = 1.2
                elif accuracy >= 55:
                    multiplier = 1.0
                elif accuracy >= 45:
                    multiplier = 0.85
                elif accuracy >= 35:
                    multiplier = 0.7
                else:
                    multiplier = 0.4

                adjusted = round(base_weight * multiplier, 2)
            else:
                adjusted = base_weight  # Not enough data, use base

            dynamic_weights[layer_num] = {
                'base': base_weight,
                'adjusted': adjusted,
                'accuracy': acc_data['accuracy'] if acc_data else None,
                'sample_size': acc_data['total'] if acc_data else 0,
            }

        # Persist to DB
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            for layer_num, data in dynamic_weights.items():
                acc_info = layer_accuracy.get(layer_num, {})
                c.execute('''INSERT INTO dynamic_layer_weights
                    (timestamp, layer_num, layer_name, base_weight, accuracy_30d,
                     adjusted_weight, total_signals, wins)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                    (datetime.now().isoformat(), layer_num,
                     acc_info.get('name', f'Layer {layer_num}'),
                     data['base'], data.get('accuracy', 0),
                     data['adjusted'], data.get('sample_size', 0),
                     acc_info.get('correct', 0)))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f'  [Learning] Dynamic weight save error: {e}')

        return dynamic_weights

    def save_stats_snapshot(self):
        """Save learning stats to disk for quick access."""
        try:
            analytics = self.get_full_analytics()
            # V5.0: Also include layer accuracy in the snapshot
            analytics['layer_accuracy'] = self.get_layer_accuracy()
            analytics['dynamic_weights'] = self.compute_dynamic_layer_weights()
            with open(LEARNING_STATS_PATH, 'w') as f:
                json.dump(analytics, f, indent=2, default=str)
        except Exception as e:
            print(f'  [Learning] Stats snapshot error: {e}')


# Singleton instance
_learning_system = None

def get_learning_system():
    global _learning_system
    if _learning_system is None:
        _learning_system = AdaptiveLearningSystem()
    return _learning_system


def get_dynamic_layer_weights():
    """V5.0: Quick accessor for current dynamic layer weights."""
    try:
        if os.path.exists(LEARNING_STATS_PATH):
            with open(LEARNING_STATS_PATH, 'r') as f:
                stats = json.load(f)
            weights = stats.get('dynamic_weights', {})
            if weights:
                # Convert string keys back to ints
                return {int(k): v for k, v in weights.items()}
    except Exception:
        pass
    return {}  # No learned weights yet, use defaults
