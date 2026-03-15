"""
AI Prediction API Server v2.0
Serves real ML predictions with live signal tracking, backtest results, and market sentiment.
"""

import sys, os
# Fix Windows console Unicode encoding for emojis in reasoning strings
os.environ['PYTHONIOENCODING'] = 'utf-8'
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from flask import Flask, jsonify, request
from flask_cors import CORS
import threading
import time
import json
import os
import numpy as np
from datetime import datetime

from predict_v2 import predict_all_v2, get_predictor_v2
from predict import predict_all, get_predictor  # v1 fallback
from data import fetch_news_sentiment, fetch_fear_greed, COINS
from learning_engine import get_learning_system
from news_engine import fetch_all_news, get_coin_news_impact
from heatmap_engine import generate_full_heatmap
from alerts import get_alert_engine
from data_validator import get_validator, get_anomaly_detector
from portfolio_engine import get_vol_forecaster, get_portfolio_optimizer, get_risk_metrics
from backtest_advanced import get_monte_carlo, get_stress_tester, get_walkforward_validator
from btc_gate import check_btc_gate, should_block_long, should_block_short, get_leverage_factor
from layer_scoring import compute_all_layer_scores
try:
    from layer_scoring_v2 import compute_all_layer_scores_v2
    HAS_V2_SCORING = True
    print('[server] V5.0 20-layer scoring engine loaded')
except ImportError as e:
    HAS_V2_SCORING = False
    print(f'[server] V2 scoring not available: {e}')

# V5.0 Signal Validator Gateway
try:
    from signal_validator import get_signal_validator, register_active_signal
    HAS_VALIDATOR = True
    print('[server] V5.0 Signal Validator loaded')
except ImportError as e:
    HAS_VALIDATOR = False
    print(f'[server] Signal Validator not available: {e}')

# V5.0 Price Path + Chart Overlay engines
try:
    from price_path_engine import get_path_predictor, get_overlay_generator
    HAS_PATH_ENGINE = True
    print('[server] V5.0 Price Path + Chart Overlay engines loaded')
except ImportError as e:
    HAS_PATH_ENGINE = False
    print(f'[server] Price Path engine not available: {e}')


# Custom JSON encoder for numpy types
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

# Use v2 if trained, v1 fallback otherwise
def predict_all_smart(coins=None):
    coins = coins or COINS
    results = {}
    for coin in coins:
        try:
            results[coin] = get_predictor_v2(coin).predict()
        except Exception:
            results[coin] = get_predictor(coin).predict()
    return results


app = Flask(__name__)

# Custom JSON provider to handle numpy types
from flask.json.provider import DefaultJSONProvider
class NumpyJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

app.json_provider_class = NumpyJSONProvider
app.json = NumpyJSONProvider(app)
CORS(app)

cache = {'predictions': {}, 'news': [], 'fear_greed': None, 'backtest': {}, 'news_intelligence': {}, 'heatmap': {}, 'btc_gate': {}, 'layer_scores': {}, 'layer_scores_v2': {}, 'signal_validation': {}, 'predicted_paths': {}, 'chart_overlays': {}}
# Event that gets set once predictions are available (from disk OR fresh fetch)
predictions_ready = threading.Event()

# ═══ DISK PREDICTION CACHE ═══
# Saves predictions to disk so server restarts serve instantly with no wait
PRED_CACHE_PATH = os.path.join(os.path.dirname(__file__), 'predictions_cache.json')


def _sanitize(obj):
    """Recursively convert all numpy types to native Python types."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    elif isinstance(obj, (np.bool_,)):
        return bool(obj)
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


def save_predictions_cache():
    """Save current predictions + meta to disk for instant startup next time."""
    try:
        data = {
            'predictions': _sanitize(cache['predictions']),
            'news': _sanitize(cache['news']),
            'fear_greed': _sanitize(cache['fear_greed']),
            'saved_at': datetime.now().isoformat(),
        }
        with open(PRED_CACHE_PATH, 'w') as f:
            json.dump(data, f)
    except Exception as e:
        print(f'Cache save error: {e}')
        import traceback
        traceback.print_exc()


def load_predictions_cache():
    """Load predictions from disk instantly on startup."""
    if not os.path.exists(PRED_CACHE_PATH):
        return False
    try:
        age_min = (time.time() - os.path.getmtime(PRED_CACHE_PATH)) / 60
        if age_min > 120:  # Older than 2 hours — don't use stale data
            print(f'  Disk cache is {age_min:.0f} min old — skipping, fetching fresh')
            return False
        with open(PRED_CACHE_PATH) as f:
            data = json.load(f)
        if data.get('predictions') and len(data['predictions']) > 0:
            cache['predictions'] = data['predictions']
            if data.get('news'):
                cache['news'] = data['news']
            if data.get('fear_greed'):
                cache['fear_greed'] = data['fear_greed']
            predictions_ready.set()  # Mark as ready immediately
            saved_at = data.get('saved_at', 'unknown')
            print(f'  Loaded {len(cache["predictions"])} predictions from disk cache (saved {saved_at})')
            return True
    except Exception as e:
        print(f'  Cache load error: {e}')
    return False

# ═══ LIVE SIGNAL TRACKER ═══
# Logs every signal with timestamp, checks actual outcome later
SIGNAL_LOG_PATH = os.path.join(os.path.dirname(__file__), 'signal_log.json')
signal_history = []


def load_signal_history():
    global signal_history
    if os.path.exists(SIGNAL_LOG_PATH):
        try:
            with open(SIGNAL_LOG_PATH) as f:
                signal_history = json.load(f)
        except Exception:
            signal_history = []


def save_signal_history():
    try:
        # Keep last 1000 signals
        with open(SIGNAL_LOG_PATH, 'w') as f:
            json.dump(signal_history[-1000:], f, indent=1)
    except Exception:
        pass


def track_signals(predictions):
    """Log current signals for future accuracy verification."""
    now = datetime.now().isoformat()
    for symbol, pred in predictions.items():
        if pred.get('signal', 'HOLD') == 'HOLD':
            continue
        signal_history.append({
            'symbol': symbol,
            'signal': pred['signal'],
            'confidence': pred.get('confidence', 0),
            'price': pred.get('price', 0),
            'stopLoss': pred.get('stopLoss', 0),
            'tp1': pred.get('tp1', 0),
            'quality_score': pred.get('quality_score', 0),
            'market_regime': pred.get('market_regime', 'unknown'),
            'timestamp': now,
            'checked': False,
            'outcome': None,
        })
    save_signal_history()


def check_signal_outcomes(predictions):
    """Check if past signals hit TP or SL."""
    changed = False
    for entry in signal_history:
        if entry.get('checked') or not entry.get('price'):
            continue
        # Only check signals older than 3 hours
        try:
            sig_time = datetime.fromisoformat(entry['timestamp'])
            hours_ago = (datetime.now() - sig_time).total_seconds() / 3600
            if hours_ago < 3:
                continue
        except Exception:
            continue

        symbol = entry['symbol']
        if symbol not in predictions:
            continue

        current_price = predictions[symbol].get('price', 0)
        if not current_price:
            continue

        entry_price = entry['price']
        sl = entry['stopLoss']
        tp1 = entry['tp1']
        is_buy = entry['signal'] in ('BUY', 'STRONG_BUY')

        if is_buy:
            if current_price >= tp1:
                entry['outcome'] = 'WIN'
            elif current_price <= sl:
                entry['outcome'] = 'LOSS'
            elif hours_ago > 6:
                entry['outcome'] = 'EXPIRED'
        else:
            if current_price <= tp1:
                entry['outcome'] = 'WIN'
            elif current_price >= sl:
                entry['outcome'] = 'LOSS'
            elif hours_ago > 6:
                entry['outcome'] = 'EXPIRED'

        if entry['outcome']:
            entry['checked'] = True
            entry['exit_price'] = current_price
            changed = True

    if changed:
        save_signal_history()


def get_live_accuracy():
    """Calculate real-time accuracy from signal history."""
    checked = [s for s in signal_history if s.get('checked')]
    if not checked:
        return {'total': 0, 'wins': 0, 'losses': 0, 'expired': 0, 'win_rate': 0}

    wins = sum(1 for s in checked if s['outcome'] == 'WIN')
    losses = sum(1 for s in checked if s['outcome'] == 'LOSS')
    expired = sum(1 for s in checked if s['outcome'] == 'EXPIRED')
    decided = wins + losses
    return {
        'total': len(checked),
        'wins': wins,
        'losses': losses,
        'expired': expired,
        'win_rate': round(wins / max(decided, 1) * 100, 1),
        'decided': decided,
    }


def background_update():
    global cache
    while True:
        try:
            preds = predict_all_smart(COINS)

            # ═══ DATA VALIDATION LAYER ═══
            validator = get_validator()
            anomaly_detector = get_anomaly_detector()
            paused_count = 0
            for coin in list(preds.keys()):
                if validator.is_symbol_paused(coin):
                    preds[coin]['data_quality'] = 'PAUSED'
                    preds[coin]['data_warning'] = 'Signal paused due to data quality issues'
                    paused_count += 1
                else:
                    preds[coin]['data_quality'] = 'OK'
            if paused_count > 0:
                print(f'  ⚠️ {paused_count} symbols paused for data quality')

            cache['predictions'] = preds
            cache['news'] = fetch_news_sentiment()
            cache['fear_greed'] = fetch_fear_greed()

            # Fetch news intelligence & heatmap (non-blocking, catch errors)
            try:
                print(f'[{datetime.now().strftime("%H:%M:%S")}] Fetching news intelligence...')
                cache['news_intelligence'] = _sanitize(fetch_all_news())
                nc = len(cache['news_intelligence'].get('articles', []))
                print(f'  ✅ News intelligence: {nc} articles from multiple sources')
            except Exception as e:
                print(f'  ⚠️ News intelligence error: {e}')

            try:
                print(f'[{datetime.now().strftime("%H:%M:%S")}] Generating market heatmap...')
                cache['heatmap'] = _sanitize(generate_full_heatmap())
                sc = len(cache['heatmap'].get('sectors', []))
                print(f'  ✅ Heatmap ready: {sc} sectors, correlation matrix, volume anomalies')
            except Exception as e:
                print(f'  ⚠️ Heatmap generation error: {e}')

            # Load backtest results if available
            bt_path = os.path.join(os.path.dirname(__file__), 'trained', 'backtest_results.json')
            if os.path.exists(bt_path):
                with open(bt_path) as f:
                    cache['backtest'] = json.load(f)

            # Sanitize numpy types in-memory so Flask can serialize
            cache['predictions'] = _sanitize(preds)
            active = sum(1 for p in cache['predictions'].values() if p.get('signal', 'HOLD') != 'HOLD')
            print(f'[{datetime.now().strftime("%H:%M:%S")}] Updated {len(cache["predictions"])} predictions ({active} active signals)')

            # ═══ BTC GATE CHECK ═══
            try:
                btc_pred = cache['predictions'].get('BTCUSDT')
                btc_gate_result = check_btc_gate(btc_prediction=btc_pred)
                cache['btc_gate'] = _sanitize(btc_gate_result)
                gate_status = btc_gate_result.get('gate_status', 'green')
                gate_emoji = '✅' if gate_status == 'green' else '⚠️' if gate_status == 'caution' else '🚫'
                print(f'  {gate_emoji} BTC Gate: {gate_status.upper()}')
                for w in btc_gate_result.get('warnings', []):
                    print(f'    {w}')
            except Exception as e:
                print(f'  [BTC Gate] Error: {e}')
                cache['btc_gate'] = {'gate_status': 'green', 'warnings': []}

            # ═══ 10-LAYER SCORING (V1) ═══
            try:
                fg = cache.get('fear_greed')
                ns = cache.get('news')
                layer_scores_all = {}
                for coin, pred in cache['predictions'].items():
                    try:
                        scores = compute_all_layer_scores(pred, fear_greed=fg, news=ns)
                        layer_scores_all[coin] = _sanitize(scores)
                    except Exception as e:
                        print(f'  [Layer Scoring] {coin} error: {e}')
                cache['layer_scores'] = layer_scores_all
                scored_count = sum(1 for s in layer_scores_all.values() if s.get('publish'))
                print(f'  Layer v1 scores: {len(layer_scores_all)} coins ({scored_count} publishable)')
            except Exception as e:
                print(f'  [Layer Scoring v1] Error: {e}')

            # ═══ 20-LAYER SCORING (V5.0) ═══
            if HAS_V2_SCORING:
                try:
                    fg = cache.get('fear_greed')
                    ns = cache.get('news')
                    v2_scores_all = {}
                    for coin, pred in cache['predictions'].items():
                        try:
                            v2_scores = compute_all_layer_scores_v2(
                                pred, fear_greed=fg, news=ns,
                                live_data=pred, symbol=coin
                            )
                            v2_scores_all[coin] = _sanitize(v2_scores)
                        except Exception as e:
                            print(f'  [Layer Scoring v2] {coin} error: {e}')
                    cache['layer_scores_v2'] = v2_scores_all
                    v2_pub = sum(1 for s in v2_scores_all.values()
                                 if s.get('signal', {}).get('publish'))
                    print(f'  Layer v5.0 scores: {len(v2_scores_all)} coins ({v2_pub} publishable)')
                except Exception as e:
                    print(f'  [Layer Scoring v5.0] Error: {e}')

            # ═══ V5.0 SIGNAL VALIDATION GATEWAY ═══
            if HAS_VALIDATOR:
                try:
                    validator = get_signal_validator()
                    fg = cache.get('fear_greed')
                    btc_g = cache.get('btc_gate', {})
                    validation_results = {}
                    blocked_count = 0
                    for coin, pred in cache['predictions'].items():
                        try:
                            v2_sc = cache.get('layer_scores_v2', {}).get(coin)
                            result = validator.validate(
                                pred, layer_scores=v2_sc,
                                btc_gate=btc_g, fear_greed=fg,
                            )
                            validation_results[coin] = _sanitize(result)
                            if not result['valid']:
                                blocked_count += 1
                            elif result['publishable']:
                                register_active_signal(coin, pred)
                        except Exception as e:
                            validation_results[coin] = {'valid': True, 'error': str(e)[:50]}
                    cache['signal_validation'] = validation_results
                    valid_count = sum(1 for v in validation_results.values() if v.get('publishable'))
                    print(f'  Signal Validator: {valid_count} publishable, {blocked_count} blocked')
                except Exception as e:
                    print(f'  [Signal Validator] Error: {e}')

            # ═══ V5.0 PREDICTED PATHS + CHART OVERLAYS ═══
            if HAS_PATH_ENGINE:
                try:
                    path_pred = get_path_predictor()
                    overlay_gen = get_overlay_generator()
                    paths = {}
                    overlays = {}
                    for coin, pred in cache['predictions'].items():
                        if pred.get('signal', 'HOLD') != 'HOLD':
                            try:
                                paths[coin] = _sanitize(path_pred.predict_path(pred))
                                overlays[coin] = _sanitize(overlay_gen.generate(pred))
                            except Exception:
                                pass
                    cache['predicted_paths'] = paths
                    cache['chart_overlays'] = overlays
                    print(f'  Predicted paths: {len(paths)} | Chart overlays: {len(overlays)}')
                except Exception as e:
                    print(f'  [Price Path] Error: {e}')

            # Save to disk so next startup is instant!
            save_predictions_cache()

            # Signal ready (only matters if disk cache wasn't loaded)
            if not predictions_ready.is_set():
                predictions_ready.set()
                print('Predictions ready — server now serving live signals!')

            # Track + verify signals (legacy system)
            track_signals(preds)
            check_signal_outcomes(preds)
            live_acc = get_live_accuracy()
            if live_acc['total'] > 0:
                print(f'  Live: {live_acc["wins"]}W/{live_acc["losses"]}L ({live_acc["win_rate"]}% win rate)')

            # ═══ ADAPTIVE LEARNING SYSTEM ═══
            try:
                learning = get_learning_system()
                fg_val = cache.get('fear_greed', {}).get('value', 0) if cache.get('fear_greed') else 0

                # Record new signals with full feature snapshots
                learning.on_new_predictions(cache['predictions'], fear_greed_value=fg_val)

                # Check trade outcomes against current prices
                current_prices = {coin: p.get('price', 0) for coin, p in cache['predictions'].items()}
                outcomes_updated = learning.on_price_update(current_prices)

                # Save learning stats snapshot
                learning.save_stats_snapshot()

                # Check for model drift
                drift = learning.drift_detector.check_drift()
                if drift:
                    for d in drift:
                        print(f'  ⚠️ Drift: {d["type"]} ({d["severity"]}): {d["details"]}')

                # Check if retraining is needed
                retrain = learning.retrain_manager.check_retrain_needed()
                if retrain['retrain_needed']:
                    print(f'  🔄 Retrain recommended: {", ".join(retrain["reasons"])}')

            except Exception as e:
                print(f'  [Learning] Error: {e}')

            # ═══ ALERT ENGINE ═══
            try:
                alert_engine = get_alert_engine()
                # Store previous predictions for comparison
                if not hasattr(background_update, '_prev_preds'):
                    background_update._prev_preds = {}
                alert_engine.process_predictions(cache['predictions'], background_update._prev_preds)
                background_update._prev_preds = {k: {'direction': v.get('direction', 'HOLD')} for k, v in cache['predictions'].items()}

                # Alert on drift events
                if drift:
                    for d in drift:
                        alert_engine.alert_model_drift(d.get('type', 'unknown'), d.get('severity', 'medium'), d.get('details', ''))
            except Exception as e:
                print(f'  [Alerts] Error: {e}')

        except Exception as e:
            print(f'Update error: {e}')
            import traceback
            traceback.print_exc()
        print(f'Next refresh in 5 min...')
        time.sleep(300)


@app.route('/api/predictions')
def get_predictions():
    # If disk cache loaded on startup — serve instantly, no waiting!
    # If no disk cache — wait up to 120s for first fresh fetch
    if not predictions_ready.is_set():
        print('No disk cache found. Waiting for first prediction pass (~90s)...')
        predictions_ready.wait(timeout=120)

    preds = cache['predictions']
    active = sum(1 for p in preds.values() if p.get('signal', 'HOLD') != 'HOLD')
    print(f'  [API] Serving {len(preds)} predictions ({active} active)')

    return jsonify({
        'success': True,
        'data': preds,
        'count': len(preds),
        'live_accuracy': get_live_accuracy(),
        'from_cache': not predictions_ready.is_set(),
    })


@app.route('/api/debug')
def debug_cache():
    """Debug endpoint to check what signals are in memory."""
    signals = {}
    for k, v in cache['predictions'].items():
        signals[k] = {'signal': v.get('signal', '?'), 'confidence': v.get('confidence', 0), 'version': v.get('version', '?')}
    active = sum(1 for s in signals.values() if s['signal'] != 'HOLD')
    return jsonify({'active': active, 'total': len(signals), 'signals': signals})


@app.route('/api/prediction/<symbol>')
def get_prediction(symbol):
    symbol = symbol.upper()
    if not symbol.endswith('USDT'):
        symbol += 'USDT'
    if symbol in cache['predictions']:
        return jsonify({'success': True, 'data': cache['predictions'][symbol]})
    try:
        p = get_predictor(symbol)
        return jsonify({'success': True, 'data': p.predict()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backtest')
def get_backtest():
    return jsonify({'success': True, 'data': cache['backtest']})


@app.route('/api/backtest/<symbol>')
def get_backtest_symbol(symbol):
    symbol = symbol.upper()
    if not symbol.endswith('USDT'):
        symbol += 'USDT'
    data = cache['backtest'].get(symbol)
    if data:
        return jsonify({'success': True, 'data': data})
    return jsonify({'success': False, 'error': 'No backtest data'}), 404


@app.route('/api/sentiment')
def get_sentiment():
    return jsonify({
        'success': True,
        'news': cache['news'],
        'fear_greed': cache['fear_greed'],
    })


@app.route('/api/news-intelligence')
def get_news_intelligence():
    """Real-time multi-source news with per-coin sentiment and impact scores."""
    ni = cache.get('news_intelligence', {})
    if not ni:
        # Try fetching on-demand
        try:
            ni = _sanitize(fetch_all_news())
            cache['news_intelligence'] = ni
        except Exception:
            return jsonify({'success': False, 'error': 'News unavailable'}), 503
    return jsonify({'success': True, **ni})


@app.route('/api/heatmap')
def get_heatmap():
    """Market heatmap with sectors, correlation, strength matrix, volume anomalies."""
    hm = cache.get('heatmap', {})
    if not hm:
        try:
            hm = _sanitize(generate_full_heatmap())
            cache['heatmap'] = hm
        except Exception:
            return jsonify({'success': False, 'error': 'Heatmap unavailable'}), 503
    return jsonify({'success': True, **hm})


@app.route('/api/coin-news/<symbol>')
def get_coin_news(symbol):
    """Get news impact for a specific coin (used by signal cards)."""
    ni = cache.get('news_intelligence', {})
    if not ni:
        return jsonify({'success': False, 'error': 'News not loaded yet'}), 503
    impact = get_coin_news_impact(symbol.upper(), ni)
    return jsonify({'success': True, **impact})


@app.route('/api/accuracy')
def get_accuracy():
    path = os.path.join(os.path.dirname(__file__), 'trained', 'all_results.json')
    if os.path.exists(path):
        with open(path) as f:
            return jsonify({'success': True, 'data': json.load(f)})
    return jsonify({'success': False, 'error': 'No training results. Run: python train.py'})


@app.route('/api/live-accuracy')
def live_accuracy():
    """Real-time signal tracking accuracy."""
    acc = get_live_accuracy()
    recent = [s for s in signal_history if s.get('checked')][-20:]
    return jsonify({
        'success': True,
        'accuracy': acc,
        'recent_signals': recent,
    })


@app.route('/api/health')
def health():
    return jsonify({
        'status': 'ok',
        'version': '2.0',
        'predictions_cached': len(cache['predictions']),
        'news_cached': len(cache['news']),
        'has_backtest': bool(cache['backtest']),
        'live_accuracy': get_live_accuracy(),
    })


@app.route('/api/learning')
def get_learning_analytics():
    """Adaptive AI Learning System analytics."""
    try:
        learning = get_learning_system()
        analytics = learning.get_full_analytics()
        return jsonify({'success': True, 'data': _sanitize(analytics)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/learning/stats')
def get_learning_stats():
    """Quick learning stats (from cached snapshot)."""
    stats_path = os.path.join(os.path.dirname(__file__), 'learning_stats.json')
    if os.path.exists(stats_path):
        try:
            with open(stats_path) as f:
                return jsonify({'success': True, 'data': json.load(f)})
        except Exception:
            pass
    # Fall back to live calculation
    return get_learning_analytics()


@app.route('/api/learning/drift')
def get_drift_status():
    """Model drift detection status."""
    try:
        learning = get_learning_system()
        drift = learning.drift_detector.check_drift()
        retrain = learning.retrain_manager.check_retrain_needed()
        return jsonify({
            'success': True,
            'drift_events': drift,
            'retrain_status': retrain,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/learning/features')
def get_feature_importance():
    """Top predictive features."""
    try:
        learning = get_learning_system()
        features = learning.feature_tracker.get_top_features()
        return jsonify({'success': True, 'data': features})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# ALERTS API
# ═══════════════════════════════════════════════════════════

@app.route('/api/alerts/config', methods=['GET'])
def get_alerts_config():
    """Get current alert configuration (tokens masked)."""
    try:
        engine = get_alert_engine()
        return jsonify({'success': True, 'config': engine.get_config()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts/config', methods=['POST'])
def update_alerts_config():
    """Update alert configuration."""
    try:
        engine = get_alert_engine()
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        engine.update_config(data)
        return jsonify({'success': True, 'message': 'Config updated'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts/test/<channel>', methods=['POST'])
def test_alert(channel):
    """Send a test alert to the specified channel."""
    try:
        engine = get_alert_engine()
        if channel == 'telegram':
            result = engine.test_telegram()
        elif channel == 'discord':
            result = engine.test_discord()
        else:
            return jsonify({'success': False, 'error': f'Unknown channel: {channel}'}), 400
        return jsonify({'success': result['success'], 'message': result['message']})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts/recent')
def get_recent_alerts():
    """Get recent in-app alerts."""
    try:
        engine = get_alert_engine()
        limit = int(request.args.get('limit', 50))
        alerts = engine.get_recent_alerts(limit)
        return jsonify({'success': True, 'alerts': alerts, 'count': len(alerts)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts/mark-read', methods=['POST'])
def mark_alerts_read():
    """Mark alerts as read."""
    try:
        engine = get_alert_engine()
        data = request.json or {}
        alert_ids = data.get('ids', [])
        with engine._lock:
            for alert in engine.alerts_log:
                if not alert_ids or alert.get('id') in alert_ids:
                    alert['read'] = True
            engine._save_alerts_log()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# PORTFOLIO & RISK API
# ═══════════════════════════════════════════════════════════

@app.route('/api/portfolio/optimize')
def portfolio_optimize():
    """Run portfolio optimization across active signals."""
    try:
        optimizer = get_portfolio_optimizer()
        preds = cache.get('predictions', {})

        # Collect active signals
        active_signals = []
        for coin, pred in preds.items():
            if pred.get('signal', 'HOLD') != 'HOLD':
                active_signals.append({
                    'coin': coin,
                    'signal': pred.get('signal'),
                    'confidence': pred.get('confidence', 0),
                    'quality_score': pred.get('quality_score', 0),
                    'meta_success_prob': pred.get('meta_success_prob', 0),
                    'riskReward': pred.get('riskReward', 2),
                })

        # Kelly portfolio allocation
        kelly_result = optimizer.kelly_portfolio(active_signals)

        return jsonify({
            'success': True,
            'active_signals': len(active_signals),
            'kelly_portfolio': kelly_result,
            'risk_limits': {
                'max_single_asset': float(optimizer.MAX_SINGLE_ASSET_PCT),
                'max_total_exposure': float(optimizer.MAX_TOTAL_EXPOSURE),
                'max_correlated_group': float(optimizer.MAX_CORRELATED_GROUP_PCT),
            },
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/volatility/<symbol>')
def volatility_forecast(symbol):
    """Get GARCH/HAR-RV volatility forecast for a symbol."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        from data import fetch_binance
        df = fetch_binance(symbol, '1h', fresh_only=True)
        if df is None or len(df) < 50:
            return jsonify({'success': False, 'error': 'Insufficient data'}), 400

        returns = df['close'].pct_change().dropna().values
        forecaster = get_vol_forecaster()
        result = forecaster.ensemble_forecast(returns)

        return jsonify({'success': True, 'symbol': symbol, 'forecast': _sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/risk-metrics')
def risk_metrics_api():
    """Get professional risk metrics (Sortino, VaR, CVaR, drawdown)."""
    try:
        import sqlite3
        db_path = os.path.join(os.path.dirname(__file__), 'trade_outcomes.db')

        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT profit_r FROM trade_outcomes WHERE outcome != 'pending' AND profit_r IS NOT NULL ORDER BY timestamp")
        rows = c.fetchall()
        conn.close()

        if len(rows) < 10:
            return jsonify({'success': True, 'data': {'note': 'Need 10+ completed trades'}})

        returns = np.array([r[0] for r in rows])
        metrics = get_risk_metrics()

        result = {
            'sortino_ratio': round(metrics.sortino_ratio(returns), 3),
            'calmar_ratio': round(metrics.calmar_ratio(returns), 3),
            'var_95': round(metrics.value_at_risk(returns, 0.95), 4),
            'cvar_95': round(metrics.conditional_var(returns, 0.95), 4),
            'drawdown': metrics.max_drawdown_duration(returns),
            'total_trades': len(returns),
            'total_r': round(float(np.sum(returns)), 2),
        }

        return jsonify({'success': True, 'data': _sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/validation/summary')
def validation_summary():
    """Get data validation pipeline summary."""
    try:
        validator = get_validator()
        return jsonify({'success': True, 'data': validator.get_validation_summary()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/anomalies/<symbol>')
def get_anomalies(symbol):
    """Detect market anomalies for a symbol."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        from data import fetch_binance
        from data_live import fetch_all_live_data
        df = fetch_binance(symbol, '1h', fresh_only=True)
        live = fetch_all_live_data(symbol)

        detector = get_anomaly_detector()
        anomalies = detector.detect_anomalies(df, live)

        return jsonify({'success': True, 'symbol': symbol, 'anomalies': anomalies})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backtest/montecarlo')
def backtest_montecarlo():
    """Run Monte Carlo simulation on trade history."""
    try:
        import sqlite3
        db_path = os.path.join(os.path.dirname(__file__), 'trade_outcomes.db')

        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT profit_r FROM trade_outcomes WHERE outcome != 'pending' AND profit_r IS NOT NULL")
        rows = c.fetchall()
        conn.close()

        if len(rows) < 10:
            return jsonify({'success': True, 'data': {'note': 'Need 10+ completed trades'}})

        returns = [r[0] for r in rows]
        n_sims = int(request.args.get('n', 2000))
        mc = get_monte_carlo()
        result = mc.simulate(returns, n_simulations=n_sims)

        return jsonify({'success': True, 'data': _sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/backtest/stress')
def backtest_stress():
    """Run stress tests on trade history."""
    try:
        import sqlite3
        db_path = os.path.join(os.path.dirname(__file__), 'trade_outcomes.db')

        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT profit_r FROM trade_outcomes WHERE outcome != 'pending' AND profit_r IS NOT NULL")
        rows = c.fetchall()
        conn.close()

        if len(rows) < 10:
            return jsonify({'success': True, 'data': {'note': 'Need 10+ completed trades'}})

        returns = [r[0] for r in rows]
        stress = get_stress_tester()
        result = stress.run_all_stress_tests(returns)

        return jsonify({'success': True, 'data': _sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 20-LAYER V5.0 SIGNAL ENGINE API
# ═══════════════════════════════════════════════════════════

@app.route('/api/layer-scores-v2/<symbol>')
def layer_scores_v2_api(symbol):
    """Get V5.0 20-layer analysis breakdown for a specific coin."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        # Check cached V2 scores
        cached_v2 = cache.get('layer_scores_v2', {}).get(symbol)
        if cached_v2:
            return jsonify({'success': True, 'symbol': symbol, **cached_v2})

        # Compute on demand if V2 engine is available
        if not HAS_V2_SCORING:
            return jsonify({'success': False, 'error': 'V5.0 scoring engine not available'}), 503

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No prediction data for {symbol}'}), 404

        fg = cache.get('fear_greed')
        ns = cache.get('news')
        scores = compute_all_layer_scores_v2(pred, fear_greed=fg, news=ns,
                                              live_data=pred, symbol=symbol)
        return jsonify({'success': True, 'symbol': symbol, **_sanitize(scores)})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/layer-scores-v2')
def all_layer_scores_v2_api():
    """Get V5.0 20-layer analysis for ALL coins."""
    try:
        scores = cache.get('layer_scores_v2', {})
        if not scores:
            return jsonify({'success': True, 'data': {}, 'note': 'V5.0 scores computing...'})
        return jsonify({'success': True, 'data': scores, 'count': len(scores), 'version': '5.0'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/signal-engine-v2/<symbol>')
def signal_engine_v2_api(symbol):
    """
    V5.0 Full Signal Engine output for a specific coin.
    Returns the complete institutional-grade signal with all 20 layers,
    BTC gate check, entry/exit parameters, and management rules.
    """
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No data for {symbol}'}), 404

        if not HAS_V2_SCORING:
            return jsonify({'success': False, 'error': 'V5.0 engine not available'}), 503

        fg = cache.get('fear_greed')
        ns = cache.get('news')

        # Run V5.0 20-layer scoring
        v2_scores = compute_all_layer_scores_v2(
            pred, fear_greed=fg, news=ns,
            live_data=pred, symbol=symbol
        )

        # BTC gate
        btc_gate = cache.get('btc_gate', {})
        gate_status = btc_gate.get('gate_status', 'green')

        # V5.0 signal
        sig = v2_scores.get('signal', {})
        signal_direction = sig.get('direction', 'NO_SIGNAL')
        total_score = v2_scores.get('score', {}).get('total', 0)
        publish = sig.get('publish', False)
        confidence = sig.get('confidence_pct', 0)

        # Apply BTC gate filter
        if signal_direction in ('STRONG_LONG', 'LONG', 'WATCHLIST_LONG') and should_block_long(btc_gate):
            signal_direction = 'NO_SIGNAL'
            publish = False
        elif signal_direction in ('STRONG_SHORT', 'SHORT', 'WATCHLIST_SHORT') and should_block_short(btc_gate):
            signal_direction = 'NO_SIGNAL'
            publish = False

        # Leverage
        lev_factor = get_leverage_factor(btc_gate)
        max_lev = pred.get('risk', {}).get('max_safe_leverage', 10)
        adjusted_lev = max(2, int(max_lev * lev_factor))

        # Entry / targets
        entry = pred.get('entry', pred.get('price', 0))
        sl = pred.get('stopLoss', 0)
        rr = pred.get('riskReward', 0)

        formatted_signal = {
            'version': '5.0',
            'symbol': symbol,
            'direction': signal_direction,
            'signal_strength': sig.get('strength', 'INSUFFICIENT'),
            'confidence_pct': confidence,
            'total_score': total_score,
            'max_score': v2_scores.get('score', {}).get('max_possible', 24),
            'publish': publish and rr >= 2.0,

            # Score breakdown
            'score_details': v2_scores.get('score', {}),

            # All 20 layers
            'layers': v2_scores.get('layers', []),

            # Top 5 reasons
            'top_5_reasons': v2_scores.get('top_5_reasons', []),

            # Trade params
            'entry': entry,
            'entry_zone': _sanitize(pred.get('entry_zone', {})),
            'stop_loss': sl,
            'tp1': pred.get('tp1', 0),
            'tp2': pred.get('tp2', 0),
            'tp3': pred.get('tp3', 0),
            'risk_reward': rr,
            'leverage': adjusted_lev,

            # Management rules
            'management_rules': [
                'Move SL to breakeven after TP1',
                'Move SL to TP1 after TP2',
                'Trail remaining position',
            ],

            # BTC gate
            'btc_gate': _sanitize(btc_gate),

            # Warnings
            'warnings': v2_scores.get('warnings', []) + btc_gate.get('warnings', []),

            # Metadata
            'generated_at': datetime.now().isoformat(),
        }

        # ═══ V5.0: Add Signal Validation ═══
        if HAS_VALIDATOR:
            try:
                validator = get_signal_validator()
                fg = cache.get('fear_greed')
                validation = validator.validate(
                    pred, layer_scores=v2_scores,
                    btc_gate=btc_gate, fear_greed=fg,
                )
                formatted_signal['validation'] = _sanitize(validation)
                if not validation['valid']:
                    formatted_signal['direction'] = 'NO_SIGNAL'
                    formatted_signal['publish'] = False
                    formatted_signal['blocked_reasons'] = validation['failed_hard']
            except Exception as ve:
                formatted_signal['validation'] = {'error': str(ve)[:80]}

        # ═══ V5.0: Add Predicted Path ═══
        if HAS_PATH_ENGINE:
            try:
                path_pred = get_path_predictor()
                formatted_signal['predicted_path'] = _sanitize(
                    path_pred.predict_path(pred)
                )
                overlay_gen = get_overlay_generator()
                formatted_signal['chart_overlays'] = _sanitize(
                    overlay_gen.generate(pred)
                )
            except Exception as pe:
                formatted_signal['predicted_path'] = {'error': str(pe)[:80]}

        return jsonify({'success': True, **_sanitize(formatted_signal)})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# V5.0 SIGNAL VALIDATION API
# ═══════════════════════════════════════════════════════════

@app.route('/api/signal-validation/<symbol>')
def signal_validation_api(symbol):
    """Get V5.0 signal validation results for a specific coin."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        cached = cache.get('signal_validation', {}).get(symbol)
        if cached:
            return jsonify({'success': True, 'symbol': symbol, **cached})

        if not HAS_VALIDATOR:
            return jsonify({'success': False, 'error': 'Validator not available'}), 503

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No data for {symbol}'}), 404

        validator = get_signal_validator()
        fg = cache.get('fear_greed')
        btc_g = cache.get('btc_gate', {})
        v2_sc = cache.get('layer_scores_v2', {}).get(symbol)
        result = validator.validate(pred, layer_scores=v2_sc, btc_gate=btc_g, fear_greed=fg)
        return jsonify({'success': True, 'symbol': symbol, **_sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/signal-validation')
def all_signal_validation_api():
    """Get V5.0 signal validation for ALL coins."""
    validations = cache.get('signal_validation', {})
    return jsonify({
        'success': True,
        'data': validations,
        'summary': {
            'total': len(validations),
            'publishable': sum(1 for v in validations.values() if v.get('publishable')),
            'blocked': sum(1 for v in validations.values() if not v.get('valid')),
        },
    })


@app.route('/api/predicted-path/<symbol>')
def predicted_path_api(symbol):
    """Get predicted price path for chart visualization."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        cached = cache.get('predicted_paths', {}).get(symbol)
        if cached:
            return jsonify({'success': True, 'symbol': symbol, **cached})

        if not HAS_PATH_ENGINE:
            return jsonify({'success': False, 'error': 'Path engine not available'}), 503

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No data for {symbol}'}), 404

        path_pred = get_path_predictor()
        result = path_pred.predict_path(pred)
        return jsonify({'success': True, 'symbol': symbol, **_sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/chart-overlays/<symbol>')
def chart_overlays_api(symbol):
    """Get chart overlay data (OBs, FVGs, liquidity, Fib, P/D zones)."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        cached = cache.get('chart_overlays', {}).get(symbol)
        if cached:
            return jsonify({'success': True, 'symbol': symbol, **cached})

        if not HAS_PATH_ENGINE:
            return jsonify({'success': False, 'error': 'Overlay engine not available'}), 503

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No data for {symbol}'}), 404

        overlay_gen = get_overlay_generator()
        result = overlay_gen.generate(pred)
        return jsonify({'success': True, 'symbol': symbol, **_sanitize(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 10-LAYER SIGNAL ENGINE API (V1 — Legacy)
# ═══════════════════════════════════════════════════════════

@app.route('/api/btc-gate')
def btc_gate_api():
    """Get BTC Health Gate status."""
    try:
        btc_gate = cache.get('btc_gate')
        if not btc_gate:
            btc_pred = cache.get('predictions', {}).get('BTCUSDT')
            btc_gate = _sanitize(check_btc_gate(btc_prediction=btc_pred))
            cache['btc_gate'] = btc_gate
        return jsonify({'success': True, **btc_gate})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/layer-scores/<symbol>')
def layer_scores_api(symbol):
    """Get 10-layer analysis breakdown for a specific coin."""
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        # Check cached scores
        cached_scores = cache.get('layer_scores', {}).get(symbol)
        if cached_scores:
            return jsonify({'success': True, 'symbol': symbol, **cached_scores})

        # Compute on demand
        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No prediction data for {symbol}'}), 404

        fg = cache.get('fear_greed')
        ns = cache.get('news')
        scores = compute_all_layer_scores(pred, fear_greed=fg, news=ns)
        return jsonify({'success': True, 'symbol': symbol, **_sanitize(scores)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/layer-scores')
def all_layer_scores_api():
    """Get 10-layer analysis breakdown for ALL coins."""
    try:
        scores = cache.get('layer_scores', {})
        if not scores:
            return jsonify({'success': True, 'data': {}, 'note': 'Scores computing...'})
        return jsonify({'success': True, 'data': scores, 'count': len(scores)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/signal-engine/<symbol>')
def signal_engine_api(symbol):
    """
    Full Signal Engine output for a specific coin.
    Returns the complete formatted signal with all 10 layers,
    BTC gate check, entry/exit parameters, and management rules.
    """
    try:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'

        pred = cache.get('predictions', {}).get(symbol)
        if not pred:
            return jsonify({'success': False, 'error': f'No data for {symbol}'}), 404

        fg = cache.get('fear_greed')
        ns = cache.get('news')

        # Run layer scoring
        scores = compute_all_layer_scores(pred, fear_greed=fg, news=ns)

        # BTC gate
        btc_gate = cache.get('btc_gate', {})
        gate_status = btc_gate.get('gate_status', 'green')

        # Determine if signal should be published
        signal_direction = scores.get('signal_direction', 'NO_SIGNAL')
        total_score = scores.get('total_score', 0)
        publish = scores.get('publish', False)

        # Apply BTC gate filter
        if signal_direction in ('STRONG_LONG', 'LONG', 'WATCHLIST_LONG') and should_block_long(btc_gate):
            signal_direction = 'NO_SIGNAL'
            publish = False
            scores['gate_blocked'] = True
            scores['gate_reason'] = 'BTC gate BLOCKED all LONG signals'
        elif signal_direction in ('STRONG_SHORT', 'SHORT', 'WATCHLIST_SHORT') and should_block_short(btc_gate):
            signal_direction = 'NO_SIGNAL'
            publish = False
            scores['gate_blocked'] = True
            scores['gate_reason'] = 'BTC gate BLOCKED all SHORT signals'

        # Leverage adjustment from BTC gate
        lev_factor = get_leverage_factor(btc_gate)
        max_lev = pred.get('risk', {}).get('max_safe_leverage', 10)
        adjusted_lev = max(2, int(max_lev * lev_factor))

        # Build formatted signal
        entry = pred.get('entry', pred.get('price', 0))
        entry_zone = pred.get('entry_zone', {'low': entry * 0.998, 'high': entry * 1.002})
        sl = pred.get('stopLoss', 0)
        tp1 = pred.get('tp1', 0)
        tp2 = pred.get('tp2', 0)
        tp3 = pred.get('tp3', 0)
        rr = pred.get('riskReward', 0)

        # Check R:R minimum (Rule 3)
        rr_valid = rr >= 2.0

        # Invalidation conditions
        invalidation = []
        if sl:
            invalidation.append(f'Trade INVALID if price closes beyond ${sl:.4f} on 4H')
        if btc_gate:
            btc_price = btc_gate.get('btc_analysis', {}).get('price', 0)
            if btc_price:
                invalidation.append(f'Trade INVALID if BTC drops below ${btc_price * 0.95:.0f}')
        invalidation.append(f'Signal expires in {pred.get("signal_expiry", {}).get("hours", 12)} hours')

        # Key reasons (top 3)
        key_reasons = pred.get('key_reasons', [])[:3]
        while len(key_reasons) < 3:
            key_reasons.append('—')

        formatted_signal = {
            'symbol': symbol,
            'direction': signal_direction,
            'signal_strength': 'STRONG' if 'STRONG' in signal_direction else 'MODERATE' if total_score >= 5 or total_score <= -5 else 'WEAK',
            'confidence_pct': scores.get('confidence_pct', 0),
            'total_score': total_score,
            'publish': publish and rr_valid,
            'timeframe': pred.get('timeframe', '1h'),

            # Entry
            'entry_zone': _sanitize(entry_zone),
            'entry_type': 'Scaled',

            # Targets
            'tp1': tp1, 'tp2': tp2, 'tp3': tp3,
            'stop_loss': sl,
            'risk_reward': rr,
            'rr_valid': rr_valid,

            # Risk management
            'leverage': adjusted_lev,
            'max_leverage': 20,
            'risk_per_trade_pct': 1.5,
            'position_sizing': pred.get('position_sizing'),

            # Management rules
            'management_rules': [
                'Move SL to breakeven after TP1',
                'Move SL to TP1 after TP2',
                f'Trail remaining with {pred.get("signal_type", "trend-following")} method',
            ],

            # Layer scores
            'layer_scores': scores,

            # BTC gate
            'btc_gate': _sanitize(btc_gate),

            # Key reasons
            'key_reasons': key_reasons,

            # Warnings
            'warnings': pred.get('risk_warnings', []) + btc_gate.get('warnings', []),

            # Invalidation
            'invalidation': invalidation,

            # Metadata
            'generated_at': datetime.now().isoformat(),
            'valid_until': pred.get('signal_expiry', {}).get('expires_at', ''),
        }

        return jsonify({'success': True, **_sanitize(formatted_signal)})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# CONCURRENT SIGNAL MANAGEMENT
# ═══════════════════════════════════════════════════════════

@app.route('/api/active-signals')
def active_signals_api():
    """Get currently active signals with enforcement of max concurrent limits."""
    try:
        preds = cache.get('predictions', {})
        layer_scores = cache.get('layer_scores', {})
        btc_gate = cache.get('btc_gate', {})

        active = []
        for coin, pred in preds.items():
            sig = pred.get('signal', 'HOLD')
            if sig == 'HOLD' or pred.get('confidence', 0) <= 0:
                continue

            # Check layer score publishability
            ls = layer_scores.get(coin, {})
            layer_publish = ls.get('publish', True)  # Default True if not scored yet

            active.append({
                'symbol': coin,
                'signal': sig,
                'confidence': pred.get('confidence', 0),
                'quality_score': pred.get('quality_score', 0),
                'signal_rank': pred.get('signal_rank', 0),
                'layer_score': ls.get('total_score', 0),
                'layer_publish': layer_publish,
                'entry': pred.get('entry', pred.get('price', 0)),
                'tp1': pred.get('tp1', 0),
                'stopLoss': pred.get('stopLoss', 0),
            })

        # Sort by signal_rank descending
        active.sort(key=lambda x: x['signal_rank'], reverse=True)

        # Enforce max 5 concurrent signals
        MAX_CONCURRENT = 5
        MAX_SAME_DIRECTION = 3

        published = []
        long_count = 0
        short_count = 0

        for s in active:
            if len(published) >= MAX_CONCURRENT:
                break
            is_long = s['signal'] in ('BUY', 'STRONG_BUY')
            is_short = s['signal'] in ('SELL', 'STRONG_SELL')

            if is_long and long_count >= MAX_SAME_DIRECTION:
                continue
            if is_short and short_count >= MAX_SAME_DIRECTION:
                continue

            published.append(s)
            if is_long:
                long_count += 1
            if is_short:
                short_count += 1

        return jsonify({
            'success': True,
            'active_signals': published,
            'total_active': len(published),
            'total_candidates': len(active),
            'long_count': long_count,
            'short_count': short_count,
            'max_concurrent': MAX_CONCURRENT,
            'max_same_direction': MAX_SAME_DIRECTION,
            'btc_gate': btc_gate.get('gate_status', 'green'),
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    print('\n' + '=' * 60)
    print('  NexusAI INSTITUTIONAL TRADING INTELLIGENCE SERVER v5.0')
    print('=' * 60)
    print('  CORE SYSTEMS:')
    print('  [+] 4-model ensemble (XGBoost + LightGBM + RF + GradientBoosting)')
    print('  [+] Meta-labeling signal filter (10-feature success predictor)')
    print('  [+] Triple barrier labeling (2:1 R:R forced)')
    print('  [+] 250+ engineered features (order flow, SMC, derivatives)')
    print('  [+] Expected Value engine (reject negative EV trades)')
    print('  SIGNAL ENGINE v5.0 (INSTITUTIONAL):')
    print('  [+] 20-Layer Deep Analysis Framework (4 CRITICAL layers)')
    print('  [+] SMC Engine (Order Blocks, FVG, Liquidity, OTE)')
    print('  [+] ICT Engine (Kill Zones, Judas Swing, PO3, MM Models)')
    print('  [+] BTC Health Gate (mandatory pre-signal check)')
    print('  [+] Max 5 concurrent signals enforcement')
    print('  [+] 10/24 layer score required for signal')
    print('  MARKET INTELLIGENCE:')
    print('  [+] Real-time Binance derivatives data')
    print('  [+] Market regime detection (5 regimes)')
    print('  [+] Data validation & anomaly detection')
    print('  RISK & PORTFOLIO:')
    print('  [+] GARCH(1,1) + HAR-RV volatility forecasting')
    print('  [+] Portfolio optimization (Kelly, risk parity)')
    print('  [+] Sortino ratio, VaR, CVaR risk metrics')
    print('  LEARNING & TESTING:')
    print('  [+] Adaptive self-learning system (SQLite)')
    print('  [+] Model drift detection (4 drift types)')
    print('  [+] Monte Carlo simulation + stress testing')
    print('  [+] Walk-forward validation')
    print('  ALERTS:')
    print('  [+] Telegram + Discord real-time alerts')
    print('=' * 60)

    load_signal_history()

    # Try loading from disk cache first — this makes restart INSTANT
    print('\nChecking disk cache...')
    from_disk = load_predictions_cache()
    if from_disk:
        print('  ✅ Serving cached predictions instantly!')
        print('  Background thread will refresh with fresh data...')
    else:
        print('  No cache found. First startup will take ~90s...')

    # Start background thread — refreshes predictions every 5 minutes
    updater = threading.Thread(target=background_update, daemon=True)
    updater.start()

    print('\nServer ready at http://localhost:5000\n')
    app.run(host='0.0.0.0', port=5000, debug=False)
