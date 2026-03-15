"""
BTC Health Gate — Mandatory check before any signal generation.
================================================================
RULES:
  - If BTC is dumping >3% in 4h: BLOCK all LONG signals
  - If BTC is at major resistance and rejecting: WARN on LONG signals
  - If BTC is breaking down from key support: Only SHORT signals
  - If BTC volatility is extreme (ATR spike): Reduce leverage by 50%
  - If BTC dumps >5% in 1h: EMERGENCY — close all LONG signals
  - If BTC pumps >5% in 1h: EMERGENCY — close all SHORT signals

Returns:
  gate_status: 'green' | 'caution' | 'blocked'
  btc_analysis: dict with full BTC health check data
"""

import numpy as np
import time
from datetime import datetime

# Cache to avoid repeated BTC analysis
_btc_gate_cache = {'data': None, 'ts': 0}
BTC_GATE_TTL = 120  # 2 minutes


def check_btc_gate(btc_prediction=None, btc_df=None):
    """
    Run BTC Health Check gate.
    
    Args:
        btc_prediction: The predict_v2 output for BTCUSDT (if available)
        btc_df: DataFrame of BTC OHLCV data (1h candles)
    
    Returns:
        dict with gate_status, btc_analysis, warnings, emergency
    """
    now = time.time()
    cached = _btc_gate_cache.get('data')
    if cached and (now - _btc_gate_cache['ts']) < BTC_GATE_TTL:
        return cached

    result = _analyze_btc(btc_prediction, btc_df)
    _btc_gate_cache['data'] = result
    _btc_gate_cache['ts'] = now
    return result


def _analyze_btc(btc_pred, btc_df):
    """Core BTC analysis logic."""
    warnings = []
    
    # ═══ Extract BTC data from prediction ═══
    btc_price = 0
    btc_rsi = 50
    btc_funding = 0
    btc_oi_change = 0
    btc_atr_pct = 0.02
    btc_trend = 'unknown'
    btc_4h_trend = 'unknown'
    btc_regime = 0
    btc_structure = 'unknown'
    btc_adx = 20
    
    if btc_pred:
        btc_price = btc_pred.get('price', 0)
        btc_funding = btc_pred.get('funding_rate', 0) or 0
        oi_data = btc_pred.get('open_interest')
        btc_oi_change = oi_data.get('change_1h_pct', 0) if isinstance(oi_data, dict) else 0
        btc_atr_pct = btc_pred.get('volatility', {}).get('atr_pct', 0.02)
        btc_regime = 0  # will extract from market_regime
        btc_adx = btc_pred.get('adx', 20)
        
        # Determine trend from timeframe breakdown
        tf_breakdown = btc_pred.get('timeframe_breakdown', [])
        for tf in tf_breakdown:
            if tf.get('tf') == '1h':
                btc_trend = tf.get('trend', 'neutral')
            if tf.get('tf') == '4h':
                btc_4h_trend = tf.get('trend', 'neutral')
        
        # Market structure
        mkt_struct = btc_pred.get('market_structure', {})
        if isinstance(mkt_struct, dict):
            btc_structure = mkt_struct.get('structure', 'unknown')
        
        # Regime
        regime_str = btc_pred.get('market_regime', 'unknown')
        if 'up' in regime_str:
            btc_regime = 1
        elif 'down' in regime_str:
            btc_regime = -1
        else:
            btc_regime = 0
    
    # ═══ Calculate price changes from DataFrame ═══
    change_1h = 0
    change_4h = 0
    change_24h = 0
    at_key_level = False
    key_level_type = None
    
    if btc_df is not None and len(btc_df) >= 25:
        closes = btc_df['close'].values.astype(float)
        highs = btc_df['high'].values.astype(float)
        lows = btc_df['low'].values.astype(float)
        
        btc_price = float(closes[-1])
        
        # Price changes
        if len(closes) >= 2:
            change_1h = round((closes[-1] - closes[-2]) / closes[-2] * 100, 2)
        if len(closes) >= 5:
            change_4h = round((closes[-1] - closes[-5]) / closes[-5] * 100, 2)
        if len(closes) >= 25:
            change_24h = round((closes[-1] - closes[-25]) / closes[-25] * 100, 2)
        
        # RSI
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        if len(gains) >= 14:
            avg_gain = np.mean(gains[-14:])
            avg_loss = np.mean(losses[-14:])
            if avg_loss > 0:
                rs = avg_gain / avg_loss
                btc_rsi = 100 - 100 / (1 + rs)
            else:
                btc_rsi = 100
        
        # Key level detection
        recent_high = float(np.max(highs[-20:]))
        recent_low = float(np.min(lows[-20:]))
        dist_to_high = (recent_high - btc_price) / btc_price * 100
        dist_to_low = (btc_price - recent_low) / btc_price * 100
        
        if dist_to_high < 0.5:  # Within 0.5% of recent high
            at_key_level = True
            key_level_type = 'resistance'
        elif dist_to_low < 0.5:  # Within 0.5% of recent low
            at_key_level = True
            key_level_type = 'support'
    
    # ═══ GATE LOGIC ═══
    gate_status = 'green'
    emergency = None
    
    # EMERGENCY: BTC crashes >5% in 1h
    if change_1h <= -5:
        gate_status = 'blocked'
        emergency = 'btc_crash'
        warnings.append(f'🚨 EMERGENCY: BTC crashed {change_1h:.1f}% in 1h — CLOSE ALL LONGS')
    elif change_1h >= 5:
        gate_status = 'blocked'
        emergency = 'btc_pump'
        warnings.append(f'🚨 EMERGENCY: BTC pumped +{change_1h:.1f}% in 1h — CLOSE ALL SHORTS')
    
    # BLOCKED: BTC dumping >3% in 4h
    if change_4h <= -3 and gate_status != 'blocked':
        gate_status = 'blocked'
        warnings.append(f'🚫 BTC dumping {change_4h:.1f}% in 4h — NO LONG signals allowed')
    
    # CAUTION: BTC at major resistance and showing rejection
    if at_key_level and key_level_type == 'resistance':
        if gate_status == 'green':
            gate_status = 'caution'
        warnings.append('⚠️ BTC at major resistance — LONG signals carry higher risk')
    
    # CAUTION: BTC breaking down from support
    if at_key_level and key_level_type == 'support' and change_4h < 0:
        if gate_status == 'green':
            gate_status = 'caution'
        warnings.append('⚠️ BTC breaking support — Only SHORT signals recommended')
    
    # CAUTION: Extreme BTC volatility
    volatility_level = 'normal'
    if btc_atr_pct > 0.04:
        volatility_level = 'extreme'
        if gate_status == 'green':
            gate_status = 'caution'
        warnings.append(f'⚠️ BTC volatility extreme (ATR {btc_atr_pct*100:.1f}%) — Reduce leverage by 50%')
    elif btc_atr_pct > 0.03:
        volatility_level = 'high'
        warnings.append(f'⚠️ BTC volatility elevated (ATR {btc_atr_pct*100:.1f}%)')
    
    # CAUTION: BTC downtrend on daily
    if btc_regime == -1:
        if gate_status == 'green':
            gate_status = 'caution'
        warnings.append('⚠️ BTC in confirmed downtrend — LONG signals require extreme confluence')
    
    # CAUTION: Extreme BTC funding
    if abs(btc_funding) > 0.001:
        direction = 'longs crowded' if btc_funding > 0 else 'shorts crowded'
        warnings.append(f'⚠️ BTC funding extreme ({btc_funding*100:.3f}%) — {direction}')
    
    # Determine overall BTC trend label
    if btc_regime == 1 and btc_trend == 'bullish':
        btc_overall_trend = 'bullish'
    elif btc_regime == -1 and btc_trend == 'bearish':
        btc_overall_trend = 'bearish'
    elif btc_trend == 'bullish' or btc_4h_trend == 'bullish':
        btc_overall_trend = 'sideways_bullish'
    elif btc_trend == 'bearish' or btc_4h_trend == 'bearish':
        btc_overall_trend = 'sideways_bearish'
    else:
        btc_overall_trend = 'sideways'
    
    # Leverage adjustment factor
    leverage_factor = 1.0
    if volatility_level == 'extreme':
        leverage_factor = 0.5
    elif volatility_level == 'high':
        leverage_factor = 0.75
    if gate_status == 'caution':
        leverage_factor *= 0.8
    
    return {
        'gate_status': gate_status,  # 'green' | 'caution' | 'blocked'
        'emergency': emergency,      # None | 'btc_crash' | 'btc_pump'
        'warnings': warnings,
        'leverage_factor': round(leverage_factor, 2),
        'btc_analysis': {
            'price': btc_price,
            'trend': btc_overall_trend,
            'trend_1h': btc_trend,
            'trend_4h': btc_4h_trend,
            'rsi_daily': round(btc_rsi, 1),
            'funding_rate': round(btc_funding * 100, 4) if btc_funding else 0,
            'oi_change_1h': btc_oi_change,
            'change_1h': change_1h,
            'change_4h': change_4h,
            'change_24h': change_24h,
            'volatility': volatility_level,
            'atr_pct': round(btc_atr_pct * 100, 2) if btc_atr_pct else 0,
            'at_key_level': at_key_level,
            'key_level_type': key_level_type,
            'structure': btc_structure,
            'adx': round(btc_adx, 1),
            'regime': btc_regime,
        },
        'timestamp': datetime.now().isoformat(),
    }


def should_block_long(btc_gate_result):
    """Check if LONG signals should be blocked based on BTC gate."""
    if not btc_gate_result:
        return False
    return btc_gate_result.get('gate_status') == 'blocked' and \
           btc_gate_result.get('emergency') in ('btc_crash', None)


def should_block_short(btc_gate_result):
    """Check if SHORT signals should be blocked based on BTC gate."""
    if not btc_gate_result:
        return False
    return btc_gate_result.get('emergency') == 'btc_pump'


def get_leverage_factor(btc_gate_result):
    """Get the leverage reduction factor from BTC gate."""
    if not btc_gate_result:
        return 1.0
    return btc_gate_result.get('leverage_factor', 1.0)
