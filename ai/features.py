"""
Calculates 120+ features for ML training.
Every feature is computed from real OHLCV data.
"""

import numpy as np
import pandas as pd


def build_features(df):
    """Add 120+ technical features to dataframe."""
    df = df.copy()
    c = df['close'].values.astype(float)
    h = df['high'].values.astype(float)
    l = df['low'].values.astype(float)
    o = df['open'].values.astype(float)
    v = df['volume'].values.astype(float)

    # ================================================================
    # 1. RETURNS (12 features)
    # ================================================================
    for p in [1,2,3,5,10,20,30,50]:
        df[f'ret_{p}'] = pd.Series(c).pct_change(p)
    df['ret_vol_5'] = pd.Series(c).pct_change().rolling(5).std()
    df['ret_vol_10'] = pd.Series(c).pct_change().rolling(10).std()
    df['ret_vol_20'] = pd.Series(c).pct_change().rolling(20).std()
    df['ret_vol_50'] = pd.Series(c).pct_change().rolling(50).std()

    # ================================================================
    # 2. MOVING AVERAGES — distance from price (20 features)
    # ================================================================
    for p in [5,7,10,14,20,25,30,50,100,200]:
        ma = pd.Series(c).rolling(p).mean()
        df[f'dist_sma_{p}'] = (pd.Series(c) - ma) / ma

    for p in [5,9,12,21,26,50,100,200]:
        em = pd.Series(c).ewm(span=p).mean()
        df[f'dist_ema_{p}'] = (pd.Series(c) - em) / em

    # MA cross signals
    sma20 = pd.Series(c).rolling(20).mean()
    sma50 = pd.Series(c).rolling(50).mean()
    sma200 = pd.Series(c).rolling(200).mean()
    df['sma20_above_50'] = (sma20 > sma50).astype(int)
    df['sma50_above_200'] = (sma50 > sma200).astype(int)
    df['price_above_sma20'] = (pd.Series(c) > sma20).astype(int)
    df['price_above_sma50'] = (pd.Series(c) > sma50).astype(int)
    df['price_above_sma200'] = (pd.Series(c) > sma200).astype(int)

    # ================================================================
    # 3. RSI variants (7 features)
    # ================================================================
    for period in [6, 14, 21]:
        delta = pd.Series(c).diff()
        gain = delta.where(delta > 0, 0).rolling(period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
        rs = gain / (loss + 1e-10)
        df[f'rsi_{period}'] = 100 - (100 / (1 + rs))

    df['rsi_14_sma'] = df['rsi_14'].rolling(10).mean()
    df['rsi_momentum'] = df['rsi_14'] - df['rsi_14'].shift(5)
    df['rsi_oversold'] = (df['rsi_14'] < 30).astype(int)
    df['rsi_overbought'] = (df['rsi_14'] > 70).astype(int)

    # ================================================================
    # 4. MACD (5 features)
    # ================================================================
    ema12 = pd.Series(c).ewm(span=12).mean()
    ema26 = pd.Series(c).ewm(span=26).mean()
    df['macd'] = ema12 - ema26
    df['macd_signal'] = df['macd'].ewm(span=9).mean()
    df['macd_hist'] = df['macd'] - df['macd_signal']
    df['macd_cross'] = np.sign(df['macd_hist']).diff()
    df['macd_hist_momentum'] = df['macd_hist'] - df['macd_hist'].shift(3)

    # ================================================================
    # 5. BOLLINGER BANDS (5 features)
    # ================================================================
    bb_sma = pd.Series(c).rolling(20).mean()
    bb_std = pd.Series(c).rolling(20).std()
    df['bb_upper'] = bb_sma + 2 * bb_std
    df['bb_lower'] = bb_sma - 2 * bb_std
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / bb_sma
    df['bb_pct'] = (pd.Series(c) - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10)
    df['bb_squeeze'] = (df['bb_width'] < df['bb_width'].rolling(50).quantile(0.2)).astype(int)

    # ================================================================
    # 6. ATR / VOLATILITY (8 features)
    # ================================================================
    tr_hl = pd.Series(h) - pd.Series(l)
    tr_hc = abs(pd.Series(h) - pd.Series(c).shift(1))
    tr_lc = abs(pd.Series(l) - pd.Series(c).shift(1))
    tr = pd.concat([tr_hl, tr_hc, tr_lc], axis=1).max(axis=1)

    for p in [7, 14, 21]:
        atr_val = tr.rolling(p).mean()
        df[f'atr_{p}'] = atr_val
        df[f'atr_{p}_pct'] = atr_val / pd.Series(c)

    df['volatility_ratio'] = tr.rolling(5).mean() / (tr.rolling(20).mean() + 1e-10)
    df['range_pct'] = (pd.Series(h) - pd.Series(l)) / pd.Series(c)

    # ================================================================
    # 7. VOLUME (12 features)
    # ================================================================
    for p in [5, 10, 20, 50]:
        vol_ma = pd.Series(v).rolling(p).mean()
        df[f'vol_ratio_{p}'] = pd.Series(v) / (vol_ma + 1e-10)

    df['vol_trend'] = pd.Series(v).rolling(5).mean() / (pd.Series(v).rolling(20).mean() + 1e-10)

    # OBV
    obv_vals = np.where(np.diff(c, prepend=c[0]) > 0, v, np.where(np.diff(c, prepend=c[0]) < 0, -v, 0))
    df['obv'] = np.cumsum(obv_vals)
    obv_sma = pd.Series(df['obv']).rolling(20).mean()
    df['obv_signal'] = (df['obv'] > obv_sma).astype(int)

    # VWAP
    if 'quote_vol' in df.columns:
        df['vwap'] = df['quote_vol'] / (pd.Series(v) + 1e-10)
        df['dist_vwap'] = (pd.Series(c) - df['vwap']) / (df['vwap'] + 1e-10)

    # Buy pressure
    if 'taker_buy_base' in df.columns:
        df['buy_pressure'] = df['taker_buy_base'] / (pd.Series(v) + 1e-10)
        df['buy_pressure_ma'] = df['buy_pressure'].rolling(10).mean()

    # MFI
    tp = (pd.Series(h) + pd.Series(l) + pd.Series(c)) / 3
    mf = tp * pd.Series(v)
    pos_mf = mf.where(tp > tp.shift(1), 0).rolling(14).sum()
    neg_mf = mf.where(tp <= tp.shift(1), 0).rolling(14).sum()
    df['mfi'] = 100 - (100 / (1 + pos_mf / (neg_mf + 1e-10)))

    # CMF
    clv = ((pd.Series(c) - pd.Series(l)) - (pd.Series(h) - pd.Series(c))) / (pd.Series(h) - pd.Series(l) + 1e-10)
    df['cmf'] = (clv * pd.Series(v)).rolling(20).sum() / (pd.Series(v).rolling(20).sum() + 1e-10)

    # ================================================================
    # 8. STOCHASTIC (4 features)
    # ================================================================
    low14 = pd.Series(l).rolling(14).min()
    high14 = pd.Series(h).rolling(14).max()
    df['stoch_k'] = 100 * (pd.Series(c) - low14) / (high14 - low14 + 1e-10)
    df['stoch_d'] = df['stoch_k'].rolling(3).mean()
    df['stoch_cross'] = np.sign(df['stoch_k'] - df['stoch_d']).diff()
    df['stoch_oversold'] = (df['stoch_k'] < 20).astype(int)

    # ================================================================
    # 9. WILLIAMS %R (2 features)
    # ================================================================
    df['williams_r'] = -100 * (high14 - pd.Series(c)) / (high14 - low14 + 1e-10)
    df['williams_oversold'] = (df['williams_r'] < -80).astype(int)

    # ================================================================
    # 10. CCI (2 features)
    # ================================================================
    tp2 = (pd.Series(h) + pd.Series(l) + pd.Series(c)) / 3
    tp_sma = tp2.rolling(20).mean()
    tp_mad = tp2.rolling(20).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
    df['cci'] = (tp2 - tp_sma) / (0.015 * tp_mad + 1e-10)
    df['cci_signal'] = np.where(df['cci'] > 100, 1, np.where(df['cci'] < -100, -1, 0))

    # ================================================================
    # 11. CANDLE PATTERNS (10 features)
    # ================================================================
    body = abs(pd.Series(c) - pd.Series(o))
    full_range = pd.Series(h) - pd.Series(l) + 1e-10
    upper_shadow = pd.Series(h) - pd.concat([pd.Series(c), pd.Series(o)], axis=1).max(axis=1)
    lower_shadow = pd.concat([pd.Series(c), pd.Series(o)], axis=1).min(axis=1) - pd.Series(l)

    df['body_pct'] = body / full_range
    df['upper_shadow_pct'] = upper_shadow / full_range
    df['lower_shadow_pct'] = lower_shadow / full_range
    df['is_green'] = (pd.Series(c) > pd.Series(o)).astype(int)
    df['is_doji'] = (df['body_pct'] < 0.1).astype(int)
    df['is_hammer'] = ((df['lower_shadow_pct'] > 0.6) & (df['body_pct'] < 0.3)).astype(int)
    df['is_shooting_star'] = ((df['upper_shadow_pct'] > 0.6) & (df['body_pct'] < 0.3)).astype(int)

    # Consecutive candles
    green_streak = []
    cnt = 0
    for g in df['is_green']:
        cnt = cnt + 1 if g == 1 else 0
        green_streak.append(cnt)
    df['green_streak'] = green_streak

    red_streak = []
    cnt = 0
    for g in df['is_green']:
        cnt = cnt + 1 if g == 0 else 0
        red_streak.append(cnt)
    df['red_streak'] = red_streak

    df['engulfing'] = ((df['is_green'] == 1) & (df['is_green'].shift(1) == 0) &
                       (pd.Series(c) > pd.Series(o).shift(1)) &
                       (pd.Series(o) < pd.Series(c).shift(1))).astype(int)

    # ================================================================
    # 12. POSITION IN RANGE (6 features)
    # ================================================================
    for p in [20, 50, 100]:
        rng_high = pd.Series(h).rolling(p).max()
        rng_low = pd.Series(l).rolling(p).min()
        df[f'range_pos_{p}'] = (pd.Series(c) - rng_low) / (rng_high - rng_low + 1e-10)
        df[f'dist_high_{p}'] = (pd.Series(c) - rng_high) / rng_high

    # ================================================================
    # 13. STATISTICAL (8 features)
    # ================================================================
    returns = pd.Series(c).pct_change()
    df['return_skew'] = returns.rolling(20).skew()
    df['return_kurt'] = returns.rolling(20).kurt()
    df['price_zscore_20'] = (pd.Series(c) - pd.Series(c).rolling(20).mean()) / (pd.Series(c).rolling(20).std() + 1e-10)
    df['price_zscore_50'] = (pd.Series(c) - pd.Series(c).rolling(50).mean()) / (pd.Series(c).rolling(50).std() + 1e-10)
    df['vol_zscore'] = (pd.Series(v) - pd.Series(v).rolling(20).mean()) / (pd.Series(v).rolling(20).std() + 1e-10)

    # Hurst exponent approximation
    def hurst_approx(series, max_lag=20):
        lags = range(2, max_lag)
        tau = [np.std(np.subtract(series[lag:], series[:-lag])) for lag in lags]
        reg = np.polyfit(np.log(list(lags)), np.log([t if t > 0 else 1e-10 for t in tau]), 1)
        return reg[0]

    df['hurst'] = returns.rolling(100).apply(
        lambda x: hurst_approx(x.values) if len(x) >= 100 else 0.5, raw=False
    )

    # Autocorrelation
    df['autocorr_1'] = returns.rolling(30).apply(lambda x: x.autocorr(lag=1) if len(x) > 1 else 0, raw=False)
    df['autocorr_5'] = returns.rolling(30).apply(lambda x: x.autocorr(lag=5) if len(x) > 5 else 0, raw=False)

    # ================================================================
    # 14. TIME (6 features)
    # ================================================================
    if 'timestamp' in df.columns:
        ts = pd.to_datetime(df['timestamp'])
        df['hour_sin'] = np.sin(2 * np.pi * ts.dt.hour / 24)
        df['hour_cos'] = np.cos(2 * np.pi * ts.dt.hour / 24)
        df['dow_sin'] = np.sin(2 * np.pi * ts.dt.dayofweek / 7)
        df['dow_cos'] = np.cos(2 * np.pi * ts.dt.dayofweek / 7)
        df['month_sin'] = np.sin(2 * np.pi * ts.dt.month / 12)
        df['month_cos'] = np.cos(2 * np.pi * ts.dt.month / 12)

    # ================================================================
    # 15. MULTI-TIMEFRAME proxy from 1h (4 features)
    # ================================================================
    df['close_4h_ret'] = pd.Series(c).pct_change(4)
    df['close_12h_ret'] = pd.Series(c).pct_change(12)
    df['close_24h_ret'] = pd.Series(c).pct_change(24)
    df['close_7d_ret'] = pd.Series(c).pct_change(168)

    # ================================================================
    # 16. REAL MULTI-TIMEFRAME (from actual 4h candles) (8 features)
    # ================================================================
    if 'close_4h' in df.columns:
        c4 = df['close_4h'].values.astype(float)
        h4 = df['high_4h'].values.astype(float)
        l4 = df['low_4h'].values.astype(float)

        # 4h trend
        df['mtf_4h_ret_1'] = pd.Series(c4).pct_change(1)
        df['mtf_4h_ret_3'] = pd.Series(c4).pct_change(3)

        # 4h RSI
        delta4 = pd.Series(c4).diff()
        gain4 = delta4.where(delta4 > 0, 0).rolling(14).mean()
        loss4 = (-delta4.where(delta4 < 0, 0)).rolling(14).mean()
        rs4 = gain4 / (loss4 + 1e-10)
        df['mtf_4h_rsi'] = 100 - (100 / (1 + rs4))

        # 4h SMA position
        sma4_20 = pd.Series(c4).rolling(20).mean()
        df['mtf_4h_dist_sma20'] = (pd.Series(c4) - sma4_20) / (sma4_20 + 1e-10)

        # 4h ATR
        tr4 = pd.concat([pd.Series(h4) - pd.Series(l4),
                         abs(pd.Series(h4) - pd.Series(c4).shift(1)),
                         abs(pd.Series(l4) - pd.Series(c4).shift(1))], axis=1).max(axis=1)
        df['mtf_4h_atr_pct'] = tr4.rolling(14).mean() / (pd.Series(c4) + 1e-10)

        # 4h volatility ratio vs 1h
        atr_1h = tr.rolling(14).mean()
        atr_4h_mapped = tr4.rolling(14).mean()
        df['mtf_vol_ratio_1h_4h'] = atr_1h / (atr_4h_mapped + 1e-10)

        # 4h trend alignment with 1h
        sma1h_20 = pd.Series(c).rolling(20).mean()
        df['mtf_trend_aligned'] = ((pd.Series(c) > sma1h_20) & (pd.Series(c4) > sma4_20)).astype(int)

    # ================================================================
    # 17. FUNDING RATE FEATURES (6 features)
    # ================================================================
    if 'funding_rate' in df.columns:
        fr = df['funding_rate'].values.astype(float)
        df['fr_current'] = fr
        df['fr_ma_8'] = pd.Series(fr).rolling(8).mean()  # 8 funding periods = 1 day
        df['fr_cumulative_3d'] = pd.Series(fr).rolling(24).sum()  # ~3 days cumulative
        df['fr_extreme_pos'] = (pd.Series(fr) > 0.001).astype(int)  # overleveraged long
        df['fr_extreme_neg'] = (pd.Series(fr) < -0.001).astype(int)  # overleveraged short
        df['fr_momentum'] = pd.Series(fr) - pd.Series(fr).shift(8)

    # ================================================================
    # 18. OPEN INTEREST FEATURES (8 features)
    # ================================================================
    if 'open_interest' in df.columns:
        oi = df['open_interest'].values.astype(float)
        df['oi_change_1h'] = pd.Series(oi).pct_change(1)
        df['oi_change_4h'] = pd.Series(oi).pct_change(4)
        df['oi_change_24h'] = pd.Series(oi).pct_change(24)
        df['oi_ma_ratio'] = pd.Series(oi) / (pd.Series(oi).rolling(24).mean() + 1e-10)
        df['oi_zscore'] = (pd.Series(oi) - pd.Series(oi).rolling(48).mean()) / (pd.Series(oi).rolling(48).std() + 1e-10)

        # OI + price divergence (OI up + price down = bearish accumulation)
        price_ret = pd.Series(c).pct_change(4)
        oi_ret = pd.Series(oi).pct_change(4)
        df['oi_price_diverge'] = oi_ret - price_ret  # positive = OI growing faster than price
        df['oi_vol_ratio'] = pd.Series(oi) / (pd.Series(v).rolling(24).sum() + 1e-10)

        # OI spike detection
        oi_std = pd.Series(oi).pct_change().rolling(48).std()
        df['oi_spike'] = (abs(pd.Series(oi).pct_change()) > 2 * oi_std).astype(int)

    # ================================================================
    # 19. LIQUIDATION ZONE FEATURES (3 features)
    # ================================================================
    # Estimate where leverage traders would get liquidated
    for lev in [10, 20, 50]:
        liq_long = pd.Series(c) * (1 - 1/lev)   # long liquidation price
        liq_short = pd.Series(c) * (1 + 1/lev)   # short liquidation price
        # How close current price is to recent low (long liq zone)
        recent_low = pd.Series(l).rolling(24).min()
        df[f'liq_dist_long_{lev}x'] = (pd.Series(c) - recent_low) / (pd.Series(c) + 1e-10)

    # ================================================================
    # CLEANUP
    # ================================================================
    df = df.replace([np.inf, -np.inf], 0)
    df = df.bfill().fillna(0)

    return df


def feature_columns(df):
    """Return only feature column names."""
    skip = {'timestamp','open','high','low','close','volume',
            'close_time','quote_vol','trades','taker_buy_base',
            'taker_buy_quote','ignore','target','future_ret',
            'bb_upper','bb_lower','obv','vwap','atr_7','atr_14','atr_21',
            'close_4h','high_4h','low_4h','open_4h','volume_4h',
            'funding_rate','open_interest','oi_value'}
    return [c for c in df.columns if c not in skip]


if __name__ == '__main__':
    from data import fetch_binance
    df = fetch_binance('BTCUSDT', '1h', 100)
    df = build_features(df)
    cols = feature_columns(df)
    print(f'Total features: {len(cols)}')
    for c in sorted(cols):
        print(f'  {c}')
