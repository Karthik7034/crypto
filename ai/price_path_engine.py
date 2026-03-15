"""
NexusAI v5.0 — Predicted Price Path Engine
============================================
Generates predicted price paths showing HOW price is expected to move
from entry to targets, including pullbacks, consolidation, and
key level interactions.

This is the critical feature for chart visualization - replacing
straight-line expectations with realistic market movement paths.
"""

import math
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional


class PricePathPredictor:
    """
    Generates predicted price paths for chart visualization.

    Path Types:
    - direct_impulse: Strong trend + strong momentum → straight move
    - pullback_continuation: Strong trend + OB entry → pull back then continue
    - zigzag_grind: Choppy market → gradual move with consolidation
    - sweep_reversal: Liquidity sweep just happened → reversal trade
    - range_breakout: Range market + breakout → explosive move after break
    """

    def predict_path(self, signal_data: dict,
                     smc_data: Optional[dict] = None,
                     layer_scores: Optional[dict] = None) -> dict:
        """
        Generate predicted price path from entry to TPs.

        Args:
            signal_data: Full prediction output (entry, SL, TPs, ATR, etc.)
            smc_data: SMC engine data (OBs, FVGs, liquidity levels)
            layer_scores: 20-layer scoring output

        Returns:
            dict with path_type, waypoints, key_interactions,
            path_reasoning, path_confidence, estimated_duration, path_color
        """
        sig = signal_data.get('signal', 'HOLD')
        if sig == 'HOLD':
            return self._empty_path()

        is_long = sig in ('BUY', 'STRONG_BUY')
        entry = signal_data.get('entry', 0) or signal_data.get('price', 0)
        sl = signal_data.get('stopLoss', 0)
        tp1 = signal_data.get('tp1', 0)
        tp2 = signal_data.get('tp2', 0)
        tp3 = signal_data.get('tp3', 0)

        if not entry or not tp1:
            return self._empty_path()

        # Determine ATR for scale
        volatility = signal_data.get('volatility', {})
        atr = volatility.get('atr_14', entry * 0.02)
        if atr == 0:
            atr = entry * 0.02

        # Determine path type
        path_type = self._select_path_type(signal_data, layer_scores)

        # Collect key levels
        key_levels = self._collect_key_levels(signal_data, smc_data)

        # Generate waypoints
        waypoints = self._generate_waypoints(
            path_type, is_long, entry, sl, tp1, tp2, tp3,
            atr, key_levels, signal_data
        )

        # Generate key interactions
        key_interactions = self._generate_interactions(
            is_long, entry, tp1, tp2, tp3, key_levels
        )

        # Generate reasoning
        path_reasoning = self._generate_reasoning(
            path_type, is_long, entry, tp1, tp2, tp3, key_interactions, signal_data
        )

        # Calculate confidence
        confidence = self._calculate_path_confidence(signal_data, layer_scores)

        # Estimate duration
        time_to_tp = signal_data.get('time_to_tp', {})
        tp3_hours = time_to_tp.get('tp3_hours', 48)
        if tp3_hours <= 6:
            duration = f"{max(1, int(tp3_hours * 0.7))}-{int(tp3_hours * 1.3)} hours"
        elif tp3_hours <= 24:
            duration = f"{max(2, int(tp3_hours * 0.7))}-{int(tp3_hours * 1.3)} hours"
        elif tp3_hours <= 72:
            d_min = max(1, int(tp3_hours / 24 * 0.7))
            d_max = int(tp3_hours / 24 * 1.3) + 1
            duration = f"{d_min}-{d_max} days"
        else:
            duration = f"{int(tp3_hours / 24)}-{int(tp3_hours / 24 * 1.5)} days"

        return {
            'path_type': path_type,
            'waypoints': waypoints,
            'key_interactions': key_interactions,
            'path_reasoning': path_reasoning,
            'path_confidence': confidence,
            'estimated_duration': duration,
            'path_color': '#00FF88' if is_long else '#FF4444',
        }

    # ═══════════════════════════════════════════════════════════
    #  PATH TYPE SELECTION
    # ═══════════════════════════════════════════════════════════

    def _select_path_type(self, signal_data: dict,
                          layer_scores: Optional[dict]) -> str:
        """Select the most likely price path pattern."""
        reasons = ' '.join(str(r) for r in signal_data.get('key_reasons', [])).lower()
        regime = signal_data.get('market_regime', 'unknown')
        signal_type = signal_data.get('signal_type', 'trend-following')

        # Liquidity sweep just happened → sweep_reversal
        if 'sweep' in reasons or 'stop hunt' in reasons or 'spring' in reasons:
            return 'sweep_reversal'

        # Range breakout
        if regime in ('ranging', 'low_volatility') and signal_type == 'trend-following':
            vol_breakout = signal_data.get('volatility_breakout', {})
            if vol_breakout and vol_breakout.get('squeeze'):
                return 'range_breakout'

        # Strong trend with OB entry → pullback_continuation
        if ('order block' in reasons or 'ob' in reasons or 'fvg' in reasons):
            return 'pullback_continuation'

        # Strong momentum → direct_impulse
        if signal_type == 'trend-following' and regime in ('trending_up', 'trending_down'):
            adx = signal_data.get('adx', 20)
            if adx > 30:
                return 'direct_impulse'

        # Default: zigzag_grind (most conservative)
        return 'zigzag_grind'

    # ═══════════════════════════════════════════════════════════
    #  KEY LEVEL COLLECTION
    # ═══════════════════════════════════════════════════════════

    def _collect_key_levels(self, signal_data: dict,
                            smc_data: Optional[dict]) -> List[dict]:
        """Collect all key price levels for path interaction."""
        levels = []

        # From liquidity targets
        liq = signal_data.get('liquidity_targets', {})
        if liq.get('above'):
            levels.append({'price': liq['above'], 'type': 'liquidity',
                           'desc': 'Buy-side liquidity (BSL)'})
        if liq.get('below'):
            levels.append({'price': liq['below'], 'type': 'liquidity',
                           'desc': 'Sell-side liquidity (SSL)'})
        if liq.get('poc'):
            levels.append({'price': liq['poc'], 'type': 'vpoc',
                           'desc': 'Volume POC'})

        # From liquidation clusters
        liq_clusters = signal_data.get('liquidation_clusters', {})
        if liq_clusters:
            if liq_clusters.get('nearest_long_liq'):
                levels.append({'price': liq_clusters['nearest_long_liq'],
                               'type': 'liquidation',
                               'desc': 'Long liquidation cluster'})
            if liq_clusters.get('nearest_short_liq'):
                levels.append({'price': liq_clusters['nearest_short_liq'],
                               'type': 'liquidation',
                               'desc': 'Short liquidation cluster'})

        # From SMC data (if available)
        if smc_data:
            for ob in smc_data.get('order_blocks', []):
                levels.append({'price': (ob.get('top', 0) + ob.get('bottom', 0)) / 2,
                               'type': 'order_block',
                               'desc': f"{ob.get('type', 'OB')} ({ob.get('tf', '4H')})"})
            for fvg in smc_data.get('fvg_zones', []):
                levels.append({'price': fvg.get('ce_level', (fvg.get('top', 0) + fvg.get('bottom', 0)) / 2),
                               'type': 'fvg',
                               'desc': f"FVG CE ({fvg.get('tf', '4H')})"})

        return sorted(levels, key=lambda x: x.get('price', 0))

    # ═══════════════════════════════════════════════════════════
    #  WAYPOINT GENERATION
    # ═══════════════════════════════════════════════════════════

    def _generate_waypoints(self, path_type: str, is_long: bool,
                            entry: float, sl: float,
                            tp1: float, tp2: float, tp3: float,
                            atr: float, key_levels: List[dict],
                            signal_data: dict) -> List[dict]:
        """Generate 5+ waypoints based on path type."""
        waypoints = []
        time_to_tp = signal_data.get('time_to_tp', {})

        tp1_eta = max(1, time_to_tp.get('tp1_hours', 8))
        tp2_eta = max(tp1_eta + 2, time_to_tp.get('tp2_hours', 24))
        tp3_eta = max(tp2_eta + 4, time_to_tp.get('tp3_hours', 48))

        direction = 1 if is_long else -1
        pullback_amt = atr * 0.3  # Amount of pullback

        if path_type == 'direct_impulse':
            waypoints = self._path_direct_impulse(
                is_long, entry, tp1, tp2, tp3, atr,
                tp1_eta, tp2_eta, tp3_eta, direction, pullback_amt
            )

        elif path_type == 'pullback_continuation':
            waypoints = self._path_pullback_continuation(
                is_long, entry, tp1, tp2, tp3, atr,
                tp1_eta, tp2_eta, tp3_eta, direction, pullback_amt
            )

        elif path_type == 'sweep_reversal':
            waypoints = self._path_sweep_reversal(
                is_long, entry, sl, tp1, tp2, tp3, atr,
                tp1_eta, tp2_eta, tp3_eta, direction, pullback_amt
            )

        elif path_type == 'range_breakout':
            waypoints = self._path_range_breakout(
                is_long, entry, tp1, tp2, tp3, atr,
                tp1_eta, tp2_eta, tp3_eta, direction, pullback_amt
            )

        else:  # zigzag_grind
            waypoints = self._path_zigzag_grind(
                is_long, entry, tp1, tp2, tp3, atr,
                tp1_eta, tp2_eta, tp3_eta, direction, pullback_amt
            )

        return waypoints

    def _path_direct_impulse(self, is_long, entry, tp1, tp2, tp3, atr,
                              tp1_eta, tp2_eta, tp3_eta, d, pb):
        return [
            {'price': round(entry, 6), 'hours': 0,
             'label': 'ENTRY', 'type': 'entry'},
            {'price': round(entry + d * atr * 0.4, 6), 'hours': round(tp1_eta * 0.3),
             'label': 'Initial impulse', 'type': 'momentum'},
            {'price': round(entry + d * atr * 0.3, 6), 'hours': round(tp1_eta * 0.5),
             'label': 'Minor consolidation', 'type': 'consolidation'},
            {'price': round(tp1, 6), 'hours': round(tp1_eta),
             'label': 'TP1 — Move SL to BE', 'type': 'tp1'},
            {'price': round(tp1 + d * atr * 0.2, 6), 'hours': round(tp1_eta + (tp2_eta - tp1_eta) * 0.3),
             'label': 'Continuation', 'type': 'momentum'},
            {'price': round(tp2, 6), 'hours': round(tp2_eta),
             'label': 'TP2 — Move SL to TP1', 'type': 'tp2'},
            {'price': round(tp3, 6), 'hours': round(tp3_eta),
             'label': 'TP3 — Full target', 'type': 'tp3'},
        ]

    def _path_pullback_continuation(self, is_long, entry, tp1, tp2, tp3, atr,
                                     tp1_eta, tp2_eta, tp3_eta, d, pb):
        return [
            {'price': round(entry, 6), 'hours': 0,
             'label': 'ENTRY (OB/FVG zone)', 'type': 'entry'},
            {'price': round(entry - d * pb, 6), 'hours': round(tp1_eta * 0.15),
             'label': 'Brief pullback to retest', 'type': 'pullback'},
            {'price': round(entry + d * atr * 0.15, 6), 'hours': round(tp1_eta * 0.35),
             'label': 'Bounce + momentum building', 'type': 'momentum'},
            {'price': round(entry + d * atr * 0.1, 6), 'hours': round(tp1_eta * 0.5),
             'label': 'Re-accumulation', 'type': 'consolidation'},
            {'price': round(tp1, 6), 'hours': round(tp1_eta),
             'label': 'TP1 — Move SL to BE', 'type': 'tp1'},
            {'price': round(tp1 - d * pb * 0.5, 6), 'hours': round(tp1_eta + (tp2_eta - tp1_eta) * 0.25),
             'label': 'Retest TP1 as support/resistance', 'type': 'consolidation'},
            {'price': round(tp2, 6), 'hours': round(tp2_eta),
             'label': 'TP2 — Move SL to TP1', 'type': 'tp2'},
            {'price': round(tp2 - d * pb * 0.3, 6), 'hours': round(tp2_eta + (tp3_eta - tp2_eta) * 0.3),
             'label': 'Consolidation before final push', 'type': 'consolidation'},
            {'price': round(tp3, 6), 'hours': round(tp3_eta),
             'label': 'TP3 — Full target', 'type': 'tp3'},
        ]

    def _path_sweep_reversal(self, is_long, entry, sl, tp1, tp2, tp3, atr,
                              tp1_eta, tp2_eta, tp3_eta, d, pb):
        # Sweep happened → sharp reversal from entry
        sweep_extreme = round(entry - d * atr * 0.3, 6)  # Where sweep wick goes
        return [
            {'price': sweep_extreme, 'hours': 0,
             'label': 'Sweep wick (stop hunt)', 'type': 'sweep'},
            {'price': round(entry, 6), 'hours': round(tp1_eta * 0.1),
             'label': 'ENTRY — Reversal confirmed', 'type': 'entry'},
            {'price': round(entry + d * atr * 0.5, 6), 'hours': round(tp1_eta * 0.4),
             'label': 'Aggressive reversal impulse', 'type': 'momentum'},
            {'price': round(entry + d * atr * 0.35, 6), 'hours': round(tp1_eta * 0.6),
             'label': 'Brief pause', 'type': 'consolidation'},
            {'price': round(tp1, 6), 'hours': round(tp1_eta),
             'label': 'TP1 — Move SL to BE', 'type': 'tp1'},
            {'price': round(tp1 + d * atr * 0.15, 6), 'hours': round(tp1_eta + (tp2_eta - tp1_eta) * 0.3),
             'label': 'Continuation', 'type': 'momentum'},
            {'price': round(tp2, 6), 'hours': round(tp2_eta),
             'label': 'TP2 — Move SL to TP1', 'type': 'tp2'},
            {'price': round(tp3, 6), 'hours': round(tp3_eta),
             'label': 'TP3 — Full reversal target', 'type': 'tp3'},
        ]

    def _path_range_breakout(self, is_long, entry, tp1, tp2, tp3, atr,
                              tp1_eta, tp2_eta, tp3_eta, d, pb):
        return [
            {'price': round(entry, 6), 'hours': 0,
             'label': 'ENTRY — Range breakout', 'type': 'entry'},
            {'price': round(entry + d * atr * 0.6, 6), 'hours': round(tp1_eta * 0.25),
             'label': 'Explosive breakout candle', 'type': 'momentum'},
            {'price': round(entry + d * atr * 0.3, 6), 'hours': round(tp1_eta * 0.45),
             'label': 'Retest breakout level', 'type': 'pullback'},
            {'price': round(entry + d * atr * 0.5, 6), 'hours': round(tp1_eta * 0.65),
             'label': 'Breakout confirmed', 'type': 'momentum'},
            {'price': round(tp1, 6), 'hours': round(tp1_eta),
             'label': 'TP1 — Move SL to BE', 'type': 'tp1'},
            {'price': round(tp2, 6), 'hours': round(tp2_eta),
             'label': 'TP2 — Measured move', 'type': 'tp2'},
            {'price': round(tp3, 6), 'hours': round(tp3_eta),
             'label': 'TP3 — Extended target', 'type': 'tp3'},
        ]

    def _path_zigzag_grind(self, is_long, entry, tp1, tp2, tp3, atr,
                            tp1_eta, tp2_eta, tp3_eta, d, pb):
        """Choppy/slow grind toward targets."""
        step = abs(tp1 - entry) / 4
        return [
            {'price': round(entry, 6), 'hours': 0,
             'label': 'ENTRY', 'type': 'entry'},
            {'price': round(entry + d * step, 6), 'hours': round(tp1_eta * 0.2),
             'label': 'Slow grind begin', 'type': 'momentum'},
            {'price': round(entry + d * step * 0.5, 6), 'hours': round(tp1_eta * 0.35),
             'label': 'Pullback (zigzag)', 'type': 'pullback'},
            {'price': round(entry + d * step * 2, 6), 'hours': round(tp1_eta * 0.55),
             'label': 'Recovery + push', 'type': 'momentum'},
            {'price': round(entry + d * step * 1.7, 6), 'hours': round(tp1_eta * 0.7),
             'label': 'Another small pullback', 'type': 'pullback'},
            {'price': round(tp1, 6), 'hours': round(tp1_eta),
             'label': 'TP1 — Move SL to BE', 'type': 'tp1'},
            {'price': round(tp1 - d * pb * 0.3, 6), 'hours': round(tp1_eta + (tp2_eta - tp1_eta) * 0.3),
             'label': 'Consolidation zone', 'type': 'consolidation'},
            {'price': round(tp2, 6), 'hours': round(tp2_eta),
             'label': 'TP2', 'type': 'tp2'},
            {'price': round(tp3, 6), 'hours': round(tp3_eta),
             'label': 'TP3', 'type': 'tp3'},
        ]

    # ═══════════════════════════════════════════════════════════
    #  KEY INTERACTIONS
    # ═══════════════════════════════════════════════════════════

    def _generate_interactions(self, is_long: bool, entry: float,
                                tp1: float, tp2: float, tp3: float,
                                key_levels: List[dict]) -> List[dict]:
        """Identify key levels price will interact with on the journey."""
        interactions = []

        if is_long:
            # Levels between entry and TP3
            for level in key_levels:
                p = level.get('price', 0)
                if entry < p < tp3 and p > 0:
                    interactions.append({
                        'price': round(p, 6),
                        'type': level['type'],
                        'description': f"{level['desc']} — expect {'resistance' if is_long else 'support'}"
                    })
        else:
            for level in key_levels:
                p = level.get('price', 0)
                if tp3 < p < entry and p > 0:
                    interactions.append({
                        'price': round(p, 6),
                        'type': level['type'],
                        'description': f"{level['desc']} — expect {'support' if not is_long else 'resistance'}"
                    })

        return interactions[:5]  # Max 5 interactions

    # ═══════════════════════════════════════════════════════════
    #  REASONING
    # ═══════════════════════════════════════════════════════════

    def _generate_reasoning(self, path_type: str, is_long: bool,
                             entry: float, tp1: float, tp2: float, tp3: float,
                             interactions: List[dict],
                             signal_data: dict) -> str:
        """Generate human-readable path reasoning."""
        direction = 'Long' if is_long else 'Short'
        entry_str = f"${entry:,.2f}" if entry > 100 else f"${entry:.4f}"
        tp1_str = f"${tp1:,.2f}" if tp1 > 100 else f"${tp1:.4f}"

        type_desc = {
            'direct_impulse': 'Strong trend momentum expected — direct impulse toward targets',
            'pullback_continuation': f'Price expected to pull back briefly before continuing toward TP1 at {tp1_str}',
            'sweep_reversal': 'Liquidity sweep completed — sharp reversal expected from entry',
            'range_breakout': 'Range breakout imminent — explosive move after break confirmation',
            'zigzag_grind': 'Slow, choppy grind expected — patience required for TPs',
        }

        reasoning = f"{direction} entry at {entry_str}. {type_desc.get(path_type, 'Standard path')}."

        if interactions:
            first = interactions[0]
            reasoning += f" Key interaction at ${first['price']:,.2f} ({first['type']})."

        # Add regime context
        regime = signal_data.get('market_regime', 'unknown')
        if 'trending' in regime:
            reasoning += " Trending market supports faster TP achievement."
        elif 'ranging' in regime:
            reasoning += " Ranging conditions may slow progress — tighter trailing stops recommended."

        return reasoning

    # ═══════════════════════════════════════════════════════════
    #  CONFIDENCE
    # ═══════════════════════════════════════════════════════════

    def _calculate_path_confidence(self, signal_data: dict,
                                    layer_scores: Optional[dict]) -> int:
        """Calculate confidence in the predicted path (0-100)."""
        base = 50

        # Boost for strong signals
        strength = signal_data.get('signal_strength', 0)
        base += min(15, strength * 0.15)

        # Boost for trend alignment
        tf_alignment = signal_data.get('tf_alignment', '0/0')
        try:
            aligned, total = tf_alignment.split('/')
            if int(total) > 0:
                align_ratio = int(aligned) / int(total)
                base += align_ratio * 10
        except (ValueError, ZeroDivisionError):
            pass

        # Boost for model agreement
        agreement = signal_data.get('agreement', 50)
        base += min(10, (agreement - 50) * 0.2)

        # Penalty for high volatility
        atr_pct = signal_data.get('volatility', {}).get('atr_pct', 0.02)
        if atr_pct > 0.05:
            base -= 10
        elif atr_pct > 0.03:
            base -= 5

        # Penalty for counter-trend
        if signal_data.get('signal_type') == 'counter-trend':
            base -= 10

        return max(20, min(90, int(base)))

    # ═══════════════════════════════════════════════════════════
    #  EMPTY PATH
    # ═══════════════════════════════════════════════════════════

    def _empty_path(self) -> dict:
        return {
            'path_type': 'none',
            'waypoints': [],
            'key_interactions': [],
            'path_reasoning': 'No signal — no predicted path',
            'path_confidence': 0,
            'estimated_duration': '0',
            'path_color': '#888888',
        }


# ═══════════════════════════════════════════════════════════════
#  CHART OVERLAY GENERATOR
# ═══════════════════════════════════════════════════════════════

class ChartOverlayGenerator:
    """
    Generates chart overlay data for frontend visualization.
    Includes Order Blocks, FVGs, Liquidity levels, Fibonacci,
    Premium/Discount zones, Volume Profile, and Structural levels.
    """

    def generate(self, signal_data: dict,
                 smc_data: Optional[dict] = None,
                 ict_data: Optional[dict] = None,
                 layer_scores: Optional[dict] = None) -> dict:
        """
        Generate all chart overlay data.

        Returns structured data for frontend rendering.
        """
        entry = signal_data.get('entry', 0) or signal_data.get('price', 0)
        is_long = signal_data.get('signal', 'HOLD') in ('BUY', 'STRONG_BUY')

        overlays = {
            'order_blocks': self._extract_order_blocks(smc_data, layer_scores),
            'fvg_zones': self._extract_fvg_zones(smc_data, layer_scores),
            'liquidity_levels': self._extract_liquidity_levels(signal_data),
            'fibonacci': self._extract_fibonacci(signal_data),
            'premium_discount': self._extract_premium_discount(signal_data),
            'supply_demand': self._extract_supply_demand(signal_data, layer_scores),
            'volume_profile': self._extract_volume_profile(signal_data),
            'structural_levels': self._extract_structural_levels(signal_data),
        }

        return overlays

    def _extract_order_blocks(self, smc_data, layer_scores) -> list:
        """Extract order block zones for chart rendering."""
        obs = []
        if smc_data and isinstance(smc_data, dict):
            for ob in smc_data.get('order_blocks', []):
                obs.append({
                    'type': ob.get('type', 'bullish_ob'),
                    'timeframe': ob.get('tf', '4H'),
                    'top': ob.get('top', 0),
                    'bottom': ob.get('bottom', 0),
                    'grade': ob.get('grade', 'B'),
                    'status': ob.get('status', 'fresh'),
                    'color': 'rgba(0,255,136,0.15)' if 'bullish' in ob.get('type', '') else 'rgba(255,68,68,0.15)',
                })

        # Extract from layer scores if SMC data not directly available
        if not obs and layer_scores:
            for layer in layer_scores.get('layers', []):
                details = layer.get('details', {})
                if isinstance(details, dict):
                    for ob in details.get('order_blocks', []):
                        obs.append(ob)

        return obs

    def _extract_fvg_zones(self, smc_data, layer_scores) -> list:
        """Extract Fair Value Gap zones."""
        fvgs = []
        if smc_data and isinstance(smc_data, dict):
            for fvg in smc_data.get('fvg_zones', []):
                fvgs.append({
                    'type': fvg.get('type', 'bullish_fvg'),
                    'timeframe': fvg.get('tf', '4H'),
                    'top': fvg.get('top', 0),
                    'bottom': fvg.get('bottom', 0),
                    'ce_level': fvg.get('ce', (fvg.get('top', 0) + fvg.get('bottom', 0)) / 2),
                    'filled_pct': fvg.get('filled', 0),
                    'color': 'rgba(255,165,0,0.12)',
                })
        return fvgs

    def _extract_liquidity_levels(self, signal_data) -> list:
        """Extract liquidity levels."""
        levels = []
        liq = signal_data.get('liquidity_targets', {})
        if liq.get('above'):
            levels.append({
                'type': 'bsl', 'price': liq['above'],
                'strength': 'strong', 'status': 'intact',
                'label': '$$$ BSL',
            })
        if liq.get('below'):
            levels.append({
                'type': 'ssl', 'price': liq['below'],
                'strength': 'strong', 'status': 'intact',
                'label': '$$$ SSL',
            })

        # From liquidation clusters
        liq_clusters = signal_data.get('liquidation_clusters', {})
        if liq_clusters:
            if liq_clusters.get('nearest_long_liq'):
                levels.append({
                    'type': 'long_liq', 'price': liq_clusters['nearest_long_liq'],
                    'strength': 'moderate', 'status': 'intact',
                    'label': 'Long Liq Cluster',
                })
            if liq_clusters.get('nearest_short_liq'):
                levels.append({
                    'type': 'short_liq', 'price': liq_clusters['nearest_short_liq'],
                    'strength': 'moderate', 'status': 'intact',
                    'label': 'Short Liq Cluster',
                })

        return levels

    def _extract_fibonacci(self, signal_data) -> dict:
        """Extract Fibonacci retracement levels."""
        mkt = signal_data.get('market_structure', {})
        if not isinstance(mkt, dict):
            return {}

        high = mkt.get('swing_high', 0)
        low = mkt.get('swing_low', 0)

        if not high or not low or high <= low:
            # Estimate from recent price action
            entry = signal_data.get('price', 0)
            atr = signal_data.get('volatility', {}).get('atr_14', entry * 0.02)
            high = entry + atr * 3
            low = entry - atr * 3

        diff = high - low
        levels = []
        for ratio in [0.236, 0.382, 0.5, 0.618, 0.786]:
            level_price = high - diff * ratio
            levels.append({'ratio': ratio, 'price': round(level_price, 6)})

        golden_pocket_top = round(high - diff * 0.618, 6)
        golden_pocket_bottom = round(high - diff * 0.65, 6)

        return {
            'swing_high': round(high, 6),
            'swing_low': round(low, 6),
            'levels': levels,
            'golden_pocket': {'top': golden_pocket_top, 'bottom': golden_pocket_bottom},
        }

    def _extract_premium_discount(self, signal_data) -> dict:
        """Extract Premium/Discount zones."""
        mkt = signal_data.get('market_structure', {})
        if not isinstance(mkt, dict):
            return {}

        high = mkt.get('swing_high', 0)
        low = mkt.get('swing_low', 0)

        if not high or not low or high <= low:
            entry = signal_data.get('price', 0)
            atr = signal_data.get('volatility', {}).get('atr_14', entry * 0.02)
            high = entry + atr * 3
            low = entry - atr * 3

        equilibrium = (high + low) / 2
        current_price = signal_data.get('price', 0)
        zone = 'premium' if current_price > equilibrium else 'discount'

        return {
            'swing_high': round(high, 6),
            'swing_low': round(low, 6),
            'equilibrium': round(equilibrium, 6),
            'current_zone': zone,
        }

    def _extract_supply_demand(self, signal_data, layer_scores) -> list:
        """Extract supply and demand zones."""
        zones = []
        # Extract from layer scores if available
        if layer_scores:
            for layer in layer_scores.get('layers', []):
                details = layer.get('details', {})
                if isinstance(details, dict):
                    for sd in details.get('supply_demand', []):
                        zones.append(sd)
        return zones

    def _extract_volume_profile(self, signal_data) -> dict:
        """Extract Volume Profile data (POC, VAH, VAL)."""
        liq = signal_data.get('liquidity_targets', {})
        poc = liq.get('poc', 0)

        if poc:
            entry = signal_data.get('price', 0)
            atr = signal_data.get('volatility', {}).get('atr_14', entry * 0.02)
            return {
                'poc': round(poc, 6),
                'vah': round(poc + atr * 0.8, 6),
                'val': round(poc - atr * 0.8, 6),
            }
        return {}

    def _extract_structural_levels(self, signal_data) -> dict:
        """Extract structural price levels (PDH, PDL, PWH, PWL)."""
        # These would come from multi-timeframe data
        mkt = signal_data.get('market_structure', {})
        entry = signal_data.get('price', 0)
        atr = signal_data.get('volatility', {}).get('atr_14', entry * 0.02)

        return {
            'pdh': round(mkt.get('swing_high', entry + atr * 2), 6),
            'pdl': round(mkt.get('swing_low', entry - atr * 2), 6),
        }


# ═══════════════════════════════════════════════════════════════
#  MODULE-LEVEL SINGLETONS
# ═══════════════════════════════════════════════════════════════

_path_predictor = None
_overlay_generator = None


def get_path_predictor() -> PricePathPredictor:
    global _path_predictor
    if _path_predictor is None:
        _path_predictor = PricePathPredictor()
    return _path_predictor


def get_overlay_generator() -> ChartOverlayGenerator:
    global _overlay_generator
    if _overlay_generator is None:
        _overlay_generator = ChartOverlayGenerator()
    return _overlay_generator
