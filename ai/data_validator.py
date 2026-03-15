"""
NexusAI — Data Validation & Integrity Layer
=============================================
Professional-grade data validation before signal generation.

Validates:
  - Missing data detection
  - Abnormal spike removal (Z-score based)
  - API response verification
  - Timestamp synchronization
  - Schema validation
  - Staleness detection
  - Anomaly flagging

If validation fails critically → signals are paused.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import time


class DataValidator:
    """Institutional-grade data validation pipeline."""

    # Thresholds
    MAX_MISSING_PCT = 0.05          # 5% max missing values
    SPIKE_ZSCORE_THRESHOLD = 8.0    # Z-score for spike detection
    MAX_STALENESS_MIN = 15          # Max minutes since last candle
    MIN_CANDLES = 200               # Minimum candles required
    MAX_SPREAD_PCT = 0.05           # 5% max bid-ask spread
    MIN_VOLUME_RATIO = 0.01        # Min volume vs 20-period average

    def __init__(self):
        self._validation_log: list = []
        self._last_valid = {}       # {symbol: timestamp}
        self._paused_symbols = set()

    def validate_ohlcv(self, df: pd.DataFrame, symbol: str = '') -> dict:
        """
        Full validation pipeline for OHLCV data.
        Returns: {valid: bool, warnings: [], errors: [], cleaned_df: DataFrame}
        """
        result = {
            'valid': True,
            'warnings': [],
            'errors': [],
            'cleaned_df': None,
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'checks': {},
        }

        if df is None or len(df) == 0:
            result['valid'] = False
            result['errors'].append('No data received')
            return result

        df = df.copy()

        # ─── 1. SCHEMA VALIDATION ───
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        missing_cols = [c for c in required_cols if c not in df.columns]
        if missing_cols:
            result['valid'] = False
            result['errors'].append(f'Missing columns: {missing_cols}')
            return result
        result['checks']['schema'] = 'PASS'

        # ─── 2. MINIMUM DATA CHECK ───
        if len(df) < self.MIN_CANDLES:
            result['warnings'].append(f'Low data: {len(df)} candles (need {self.MIN_CANDLES})')
            if len(df) < 50:
                result['valid'] = False
                result['errors'].append(f'Critically low data: {len(df)} candles')
                return result
        result['checks']['min_data'] = f'PASS ({len(df)} candles)'

        # ─── 3. MISSING VALUES DETECTION ───
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        missing_pct = df[numeric_cols].isna().mean()
        bad_cols = missing_pct[missing_pct > self.MAX_MISSING_PCT]
        if len(bad_cols) > 0:
            for col, pct in bad_cols.items():
                result['warnings'].append(f'{col}: {pct*100:.1f}% missing values')
                if pct > 0.20:
                    result['valid'] = False
                    result['errors'].append(f'{col}: {pct*100:.1f}% missing (critical)')

        # Forward-fill small gaps
        df[numeric_cols] = df[numeric_cols].ffill().bfill()
        result['checks']['missing_values'] = 'PASS' if len(bad_cols) == 0 else f'WARN ({len(bad_cols)} cols)'

        # ─── 4. OHLC INTEGRITY ───
        # High must be >= max(open, close), Low must be <= min(open, close)
        invalid_high = (df['high'] < df[['open', 'close']].max(axis=1)).sum()
        invalid_low = (df['low'] > df[['open', 'close']].min(axis=1)).sum()
        zero_volume = (df['volume'] <= 0).sum()
        zero_close = (df['close'] <= 0).sum()

        if invalid_high > 0:
            result['warnings'].append(f'{invalid_high} candles with high < max(open,close)')
            # Fix: set high to max
            df['high'] = df[['high', 'open', 'close']].max(axis=1)

        if invalid_low > 0:
            result['warnings'].append(f'{invalid_low} candles with low > min(open,close)')
            df['low'] = df[['low', 'open', 'close']].min(axis=1)

        if zero_close > 0:
            result['valid'] = False
            result['errors'].append(f'{zero_close} candles with zero close price')

        result['checks']['ohlc_integrity'] = 'PASS' if (invalid_high + invalid_low + zero_close) == 0 else 'FIXED'

        # ─── 5. ABNORMAL SPIKE REMOVAL (Z-score) ───
        returns = df['close'].pct_change()
        if len(returns.dropna()) > 20:
            rolling_mean = returns.rolling(20).mean()
            rolling_std = returns.rolling(20).std()
            z_scores = abs((returns - rolling_mean) / (rolling_std + 1e-10))

            spikes = (z_scores > self.SPIKE_ZSCORE_THRESHOLD).sum()
            if spikes > 0:
                result['warnings'].append(f'{spikes} abnormal price spikes detected (Z>{self.SPIKE_ZSCORE_THRESHOLD})')
                # Cap extreme returns at 3 sigma
                cap = rolling_mean + 3 * rolling_std
                floor = rolling_mean - 3 * rolling_std
                capped_returns = returns.clip(lower=floor, upper=cap)
                # Reconstruct close from capped returns (only fix extreme ones)
                spike_mask = z_scores > self.SPIKE_ZSCORE_THRESHOLD
                if spike_mask.any():
                    for idx in spike_mask[spike_mask].index:
                        if idx > 0:
                            prev_close = df.loc[idx - 1, 'close'] if idx - 1 in df.index else df['close'].iloc[max(0, df.index.get_loc(idx) - 1)]
                            df.loc[idx, 'close'] = prev_close * (1 + capped_returns.loc[idx])

        result['checks']['spike_removal'] = 'PASS' if spikes == 0 else f'FIXED ({spikes} spikes)'

        # ─── 6. VOLUME ANOMALY DETECTION ───
        if len(df) > 20:
            vol_ma20 = df['volume'].rolling(20).mean()
            vol_ratio = df['volume'] / (vol_ma20 + 1e-10)
            # Flag extremely low volume (possible data issues)
            dead_vol = (vol_ratio.iloc[-5:] < self.MIN_VOLUME_RATIO).sum()
            if dead_vol > 2:
                result['warnings'].append(f'Last 5 candles have {dead_vol} with nearly zero volume')

            # Flag extremely high volume (>50x average — possible data error)
            extreme_vol = (vol_ratio > 50).sum()
            if extreme_vol > 0:
                result['warnings'].append(f'{extreme_vol} candles with volume >50x average')
        result['checks']['volume'] = 'PASS'

        # ─── 7. TIMESTAMP CONTINUITY ───
        if 'timestamp' in df.columns:
            ts = pd.to_datetime(df['timestamp'])
            diffs = ts.diff().dt.total_seconds()
            expected_interval = diffs.median()  # Auto-detect timeframe

            if expected_interval and expected_interval > 0:
                gaps = diffs[diffs > expected_interval * 2].count()
                if gaps > 0:
                    result['warnings'].append(f'{gaps} timestamp gaps detected (>{expected_interval*2/3600:.1f}h)')

                # Check staleness
                last_ts = ts.iloc[-1]
                if pd.notna(last_ts):
                    minutes_old = (datetime.now() - last_ts.to_pydatetime().replace(tzinfo=None)).total_seconds() / 60
                    if minutes_old > self.MAX_STALENESS_MIN:
                        result['warnings'].append(f'Data is {minutes_old:.0f} minutes old')
                        if minutes_old > 120:
                            result['errors'].append(f'Data extremely stale: {minutes_old:.0f} minutes')

        result['checks']['timestamps'] = 'PASS'

        # ─── 8. PRICE RANGE SANITY ───
        close = df['close'].iloc[-1]
        if close > 0:
            max_change_24h = abs(df['close'].iloc[-24:].pct_change().max()) if len(df) > 24 else 0
            if max_change_24h > 0.50:
                result['warnings'].append(f'Extreme 24h move: {max_change_24h*100:.1f}%')

        result['checks']['price_range'] = 'PASS'

        # ─── FINAL VERDICT ───
        if result['errors']:
            result['valid'] = False
            self._paused_symbols.add(symbol)
        else:
            self._paused_symbols.discard(symbol)
            self._last_valid[symbol] = datetime.now()

        result['cleaned_df'] = df
        result['total_warnings'] = len(result['warnings'])
        result['total_errors'] = len(result['errors'])

        self._validation_log.append({
            'symbol': symbol,
            'valid': result['valid'],
            'warnings': len(result['warnings']),
            'errors': len(result['errors']),
            'timestamp': result['timestamp'],
        })
        # Keep log manageable
        if len(self._validation_log) > 1000:
            self._validation_log = self._validation_log[-500:]

        return result

    def validate_live_data(self, live_data: dict, symbol: str = '') -> dict:
        """Validate live derivatives data from data_live.py."""
        result = {'valid': True, 'warnings': [], 'data': live_data}

        if not live_data:
            result['valid'] = False
            result['warnings'].append('No live data received')
            return result

        # Check each data source
        sources = ['funding', 'open_interest', 'orderbook', 'long_short', 'trade_flow']
        available = sum(1 for s in sources if live_data.get(s) is not None)

        if available < 2:
            result['warnings'].append(f'Only {available}/{len(sources)} data sources available')
            if available == 0:
                result['valid'] = False
                result['warnings'].append('No live data sources available')

        # Validate orderbook spread
        ob = live_data.get('orderbook')
        if ob and ob.get('ratio'):
            ratio = ob['ratio']
            if ratio > 10 or ratio < 0.1:
                result['warnings'].append(f'Extreme orderbook ratio: {ratio:.2f}')

        # Validate funding rate
        fr = live_data.get('funding')
        if fr and fr.get('current') is not None:
            if abs(fr['current']) > 0.01:
                result['warnings'].append(f'Extreme funding rate: {fr["current"]*100:.4f}%')

        return result

    def is_symbol_paused(self, symbol: str) -> bool:
        """Check if a symbol's signals should be paused."""
        return symbol in self._paused_symbols

    def get_validation_summary(self) -> dict:
        """Get summary of recent validations."""
        if not self._validation_log:
            return {'total': 0, 'valid': 0, 'invalid': 0, 'paused_symbols': list(self._paused_symbols)}

        recent = self._validation_log[-100:]
        return {
            'total': len(recent),
            'valid': sum(1 for r in recent if r['valid']),
            'invalid': sum(1 for r in recent if not r['valid']),
            'warning_count': sum(r['warnings'] for r in recent),
            'paused_symbols': list(self._paused_symbols),
            'last_validated': recent[-1] if recent else None,
        }


class AnomalyDetector:
    """
    Detect abnormal market conditions that often precede large moves.

    Detects:
    - Volume spikes (>3x average)
    - Liquidity collapse (orderbook thinning)
    - Spread expansion (market stress)
    - Price dislocations (flash crashes/pumps)
    - Manipulation patterns (pump & dump signatures)
    """

    def detect_anomalies(self, df: pd.DataFrame, live_data: Optional[dict] = None) -> list:
        """Run all anomaly detectors. Returns list of anomaly events."""
        anomalies = []

        if df is None or len(df) < 30:
            return anomalies

        close = df['close'].values.astype(float)
        volume = df['volume'].values.astype(float)
        high = df['high'].values.astype(float)
        low = df['low'].values.astype(float)

        # ─── 1. VOLUME SPIKE DETECTION ───
        vol_ma = pd.Series(volume).rolling(20).mean().values
        if vol_ma[-1] > 0:
            vol_ratio = volume[-1] / vol_ma[-1]
            if vol_ratio > 5:
                anomalies.append({
                    'type': 'volume_spike',
                    'severity': 'high' if vol_ratio > 10 else 'medium',
                    'value': round(float(vol_ratio), 2),
                    'description': f'Volume {vol_ratio:.1f}x above average',
                })

        # ─── 2. FLASH CRASH / PUMP DETECTION ───
        returns = pd.Series(close).pct_change().values
        if len(returns) > 5:
            last_5_max = max(abs(returns[-5:]))
            avg_abs_ret = np.mean(abs(returns[-50:])) if len(returns) > 50 else np.mean(abs(returns))
            if avg_abs_ret > 0 and last_5_max > avg_abs_ret * 5:
                direction = 'pump' if returns[-1] > 0 else 'crash'
                anomalies.append({
                    'type': f'flash_{direction}',
                    'severity': 'high',
                    'value': round(float(last_5_max * 100), 2),
                    'description': f'Flash {direction}: {last_5_max*100:.2f}% move ({last_5_max/avg_abs_ret:.1f}x normal)',
                })

        # ─── 3. SPREAD EXPANSION (from live data) ───
        if live_data and live_data.get('orderbook'):
            ob = live_data['orderbook']
            bid_vol = ob.get('bid_volume', 0)
            ask_vol = ob.get('ask_volume', 0)
            if bid_vol > 0 and ask_vol > 0:
                total_liquidity = bid_vol + ask_vol
                # Compare with recent average (simple heuristic)
                if ob.get('ratio', 1) > 3 or ob.get('ratio', 1) < 0.33:
                    anomalies.append({
                        'type': 'liquidity_imbalance',
                        'severity': 'medium',
                        'value': round(float(ob['ratio']), 3),
                        'description': f'Extreme orderbook imbalance: {ob["ratio"]:.2f} ratio',
                    })

        # ─── 4. VOLATILITY REGIME SHIFT ───
        if len(close) > 50:
            vol_short = np.std(returns[-10:]) if len(returns) > 10 else 0
            vol_long = np.std(returns[-50:]) if len(returns) > 50 else vol_short
            if vol_long > 0:
                vol_expansion = vol_short / vol_long
                if vol_expansion > 3:
                    anomalies.append({
                        'type': 'volatility_explosion',
                        'severity': 'high',
                        'value': round(float(vol_expansion), 2),
                        'description': f'Volatility {vol_expansion:.1f}x higher than normal',
                    })
                elif vol_expansion < 0.3:
                    anomalies.append({
                        'type': 'volatility_compression',
                        'severity': 'low',
                        'value': round(float(vol_expansion), 2),
                        'description': f'Extreme low volatility — breakout incoming?',
                    })

        # ─── 5. PUMP & DUMP SIGNATURE ───
        if len(close) > 20 and len(volume) > 20:
            # Pattern: sharp rise on high volume followed by declining volume
            price_5 = (close[-1] / close[-5] - 1) * 100 if close[-5] > 0 else 0
            vol_trend = volume[-1] / (np.mean(volume[-5:-1]) + 1e-10)

            if price_5 > 10 and vol_trend < 0.5:
                anomalies.append({
                    'type': 'pump_dump_risk',
                    'severity': 'high',
                    'value': round(float(price_5), 2),
                    'description': f'Price +{price_5:.1f}% but volume declining — possible dump ahead',
                })

        # ─── 6. WICK REJECTION PATTERN ───
        if len(high) > 5 and len(low) > 5:
            last_wick_up = (high[-1] - max(close[-1], close[-1])) / (high[-1] - low[-1] + 1e-10)
            last_wick_down = (min(close[-1], close[-1]) - low[-1]) / (high[-1] - low[-1] + 1e-10)
            if last_wick_up > 0.6:
                anomalies.append({
                    'type': 'strong_rejection_high',
                    'severity': 'medium',
                    'value': round(float(last_wick_up * 100), 1),
                    'description': f'Strong upper wick rejection ({last_wick_up*100:.0f}% of candle)',
                })
            elif last_wick_down > 0.6:
                anomalies.append({
                    'type': 'strong_rejection_low',
                    'severity': 'medium',
                    'value': round(float(last_wick_down * 100), 1),
                    'description': f'Strong lower wick rejection ({last_wick_down*100:.0f}% of candle)',
                })

        return anomalies


# ═══ SINGLETON ═══
_validator = None
_anomaly_detector = None

def get_validator() -> DataValidator:
    global _validator
    if _validator is None:
        _validator = DataValidator()
    return _validator

def get_anomaly_detector() -> AnomalyDetector:
    global _anomaly_detector
    if _anomaly_detector is None:
        _anomaly_detector = AnomalyDetector()
    return _anomaly_detector
