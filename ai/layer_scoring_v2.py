"""
NexusAI v5.0 — 20-Layer Institutional Scoring Orchestrator
============================================================
Replaces the 10-layer system with a 20-layer INSTITUTIONAL framework.

Score System:
  ● CRITICAL layers (L1 SMC, L2 ICT, L8 Volume, L9 Derivatives): ±2
  ● All other layers: ±1
  ● Max possible score: ±24 (4×2 + 16×1)
  ● Signal thresholds: ±10 to publish, ±14 for STRONG

Signal Thresholds:
  ≥ +14  → STRONG_LONG   (90%+ confidence)
  +10-13 → LONG           (75-89% confidence)
  +7-9   → WATCHLIST_LONG (60-74%, NOT published)
  -6 to +6 → NO_SIGNAL
  -7 to -9 → WATCHLIST_SHORT
  -10 to -13 → SHORT
  ≤ -14  → STRONG_SHORT

Integrates:
  - Phase 2 engines: SMC (smc_engine.py), ICT (ict_engine.py)
  - Existing v1 layers: Market Structure, S&R, Indicators, Patterns,
                         Volume, Derivatives, On-Chain, Fundamentals,
                         Macro, Sentiment
  - NEW layers 15-20: Cycles, Manipulation, Game Theory, Quantitative,
                       Institutional Flows, Proprietary Synthesis
"""

import numpy as np
import time
from datetime import datetime, timezone

# Import Phase 2 engines
try:
    from smc_engine import SMCAnalyzer
except ImportError:
    SMCAnalyzer = None

try:
    from ict_engine import ICTAnalyzer
except ImportError:
    ICTAnalyzer = None

# Import Phase 3 engines
try:
    from wyckoff_engine import WyckoffAnalyzer
except ImportError:
    WyckoffAnalyzer = None

try:
    from pattern_engine import PatternAnalyzer
except ImportError:
    PatternAnalyzer = None

# Import Phase 4 engines
try:
    from volume_engine import VolumeOrderFlowAnalyzer
except ImportError:
    VolumeOrderFlowAnalyzer = None

try:
    from derivatives_engine import DerivativesAnalyzer
except ImportError:
    DerivativesAnalyzer = None

# Import Phase 5 engines
try:
    from sr_engine import SupportResistanceAnalyzer
except ImportError:
    SupportResistanceAnalyzer = None

try:
    from onchain_engine import OnChainAnalyzer
except ImportError:
    OnChainAnalyzer = None

# Import Phase 6 engines
try:
    from market_structure_engine import MarketStructureAnalyzer
except ImportError:
    MarketStructureAnalyzer = None

try:
    from macro_engine import MacroCorrelationsAnalyzer
except ImportError:
    MacroCorrelationsAnalyzer = None

try:
    from sentiment_engine import SentimentAnalyzer
except ImportError:
    SentimentAnalyzer = None

# Import Phase 7 engines
try:
    from technical_engine import TechnicalIndicatorsAnalyzer
except ImportError:
    TechnicalIndicatorsAnalyzer = None

try:
    from fundamentals_engine import FundamentalsAnalyzer
except ImportError:
    FundamentalsAnalyzer = None

try:
    from manipulation_engine import ManipulationDetector
except ImportError:
    ManipulationDetector = None

# Import Phase 8 engines
try:
    from time_cycles_engine import TimeCyclesAnalyzer
except ImportError:
    TimeCyclesAnalyzer = None

try:
    from game_theory_engine import GameTheoryAnalyzer
except ImportError:
    GameTheoryAnalyzer = None

try:
    from quantitative_engine import QuantitativeAnalyzer
except ImportError:
    QuantitativeAnalyzer = None

try:
    from institutional_engine import InstitutionalFlowsAnalyzer
except ImportError:
    InstitutionalFlowsAnalyzer = None

try:
    from synthesis_engine import ProprietarySynthesisAnalyzer
except ImportError:
    ProprietarySynthesisAnalyzer = None

try:
    from options_engine import OptionsFlowAnalyzer
except ImportError:
    OptionsFlowAnalyzer = None

# Import existing v1 layer scoring
try:
    from layer_scoring import (
        score_layer_1_market_structure,
        score_layer_2_support_resistance,
        score_layer_3_technical_indicators,
        score_layer_4_patterns,
        score_layer_5_volume_orderflow,
        score_layer_6_derivatives,
        score_layer_7_onchain,
        score_layer_8_fundamentals,
        score_layer_9_macro,
        score_layer_10_sentiment,
    )
except ImportError:
    print("[layer_scoring_v2] WARNING: Could not import v1 layer_scoring")


# ═══════════════════════════════════════════════════════════════
#  CONFIGURATION
# ═══════════════════════════════════════════════════════════════

LAYER_CONFIG = {
    1:  {'name': 'Smart Money Concepts (SMC)',   'weight': 'CRITICAL',  'max_score': 2},
    2:  {'name': 'ICT Concepts',                 'weight': 'CRITICAL',  'max_score': 2},
    3:  {'name': 'Wyckoff Analysis',             'weight': 'HIGH',      'max_score': 1},
    4:  {'name': 'Market Structure (Multi-TF)',   'weight': 'HIGH',      'max_score': 1},
    5:  {'name': 'S&R / Supply-Demand / Fib',    'weight': 'HIGH',      'max_score': 1},
    6:  {'name': 'Technical Indicators',          'weight': 'STANDARD',  'max_score': 1},
    7:  {'name': 'Candlestick & Chart Patterns',  'weight': 'STANDARD',  'max_score': 1},
    8:  {'name': 'Volume & Order Flow',           'weight': 'CRITICAL',  'max_score': 2},
    9:  {'name': 'Derivatives & Funding',         'weight': 'CRITICAL',  'max_score': 2},
    10: {'name': 'Options Flow',                  'weight': 'HIGH',      'max_score': 1},
    11: {'name': 'Advanced On-Chain',             'weight': 'HIGH',      'max_score': 1},
    12: {'name': 'Fundamentals & News',           'weight': 'STANDARD',  'max_score': 1},
    13: {'name': 'Macro & Correlations',          'weight': 'HIGH',      'max_score': 1},
    14: {'name': 'Sentiment',                     'weight': 'STANDARD',  'max_score': 1},
    15: {'name': 'Time Cycles',                   'weight': 'STANDARD',  'max_score': 1},
    16: {'name': 'Manipulation Detection',        'weight': 'HIGH',      'max_score': 1},
    17: {'name': 'Game Theory & Behavioral',      'weight': 'STANDARD',  'max_score': 1},
    18: {'name': 'Quantitative & Statistical',    'weight': 'STANDARD',  'max_score': 1},
    19: {'name': 'Institutional Flows',           'weight': 'STANDARD',  'max_score': 1},
    20: {'name': 'Proprietary Synthesis',         'weight': 'STANDARD',  'max_score': 1},
}

MAX_SCORE = sum(cfg['max_score'] for cfg in LAYER_CONFIG.values())  # 24

SIGNAL_THRESHOLDS = {
    'STRONG_LONG':    14,
    'LONG':           10,
    'WATCHLIST_LONG':  7,
    'NO_SIGNAL_HIGH':  6,
    'NO_SIGNAL_LOW':  -6,
    'WATCHLIST_SHORT': -7,
    'SHORT':          -10,
    'STRONG_SHORT':   -14,
}

MIN_CONFIDENCE_PCT = 75  # V5.0 Rule R12
MIN_VOLUME_24H_USD = 10_000_000  # V5.0 Rule R15


# ═══════════════════════════════════════════════════════════════
#  V2 LAYER RESULT (supports ±2 for CRITICAL layers)
# ═══════════════════════════════════════════════════════════════

class LayerResultV2:
    """Result from a single V5.0 analysis layer."""

    def __init__(self, layer_num, name, score, reasoning, weight='STANDARD',
                 details=None):
        max_score = LAYER_CONFIG.get(layer_num, {}).get('max_score', 1)
        self.layer_num = layer_num
        self.name = name
        self.score = max(-max_score, min(max_score, score))
        self.max_score = max_score
        self.weight = weight
        self.reasoning = reasoning
        self.details = details or {}

    def to_dict(self):
        abs_score = abs(self.score)
        if abs_score == 0:
            label = 'NEUTRAL'
            icon = '➖'
        elif self.score > 0:
            label = 'STRONGLY BULLISH' if abs_score == 2 else 'BULLISH'
            icon = '🟢' if abs_score == 1 else '✅'
        else:
            label = 'STRONGLY BEARISH' if abs_score == 2 else 'BEARISH'
            icon = '🔴' if abs_score == 1 else '❌'

        return {
            'layer': self.layer_num,
            'name': self.name,
            'score': self.score,
            'max_score': self.max_score,
            'weight': self.weight,
            'label': label,
            'icon': icon,
            'reasoning': self.reasoning,
            'details': self.details,
        }


# ═══════════════════════════════════════════════════════════════
#  LAYER SCORING FUNCTIONS (Layers 15-20 — New in V5.0)
# ═══════════════════════════════════════════════════════════════

def score_layer_15_cycles(pred_data):
    """
    LAYER 15: TIME CYCLES (Weight: STANDARD, ±1)
    Halving cycle, weekly/monthly tendencies, quarterly seasonality.
    """
    now = datetime.now(timezone.utc)
    score = 0
    reasons = []

    # ── Bitcoin Halving Cycle ──
    # Last halving: April 19, 2024
    last_halving = datetime(2024, 4, 19, tzinfo=timezone.utc)
    next_halving = datetime(2028, 4, 1, tzinfo=timezone.utc)  # estimated
    days_since = (now - last_halving).days
    total_cycle = (next_halving - last_halving).days

    cycle_pct = days_since / total_cycle * 100
    if 180 < days_since < 540:
        # 6-18 months after halving = historically bullish
        score += 1
        reasons.append(f'Post-halving bullish window (Day {days_since}, {cycle_pct:.0f}% through cycle)')
    elif days_since > 900:
        # Late cycle (bear market risk)
        reasons.append(f'Late halving cycle (Day {days_since}) — historically risk zone')

    # ── Day of Week Tendencies ──
    # Based on historical crypto data:
    # Monday: Dip (accumulation after weekend)
    # Tuesday-Wednesday: Often continuation or reversal
    # Thursday: Big moves (US data releases)
    # Friday: Profit-taking before weekend
    # Saturday-Sunday: Low vol, easy manipulation
    day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    day = now.weekday()
    day_quality = {
        0: ('moderate', 'Monday — potential dip/accumulation'),
        1: ('good', 'Tuesday — historically bullish'),
        2: ('good', 'Wednesday — mid-week moves'),
        3: ('good', 'Thursday — data releases, big moves'),
        4: ('moderate', 'Friday — weekend positioning'),
        5: ('poor', 'Saturday — low volume, manipulation risk'),
        6: ('poor', 'Sunday — low volume, CME gap risk'),
    }
    quality, desc = day_quality.get(day, ('unknown', ''))
    if quality == 'poor':
        reasons.append(f'{desc} — avoid trading')
    else:
        reasons.append(desc)

    # ── Monthly Seasonality ──
    month = now.month
    # Historical crypto seasonal tendencies:
    bullish_months = {1: 'January (new year effect)', 4: 'April (post-Q1)',
                      7: 'July (summer rally)', 10: 'October (Q4 start)',
                      11: 'November (historically strongest)', 12: 'December (year-end)'}
    bearish_months = {5: 'May (sell in May)', 6: 'June (summer lull)',
                      8: 'August (summer doldrums)', 9: 'September (historically weakest)'}
    if month in bullish_months:
        reasons.append(f'Seasonal bullish: {bullish_months[month]}')
        if score == 0:
            score = 1
    elif month in bearish_months:
        reasons.append(f'Seasonal bearish: {bearish_months[month]}')
        if score == 0:
            score = -1

    # ── Quarter timing ──
    quarter_end_months = {3, 6, 9, 12}
    day_of_month = now.day
    if month in quarter_end_months and day_of_month >= 25:
        reasons.append('Quarter-end rebalancing risk')

    reasoning = '; '.join(reasons) if reasons else 'No cycle signals'
    return LayerResultV2(15, 'Time Cycles', score, reasoning, 'STANDARD', {
        'halving_day': days_since,
        'cycle_pct': round(cycle_pct, 1),
        'day_of_week': day_names[day],
        'day_quality': quality,
        'month': now.strftime('%B'),
    })


def score_layer_16_manipulation(pred_data, live_data=None):
    """
    LAYER 16: MANIPULATION DETECTION (Weight: HIGH, ±1)
    Stop hunt, spoofing, pump/dump, weekend trap.
    """
    score = 0
    reasons = []
    manipulation_detected = False

    now = datetime.now(timezone.utc)

    # ── Stop Hunt Detection ──
    # Price wicked below recent lows then reversed
    mkt_struct = pred_data.get('market_structure', {}) or {}
    has_sweep = False
    for reason in pred_data.get('key_reasons', []):
        if 'sweep' in reason.lower() or 'stop hunt' in reason.lower():
            has_sweep = True
            reasons.append('Liquidity sweep / stop hunt detected')
            break

    # ── Weekend Trap ──
    if now.weekday() >= 5:  # Saturday or Sunday
        vol_ratio = pred_data.get('volume_ratio', 1.0)
        if isinstance(vol_ratio, (int, float)) and vol_ratio < 0.5:
            manipulation_detected = True
            reasons.append('Weekend low-vol trap risk — easy to manipulate')

    # ── Pump-and-Dump Detection ──
    # Sudden price spike (>5%) followed by reversal
    tf_breakdown = pred_data.get('timeframe_breakdown', [])
    for tf in tf_breakdown:
        if tf.get('tf') == '1h':
            if tf.get('trend') == 'bullish' and tf.get('strength') == 'strong':
                # Check if volume is abnormally high
                vol_ratio = pred_data.get('volume_ratio', 1.0)
                if isinstance(vol_ratio, (int, float)) and vol_ratio > 3.0:
                    reasons.append('Abnormally high volume on impulse — possible P&D')
                    manipulation_detected = True

    # ── Spoofing Analysis (from orderbook data) ──
    if live_data and isinstance(live_data, dict):
        deep_book = live_data.get('deep_orderbook') or {}
        if isinstance(deep_book, dict):
            bid_walls = deep_book.get('bid_walls', [])
            ask_walls = deep_book.get('ask_walls', [])
            # Large walls that appeared recently could be spoofing
            if len(bid_walls) > 2 and len(ask_walls) > 2:
                reasons.append('Multiple order walls on both sides — possible spoofing')
                manipulation_detected = True

    # ── Score: Manipulation detected = NEUTRAL to warn, not directional ──
    if manipulation_detected:
        score = 0  # Manipulation = don't trade, not a direction signal
        reasons.append('⚠️ Manipulation Risk — proceed with extreme caution')
    elif has_sweep:
        # Completed sweep = post-manipulation, can trade the reverse
        score = 0  # Neutral — the SMC/ICT layers handle sweep signals
        reasons.append('Post-sweep environment — ICT/SMC layers have the edge here')

    reasoning = '; '.join(reasons) if reasons else 'No manipulation detected — clean price action'
    return LayerResultV2(16, 'Manipulation Detection', score, reasoning, 'HIGH', {
        'manipulation_detected': manipulation_detected,
        'has_sweep': has_sweep,
        'is_weekend': now.weekday() >= 5,
    })


def score_layer_17_game_theory(pred_data, live_data=None):
    """
    LAYER 17: GAME THEORY & BEHAVIORAL (Weight: STANDARD, ±1)
    Pain trade, herding, reflexivity, crowded positioning.
    """
    score = 0
    reasons = []

    # ── Pain Trade Analysis ──
    # The pain trade = opposite of consensus (market punishes the majority)
    ls_ratio = pred_data.get('long_short_ratio') or pred_data.get('longShortRatio') or {}
    if isinstance(ls_ratio, dict):
        ratio = ls_ratio.get('ratio', 1.0)
        crowded = ls_ratio.get('crowded', 'balanced')
        if crowded == 'longs' or (isinstance(ratio, (int, float)) and ratio > 2.0):
            score = -1  # Pain trade = shorts profit when longs crowded
            reasons.append(f'Pain trade SHORT: longs overcrowded (L/S={ratio:.2f})')
        elif crowded == 'shorts' or (isinstance(ratio, (int, float)) and ratio < 0.5):
            score = 1  # Pain trade = longs profit when shorts crowded
            reasons.append(f'Pain trade LONG: shorts overcrowded (L/S={ratio:.2f})')
        else:
            reasons.append(f'L/S ratio balanced ({ratio:.2f}) — no pain trade setup')

    # ── Herding Detection ──
    # Extreme Fear & Greed + Extreme L/S + Extreme Funding = herding
    funding = pred_data.get('funding_rate') or pred_data.get('fundingRate', 0)
    if funding and isinstance(funding, (int, float)):
        if abs(funding) > 0.001:
            herding_dir = 'long' if funding > 0 else 'short'
            reasons.append(f'Herding detected ({herding_dir} side, funding={funding * 100:.3f}%)')

    # ── Reflexivity Detection ──
    # Positive feedback loop: price rises → more longs → price rises more → leverage builds
    oi_data = pred_data.get('open_interest') or pred_data.get('openInterest') or {}
    if isinstance(oi_data, dict):
        oi_change = oi_data.get('change_1h_pct', 0)
        if isinstance(oi_change, (int, float)) and oi_change > 5:
            reasons.append(f'Reflexivity risk: OI spiking +{oi_change:.1f}% — overleveraged')
            if score > 0:
                score = 0  # Reduce conviction — overleverage = risk

    reasoning = '; '.join(reasons) if reasons else 'No game theory edge'
    return LayerResultV2(17, 'Game Theory & Behavioral', score, reasoning, 'STANDARD', {
        'pain_trade_direction': 'short' if score < 0 else 'long' if score > 0 else 'none',
        'ls_ratio': ls_ratio.get('ratio', 1.0) if isinstance(ls_ratio, dict) else 1.0,
        'overleveraged': isinstance(oi_data, dict) and isinstance(oi_data.get('change_1h_pct'), (int, float)) and oi_data.get('change_1h_pct', 0) > 5,
    })


def score_layer_18_quantitative(pred_data, df=None):
    """
    LAYER 18: QUANTITATIVE & STATISTICAL (Weight: STANDARD, ±1)
    Z-score, mean reversion, volatility regime, Kelly criterion.
    """
    score = 0
    reasons = []
    price = pred_data.get('price', 0)

    # ── Z-Score from 20-period mean ──
    z_score = None
    if df is not None and len(df) >= 20:
        closes = df['close'].values.astype(float)
        mean_20 = np.mean(closes[-20:])
        std_20 = np.std(closes[-20:])
        if std_20 > 0:
            z_score = (closes[-1] - mean_20) / std_20
            if z_score > 2.0:
                score = -1  # > 2 std devs = mean reversion SHORT
                reasons.append(f'Z-score {z_score:.2f} (>2.0) — extreme overbought, mean reversion SHORT')
            elif z_score > 1.5:
                reasons.append(f'Z-score {z_score:.2f} — moderately extended up')
            elif z_score < -2.0:
                score = 1  # < -2 std devs = mean reversion LONG
                reasons.append(f'Z-score {z_score:.2f} (<-2.0) — extreme oversold, mean reversion LONG')
            elif z_score < -1.5:
                reasons.append(f'Z-score {z_score:.2f} — moderately extended down')
            else:
                reasons.append(f'Z-score {z_score:.2f} — within normal range')

    # ── ATR Percentile ──
    if df is not None and len(df) >= 100:
        highs = df['high'].values.astype(float)
        lows = df['low'].values.astype(float)
        closes = df['close'].values.astype(float)

        # True Range
        tr_series = np.maximum(
            highs[1:] - lows[1:],
            np.maximum(np.abs(highs[1:] - closes[:-1]),
                       np.abs(lows[1:] - closes[:-1]))
        )

        current_atr = np.mean(tr_series[-14:])
        historical_atrs = [np.mean(tr_series[max(0, i - 14):i]) for i in range(14, len(tr_series))]
        if historical_atrs:
            atr_pctile = np.percentile(historical_atrs, [25, 50, 75])
            if current_atr > atr_pctile[2]:
                reasons.append(f'ATR in upper quartile — high volatility regime')
            elif current_atr < atr_pctile[0]:
                reasons.append(f'ATR in lower quartile — low vol, squeeze possible')

    # ── Distance from 200 EMA ──
    if df is not None and len(df) >= 200:
        closes = df['close'].values.astype(float)
        ema_200 = _ema(closes, 200)
        if ema_200 > 0:
            dist_pct = (closes[-1] - ema_200) / ema_200 * 100
            if dist_pct > 20:
                reasons.append(f'{dist_pct:.1f}% above 200 EMA — historically extended')
                if score == 0:
                    score = -1
            elif dist_pct < -20:
                reasons.append(f'{dist_pct:.1f}% below 200 EMA — historically undervalued')
                if score == 0:
                    score = 1
            else:
                reasons.append(f'{dist_pct:.1f}% from 200 EMA')

    if not reasons:
        reasons.append('Insufficient data for quantitative analysis')

    reasoning = '; '.join(reasons)
    return LayerResultV2(18, 'Quantitative & Statistical', score, reasoning, 'STANDARD', {
        'z_score': round(z_score, 3) if z_score is not None else None,
    })


def score_layer_19_institutional(pred_data, live_data=None):
    """
    LAYER 19: INSTITUTIONAL FLOWS (Weight: STANDARD, ±1)
    ETF flows, OTC desk activity, stablecoin supply, CME basis.
    NOTE: Limited without premium data sources.
    """
    score = 0
    reasons = []

    # ── Stablecoin Supply as Proxy for Institutional Buying ──
    # If stablecoin supply (USDT, USDC) is increasing → dry powder = bullish
    # This is estimated from general market observations
    reasons.append('ETF flow data: Requires SoSoValue API (not integrated)')
    reasons.append('OTC desk data: Requires Kaiko/Genesis API (not integrated)')

    # ── CME BTC Futures Basis ──
    # If CME futures trade at premium to spot → institutional demand
    # This is partially captured by L9 (derivatives) through funding rate
    funding = pred_data.get('funding_rate') or pred_data.get('fundingRate', 0)
    if isinstance(funding, (int, float)):
        if funding > 0.0005:
            reasons.append('Positive basis suggests institutional demand (bullish)')
            score = 1
        elif funding < -0.001:
            reasons.append('Negative basis suggests institutional distribution (bearish)')
            score = -1

    reasoning = '; '.join(reasons) if reasons else 'Institutional data limited — APIs not integrated'
    return LayerResultV2(19, 'Institutional Flows', score, reasoning, 'STANDARD', {
        'etf_data': 'NOT_AVAILABLE',
        'otc_data': 'NOT_AVAILABLE',
        'note': 'Full institutional data requires SoSoValue, Kaiko, and CME API',
    })


def score_layer_20_proprietary(all_layers, pred_data):
    """
    LAYER 20: PROPRIETARY SYNTHESIS (Weight: STANDARD, ±1)
    Cross-layer confluence analysis, anomaly detection, signal consistency.
    """
    score = 0
    reasons = []

    if not all_layers:
        return LayerResultV2(20, 'Proprietary Synthesis', 0, 'No layers to synthesize', 'STANDARD')

    # ── Cross-Layer Confluence ──
    bullish_layers = [l for l in all_layers if l.score > 0]
    bearish_layers = [l for l in all_layers if l.score < 0]

    # Check if CRITICAL layers agree
    critical_layers = [l for l in all_layers if l.weight == 'CRITICAL']
    critical_bullish = sum(1 for l in critical_layers if l.score > 0)
    critical_bearish = sum(1 for l in critical_layers if l.score < 0)

    if critical_bullish >= 3:
        score = 1
        reasons.append(f'{critical_bullish}/4 CRITICAL layers bullish — strong smart money consensus')
    elif critical_bearish >= 3:
        score = -1
        reasons.append(f'{critical_bearish}/4 CRITICAL layers bearish — strong smart money consensus')

    # ── Anomaly: Critical vs Standard conflict ──
    standard_bullish = sum(1 for l in all_layers if l.score > 0 and l.weight != 'CRITICAL')
    standard_bearish = sum(1 for l in all_layers if l.score < 0 and l.weight != 'CRITICAL')

    if critical_bullish >= 3 and standard_bearish > standard_bullish + 3:
        reasons.append('⚠️ ANOMALY: Smart money bullish but standard metrics bearish — possible manipulation')
    elif critical_bearish >= 3 and standard_bullish > standard_bearish + 3:
        reasons.append('⚠️ ANOMALY: Smart money bearish but standard metrics bullish — possible distribution')

    # ── Signal Consistency with ML ──
    ml_signal = pred_data.get('signal', 'HOLD')
    ml_confidence = pred_data.get('confidence', 50)
    layer_direction = 'LONG' if len(bullish_layers) > len(bearish_layers) else 'SHORT' if len(bearish_layers) > len(bullish_layers) else 'NONE'

    if ml_signal in ('BUY', 'STRONG_BUY') and layer_direction == 'LONG':
        reasons.append(f'ML model confirms LONG ({ml_confidence:.0f}% confidence)')
    elif ml_signal in ('SELL', 'STRONG_SELL') and layer_direction == 'SHORT':
        reasons.append(f'ML model confirms SHORT ({ml_confidence:.0f}% confidence)')
    elif ml_signal in ('BUY', 'STRONG_BUY') and layer_direction == 'SHORT':
        reasons.append(f'⚠️ ML model contradicts layers (ML=LONG, Layers=SHORT)')
    elif ml_signal in ('SELL', 'STRONG_SELL') and layer_direction == 'LONG':
        reasons.append(f'⚠️ ML model contradicts layers (ML=SHORT, Layers=LONG)')

    reasoning = '; '.join(reasons) if reasons else 'Insufficient cross-layer data'
    return LayerResultV2(20, 'Proprietary Synthesis', score, reasoning, 'STANDARD', {
        'critical_consensus': f'{critical_bullish} bull / {critical_bearish} bear',
        'ml_agreement': ml_signal == layer_direction or (
            ml_signal in ('BUY', 'STRONG_BUY') and layer_direction == 'LONG') or (
            ml_signal in ('SELL', 'STRONG_SELL') and layer_direction == 'SHORT'),
    })


# ═══════════════════════════════════════════════════════════════
#  HELPER: Exponential Moving Average
# ═══════════════════════════════════════════════════════════════

def _ema(data, period):
    """Compute the latest EMA value."""
    if len(data) < period:
        return np.mean(data) if len(data) > 0 else 0
    multiplier = 2 / (period + 1)
    ema_val = np.mean(data[:period])
    for val in data[period:]:
        ema_val = (val - ema_val) * multiplier + ema_val
    return ema_val


# ═══════════════════════════════════════════════════════════════
#  V1 → V2 LAYER ADAPTER
# ═══════════════════════════════════════════════════════════════

def _adapt_v1_layer(v1_result, new_layer_num, new_name, new_weight='STANDARD'):
    """Convert a v1 LayerResult (±1) to a V2 LayerResultV2."""
    v1_dict = v1_result.to_dict()
    return LayerResultV2(
        layer_num=new_layer_num,
        name=new_name,
        score=v1_dict['score'],  # Already ±1
        reasoning=v1_dict['reasoning'],
        weight=new_weight,
        details=v1_dict.get('details', {}),
    )


def _adapt_v1_layer_critical(v1_result, new_layer_num, new_name):
    """
    Upgrade v1 layer ±1 → v2 CRITICAL ±2.
    Maps the v1 score: +1 → +1 (moderate), 0 → 0, -1 → -1 (moderate).
    Full ±2 scores require the dedicated v5.0 engine (Phase 4+).
    """
    v1_dict = v1_result.to_dict()
    return LayerResultV2(
        layer_num=new_layer_num,
        name=new_name,
        score=v1_dict['score'],  # ±1 range (will get ±2 from dedicated engines)
        reasoning=v1_dict['reasoning'] + ' [v1 adapter — limited to ±1 until v5.0 engine integrated]',
        weight='CRITICAL',
        details=v1_dict.get('details', {}),
    )


# ═══════════════════════════════════════════════════════════════
#  PLACEHOLDER LAYERS (Layer 10 — Future Engine)
# ═══════════════════════════════════════════════════════════════

def _placeholder_layer(layer_num, name, weight, reason='Engine not yet integrated'):
    """Create a neutral placeholder for layers without engines yet."""
    return LayerResultV2(layer_num, name, 0, reason, weight, {
        'status': 'PLACEHOLDER',
        'note': f'Requires dedicated engine (Phase 3-6 of v5.0 roadmap)',
    })


# ═══════════════════════════════════════════════════════════════
#  MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════

def compute_all_layer_scores_v2(pred_data, fear_greed=None, news=None, df=None,
                                 live_data=None, symbol=None):
    """
    Run ALL 20 analysis layers and compute the V5.0 institutional score.

    Args:
        pred_data: Output from predict_v2 (dict with ML predictions + features)
        fear_greed: Fear & Greed index data
        news: News data from news_engine
        df: DataFrame of OHLCV data (for quantitative analysis)
        live_data: Output from fetch_all_live_data (derivatives/orderbook)
        symbol: Trading pair symbol (e.g., 'BTCUSDT')

    Returns:
        dict with 20-layer breakdown, scores, signal, and trading params
    """
    layers = []
    sym = symbol or pred_data.get('symbol', 'UNKNOWN')

    # ════════════════════════════════════════════
    # LAYER 1: SMC (CRITICAL ±2) — Phase 2 Engine
    # ════════════════════════════════════════════
    if SMCAnalyzer is not None:
        try:
            smc = SMCAnalyzer(sym)
            smc_result = smc.analyze()
            layer_1 = LayerResultV2(
                1, 'Smart Money Concepts (SMC)',
                smc_result.get('score', 0),
                smc_result.get('reasoning', 'SMC analysis complete'),
                'CRITICAL',
                smc_result,
            )
        except Exception as e:
            layer_1 = _placeholder_layer(1, 'Smart Money Concepts (SMC)', 'CRITICAL',
                                         f'SMC engine error: {str(e)[:80]}')
    else:
        layer_1 = _placeholder_layer(1, 'Smart Money Concepts (SMC)', 'CRITICAL',
                                     'SMC engine not loaded')
    layers.append(layer_1)

    # ════════════════════════════════════════════
    # LAYER 2: ICT (CRITICAL ±2) — Phase 2 Engine
    # ════════════════════════════════════════════
    if ICTAnalyzer is not None:
        try:
            ict = ICTAnalyzer(sym)
            ict_result = ict.analyze()
            layer_2 = LayerResultV2(
                2, 'ICT Concepts',
                ict_result.get('score', 0),
                ict_result.get('reasoning', 'ICT analysis complete'),
                'CRITICAL',
                ict_result,
            )
        except Exception as e:
            layer_2 = _placeholder_layer(2, 'ICT Concepts', 'CRITICAL',
                                         f'ICT engine error: {str(e)[:80]}')
    else:
        layer_2 = _placeholder_layer(2, 'ICT Concepts', 'CRITICAL',
                                     'ICT engine not loaded')
    layers.append(layer_2)

    # ════════════════════════════════════════════
    # LAYER 3: Wyckoff (HIGH ±1) — Phase 3 Engine
    # ════════════════════════════════════════════
    if WyckoffAnalyzer is not None:
        try:
            wyck = WyckoffAnalyzer(sym)
            wyck_result = wyck.analyze()
            layer_3 = LayerResultV2(
                3, 'Wyckoff Analysis',
                wyck_result.get('score', 0),
                wyck_result.get('reasoning', 'Wyckoff analysis complete'),
                'HIGH',
                wyck_result,
            )
        except Exception as e:
            layer_3 = _placeholder_layer(3, 'Wyckoff Analysis', 'HIGH',
                                         f'Wyckoff engine error: {str(e)[:80]}')
    else:
        layer_3 = _placeholder_layer(3, 'Wyckoff Analysis', 'HIGH',
                                     'Wyckoff engine not loaded')
    layers.append(layer_3)

    # ════════════════════════════════════════════
    # LAYER 4: Market Structure (HIGH ±1) — Phase 6 Engine
    # ════════════════════════════════════════════
    if MarketStructureAnalyzer is not None:
        try:
            ms_eng = MarketStructureAnalyzer(sym)
            ms_result = ms_eng.analyze()
            layer_4 = LayerResultV2(
                4, 'Market Structure (Multi-TF)',
                ms_result.get('score', 0),
                ms_result.get('reasoning', 'Market structure analysis complete'),
                'HIGH',
                ms_result,
            )
        except Exception as e:
            layer_4 = _placeholder_layer(4, 'Market Structure', 'HIGH',
                                         f'Structure engine error: {str(e)[:80]}')
    else:
        try:
            v1_l1 = score_layer_1_market_structure(pred_data, df)
            layer_4 = _adapt_v1_layer(v1_l1, 4, 'Market Structure (Multi-TF)', 'HIGH')
        except Exception as e:
            layer_4 = _placeholder_layer(4, 'Market Structure', 'HIGH',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_4)

    # ════════════════════════════════════════════
    # LAYER 5: S&R / Supply-Demand / Fib (HIGH ±1) — Phase 5 Engine
    # ════════════════════════════════════════════
    if SupportResistanceAnalyzer is not None:
        try:
            sr_eng = SupportResistanceAnalyzer(sym)
            sr_result = sr_eng.analyze()
            layer_5 = LayerResultV2(
                5, 'S&R / Supply-Demand / Fib',
                sr_result.get('score', 0),
                sr_result.get('reasoning', 'S&R analysis complete'),
                'HIGH',
                sr_result,
            )
        except Exception as e:
            layer_5 = _placeholder_layer(5, 'S&R / Supply-Demand / Fib', 'HIGH',
                                         f'S&R engine error: {str(e)[:80]}')
    else:
        try:
            v1_l2 = score_layer_2_support_resistance(pred_data, df)
            layer_5 = _adapt_v1_layer(v1_l2, 5, 'S&R / Supply-Demand / Fib', 'HIGH')
        except Exception as e:
            layer_5 = _placeholder_layer(5, 'S&R / Supply-Demand / Fib', 'HIGH',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_5)

    # ════════════════════════════════════════════
    # LAYER 6: Technical Indicators (STANDARD ±1) — Phase 7 Engine
    # ════════════════════════════════════════════
    if TechnicalIndicatorsAnalyzer is not None:
        try:
            ti_eng = TechnicalIndicatorsAnalyzer(sym)
            ti_result = ti_eng.analyze()
            layer_6 = LayerResultV2(
                6, 'Technical Indicators',
                ti_result.get('score', 0),
                ti_result.get('reasoning', 'Technical analysis complete'),
                'STANDARD',
                ti_result,
            )
        except Exception as e:
            layer_6 = _placeholder_layer(6, 'Technical Indicators', 'STANDARD',
                                         f'Technical engine error: {str(e)[:80]}')
    else:
        try:
            v1_l3 = score_layer_3_technical_indicators(pred_data, df)
            layer_6 = _adapt_v1_layer(v1_l3, 6, 'Technical Indicators', 'STANDARD')
        except Exception as e:
            layer_6 = _placeholder_layer(6, 'Technical Indicators', 'STANDARD',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_6)

    # ════════════════════════════════════════════
    # LAYER 7: Pattern Recognition (STANDARD ±1) — Phase 3 Engine
    # ════════════════════════════════════════════
    if PatternAnalyzer is not None:
        try:
            pat = PatternAnalyzer(sym)
            pat_result = pat.analyze()
            layer_7 = LayerResultV2(
                7, 'Pattern Recognition',
                pat_result.get('score', 0),
                pat_result.get('reasoning', 'Pattern analysis complete'),
                'STANDARD',
                pat_result,
            )
        except Exception as e:
            layer_7 = _placeholder_layer(7, 'Pattern Recognition', 'STANDARD',
                                         f'Pattern engine error: {str(e)[:80]}')
    else:
        # Fallback to v1 pattern scoring
        try:
            v1_l4 = score_layer_4_patterns(pred_data, df)
            layer_7 = _adapt_v1_layer(v1_l4, 7, 'Candlestick & Chart Patterns', 'STANDARD')
        except Exception as e:
            layer_7 = _placeholder_layer(7, 'Pattern Recognition', 'STANDARD',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_7)

    # ════════════════════════════════════════════
    # LAYER 8: Volume & Order Flow (CRITICAL ±2) — Phase 4 Engine
    # ════════════════════════════════════════════
    if VolumeOrderFlowAnalyzer is not None:
        try:
            vol_eng = VolumeOrderFlowAnalyzer(sym)
            vol_result = vol_eng.analyze()
            layer_8 = LayerResultV2(
                8, 'Volume & Order Flow',
                vol_result.get('score', 0),
                vol_result.get('reasoning', 'Volume analysis complete'),
                'CRITICAL',
                vol_result,
            )
        except Exception as e:
            layer_8 = _placeholder_layer(8, 'Volume & Order Flow', 'CRITICAL',
                                         f'Volume engine error: {str(e)[:80]}')
    else:
        try:
            v1_l5 = score_layer_5_volume_orderflow(pred_data, df)
            layer_8 = _adapt_v1_layer_critical(v1_l5, 8, 'Volume & Order Flow')
        except Exception as e:
            layer_8 = _placeholder_layer(8, 'Volume & Order Flow', 'CRITICAL',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_8)

    # ════════════════════════════════════════════
    # LAYER 9: Derivatives & Funding (CRITICAL ±2) — Phase 4 Engine
    # ════════════════════════════════════════════
    if DerivativesAnalyzer is not None:
        try:
            deriv_eng = DerivativesAnalyzer(sym)
            deriv_result = deriv_eng.analyze()
            layer_9 = LayerResultV2(
                9, 'Derivatives & Funding',
                deriv_result.get('score', 0),
                deriv_result.get('reasoning', 'Derivatives analysis complete'),
                'CRITICAL',
                deriv_result,
            )
        except Exception as e:
            layer_9 = _placeholder_layer(9, 'Derivatives & Funding', 'CRITICAL',
                                         f'Derivatives engine error: {str(e)[:80]}')
    else:
        try:
            v1_l6 = score_layer_6_derivatives(pred_data, df)
            layer_9 = _adapt_v1_layer_critical(v1_l6, 9, 'Derivatives & Funding')
        except Exception as e:
            layer_9 = _placeholder_layer(9, 'Derivatives & Funding', 'CRITICAL',
                                         f'Error: {str(e)[:50]}')
    layers.append(layer_9)

    # ════════════════════════════════════════════
    # LAYER 10: Options Flow (HIGH ±1) — Deribit Public API Engine
    # ════════════════════════════════════════════
    if OptionsFlowAnalyzer is not None:
        try:
            opt_eng = OptionsFlowAnalyzer(sym)
            opt_result = opt_eng.analyze()
            layer_10 = LayerResultV2(
                10, 'Options Flow',
                opt_result.get('score', 0),
                opt_result.get('reasoning', 'Options flow analysis complete'),
                'HIGH',
                opt_result,
            )
        except Exception as e:
            layer_10 = _placeholder_layer(10, 'Options Flow', 'HIGH',
                                          f'Options engine error: {str(e)[:80]}')
    else:
        layer_10 = _placeholder_layer(10, 'Options Flow', 'HIGH',
                                      'Options engine not available')
    layers.append(layer_10)

    # ════════════════════════════════════════════
    # LAYER 11: Advanced On-Chain (HIGH ±1) — Phase 5 Engine
    # ════════════════════════════════════════════
    if OnChainAnalyzer is not None:
        try:
            oc_eng = OnChainAnalyzer(sym)
            oc_result = oc_eng.analyze()
            layer_11 = LayerResultV2(
                11, 'Advanced On-Chain',
                oc_result.get('score', 0),
                oc_result.get('reasoning', 'On-chain analysis complete'),
                'HIGH',
                oc_result,
            )
        except Exception as e:
            layer_11 = _placeholder_layer(11, 'Advanced On-Chain', 'HIGH',
                                          f'On-chain engine error: {str(e)[:80]}')
    else:
        try:
            v1_l7 = score_layer_7_onchain(pred_data, df)
            layer_11 = _adapt_v1_layer(v1_l7, 11, 'Advanced On-Chain', 'HIGH')
        except Exception as e:
            layer_11 = _placeholder_layer(11, 'Advanced On-Chain', 'HIGH',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_11)

    # ════════════════════════════════════════════
    # LAYER 12: Fundamentals & News (STANDARD ±1) — Phase 7 Engine
    # ════════════════════════════════════════════
    if FundamentalsAnalyzer is not None:
        try:
            fund_eng = FundamentalsAnalyzer(sym)
            fund_result = fund_eng.analyze()
            layer_12 = LayerResultV2(
                12, 'Fundamentals & News',
                fund_result.get('score', 0),
                fund_result.get('reasoning', 'Fundamentals analysis complete'),
                'STANDARD',
                fund_result,
            )
        except Exception as e:
            layer_12 = _placeholder_layer(12, 'Fundamentals & News', 'STANDARD',
                                          f'Fundamentals engine error: {str(e)[:80]}')
    else:
        try:
            v1_l8 = score_layer_8_fundamentals(pred_data, fear_greed, news)
            layer_12 = _adapt_v1_layer(v1_l8, 12, 'Fundamentals & News', 'STANDARD')
        except Exception as e:
            layer_12 = _placeholder_layer(12, 'Fundamentals & News', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_12)

    # ════════════════════════════════════════════
    # LAYER 13: Macro & Correlations (HIGH ±1) — Phase 6 Engine
    # ════════════════════════════════════════════
    if MacroCorrelationsAnalyzer is not None:
        try:
            macro_eng = MacroCorrelationsAnalyzer(sym)
            macro_result = macro_eng.analyze()
            layer_13 = LayerResultV2(
                13, 'Macro & Correlations',
                macro_result.get('score', 0),
                macro_result.get('reasoning', 'Macro analysis complete'),
                'HIGH',
                macro_result,
            )
        except Exception as e:
            layer_13 = _placeholder_layer(13, 'Macro & Correlations', 'HIGH',
                                          f'Macro engine error: {str(e)[:80]}')
    else:
        try:
            v1_l9 = score_layer_9_macro(pred_data, fear_greed)
            layer_13 = _adapt_v1_layer(v1_l9, 13, 'Macro & Correlations', 'HIGH')
        except Exception as e:
            layer_13 = _placeholder_layer(13, 'Macro & Correlations', 'HIGH',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_13)

    # ════════════════════════════════════════════
    # LAYER 14: Sentiment (STANDARD ±1) — Phase 6 Engine
    # ════════════════════════════════════════════
    if SentimentAnalyzer is not None:
        try:
            sent_eng = SentimentAnalyzer(sym)
            sent_result = sent_eng.analyze()
            layer_14 = LayerResultV2(
                14, 'Sentiment',
                sent_result.get('score', 0),
                sent_result.get('reasoning', 'Sentiment analysis complete'),
                'STANDARD',
                sent_result,
            )
        except Exception as e:
            layer_14 = _placeholder_layer(14, 'Sentiment', 'STANDARD',
                                          f'Sentiment engine error: {str(e)[:80]}')
    else:
        try:
            v1_l10 = score_layer_10_sentiment(pred_data, fear_greed, news)
            layer_14 = _adapt_v1_layer(v1_l10, 14, 'Sentiment', 'STANDARD')
        except Exception as e:
            layer_14 = _placeholder_layer(14, 'Sentiment', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_14)

    # ════════════════════════════════════════════
    # LAYER 15: Time Cycles (STANDARD ±1) — Phase 8 Engine
    # ════════════════════════════════════════════
    if TimeCyclesAnalyzer is not None:
        try:
            tc_eng = TimeCyclesAnalyzer(sym)
            tc_result = tc_eng.analyze()
            layer_15 = LayerResultV2(
                15, 'Time Cycles',
                tc_result.get('score', 0),
                tc_result.get('reasoning', 'Time cycles analysis complete'),
                'STANDARD',
                tc_result,
            )
        except Exception as e:
            layer_15 = _placeholder_layer(15, 'Time Cycles', 'STANDARD',
                                          f'Time cycles engine error: {str(e)[:80]}')
    else:
        try:
            layer_15 = score_layer_15_cycles(pred_data)
        except Exception as e:
            layer_15 = _placeholder_layer(15, 'Time Cycles', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_15)

    # ════════════════════════════════════════════
    # LAYER 16: Manipulation Detection (HIGH ±1) — Phase 7 Engine
    # ════════════════════════════════════════════
    if ManipulationDetector is not None:
        try:
            manip_eng = ManipulationDetector(sym)
            manip_result = manip_eng.analyze()
            layer_16 = LayerResultV2(
                16, 'Manipulation Detection',
                manip_result.get('score', 0),
                manip_result.get('reasoning', 'Manipulation check complete'),
                'HIGH',
                manip_result,
            )
        except Exception as e:
            layer_16 = _placeholder_layer(16, 'Manipulation Detection', 'HIGH',
                                          f'Manipulation engine error: {str(e)[:80]}')
    else:
        try:
            layer_16 = score_layer_16_manipulation(pred_data, live_data)
            layers.append(layer_16)
            layer_16 = None  # already appended
        except Exception as e:
            layer_16 = _placeholder_layer(16, 'Manipulation Detection', 'HIGH',
                                          f'Error: {str(e)[:50]}')
    if layer_16 is not None:
        layers.append(layer_16)

    # ════════════════════════════════════════════
    # LAYER 17: Game Theory & Behavioral (STANDARD ±1) — Phase 8 Engine
    # ════════════════════════════════════════════
    if GameTheoryAnalyzer is not None:
        try:
            gt_eng = GameTheoryAnalyzer(sym)
            gt_result = gt_eng.analyze()
            layer_17 = LayerResultV2(
                17, 'Game Theory & Behavioral',
                gt_result.get('score', 0),
                gt_result.get('reasoning', 'Game theory analysis complete'),
                'STANDARD',
                gt_result,
            )
        except Exception as e:
            layer_17 = _placeholder_layer(17, 'Game Theory & Behavioral', 'STANDARD',
                                          f'Game theory engine error: {str(e)[:80]}')
    else:
        try:
            layer_17 = score_layer_17_game_theory(pred_data, live_data)
        except Exception as e:
            layer_17 = _placeholder_layer(17, 'Game Theory & Behavioral', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_17)

    # ════════════════════════════════════════════
    # LAYER 18: Quantitative & Statistical (STANDARD ±1) — Phase 8 Engine
    # ════════════════════════════════════════════
    if QuantitativeAnalyzer is not None:
        try:
            qa_eng = QuantitativeAnalyzer(sym)
            qa_result = qa_eng.analyze()
            layer_18 = LayerResultV2(
                18, 'Quantitative & Statistical',
                qa_result.get('score', 0),
                qa_result.get('reasoning', 'Quantitative analysis complete'),
                'STANDARD',
                qa_result,
            )
        except Exception as e:
            layer_18 = _placeholder_layer(18, 'Quantitative & Statistical', 'STANDARD',
                                          f'Quant engine error: {str(e)[:80]}')
    else:
        try:
            layer_18 = score_layer_18_quantitative(pred_data, df)
        except Exception as e:
            layer_18 = _placeholder_layer(18, 'Quantitative & Statistical', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_18)

    # ════════════════════════════════════════════
    # LAYER 19: Institutional Flows (STANDARD ±1) — Phase 8 Engine
    # ════════════════════════════════════════════
    if InstitutionalFlowsAnalyzer is not None:
        try:
            inst_eng = InstitutionalFlowsAnalyzer(sym)
            inst_result = inst_eng.analyze()
            layer_19 = LayerResultV2(
                19, 'Institutional Flows',
                inst_result.get('score', 0),
                inst_result.get('reasoning', 'Institutional analysis complete'),
                'STANDARD',
                inst_result,
            )
        except Exception as e:
            layer_19 = _placeholder_layer(19, 'Institutional Flows', 'STANDARD',
                                          f'Institutional engine error: {str(e)[:80]}')
    else:
        try:
            layer_19 = score_layer_19_institutional(pred_data, live_data)
        except Exception as e:
            layer_19 = _placeholder_layer(19, 'Institutional Flows', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_19)

    # ════════════════════════════════════════════
    # LAYER 20: Proprietary Synthesis (STANDARD ±1) — Phase 8 Engine
    # ════════════════════════════════════════════
    if ProprietarySynthesisAnalyzer is not None:
        try:
            # Pass layer results for meta-analysis
            layer_dicts = [l.to_dict() if hasattr(l, 'to_dict') else l for l in layers]
            synth_eng = ProprietarySynthesisAnalyzer(sym, pred_data, layer_dicts)
            synth_result = synth_eng.analyze()
            layer_20 = LayerResultV2(
                20, 'Proprietary Synthesis',
                synth_result.get('score', 0),
                synth_result.get('reasoning', 'Synthesis complete'),
                'STANDARD',
                synth_result,
            )
        except Exception as e:
            layer_20 = _placeholder_layer(20, 'Proprietary Synthesis', 'STANDARD',
                                          f'Synthesis engine error: {str(e)[:80]}')
    else:
        try:
            layer_20 = score_layer_20_proprietary(layers[:-1], pred_data)
        except Exception as e:
            layer_20 = _placeholder_layer(20, 'Proprietary Synthesis', 'STANDARD',
                                          f'Error: {str(e)[:50]}')
    layers.append(layer_20)

    # ═══════════════════════════════════════════════════════════
    # AGGREGATE SCORING
    # ═══════════════════════════════════════════════════════════
    total_score = sum(layer.score for layer in layers)
    bullish_count = sum(1 for l in layers if l.score > 0)
    bearish_count = sum(1 for l in layers if l.score < 0)
    neutral_count = sum(1 for l in layers if l.score == 0)
    active_layers = sum(1 for l in layers if 'PLACEHOLDER' not in l.reasoning
                        and 'not loaded' not in l.reasoning)

    # Critical layer alignment
    critical_scores = [l.score for l in layers if l.weight == 'CRITICAL']
    critical_bull = sum(1 for s in critical_scores if s > 0)
    critical_bear = sum(1 for s in critical_scores if s < 0)

    # ── Signal Direction (V5.0 thresholds) ──
    if total_score >= SIGNAL_THRESHOLDS['STRONG_LONG']:
        signal_direction = 'STRONG_LONG'
        base_confidence = 90
        publish = True
    elif total_score >= SIGNAL_THRESHOLDS['LONG']:
        signal_direction = 'LONG'
        base_confidence = 78
        publish = True
    elif total_score >= SIGNAL_THRESHOLDS['WATCHLIST_LONG']:
        signal_direction = 'WATCHLIST_LONG'
        base_confidence = 62
        publish = False
    elif total_score <= SIGNAL_THRESHOLDS['STRONG_SHORT']:
        signal_direction = 'STRONG_SHORT'
        base_confidence = 90
        publish = True
    elif total_score <= SIGNAL_THRESHOLDS['SHORT']:
        signal_direction = 'SHORT'
        base_confidence = 78
        publish = True
    elif total_score <= SIGNAL_THRESHOLDS['WATCHLIST_SHORT']:
        signal_direction = 'WATCHLIST_SHORT'
        base_confidence = 62
        publish = False
    else:
        signal_direction = 'NO_SIGNAL'
        base_confidence = 0
        publish = False

    # ── Confidence Calculation ──
    if signal_direction != 'NO_SIGNAL':
        # Factor 1: Layer agreement (more layers agree = higher confidence)
        agreement = max(bullish_count, bearish_count) / max(1, active_layers) * 100
        # Factor 2: Critical layer consensus
        critical_alignment = max(critical_bull, critical_bear) / max(1, len(critical_scores)) * 100
        # Factor 3: Score magnitude
        score_strength = abs(total_score) / MAX_SCORE * 100

        confidence = (
            base_confidence * 0.4 +
            agreement * 0.3 +
            critical_alignment * 0.2 +
            score_strength * 0.1
        )
        confidence = min(95, max(50, confidence))
    else:
        confidence = 0

    # ── V5.0 Rule R12: Minimum 75% confidence ──
    if publish and confidence < MIN_CONFIDENCE_PCT:
        publish = False
        signal_direction = signal_direction.replace('STRONG_', 'WATCHLIST_').replace('LONG', 'WATCHLIST_LONG').replace('SHORT', 'WATCHLIST_SHORT') if 'WATCHLIST' not in signal_direction else signal_direction

    # ── Signal Strength Label ──
    if abs(total_score) >= 14:
        strength = 'STRONG'
    elif abs(total_score) >= 10:
        strength = 'MODERATE'
    elif abs(total_score) >= 7:
        strength = 'WEAK'
    else:
        strength = 'INSUFFICIENT'

    # ── Top 5 Reasons ──
    scored_layers = sorted(layers, key=lambda l: abs(l.score), reverse=True)
    top_reasons = []
    for l in scored_layers:
        if l.score != 0 and len(top_reasons) < 5:
            direction = 'BULL' if l.score > 0 else 'BEAR'
            top_reasons.append(f'L{l.layer_num} {l.name} [{direction}]: {l.reasoning[:80]}')

    # ── Warnings ──
    warnings = []
    placeholder_count = sum(1 for l in layers if 'PLACEHOLDER' in str(l.details.get('status', ''))
                            or 'not loaded' in l.reasoning or 'not integrated' in l.reasoning)
    if placeholder_count > 5:
        warnings.append(f'{placeholder_count}/20 layers are placeholders — limited accuracy')
    if active_layers < 14:
        warnings.append(f'Only {active_layers}/20 layers active (V5.0 requires 14+)')

    return {
        'version': '5.0',
        'layers': [layer.to_dict() for layer in layers],
        'score': {
            'total': total_score,
            'max_possible': MAX_SCORE,
            'bullish_layers': bullish_count,
            'bearish_layers': bearish_count,
            'neutral_layers': neutral_count,
            'active_layers': active_layers,
            'critical_alignment': f'{critical_bull} bull / {critical_bear} bear',
        },
        'signal': {
            'direction': signal_direction,
            'strength': strength,
            'confidence_pct': round(confidence, 1),
            'publish': publish,
            'meets_threshold': abs(total_score) >= SIGNAL_THRESHOLDS['LONG'],
        },
        'top_5_reasons': top_reasons,
        'warnings': warnings,
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }


# ═══ Quick Test ═══
if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 — 20-Layer Scoring Test")
    print("=" * 60)

    # Simulate minimal pred_data
    mock_pred = {
        'symbol': 'BTCUSDT',
        'price': 85000,
        'signal': 'BUY',
        'confidence': 72,
        'funding_rate': 0.00015,
        'funding_status': 'neutral',
        'market_regime': 'uptrend',
        'market_structure': {'structure': 'uptrend', 'last_bos': 'bullish'},
        'timeframe_breakdown': [
            {'tf': '1h', 'trend': 'bullish', 'strength': 'strong'},
            {'tf': '4h', 'trend': 'bullish', 'strength': 'moderate'},
            {'tf': '1d', 'trend': 'bullish', 'strength': 'strong'},
        ],
        'confluence_score': 68,
        'alpha_flow': 25,
        'smart_money_pressure': 40,
        'adx': 28,
        'probabilities': {'buy': 0.65, 'sell': 0.15, 'hold': 0.20},
        'key_reasons': ['🟢 Bullish BOS on 4H', '🟢 Bullish FVG near entry'],
        'open_interest': {'rising': True, 'change_1h_pct': 3.2},
        'long_short_ratio': {'ratio': 1.5, 'crowded': 'balanced'},
        'liquidation_clusters': {'nearest_long_liq': 82000, 'nearest_short_liq': 88000},
        'deep_orderbook': {'pressure': 'moderate_buy', 'ratio': 1.3},
        'whale_activity': True,
        'whale_behavior': 'accumulation',
        'volume_ratio': 1.5,
        'liquidity_targets': {'above': 87000, 'below': 83000, 'poc': 84500},
    }

    mock_fg = {'value': 45, 'value_classification': 'Neutral'}

    result = compute_all_layer_scores_v2(
        mock_pred,
        fear_greed=mock_fg,
        symbol='BTCUSDT',
    )

    print(f"\n  Total Score: {result['score']['total']} / ±{result['score']['max_possible']}")
    print(f"  Signal: {result['signal']['direction']} ({result['signal']['strength']})")
    print(f"  Confidence: {result['signal']['confidence_pct']}%")
    print(f"  Publish: {result['signal']['publish']}")
    print(f"  Active Layers: {result['score']['active_layers']}/20")
    print(f"  Critical: {result['score']['critical_alignment']}")

    print(f"\n  Top 5 Reasons:")
    for i, reason in enumerate(result['top_5_reasons'], 1):
        print(f"    {i}. {reason}")

    if result['warnings']:
        print(f"\n  Warnings:")
        for w in result['warnings']:
            print(f"    ⚠️ {w}")

    print(f"\n  Layer Breakdown:")
    for layer in result['layers']:
        print(f"    L{layer['layer']:2d} {layer['icon']} {layer['name']:35s} Score={layer['score']:+d}/{layer['max_score']} ({layer['weight']})")
        if layer.get('reasoning'):
            print(f"         {layer['reasoning'][:85]}")
