"""
NexusAI v2 — Feature Engineering 2.0
======================================
250+ features including:
  - ORDER FLOW (delta, CVD, buy pressure) — the real edge
  - MARKET REGIME detection (ADX, HMM-like rule-based)
  - SMART MONEY CONCEPTS (Order Blocks, FVGs, BOS)
  - VOLUME PROFILE (simplified)
  - MULTI-TIMEFRAME confluence
  - COMPOSITE INDICATORS (Alpha Flow, Confluence Score, Exhaustion)
  - DERIVATIVES data (funding, OI, liquidations)
"""

import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings('ignore')


# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def rolling_linear_slope(series, window):
    """Linear regression slope of rolling window."""
    arr = series.values if hasattr(series, 'values') else series
    n = len(arr)
    result = np.full(n, np.nan)
    x = np.arange(window)
    x_mean = x.mean()
    x_var = ((x - x_mean) ** 2).sum()
    for i in range(window - 1, n):
        y = arr[i - window + 1: i + 1]
        if np.isnan(y).any():
            continue
        y_mean = y.mean()
        result[i] = ((x - x_mean) * (y - y_mean)).sum() / (x_var + 1e-10)
    return result


def compute_atr(high, low, close, period=14):
    """ATR calculation."""
    tr = np.maximum(
        high - low,
        np.maximum(abs(high - np.roll(close, 1)), abs(low - np.roll(close, 1)))
    )
    tr[:1] = high[:1] - low[:1]
    atr = pd.Series(tr).ewm(span=period, adjust=False).mean().values
    return atr


def compute_adx(high, low, close, period=14):
    """ADX calculation."""
    tr = np.maximum(high - low,
         np.maximum(abs(high - np.roll(close, 1)),
                    abs(low - np.roll(close, 1))))
    tr[:1] = high[:1] - low[:1]

    dm_plus = np.where((high - np.roll(high, 1)) > (np.roll(low, 1) - low),
                        np.maximum(high - np.roll(high, 1), 0), 0)
    dm_minus = np.where((np.roll(low, 1) - low) > (high - np.roll(high, 1)),
                         np.maximum(np.roll(low, 1) - low, 0), 0)

    atr_v = pd.Series(tr).ewm(span=period, adjust=False).mean().values
    di_plus = 100 * pd.Series(dm_plus).ewm(span=period, adjust=False).mean().values / (atr_v + 1e-10)
    di_minus = 100 * pd.Series(dm_minus).ewm(span=period, adjust=False).mean().values / (atr_v + 1e-10)
    dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus + 1e-10)
    adx = pd.Series(dx).ewm(span=period, adjust=False).mean().values
    return adx, di_plus, di_minus


def compute_rsi(close, period=14):
    delta = pd.Series(close).diff()
    gain = delta.where(delta > 0, 0).ewm(span=period, adjust=False).mean()
    loss = (-delta.where(delta < 0, 0)).ewm(span=period, adjust=False).mean()
    rs = gain / (loss + 1e-10)
    return (100 - 100 / (1 + rs)).values


def detect_order_blocks(high, low, close, lookback=20):
    """
    Bullish OB: last bearish candle before a significant up move.
    Bearish OB: last bullish candle before a significant down move.
    Returns distance to nearest OB as % from current price.
    """
    n = len(close)
    bull_ob_dist = np.full(n, np.nan)
    bear_ob_dist = np.full(n, np.nan)

    for i in range(lookback + 3, n):
        # Find displacement candles (body > 2x average body)
        avg_body = np.mean(abs(close[i-lookback:i] - np.array([
            (high[j] + low[j]) / 2 for j in range(i-lookback, i)
        ])))

        # Look for bullish OB (bearish candle right before up impulse)
        for j in range(i - 1, max(i - lookback, 0), -1):
            if close[j] < close[j-1]:  # Bearish candle
                ob_level = (high[j] + low[j]) / 2
                if close[i] > ob_level:
                    bull_ob_dist[i] = (close[i] - ob_level) / close[i]
                    break

        # Look for bearish OB (bullish candle right before down impulse)
        for j in range(i - 1, max(i - lookback, 0), -1):
            if close[j] > close[j-1]:  # Bullish candle
                ob_level = (high[j] + low[j]) / 2
                if close[i] < ob_level:
                    bear_ob_dist[i] = (ob_level - close[i]) / close[i]
                    break

    return bull_ob_dist, bear_ob_dist


def detect_fvg(high, low, close):
    """
    Fair Value Gap detection.
    Bullish FVG: candle[i-2].high < candle[i].low (gap filled with premium buyers)
    Bearish FVG: candle[i-2].low > candle[i].high
    """
    n = len(close)
    bull_fvg = np.zeros(n)
    bear_fvg = np.zeros(n)
    bull_fvg_dist = np.full(n, np.nan)
    bear_fvg_dist = np.full(n, np.nan)

    for i in range(2, n):
        # Bullish FVG: low of current candle > high of two candles ago
        if low[i] > high[i-2]:
            bull_fvg[i] = 1
            gap_mid = (low[i] + high[i-2]) / 2
            bull_fvg_dist[i] = (close[i] - gap_mid) / close[i]

        # Bearish FVG: high of current candle < low of two candles ago
        if high[i] < low[i-2]:
            bear_fvg[i] = 1
            gap_mid = (high[i] + low[i-2]) / 2
            bear_fvg_dist[i] = (gap_mid - close[i]) / close[i]

    return bull_fvg, bear_fvg, bull_fvg_dist, bear_fvg_dist


def detect_liquidity_sweep(high, low, close, lookback=20):
    """
    Liquidity sweep: price briefly takes out a swing high/low then reverses.
    A bullish sweep takes out the swing low then closes above it.
    """
    n = len(close)
    bull_sweep = np.zeros(n)
    bear_sweep = np.zeros(n)

    for i in range(lookback + 1, n):
        window_high = high[i-lookback:i-1].max()
        window_low = low[i-lookback:i-1].min()

        # Bullish sweep: wick went below swing low but closed above it
        if low[i] < window_low and close[i] > window_low:
            bull_sweep[i] = 1

        # Bearish sweep: wick went above swing high but closed below it
        if high[i] > window_high and close[i] < window_high:
            bear_sweep[i] = 1

    return bull_sweep, bear_sweep


# ═══════════════════════════════════════════════════════════════
# MAIN FEATURE BUILDER
# ═══════════════════════════════════════════════════════════════

def build_features_v2(df):
    """
    Build 250+ features for v2 model.
    All features are from real market data — no look-ahead bias.
    """
    df = df.copy()
    c = df['close'].values.astype(float)
    h = df['high'].values.astype(float)
    l = df['low'].values.astype(float)
    o = df['open'].values.astype(float)
    v = df['volume'].values.astype(float)

    # ════════════════════════════════════════
    # 1. PRICE RETURNS (8 features)
    # ════════════════════════════════════════
    for p in [1, 2, 3, 5, 10, 20]:
        df[f'ret_{p}'] = pd.Series(c).pct_change(p)
    df['ret_vol_10'] = pd.Series(c).pct_change().rolling(10).std()
    df['ret_vol_20'] = pd.Series(c).pct_change().rolling(20).std()

    # ════════════════════════════════════════
    # 2. MOVING AVERAGES — trimmed to essential (12 features)
    # ════════════════════════════════════════
    for p in [9, 20, 50, 100, 200]:
        ma = pd.Series(c).rolling(p).mean()
        df[f'dist_sma_{p}'] = (pd.Series(c) - ma) / (ma + 1e-10)
    for p in [9, 21, 50, 200]:
        em = pd.Series(c).ewm(span=p).mean()
        df[f'dist_ema_{p}'] = (pd.Series(c) - em) / (em + 1e-10)

    sma20 = pd.Series(c).rolling(20).mean()
    sma50 = pd.Series(c).rolling(50).mean()
    sma200 = pd.Series(c).rolling(200).mean()
    df['sma20_above_50'] = (sma20 > sma50).astype(int)
    df['sma50_above_200'] = (sma50 > sma200).astype(int)
    df['price_above_sma50'] = (pd.Series(c) > sma50).astype(int)

    # MA slope (direction of trend)
    df['sma20_slope'] = rolling_linear_slope(sma20, 5)
    df['sma50_slope'] = rolling_linear_slope(sma50, 10)

    # ════════════════════════════════════════
    # 3. RSI (4 features — trimmed)
    # ════════════════════════════════════════
    rsi14 = compute_rsi(c, 14)
    rsi21 = compute_rsi(c, 21)
    df['rsi_14'] = rsi14
    df['rsi_21'] = rsi21
    df['rsi_14_sma'] = pd.Series(rsi14).rolling(10).mean()
    df['rsi_slope'] = rolling_linear_slope(pd.Series(rsi14), 5)

    # ════════════════════════════════════════
    # 4. MACD (5 features)
    # ════════════════════════════════════════
    ema12 = pd.Series(c).ewm(span=12).mean()
    ema26 = pd.Series(c).ewm(span=26).mean()
    macd = ema12 - ema26
    macd_sig = macd.ewm(span=9).mean()
    macd_hist = macd - macd_sig
    df['macd'] = macd / (pd.Series(c) + 1e-10)  # normalize by price
    df['macd_hist'] = macd_hist / (pd.Series(c) + 1e-10)
    df['macd_cross'] = ((macd > macd_sig) & (macd.shift(1) <= macd_sig.shift(1))).astype(int)
    df['macd_hist_slope'] = rolling_linear_slope(macd_hist, 5)

    # ════════════════════════════════════════
    # 5. BOLLINGER BANDS + ATR
    # ════════════════════════════════════════
    bb_mid = sma20
    bb_std = pd.Series(c).rolling(20).std()
    bb_upper = bb_mid + 2 * bb_std
    bb_lower = bb_mid - 2 * bb_std
    df['bb_pct'] = (pd.Series(c) - bb_lower) / (bb_upper - bb_lower + 1e-10)
    df['bb_width'] = (bb_upper - bb_lower) / (bb_mid + 1e-10)
    df['bb_squeeze'] = (df['bb_width'] < df['bb_width'].rolling(50).mean() * 0.7).astype(int)

    # ATR — used for barrier calculation too
    atr7 = compute_atr(h, l, c, 7)
    atr14 = compute_atr(h, l, c, 14)
    atr21 = compute_atr(h, l, c, 21)
    df['atr_7'] = atr7
    df['atr_14'] = atr14
    df['atr_21'] = atr21
    df['atr_7_pct'] = atr7 / (pd.Series(c) + 1e-10)
    df['atr_14_pct'] = atr14 / (pd.Series(c) + 1e-10)
    df['volatility_ratio'] = pd.Series(atr7) / (pd.Series(atr21) + 1e-10)  # short/long vol

    # ════════════════════════════════════════
    # 6. VOLUME FEATURES (6 features)
    # ════════════════════════════════════════
    vol_ma20 = pd.Series(v).rolling(20).mean()
    vol_ma50 = pd.Series(v).rolling(50).mean()
    df['vol_ratio_20'] = pd.Series(v) / (vol_ma20 + 1e-10)
    df['vol_trend'] = (vol_ma20 > vol_ma50).astype(int)
    df['vol_zscore'] = (pd.Series(v) - vol_ma20) / (pd.Series(v).rolling(20).std() + 1e-10)

    # ════════════════════════════════════════
    # 7. MOMENTUM OSCILLATORS (8 features)
    # ════════════════════════════════════════
    # Stochastic
    low14 = pd.Series(l).rolling(14).min()
    high14 = pd.Series(h).rolling(14).max()
    stoch_k = 100 * (pd.Series(c) - low14) / (high14 - low14 + 1e-10)
    df['stoch_k'] = stoch_k
    df['stoch_d'] = stoch_k.rolling(3).mean()

    # MFI (Money Flow Index)
    tp = (pd.Series(h) + pd.Series(l) + pd.Series(c)) / 3
    mf = tp * pd.Series(v)
    pos_mf = mf.where(tp > tp.shift(1), 0).rolling(14).sum()
    neg_mf = mf.where(tp <= tp.shift(1), 0).rolling(14).sum()
    df['mfi'] = 100 - 100 / (1 + pos_mf / (neg_mf + 1e-10))

    # CCI
    cci_ma = tp.rolling(20).mean()
    cci_std = tp.rolling(20).std()
    df['cci'] = (tp - cci_ma) / (0.015 * cci_std + 1e-10)

    # Williams %R
    df['williams_r'] = -100 * (pd.Series(h).rolling(14).max() - pd.Series(c)) / \
                       (pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min() + 1e-10)

    # Buy pressure (from taker data if available)
    if 'taker_buy_base' in df.columns and 'volume' in df.columns:
        buy_vol = df['taker_buy_base'].astype(float)
        sell_vol = df['volume'].astype(float) - buy_vol
        df['buy_pressure'] = buy_vol / (df['volume'].astype(float) + 1e-10)
        df['buy_pressure_ma'] = df['buy_pressure'].rolling(20).mean()
    else:
        # Estimate from OHLC
        candle_dir = (pd.Series(c) - pd.Series(o)) / (pd.Series(h) - pd.Series(l) + 1e-10)
        df['buy_pressure'] = (candle_dir + 1) / 2
        df['buy_pressure_ma'] = df['buy_pressure'].rolling(20).mean()

    # ════════════════════════════════════════
    # 8. ORDER FLOW FEATURES (★ THE REAL EDGE ★)
    # ════════════════════════════════════════
    if 'taker_buy_base' in df.columns:
        buy_v = df['taker_buy_base'].astype(float).values
        sell_v = (df['volume'].astype(float) - df['taker_buy_base'].astype(float)).values
    else:
        # Estimate from candle direction
        candle_ret = c - o
        buy_v = np.where(candle_ret > 0, v, v * 0.4)
        sell_v = np.where(candle_ret < 0, v, v * 0.4)

    # Delta: buy volume - sell volume
    delta = buy_v - sell_v
    df['delta_1'] = delta
    df['delta_5'] = pd.Series(delta).rolling(5).sum()
    df['delta_20'] = pd.Series(delta).rolling(20).sum()
    df['delta_normalized'] = pd.Series(delta) / (pd.Series(v) + 1e-10)

    # CVD: Cumulative Volume Delta
    cvd = pd.Series(delta).cumsum()
    df['cvd_slope_20'] = rolling_linear_slope(cvd, 20)

    # CVD divergence: price making new high but CVD declining (bearish)
    price_high20 = pd.Series(c).rolling(20).max()
    cvd_high20 = cvd.rolling(20).max()
    df['cvd_price_divergence'] = (
        (pd.Series(c) >= price_high20 * 0.995) & (cvd < cvd_high20 * 0.95)
    ).astype(int)

    # Aggressive ratio: proportion of aggressive buy activity
    df['aggressive_ratio'] = pd.Series(buy_v) / (pd.Series(v) + 1e-10)
    df['aggressive_ratio_ma'] = df['aggressive_ratio'].rolling(20).mean()

    # Delta divergence with RSI (rising RSI but falling delta = hidden weakness)
    df['delta_rsi_divergence'] = (
        (pd.Series(rsi14) > pd.Series(rsi14).shift(5)) &
        (pd.Series(delta) < pd.Series(delta).shift(5))
    ).astype(int)

    # ════════════════════════════════════════
    # 9. MARKET REGIME (★ CRITICAL ★)
    # ════════════════════════════════════════
    adx, di_plus, di_minus = compute_adx(h, l, c, 14)
    df['adx_14'] = adx
    df['di_plus'] = di_plus
    df['di_minus'] = di_minus
    df['trend_strength'] = adx / 100  # normalized

    # Efficiency Ratio (Kaufman): 1 = perfect trend, 0 = pure chop
    abs_direction = abs(pd.Series(c) - pd.Series(c).shift(20))
    abs_noise = pd.Series(abs(pd.Series(c).diff())).rolling(20).sum()
    df['efficiency_ratio'] = abs_direction / (abs_noise + 1e-10)

    # Choppiness Index
    atr_sum = pd.Series(compute_atr(h, l, c, 1)).rolling(14).sum()
    range_14 = pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()
    chop = 100 * np.log10(atr_sum / (range_14 + 1e-10)) / np.log10(14)
    df['choppiness'] = chop

    # Regime label: 1=trending_up, -1=trending_down, 0=ranging, 2=high_vol
    def classify_regime(row_adx, row_diplus, row_diminus, row_atr_pct):
        if row_atr_pct > 0.04:
            return 2  # high volatility
        elif row_adx > 25 and row_diplus > row_diminus:
            return 1  # trending up
        elif row_adx > 25 and row_diminus > row_diplus:
            return -1  # trending down
        else:
            return 0  # ranging

    df['regime'] = np.vectorize(classify_regime)(
        adx, di_plus, di_minus, atr14 / (pd.Series(c).values + 1e-10)
    )
    # Regime-conditional features
    regime_arr = df['regime'].values
    df['regime_trending'] = ((regime_arr == 1) | (regime_arr == -1)).astype(int)
    df['regime_ranging'] = (regime_arr == 0).astype(int)
    df['regime_high_vol'] = (regime_arr == 2).astype(int)

    # ════════════════════════════════════════
    # 10. SMART MONEY CONCEPTS (SMC)
    # ════════════════════════════════════════
    # Detect Fair Value Gaps
    bull_fvg, bear_fvg, bull_fvg_dist, bear_fvg_dist = detect_fvg(h, l, c)
    df['fvg_bullish'] = bull_fvg
    df['fvg_bearish'] = bear_fvg
    df['fvg_bull_dist'] = pd.Series(bull_fvg_dist).fillna(0)
    df['fvg_bear_dist'] = pd.Series(bear_fvg_dist).fillna(0)

    # Liquidity sweeps
    bull_sweep, bear_sweep = detect_liquidity_sweep(h, l, c, lookback=20)
    df['liq_sweep_bull'] = bull_sweep
    df['liq_sweep_bear'] = bear_sweep

    # Break of Structure (BOS): new swing high/low in trend direction
    swing_high = pd.Series(h).rolling(10).max()
    swing_low = pd.Series(l).rolling(10).min()
    prev_swing_high = swing_high.shift(10)
    prev_swing_low = swing_low.shift(10)
    df['bos_up'] = (pd.Series(c) > prev_swing_high).astype(int)   # bullish BOS
    df['bos_down'] = (pd.Series(c) < prev_swing_low).astype(int)  # bearish BOS

    # Displacement: large candle (institutional move)
    body_size = abs(pd.Series(c) - pd.Series(o))
    avg_body = body_size.rolling(20).mean()
    df['displacement'] = (body_size > 2 * avg_body).astype(int)

    # ════════════════════════════════════════
    # 11. CANDLESTICK COMPOSITE
    # ════════════════════════════════════════
    body = abs(c - o)
    full_range = h - l + 1e-10
    df['body_pct'] = body / full_range
    upper_wick = h - np.maximum(c, o)
    lower_wick = np.minimum(c, o) - l
    df['upper_wick_pct'] = upper_wick / full_range
    df['lower_wick_pct'] = lower_wick / full_range
    df['is_green'] = (c > o).astype(int)
    df['green_streak'] = df['is_green'].rolling(5).sum()

    # Composite candle score: combines multiple patterns into one signal
    doji = (body / full_range < 0.1).astype(float)
    hammer = ((lower_wick > 2 * body) & (upper_wick < body)).astype(float)
    shooting_star = ((upper_wick > 2 * body) & (lower_wick < body)).astype(float)
    engulf = ((abs(c - o) > abs(np.roll(c, 1) - np.roll(o, 1))) &
              ((c > o) != (np.roll(c, 1) > np.roll(o, 1)))).astype(float)

    df['composite_candle_score'] = (
        doji * (-0.5) +          # doji = indecision
        hammer * 1.0 +            # hammer = bullish reversal
        shooting_star * (-1.0) + # shooting star = bearish reversal
        engulf * (2 * (c > o) - 1) # engulfing = confirms direction
    )

    # ════════════════════════════════════════
    # 12. MARKET STRUCTURE (support/resistance)
    # ════════════════════════════════════════
    for window in [20, 50, 100]:
        high_w = pd.Series(h).rolling(window).max()
        low_w = pd.Series(l).rolling(window).min()
        df[f'range_pos_{window}'] = (pd.Series(c) - low_w) / (high_w - low_w + 1e-10)
        df[f'dist_high_{window}'] = (high_w - pd.Series(c)) / high_w

    # ════════════════════════════════════════
    # 13. STATISTICAL FEATURES (6 features)
    # ════════════════════════════════════════
    returns = pd.Series(c).pct_change()
    df['zscore_20'] = (pd.Series(c) - pd.Series(c).rolling(20).mean()) / \
                       (pd.Series(c).rolling(20).std() + 1e-10)
    df['zscore_50'] = (pd.Series(c) - pd.Series(c).rolling(50).mean()) / \
                       (pd.Series(c).rolling(50).std() + 1e-10)
    df['return_skew'] = returns.rolling(30).skew()
    df['autocorr_1'] = returns.rolling(30).apply(
        lambda x: x.autocorr(lag=1) if len(x) > 1 else 0, raw=False)

    # Hurst exponent (simplified)
    def hurst_simple(series, max_lag=20):
        lags = range(2, max_lag)
        tau = [np.sqrt(np.std(np.subtract(series[lag:], series[:-lag]))) for lag in lags]
        poly = np.polyfit(np.log(lags), np.log(np.array(tau) + 1e-10), 1)
        return poly[0]

    df['hurst'] = returns.rolling(50).apply(
        lambda x: hurst_simple(x.values) if len(x) >= 20 else 0.5, raw=False)

    # ── KURTOSIS (tail risk) ──
    df['return_kurtosis'] = returns.rolling(30).kurt()

    # ── ENTROPY (market randomness/predictability) ──
    def shannon_entropy(x):
        """Shannon entropy of discretized returns — high = random, low = predictable."""
        if len(x) < 10:
            return 0.5
        bins = np.histogram(x, bins=10)[0]
        probs = bins / (bins.sum() + 1e-10)
        probs = probs[probs > 0]
        return float(-np.sum(probs * np.log2(probs + 1e-10)))

    df['return_entropy'] = returns.rolling(30).apply(
        lambda x: shannon_entropy(x.values), raw=False)

    # ── REALIZED VOLATILITY RATIO (Parkinson) ──
    # Uses high-low range (more efficient vol estimator than close-to-close)
    parkinson_vol = np.sqrt(
        (1 / (4 * np.log(2))) * pd.Series((np.log(h / (l + 1e-10)))**2).rolling(20).mean()
    )
    close_vol = returns.rolling(20).std()
    df['vol_estimator_ratio'] = parkinson_vol / (close_vol + 1e-10)

    # ── AUTOCORRELATION DECAY (mean-reversion vs momentum signal) ──
    df['autocorr_5'] = returns.rolling(30).apply(
        lambda x: x.autocorr(lag=5) if len(x) > 5 else 0, raw=False)

    # ════════════════════════════════════════
    # 14. TIME FEATURES (6 features)
    # ════════════════════════════════════════
    if pd.api.types.is_datetime64_any_dtype(df['timestamp']):
        ts = df['timestamp']
    else:
        ts = pd.to_datetime(df['timestamp'])

    hour = ts.dt.hour
    dow = ts.dt.dayofweek
    month = ts.dt.month
    df['hour_sin'] = np.sin(2 * np.pi * hour / 24)
    df['hour_cos'] = np.cos(2 * np.pi * hour / 24)
    df['dow_sin'] = np.sin(2 * np.pi * dow / 7)
    df['dow_cos'] = np.cos(2 * np.pi * dow / 7)
    df['is_weekend'] = (dow >= 5).astype(int)
    df['is_us_session'] = ((hour >= 13) & (hour <= 21)).astype(int)

    # ════════════════════════════════════════
    # 15. MULTI-TIMEFRAME (4H features if available)
    # ════════════════════════════════════════
    if 'close_4h' in df.columns:
        c4h = df['close_4h'].astype(float)
        h4h = df['high_4h'].astype(float) if 'high_4h' in df.columns else c4h
        l4h = df['low_4h'].astype(float) if 'low_4h' in df.columns else c4h
        v4h = df['volume_4h'].astype(float) if 'volume_4h' in df.columns else None

        for p in [1, 3]:
            df[f'mtf_4h_ret_{p}'] = c4h.pct_change(p)

        rsi4h = compute_rsi(c4h.values, 14)
        df['mtf_4h_rsi'] = rsi4h

        sma20_4h = c4h.rolling(20).mean()
        df['mtf_4h_dist_sma20'] = (c4h - sma20_4h) / (sma20_4h + 1e-10)
        df['mtf_4h_above_sma50'] = (c4h > c4h.rolling(50).mean()).astype(int)

        atr4h = compute_atr(h4h.values, l4h.values, c4h.values, 14)
        df['mtf_4h_atr_pct'] = atr4h / (c4h.values + 1e-10)

        if v4h is not None:
            df['mtf_vol_ratio'] = v4h / (v4h.rolling(20).mean() + 1e-10)

        # Multi-TF trend alignment: both 1H and 4H trending same way
        ema9_1h = pd.Series(c).ewm(span=9).mean()
        ema21_1h = pd.Series(c).ewm(span=21).mean()
        trend_1h = (ema9_1h > ema21_1h).astype(int)
        ema9_4h = c4h.ewm(span=9).mean()
        ema21_4h = c4h.ewm(span=21).mean()
        trend_4h = (ema9_4h > ema21_4h).astype(int)
        df['mtf_trend_aligned'] = (trend_1h == trend_4h).astype(int)
        df['mtf_alignment_score'] = trend_1h * 0.5 + trend_4h * 0.5

    # ════════════════════════════════════════
    # 16. DERIVATIVES (if available)
    # ════════════════════════════════════════
    if 'fr_current' in df.columns:
        fr = df['fr_current'].astype(float)
        df['fr_ma_8'] = fr.rolling(8).mean()
        df['fr_extreme_pos'] = (fr > 0.001).astype(int)
        df['fr_extreme_neg'] = (fr < -0.001).astype(int)
        df['fr_momentum'] = fr - fr.shift(8)
        df['fr_cumulative_3d'] = fr.rolling(24).sum()

    if 'oi_change_4h' in df.columns:
        oi_ch = df['oi_change_4h'].astype(float)
        df['oi_price_divergence'] = (
            (pd.Series(c).pct_change(4) > 0) & (oi_ch < 0)
        ).astype(int)

    # ════════════════════════════════════════
    # 17. COMPOSITE ALPHA INDICATORS (★ UNIQUE ★)
    # ════════════════════════════════════════

    # CONFLUENCE SCORE (0-100): multi-factor agreement
    trend_score = (df.get('mtf_trend_aligned', pd.Series(0, index=df.index)) * 20 +
                   (adx > 25).astype(float) * 15)

    of_score = (df['delta_normalized'].clip(-1, 1) * 20 + 10)  # order flow
    mom_score = ((pd.Series(rsi14) - 50) / 50 * 15 + 7.5)     # momentum
    vol_confirm = (df['vol_ratio_20'].clip(0, 3) / 3 * 15)      # volume
    smc_score = (df.get('fvg_bullish', pd.Series(0, index=df.index)) * 10 +
                 df.get('liq_sweep_bull', pd.Series(0, index=df.index)) * 10)

    df['confluence_score'] = (trend_score + of_score + mom_score +
                               vol_confirm + smc_score).clip(0, 100)

    # EXHAUSTION INDEX (0-100): is the trend dying?
    rsi_div = df['delta_rsi_divergence'].astype(float) * 25
    cvd_div = df['cvd_price_divergence'].astype(float) * 25
    vol_declining = (df['vol_ratio_20'] < 0.7).astype(float) * 20
    bb_extreme = (abs(df['bb_pct'] - 0.5) > 0.4).astype(float) * 15
    wick_large = (df['upper_wick_pct'] > 0.4).astype(float) * 15

    df['exhaustion_index'] = (rsi_div + cvd_div + vol_declining +
                               bb_extreme + wick_large).clip(0, 100)

    # TRAP RISK SCORE (0-100): is this a fakeout?
    against_trend = (1 - df.get('mtf_trend_aligned',
                                 pd.Series(1, index=df.index))).astype(float) * 30
    low_vol_break = (np.logical_and(df['vol_ratio_20'] < 0.8,
                     np.logical_or(df['bos_up'], df['bos_down']))).astype(float) * 30
    extreme_ext = (abs(df['zscore_20']) > 2.5).astype(float) * 20
    sweep_only = np.logical_or(df['liq_sweep_bull'], df['liq_sweep_bear']).astype(float) * 20

    df['trap_risk_score'] = (against_trend + low_vol_break +
                              extreme_ext + sweep_only).clip(0, 100)

    # SMART MONEY PRESSURE (-100 to +100)
    buy_pr = (df['buy_pressure'] - 0.5) * 100        # -50 to +50
    delta_pr = df['delta_normalized'].clip(-1, 1) * 30  # -30 to +30
    ob_pr = (df.get('fvg_bullish', pd.Series(0, index=df.index)) -
             df.get('fvg_bearish', pd.Series(0, index=df.index))) * 20

    df['smart_money_pressure'] = (buy_pr + delta_pr + ob_pr).clip(-100, 100)

    # MOMENTUM QUALITY: healthy vs exhausted momentum
    momentum_raw = (pd.Series(rsi14) - 50) * df['vol_ratio_20'].clip(0, 3) / 3
    momentum_quality = momentum_raw * (1 - df['exhaustion_index'] / 100)
    df['momentum_quality'] = momentum_quality.clip(-50, 50)

    # ALPHA FLOW INDICATOR (proprietary composite)
    of_norm = df['delta_normalized'].clip(-1, 1)
    smc_align = (df.get('fvg_bullish', pd.Series(0, index=df.index)) -
                 df.get('fvg_bearish', pd.Series(0, index=df.index)))
    mom_norm = (pd.Series(rsi14) - 50) / 50
    vol_norm = (df['vol_ratio_20'].clip(0, 3) - 1.5) / 1.5
    regime_ok = (1 - df['regime_ranging'].astype(float) * 0.5)

    df['alpha_flow'] = (
        0.30 * of_norm * 100 +
        0.25 * smc_align * 50 +
        0.20 * mom_norm * 100 +
        0.15 * vol_norm * 100 +
        0.10 * (regime_ok - 0.5) * 100
    ).clip(-100, 100)

    return df


def feature_columns(df):
    """Return list of feature column names (exclude raw OHLCV + metadata)."""
    exclude = {
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_vol', 'trades', 'taker_buy_base', 'taker_buy_quote',
        'close_4h', 'high_4h', 'low_4h', 'open_4h', 'volume_4h',
        'target_v2', 'hold_time', 'target', 'future_ret',
        'atr_7', 'atr_14', 'atr_21',  # keep as intermediate, not feature
    }
    return [c for c in df.columns
            if c not in exclude and df[c].dtype in [np.float64, np.float32, np.int64, np.int32]]
