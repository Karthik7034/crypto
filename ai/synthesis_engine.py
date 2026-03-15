"""
NexusAI v5.0 — Proprietary Synthesis Engine
LAYER 20: STANDARD WEIGHT (Score: +1 / 0 / -1)
Covers: Meta-Analysis of all layers, Cross-layer confluence detection,
        ML model validation, Confidence calibration, Final synthesis
This engine acts as the "second opinion" — it re-examines the ML
prediction against the multi-layer consensus and provides a final
confirmation or warning signal.
Data Source: ML prediction data + layer results
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_synth_cache = {}
SYNTH_CACHE_TTL = 120


def _fetch_klines(symbol, interval='1h', limit=50):
    ck = f'synth_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _synth_cache.get(ck)
    if c and (now - c['ts']) < SYNTH_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _synth_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception:
        return []


class ProprietarySynthesisAnalyzer:
    """Proprietary Synthesis — Layer 20 (STANDARD, +/-1)
    
    This engine is unique: it receives the ML prediction AND the results
    from layers 1-19 to perform meta-analysis and cross-validation.
    """

    def __init__(self, symbol, ml_prediction=None, layer_results=None):
        self.symbol = symbol
        self.ml_pred = ml_prediction or {}
        self.layer_results = layer_results or []

    def analyze(self):
        # 1. ML Model confidence check
        ml_check = self._check_ml_confidence()

        # 2. Cross-layer confluence
        confluence = self._compute_confluence()

        # 3. Price action sanity check
        sanity = self._price_action_sanity()

        # 4. Compute meta-score
        score, reasoning = self._compute_score(ml_check, confluence, sanity)

        return {
            'layer': 20, 'name': 'Proprietary Synthesis', 'weight': 'STANDARD',
            'score': score, 'reasoning': reasoning,
            'ml_check': ml_check,
            'confluence': confluence,
            'sanity_check': sanity,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    def _check_ml_confidence(self):
        """Validate the ML model's prediction quality."""
        signal = self.ml_pred.get('signal', 'HOLD')
        confidence = self.ml_pred.get('confidence', 50)

        if confidence >= 80:
            ml_quality = 'high'
        elif confidence >= 65:
            ml_quality = 'moderate'
        elif confidence >= 50:
            ml_quality = 'low'
        else:
            ml_quality = 'very_low'

        # Check if ML agrees with layer consensus
        layer_bull = sum(1 for l in self.layer_results
                        if isinstance(l, dict) and l.get('score', 0) > 0)
        layer_bear = sum(1 for l in self.layer_results
                        if isinstance(l, dict) and l.get('score', 0) < 0)

        if signal == 'BUY' and layer_bull > layer_bear:
            agreement = 'confirmed'
        elif signal == 'SELL' and layer_bear > layer_bull:
            agreement = 'confirmed'
        elif signal == 'BUY' and layer_bear > layer_bull:
            agreement = 'contradicted'
        elif signal == 'SELL' and layer_bull > layer_bear:
            agreement = 'contradicted'
        else:
            agreement = 'neutral'

        return {
            'signal': signal, 'confidence': confidence,
            'quality': ml_quality, 'agreement': agreement,
            'bull_layers': layer_bull, 'bear_layers': layer_bear,
        }

    def _compute_confluence(self):
        """Count how many layers agree on direction."""
        if not self.layer_results:
            return {'bull': 0, 'bear': 0, 'neutral': 0, 'strength': 'none'}

        bull, bear, neutral = 0, 0, 0
        critical_bull, critical_bear = 0, 0

        for l in self.layer_results:
            if not isinstance(l, dict):
                neutral += 1
                continue
            s = l.get('score', 0)
            w = l.get('weight', 'STANDARD')
            if s > 0:
                bull += 1
                if w == 'CRITICAL':
                    critical_bull += 1
            elif s < 0:
                bear += 1
                if w == 'CRITICAL':
                    critical_bear += 1
            else:
                neutral += 1

        total = bull + bear + neutral
        if total == 0:
            return {'bull': 0, 'bear': 0, 'neutral': 0, 'strength': 'none'}

        dominant = 'bullish' if bull > bear else 'bearish' if bear > bull else 'mixed'
        ratio = max(bull, bear) / total

        if ratio > 0.6:
            strength = 'strong'
        elif ratio > 0.4:
            strength = 'moderate'
        else:
            strength = 'weak'

        return {
            'bull': bull, 'bear': bear, 'neutral': neutral,
            'dominant': dominant, 'strength': strength,
            'ratio': round(ratio * 100, 0),
            'critical_alignment': 'aligned' if (critical_bull > 0 and critical_bear == 0) or
                                                 (critical_bear > 0 and critical_bull == 0) else
                                   'mixed' if critical_bull > 0 and critical_bear > 0 else 'neutral',
        }

    def _price_action_sanity(self):
        """Final sanity check: is current price action consistent?"""
        klines = _fetch_klines(self.symbol, '1h', 24)
        if not klines or len(klines) < 6:
            return {'status': 'unknown'}

        closes = [k['close'] for k in klines]
        current = closes[-1]
        avg = float(np.mean(closes[-6:]))
        change_6h = (current - closes[-6]) / closes[-6] * 100
        change_24h = (current - closes[0]) / closes[0] * 100

        # Is price accelerating or decelerating?
        momentum = change_6h - (change_24h / 4)  # Compare recent vs avg pace

        if change_6h > 2 and momentum > 0.5:
            status = 'bullish_acceleration'
        elif change_6h < -2 and momentum < -0.5:
            status = 'bearish_acceleration'
        elif abs(change_6h) < 0.5:
            status = 'consolidation'
        else:
            status = 'normal'

        return {
            'status': status,
            'change_6h': round(change_6h, 2),
            'change_24h': round(change_24h, 2),
            'momentum': round(momentum, 2),
        }

    def _compute_score(self, ml_check, confluence, sanity):
        bull_pts, bear_pts = 0, 0
        reasons = []

        # ML agreement (2 pts)
        if ml_check.get('agreement') == 'confirmed' and ml_check.get('quality') in ('high', 'moderate'):
            signal = ml_check.get('signal', 'HOLD')
            if signal == 'BUY':
                bull_pts += 2
                reasons.append(f'ML confirms LONG ({ml_check.get("confidence",0)}% confidence)')
            elif signal == 'SELL':
                bear_pts += 2
                reasons.append(f'ML confirms SHORT ({ml_check.get("confidence",0)}% confidence)')
        elif ml_check.get('agreement') == 'contradicted':
            reasons.append(f'ML contradicts layer consensus (caution)')

        # Confluence strength (1 pt)
        dom = confluence.get('dominant', 'mixed')
        strength = confluence.get('strength', 'weak')
        if strength == 'strong':
            if dom == 'bullish':
                bull_pts += 1
                reasons.append(f'Strong bullish confluence ({confluence.get("bull",0)} layers)')
            elif dom == 'bearish':
                bear_pts += 1
                reasons.append(f'Strong bearish confluence ({confluence.get("bear",0)} layers)')

        # Price action confirmation (1 pt)
        s = sanity.get('status', 'normal')
        if s == 'bullish_acceleration':
            bull_pts += 1
            reasons.append(f'Bullish acceleration (6h: {sanity.get("change_6h",0):+.1f}%)')
        elif s == 'bearish_acceleration':
            bear_pts += 1
            reasons.append(f'Bearish acceleration (6h: {sanity.get("change_6h",0):+.1f}%)')

        # Critical layer alignment bonus
        ca = confluence.get('critical_alignment', 'neutral')
        if ca == 'aligned':
            reasons.append(f'Critical layers aligned ({dom})')

        net = bull_pts - bear_pts
        score = 1 if net >= 2 else -1 if net <= -2 else 0
        reasoning = '; '.join(reasons[:4]) if reasons else 'Synthesis neutral'
        return score, reasoning


if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Proprietary Synthesis Engine Test")
    print("=" * 60)
    # Simulate with mock data
    mock_prediction = {'signal': 'BUY', 'confidence': 72}
    mock_layers = [
        {'score': 1, 'weight': 'CRITICAL'},
        {'score': -1, 'weight': 'CRITICAL'},
        {'score': 1, 'weight': 'HIGH'},
        {'score': 0, 'weight': 'HIGH'},
        {'score': 1, 'weight': 'STANDARD'},
    ]
    for sym in ['BTCUSDT']:
        print(f'\n  {sym}')
        r = ProprietarySynthesisAnalyzer(sym, mock_prediction, mock_layers).analyze()
        print(f'  Score: {r["score"]} | {r["reasoning"][:120]}')
        c = r.get('confluence', {})
        print(f'  Confluence: {c.get("bull",0)} bull / {c.get("bear",0)} bear / {c.get("neutral",0)} neutral')
        print(f'  ML: {r.get("ml_check",{}).get("agreement","?")}')
