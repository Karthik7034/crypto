"""
10-Layer Analysis Scoring Engine
=================================
Implements the full 10-layer signal analysis framework.

Each layer produces: BULLISH (+1), BEARISH (-1), or NEUTRAL (0)
Final Signal Direction = Sum of all layer scores.

Score ≥ +7   → STRONG LONG Signal
Score +5,+6  → LONG Signal (moderate confidence)
Score +3,+4  → WEAK LONG (watchlist only, NOT published)
Score -2→+2  → NO SIGNAL (conflicting/unclear)
Score -3,-4  → WEAK SHORT (watchlist only, NOT published)
Score -5,-6  → SHORT Signal (moderate confidence)
Score ≤ -7   → STRONG SHORT Signal
"""

import numpy as np
import pandas as pd
from datetime import datetime


class LayerResult:
    """Result from a single analysis layer."""
    def __init__(self, layer_num, name, score, reasoning, details=None):
        self.layer_num = layer_num
        self.name = name
        self.score = max(-1, min(1, score))  # Clamp to -1, 0, +1
        self.reasoning = reasoning
        self.details = details or {}
    
    def to_dict(self):
        return {
            'layer': self.layer_num,
            'name': self.name,
            'score': self.score,
            'label': 'BULLISH' if self.score > 0 else 'BEARISH' if self.score < 0 else 'NEUTRAL',
            'icon': '✅' if self.score > 0 else '❌' if self.score < 0 else '➖',
            'reasoning': self.reasoning,
            'details': self.details,
        }


def score_layer_1_market_structure(pred_data, df=None):
    """
    LAYER 1: MARKET STRUCTURE ANALYSIS (Weight: CRITICAL)
    Analyze trend across multiple timeframes + BOS/ChoCH.
    """
    tf_breakdown = pred_data.get('timeframe_breakdown', [])
    mkt_struct = pred_data.get('market_structure', {})
    
    # Count bullish vs bearish timeframes
    bullish_tfs = 0
    bearish_tfs = 0
    total_tfs = len(tf_breakdown)
    
    tf_details = {}
    for tf in tf_breakdown:
        tf_name = tf.get('tf', '?')
        trend = tf.get('trend', 'neutral')
        tf_details[tf_name] = trend
        if trend == 'bullish':
            bullish_tfs += 1
        elif trend == 'bearish':
            bearish_tfs += 1
    
    # BOS detection
    last_bos = mkt_struct.get('last_bos', 'none') if isinstance(mkt_struct, dict) else 'none'
    structure = mkt_struct.get('structure', 'unknown') if isinstance(mkt_struct, dict) else 'unknown'
    
    # Scoring: at least 2 out of 3 TFs must agree
    score = 0
    reasoning = ''
    
    min_agree = max(2, total_tfs * 2 // 3)  # 2/3 majority
    
    if bullish_tfs >= min_agree:
        score = 1
        reasoning = f'{bullish_tfs}/{total_tfs} TFs bullish'
        if last_bos == 'bullish':
            reasoning += ', bullish BOS confirmed'
    elif bearish_tfs >= min_agree:
        score = -1
        reasoning = f'{bearish_tfs}/{total_tfs} TFs bearish'
        if last_bos == 'bearish':
            reasoning += ', bearish BOS confirmed'
    else:
        score = 0
        reasoning = f'Mixed: {bullish_tfs} bull / {bearish_tfs} bear / {total_tfs - bullish_tfs - bearish_tfs} neutral'
    
    # BOS bonus: if BOS disagrees with majority, reduce confidence
    if last_bos == 'bearish' and score > 0:
        reasoning += ' ⚠️ bearish BOS contradicts'
    elif last_bos == 'bullish' and score < 0:
        reasoning += ' ⚠️ bullish BOS contradicts'
    
    return LayerResult(1, 'Market Structure', score, reasoning, {
        'timeframes': tf_details,
        'bullish_tfs': bullish_tfs,
        'bearish_tfs': bearish_tfs,
        'total_tfs': total_tfs,
        'structure': structure,
        'last_bos': last_bos,
    })


def score_layer_2_support_resistance(pred_data, df=None):
    """
    LAYER 2: SUPPORT & RESISTANCE + SUPPLY/DEMAND (Weight: CRITICAL)
    Check if price is at key S/R levels, supply/demand zones.
    """
    price = pred_data.get('price', 0)
    liq_targets = pred_data.get('liquidity_targets', {}) or {}
    liq_above = liq_targets.get('above', 0)
    liq_below = liq_targets.get('below', 0)
    poc = liq_targets.get('poc', 0)
    
    # Check entry zone
    entry_zone = pred_data.get('entry_zone', {}) or {}
    
    # SMC features from the prediction
    fvg_bull = False
    fvg_bear = False
    reasoning_parts = []
    
    for r in pred_data.get('key_reasons', []):
        if 'Fair Value Gap' in r and 'Bullish' in r:
            fvg_bull = True
        if 'Fair Value Gap' in r and 'Bearish' in r:
            fvg_bear = True
        if 'liquidity sweep' in r.lower() and 'bullish' in r.lower():
            fvg_bull = True
        if 'liquidity sweep' in r.lower() and 'bearish' in r.lower():
            fvg_bear = True
    
    # Determine position relative to POC
    score = 0
    
    if price and poc:
        if price < poc * 0.98:  # Below POC (potential demand zone)
            score = 1
            reasoning_parts.append(f'Price below POC (${poc:.2f}), at demand zone')
        elif price > poc * 1.02:  # Above POC (potential supply zone)
            score = -1
            reasoning_parts.append(f'Price above POC (${poc:.2f}), at supply zone')
        else:
            reasoning_parts.append(f'Price near POC (${poc:.2f})')
    
    # FVG zones add conviction
    if fvg_bull and score >= 0:
        score = 1
        reasoning_parts.append('Bullish FVG below price')
    elif fvg_bear and score <= 0:
        score = -1
        reasoning_parts.append('Bearish FVG above price')
    
    # Liquidity context
    if liq_above and liq_below and price:
        dist_above = abs(liq_above - price) / price * 100
        dist_below = abs(price - liq_below) / price * 100
        if dist_above < dist_below:
            reasoning_parts.append(f'Closer to liquidity above ({dist_above:.1f}%)')
        else:
            reasoning_parts.append(f'Closer to liquidity below ({dist_below:.1f}%)')
    
    reasoning = '; '.join(reasoning_parts) if reasoning_parts else 'No clear S/R position'
    
    return LayerResult(2, 'S&R / Supply-Demand', score, reasoning, {
        'poc': poc,
        'liq_above': liq_above,
        'liq_below': liq_below,
    })


def score_layer_3_technical_indicators(pred_data, df=None):
    """
    LAYER 3: TECHNICAL INDICATORS ANALYSIS (Weight: HIGH)
    Evaluate EMA stack, RSI, MACD, Bollinger, ADX, etc.
    """
    confluence = pred_data.get('confluence_score', 50)
    alpha_flow = pred_data.get('alpha_flow', 0)
    smart_money = pred_data.get('smart_money_pressure', 0)
    adx = pred_data.get('adx', 20)
    
    # Count individual indicator signals from reasoning
    bullish_indicators = 0
    bearish_indicators = 0
    total_indicators = 9  # EMA, RSI, MACD, BB, StochRSI, ADX, VWAP, ATR, misc
    
    # EMA stack from timeframe breakdown
    tf_breakdown = pred_data.get('timeframe_breakdown', [])
    for tf in tf_breakdown:
        if tf.get('tf') == '1h':
            if tf.get('trend') == 'bullish' and tf.get('strength') == 'strong':
                bullish_indicators += 1  # EMA stack bullish
            elif tf.get('trend') == 'bearish' and tf.get('strength') == 'strong':
                bearish_indicators += 1
    
    # Alpha flow captures order flow direction
    if alpha_flow > 20:
        bullish_indicators += 2
    elif alpha_flow < -20:
        bearish_indicators += 2
    elif alpha_flow > 0:
        bullish_indicators += 1
    elif alpha_flow < 0:
        bearish_indicators += 1
    
    # Smart money pressure
    if smart_money > 30:
        bullish_indicators += 1
    elif smart_money < -30:
        bearish_indicators += 1
    
    # Confluence score (captures multi-factor agreement)
    if confluence > 60:
        bullish_indicators += 1
    elif confluence < 40:
        bearish_indicators += 1
    
    # ADX (trend strength — adds to whichever side is winning)
    if adx > 25:
        if bullish_indicators > bearish_indicators:
            bullish_indicators += 1
        elif bearish_indicators > bullish_indicators:
            bearish_indicators += 1
    
    # Probabilities from ML models (captures residual indicator info)
    probs = pred_data.get('probabilities', {})
    buy_prob = probs.get('buy', 0.5)
    if buy_prob > 0.6:
        bullish_indicators += 1
    elif buy_prob < 0.4:
        bearish_indicators += 1
    
    # Score
    score = 0
    if bullish_indicators >= 5:
        score = 1
    elif bearish_indicators >= 5:
        score = -1
    
    reasoning = f'{bullish_indicators} bullish / {bearish_indicators} bearish indicators'
    if adx > 25:
        reasoning += f', strong trend (ADX {adx:.0f})'
    elif adx < 20:
        reasoning += f', weak trend (ADX {adx:.0f})'
    
    return LayerResult(3, 'Technical Indicators', score, reasoning, {
        'bullish_count': bullish_indicators,
        'bearish_count': bearish_indicators,
        'confluence_score': confluence,
        'alpha_flow': alpha_flow,
        'adx': adx,
    })


def score_layer_4_patterns(pred_data, df=None):
    """
    LAYER 4: CANDLESTICK & CHART PATTERN RECOGNITION (Weight: HIGH)
    """
    key_reasons = pred_data.get('key_reasons', [])
    
    bullish_patterns = 0
    bearish_patterns = 0
    pattern_details = []
    
    # Check for pattern signals in key_reasons
    bull_keywords = ['bullish', 'BOS — bullish', 'sweep', 'Fair Value Gap', 'hammer', 'engulfing']
    bear_keywords = ['bearish', 'BOS — bearish', 'shooting star', 'rejection']
    
    for reason in key_reasons:
        reason_lower = reason.lower()
        if any(kw.lower() in reason_lower for kw in bull_keywords) and '🟢' in reason:
            bullish_patterns += 1
            pattern_details.append(reason)
        elif any(kw.lower() in reason_lower for kw in bear_keywords) and '🔴' in reason:
            bearish_patterns += 1
            pattern_details.append(reason)
    
    # Check market structure for BOS
    mkt_struct = pred_data.get('market_structure', {}) or {}
    last_bos = mkt_struct.get('last_bos', 'none')
    if last_bos == 'bullish':
        bullish_patterns += 1
    elif last_bos == 'bearish':
        bearish_patterns += 1
    
    # Volatility breakout (squeeze → breakout is a pattern)
    vol_breakout = pred_data.get('volatility_breakout') or pred_data.get('volatilityBreakout')
    if vol_breakout:
        if isinstance(vol_breakout, dict) and vol_breakout.get('squeeze'):
            bias = vol_breakout.get('direction_bias', 'none')
            prob = vol_breakout.get('breakout_prob', 0)
            if bias == 'bullish' and prob > 50:
                bullish_patterns += 1
                pattern_details.append(f'Squeeze breakout (bullish bias, {prob}% prob)')
            elif bias == 'bearish' and prob > 50:
                bearish_patterns += 1
                pattern_details.append(f'Squeeze breakout (bearish bias, {prob}% prob)')
    
    score = 0
    if bullish_patterns >= 2:
        score = 1
    elif bearish_patterns >= 2:
        score = -1
    elif bullish_patterns >= 1 and bearish_patterns == 0:
        score = 1
    elif bearish_patterns >= 1 and bullish_patterns == 0:
        score = -1
    
    reasoning = f'{bullish_patterns} bullish / {bearish_patterns} bearish patterns'
    if pattern_details:
        reasoning += ': ' + '; '.join(pattern_details[:2])
    
    return LayerResult(4, 'Patterns', score, reasoning, {
        'bullish_patterns': bullish_patterns,
        'bearish_patterns': bearish_patterns,
        'patterns': pattern_details,
    })


def score_layer_5_volume_orderflow(pred_data, df=None):
    """
    LAYER 5: VOLUME & ORDER FLOW ANALYSIS (Weight: HIGH)
    """
    deep_book = pred_data.get('deep_orderbook') or pred_data.get('deepOrderbook') or {}
    ob_imbalance = pred_data.get('orderbook_imbalance') or pred_data.get('orderbookImbalance') or {}
    whale = pred_data.get('whale_activity', False) or pred_data.get('whaleActivity', False)
    whale_behavior = pred_data.get('whale_behavior') or pred_data.get('whaleBehavior', 'none')
    alpha_flow = pred_data.get('alpha_flow', 0)
    
    score = 0
    reasoning_parts = []
    
    # Orderbook pressure
    if isinstance(deep_book, dict):
        pressure = deep_book.get('pressure', 'neutral')
        ratio = deep_book.get('ratio', 1.0)
        if 'buy' in str(pressure):
            score += 1
            reasoning_parts.append(f'Orderbook buy pressure (ratio {ratio})')
        elif 'sell' in str(pressure):
            score -= 1
            reasoning_parts.append(f'Orderbook sell pressure (ratio {ratio})')
    
    # Whale activity
    if whale:
        if whale_behavior == 'accumulation':
            score += 1
            reasoning_parts.append('Whale accumulation detected')
        elif whale_behavior == 'distribution':
            score -= 1
            reasoning_parts.append('Whale distribution detected')
        else:
            reasoning_parts.append(f'Whale activity: {whale_behavior}')
    
    # Alpha flow (composite order flow from features)
    if alpha_flow > 30:
        score += 1
        reasoning_parts.append(f'Strong buy-side flow (alpha={alpha_flow:.0f})')
    elif alpha_flow < -30:
        score -= 1
        reasoning_parts.append(f'Strong sell-side flow (alpha={alpha_flow:.0f})')
    
    # Normalize score to -1, 0, +1
    final_score = max(-1, min(1, score))
    
    reasoning = '; '.join(reasoning_parts) if reasoning_parts else 'Volume/flow inconclusive'
    
    return LayerResult(5, 'Volume & Order Flow', final_score, reasoning, {
        'orderbook_pressure': deep_book.get('pressure', 'neutral') if isinstance(deep_book, dict) else 'unknown',
        'whale_active': whale,
        'whale_behavior': whale_behavior,
        'alpha_flow': alpha_flow,
    })


def score_layer_6_derivatives(pred_data, df=None):
    """
    LAYER 6: DERIVATIVES & FUNDING DATA ANALYSIS (Weight: CRITICAL)
    """
    funding_rate = pred_data.get('funding_rate') or pred_data.get('fundingRate')
    funding_status = pred_data.get('funding_status') or pred_data.get('fundingStatus', 'neutral')
    oi_data = pred_data.get('open_interest') or pred_data.get('openInterest') or {}
    ls_ratio = pred_data.get('long_short_ratio') or pred_data.get('longShortRatio') or {}
    liq_clusters = pred_data.get('liquidation_clusters') or pred_data.get('liquidationClusters') or {}
    
    score = 0
    reasoning_parts = []
    warnings = []
    
    # Funding rate analysis
    if funding_rate is not None:
        fr = float(funding_rate)
        if abs(fr) > 0.001:
            # Extreme funding → contrarian
            if fr > 0:
                score -= 1  # Contrarian bearish
                reasoning_parts.append(f'Funding extreme +{fr*100:.3f}% (contrarian bearish)')
                warnings.append('Extreme positive funding')
            else:
                score += 1  # Contrarian bullish
                reasoning_parts.append(f'Funding extreme {fr*100:.3f}% (contrarian bullish)')
                warnings.append('Extreme negative funding')
        elif abs(fr) < 0.0001:
            # Neutral funding — healthy
            reasoning_parts.append('Funding neutral (healthy)')
        elif fr > 0:
            reasoning_parts.append(f'Funding slightly positive ({fr*100:.4f}%)')
        else:
            reasoning_parts.append(f'Funding slightly negative ({fr*100:.4f}%)')
    
    # Open Interest
    if isinstance(oi_data, dict):
        oi_rising = oi_data.get('rising', False)
        oi_change = oi_data.get('change_1h_pct', 0)
        signal = pred_data.get('signal', 'HOLD')
        is_long = signal in ('BUY', 'STRONG_BUY')
        
        if oi_rising and oi_change > 2:
            if is_long:
                score += 1
                reasoning_parts.append(f'OI rising +{oi_change}% (new longs)')
            else:
                reasoning_parts.append(f'OI rising +{oi_change}% (new shorts possible)')
        elif not oi_rising and oi_change < -2:
            reasoning_parts.append(f'OI falling {oi_change}% (liquidation/covering)')
    
    # Long/Short ratio (contrarian)
    if isinstance(ls_ratio, dict):
        ratio = ls_ratio.get('ratio', 1.0)
        crowded = ls_ratio.get('crowded', 'balanced')
        if crowded == 'longs' or ratio > 2.0:
            score -= 1  # Contrarian bearish
            reasoning_parts.append(f'L/S ratio {ratio:.2f} (longs crowded → contrarian bearish)')
        elif crowded == 'shorts' or ratio < 0.5:
            score += 1  # Contrarian bullish
            reasoning_parts.append(f'L/S ratio {ratio:.2f} (shorts crowded → contrarian bullish)')
    
    # Liquidation clusters (magnet effect)
    if isinstance(liq_clusters, dict) and liq_clusters:
        nearest_long = liq_clusters.get('nearest_long_liq')
        nearest_short = liq_clusters.get('nearest_short_liq')
        price = pred_data.get('price', 0)
        if nearest_long and nearest_short and price:
            dist_long = abs(price - nearest_long) / price * 100
            dist_short = abs(nearest_short - price) / price * 100
            if dist_short < dist_long:
                reasoning_parts.append(f'Liq magnet above ({dist_short:.1f}% away)')
            else:
                reasoning_parts.append(f'Liq magnet below ({dist_long:.1f}% away)')
    
    final_score = max(-1, min(1, score))
    reasoning = '; '.join(reasoning_parts) if reasoning_parts else 'Derivatives data neutral'
    
    return LayerResult(6, 'Derivatives Data', final_score, reasoning, {
        'funding_rate': funding_rate,
        'funding_status': funding_status,
        'oi_data': oi_data if isinstance(oi_data, dict) else {},
        'ls_ratio': ls_ratio if isinstance(ls_ratio, dict) else {},
        'warnings': warnings,
    })


def score_layer_7_onchain(pred_data, df=None):
    """
    LAYER 7: ON-CHAIN ANALYSIS (Weight: MODERATE)
    Exchange flows, whale activity, network metrics.
    NOTE: Limited data available without Glassnode/CryptoQuant API.
    """
    whale = pred_data.get('whale_activity', False) or pred_data.get('whaleActivity', False)
    whale_behavior = pred_data.get('whale_behavior') or pred_data.get('whaleBehavior', 'none')
    
    score = 0
    reasoning_parts = []
    data_available = False
    
    # Whale transaction analysis
    if whale:
        data_available = True
        if whale_behavior == 'accumulation':
            score = 1
            reasoning_parts.append('Whales accumulating (exchange outflow pattern)')
        elif whale_behavior == 'distribution':
            score = -1
            reasoning_parts.append('Whales distributing (exchange inflow pattern)')
        else:
            reasoning_parts.append(f'Whale activity detected ({whale_behavior})')
    
    if not data_available:
        reasoning_parts.append('Limited on-chain data (no Glassnode/CryptoQuant API)')
        score = 0
    
    return LayerResult(7, 'On-Chain', score, '; '.join(reasoning_parts), {
        'whale_active': whale,
        'whale_behavior': whale_behavior,
        'data_available': data_available,
        'note': 'Full on-chain requires Glassnode/CryptoQuant integration',
    })


def score_layer_8_fundamentals(pred_data, fear_greed=None, news=None):
    """
    LAYER 8: FUNDAMENTAL & NEWS ANALYSIS (Weight: MODERATE)
    Tokenomics, unlock schedule, catalysts, news.
    """
    score = 0
    reasoning_parts = []
    
    # News sentiment from key_reasons
    key_reasons = pred_data.get('key_reasons', [])
    positive_news = 0
    negative_news = 0
    
    for reason in key_reasons:
        if any(word in reason.lower() for word in ['partnership', 'upgrade', 'listing', 'mainnet', 'adoption']):
            positive_news += 1
        if any(word in reason.lower() for word in ['hack', 'exploit', 'regulatory', 'lawsuit', 'delist']):
            negative_news += 1
    
    if positive_news > negative_news:
        score = 1
        reasoning_parts.append(f'{positive_news} positive catalyst(s)')
    elif negative_news > positive_news:
        score = -1
        reasoning_parts.append(f'{negative_news} negative catalyst(s)')
    
    # Fear & Greed contributes to fundamentals context
    if fear_greed and isinstance(fear_greed, dict):
        fg_value = fear_greed.get('value', 50)
        if isinstance(fg_value, (int, float)):
            if fg_value <= 20:
                reasoning_parts.append(f'Extreme Fear ({fg_value}) — contrarian buy opportunity')
                if score == 0:
                    score = 1
            elif fg_value >= 80:
                reasoning_parts.append(f'Extreme Greed ({fg_value}) — contrarian sell warning')
                if score == 0:
                    score = -1
    
    if not reasoning_parts:
        reasoning_parts.append('No significant fundamental catalysts')
    
    # Token unlock warning (placeholder — needs TokenUnlocks API)
    reasoning_parts.append('⚠️ Token unlock check: API not integrated')
    
    return LayerResult(8, 'Fundamentals & News', score, '; '.join(reasoning_parts), {
        'positive_news': positive_news,
        'negative_news': negative_news,
        'token_unlock_checked': False,
    })


def score_layer_9_macro(pred_data, fear_greed=None):
    """
    LAYER 9: MACRO & CORRELATION ANALYSIS (Weight: HIGH)
    Fed stance, DXY, equities, BTC dominance, USDT dominance.
    NOTE: Limited without macro data APIs.
    """
    score = 0
    reasoning_parts = []
    
    # Fear & Greed as macro proxy
    macro_bias = 'neutral'
    if fear_greed and isinstance(fear_greed, dict):
        fg_value = fear_greed.get('value', 50)
        if isinstance(fg_value, (int, float)):
            if fg_value > 60:
                macro_bias = 'risk_on'
                score = 1
                reasoning_parts.append(f'Market in Greed ({fg_value}) — Risk-On environment')
            elif fg_value < 30:
                macro_bias = 'risk_off'
                score = -1
                reasoning_parts.append(f'Market in Fear ({fg_value}) — Risk-Off environment')
            else:
                reasoning_parts.append(f'Market neutral ({fg_value})')
    
    # BTC regime as macro proxy
    regime = pred_data.get('market_regime', 'unknown')
    if 'up' in str(regime):
        if score == 0:
            score = 1
        reasoning_parts.append('BTC trending up — bullish macro')
    elif 'down' in str(regime):
        if score == 0:
            score = -1
        reasoning_parts.append('BTC trending down — bearish macro')
    
    if not reasoning_parts:
        reasoning_parts.append('Macro data limited (FRED/DXY APIs not integrated)')
    
    return LayerResult(9, 'Macro & Correlations', score, '; '.join(reasoning_parts), {
        'macro_bias': macro_bias,
        'btc_regime': regime,
        'note': 'Full macro analysis requires FRED API + DXY + BTC.D integration',
    })


def score_layer_10_sentiment(pred_data, fear_greed=None, news=None):
    """
    LAYER 10: SENTIMENT ANALYSIS (Weight: MODERATE)
    Fear & Greed Index, social volume, contrarian signals.
    """
    score = 0
    reasoning_parts = []
    fg_value = 50
    fg_category = 'Neutral'
    contrarian_signal = 'none'
    
    if fear_greed and isinstance(fear_greed, dict):
        fg_value = fear_greed.get('value', 50)
        fg_category = fear_greed.get('value_classification', 'Neutral')
        
        if isinstance(fg_value, (int, float)):
            # Contrarian logic
            if fg_value <= 20:
                score = 1  # Extreme fear → contrarian buy
                contrarian_signal = 'buy'
                reasoning_parts.append(f'Extreme Fear ({fg_value}) — contrarian BUY opportunity')
            elif fg_value <= 35:
                score = 1
                contrarian_signal = 'buy'
                reasoning_parts.append(f'Fear ({fg_value}) — potential buying opportunity')
            elif fg_value >= 80:
                score = -1  # Extreme greed → contrarian sell
                contrarian_signal = 'sell'
                reasoning_parts.append(f'Extreme Greed ({fg_value}) — contrarian SELL warning')
            elif fg_value >= 65:
                score = -1
                contrarian_signal = 'sell'
                reasoning_parts.append(f'Greed ({fg_value}) — elevated risk')
            else:
                reasoning_parts.append(f'Neutral sentiment ({fg_value})')
    
    if not reasoning_parts:
        reasoning_parts.append('Sentiment data limited')
    
    return LayerResult(10, 'Sentiment', score, '; '.join(reasoning_parts), {
        'fear_greed': fg_value,
        'fear_greed_category': fg_category,
        'contrarian_signal': contrarian_signal,
        'social_volume': 'N/A (LunarCrush not integrated)',
    })


def compute_all_layer_scores(pred_data, fear_greed=None, news=None, df=None):
    """
    Run all 10 analysis layers and compute the total score.
    
    Returns:
        dict with:
            - layers: list of LayerResult dicts
            - total_score: int (-10 to +10)
            - signal_direction: str (STRONG_LONG, LONG, WATCHLIST_LONG, NO_SIGNAL, etc.)
            - confidence_pct: float
            - publish: bool (whether signal qualifies for publishing)
    """
    layers = [
        score_layer_1_market_structure(pred_data, df),
        score_layer_2_support_resistance(pred_data, df),
        score_layer_3_technical_indicators(pred_data, df),
        score_layer_4_patterns(pred_data, df),
        score_layer_5_volume_orderflow(pred_data, df),
        score_layer_6_derivatives(pred_data, df),
        score_layer_7_onchain(pred_data, df),
        score_layer_8_fundamentals(pred_data, fear_greed, news),
        score_layer_9_macro(pred_data, fear_greed),
        score_layer_10_sentiment(pred_data, fear_greed, news),
    ]
    
    total_score = sum(layer.score for layer in layers)
    bullish_count = sum(1 for layer in layers if layer.score > 0)
    bearish_count = sum(1 for layer in layers if layer.score < 0)
    neutral_count = sum(1 for layer in layers if layer.score == 0)
    
    # Determine signal direction
    if total_score >= 7:
        signal_direction = 'STRONG_LONG'
        confidence = 90
        publish = True
    elif total_score >= 5:
        signal_direction = 'LONG'
        confidence = 75
        publish = True
    elif total_score >= 3:
        signal_direction = 'WATCHLIST_LONG'
        confidence = 55
        publish = False  # Do NOT publish as signal
    elif total_score <= -7:
        signal_direction = 'STRONG_SHORT'
        confidence = 90
        publish = True
    elif total_score <= -5:
        signal_direction = 'SHORT'
        confidence = 75
        publish = True
    elif total_score <= -3:
        signal_direction = 'WATCHLIST_SHORT'
        confidence = 55
        publish = False  # Do NOT publish as signal
    else:
        signal_direction = 'NO_SIGNAL'
        confidence = 0
        publish = False
    
    # Adjust confidence based on layer agreement
    max_agree = max(bullish_count, bearish_count)
    agreement_bonus = (max_agree / 10) * 10  # up to +10%
    confidence = min(95, confidence + agreement_bonus)
    
    return {
        'layers': [layer.to_dict() for layer in layers],
        'total_score': total_score,
        'bullish_layers': bullish_count,
        'bearish_layers': bearish_count,
        'neutral_layers': neutral_count,
        'signal_direction': signal_direction,
        'confidence_pct': round(confidence, 1),
        'publish': publish,
        'min_required': 7,  # Minimum score for signal
        'timestamp': datetime.now().isoformat(),
    }
