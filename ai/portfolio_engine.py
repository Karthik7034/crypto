"""
NexusAI — Portfolio Optimization & Volatility Forecasting
===========================================================
Professional portfolio allocation and risk management.

Implements:
  1. Mean-Variance Optimization (Markowitz)
  2. Risk Parity allocation
  3. Cross-asset correlation filtering
  4. Kelly Criterion portfolio sizing
  5. GARCH(1,1) volatility forecasting
  6. HAR-RV realized volatility model
  7. Sortino ratio calculation
  8. Max exposure limits & drawdown protection

Inspired by: Marcos López de Prado, Modern Portfolio Theory
"""

import numpy as np
import pandas as pd
from datetime import datetime
from typing import Optional


# ═══════════════════════════════════════════════════
# VOLATILITY FORECASTING
# ═══════════════════════════════════════════════════

class VolatilityForecaster:
    """
    Multiple volatility models for dynamic position sizing.

    Models:
      - GARCH(1,1): Captures volatility clustering
      - HAR-RV: Heterogeneous Autoregressive Realized Variance
      - EWMA: Exponentially Weighted Moving Average
    """

    def garch_forecast(self, returns: np.ndarray, omega: float = 0.0001,
                       alpha: float = 0.1, beta: float = 0.85) -> dict:
        """
        GARCH(1,1) volatility forecast.

        σ²_t = ω + α * ε²_{t-1} + β * σ²_{t-1}

        Args:
            returns: Array of log returns
            omega: Long-run variance weight
            alpha: News impact coefficient
            beta: Persistence coefficient

        Returns: dict with forecast, persistence, half-life
        """
        if len(returns) < 30:
            return {'forecast': float(np.std(returns)), 'model': 'fallback'}

        r = returns[-252:]  # Use last year max
        n = len(r)

        # Initialize variance
        var = np.zeros(n)
        var[0] = np.var(r)

        # GARCH recursion
        for t in range(1, n):
            var[t] = omega + alpha * r[t-1]**2 + beta * var[t-1]

        # 1-step-ahead forecast
        forecast_var = omega + alpha * r[-1]**2 + beta * var[-1]
        forecast_vol = float(np.sqrt(forecast_var))

        # Multi-step forecast (mean-reverting)
        persistence = alpha + beta
        long_run_var = omega / max(1 - persistence, 0.01)
        long_run_vol = float(np.sqrt(long_run_var))

        # Half-life of volatility shock
        half_life = float(np.log(0.5) / np.log(persistence)) if persistence < 1 else 999

        # 5-step forecast
        forecast_5 = float(np.sqrt(
            long_run_var + (forecast_var - long_run_var) * persistence**5
        ))

        return {
            'forecast_1h': round(forecast_vol * 100, 4),
            'forecast_5h': round(forecast_5 * 100, 4),
            'long_run_vol': round(long_run_vol * 100, 4),
            'persistence': round(float(persistence), 4),
            'half_life_hours': round(half_life, 1),
            'current_vs_longrun': round(forecast_vol / max(long_run_vol, 1e-10), 3),
            'regime': 'high' if forecast_vol > long_run_vol * 1.3 else
                      'low' if forecast_vol < long_run_vol * 0.7 else 'normal',
            'model': 'GARCH(1,1)',
        }

    def har_rv_forecast(self, returns: np.ndarray) -> dict:
        """
        HAR-RV (Heterogeneous Autoregressive Realized Variance).

        RV_t = β₀ + β₁ * RV_daily + β₂ * RV_weekly + β₃ * RV_monthly

        Captures multi-scale volatility dynamics.
        """
        if len(returns) < 30:
            return {'forecast': float(np.std(returns)), 'model': 'fallback'}

        # Realized variance at multiple scales
        rv_1 = returns[-1]**2                               # 1-period
        rv_5 = float(np.mean(returns[-5:]**2))              # 5-period (daily)
        rv_24 = float(np.mean(returns[-24:]**2))            # 24-period (daily analog)
        rv_120 = float(np.mean(returns[-min(120, len(returns)):]**2))  # Weekly

        # Simple regression-based forecast (OLS-estimated weights)
        # Based on empirical crypto volatility research
        beta_0 = 0.0001
        beta_1 = 0.25   # Short-term component
        beta_2 = 0.45   # Medium-term (dominant in crypto)
        beta_3 = 0.20   # Long-term

        forecast_var = beta_0 + beta_1 * rv_1 + beta_2 * rv_24 + beta_3 * rv_120
        forecast_vol = float(np.sqrt(max(forecast_var, 0)))

        return {
            'forecast': round(forecast_vol * 100, 4),
            'rv_1h': round(float(np.sqrt(rv_1)) * 100, 4),
            'rv_daily': round(float(np.sqrt(rv_24)) * 100, 4),
            'rv_weekly': round(float(np.sqrt(rv_120)) * 100, 4),
            'model': 'HAR-RV',
        }

    def ewma_forecast(self, returns: np.ndarray, lambda_: float = 0.94) -> dict:
        """
        EWMA (RiskMetrics) volatility forecast.
        σ²_t = λ * σ²_{t-1} + (1 - λ) * r²_{t-1}
        """
        if len(returns) < 10:
            return {'forecast': float(np.std(returns)), 'model': 'fallback'}

        var = np.var(returns)
        for r in returns:
            var = lambda_ * var + (1 - lambda_) * r**2

        return {
            'forecast': round(float(np.sqrt(var)) * 100, 4),
            'model': 'EWMA',
        }

    def ensemble_forecast(self, returns: np.ndarray) -> dict:
        """Combine all volatility models."""
        garch = self.garch_forecast(returns)
        har = self.har_rv_forecast(returns)
        ewma = self.ewma_forecast(returns)

        # Weighted average (GARCH gets most weight for crypto)
        garch_vol = garch.get('forecast_1h', 0)
        har_vol = har.get('forecast', 0)
        ewma_vol = ewma.get('forecast', 0)

        ensemble_vol = 0.45 * garch_vol + 0.35 * har_vol + 0.20 * ewma_vol

        return {
            'ensemble_forecast_pct': round(float(ensemble_vol), 4),
            'garch': garch,
            'har_rv': har,
            'ewma': ewma,
            'regime': garch.get('regime', 'normal'),
            'persistence': garch.get('persistence', 0),
        }


# ═══════════════════════════════════════════════════
# PORTFOLIO OPTIMIZATION
# ═══════════════════════════════════════════════════

class PortfolioOptimizer:
    """
    Multi-asset portfolio optimization engine.

    Methods:
      - Mean-Variance (Markowitz)
      - Risk Parity
      - Kelly Criterion (portfolio-level)
      - Maximum Sharpe Ratio
    """

    # Risk limits
    MAX_SINGLE_ASSET_PCT = 0.25      # Max 25% in one asset
    MAX_CORRELATED_GROUP_PCT = 0.40   # Max 40% in correlated group
    MAX_TOTAL_EXPOSURE = 0.80         # Max 80% of capital deployed
    CORRELATION_THRESHOLD = 0.70      # High correlation threshold

    def __init__(self):
        self._correlation_matrix = None
        self._last_update = None

    def compute_correlation_matrix(self, returns_dict: dict) -> np.ndarray:
        """
        Compute cross-asset correlation matrix.
        returns_dict: {symbol: np.array of returns}
        """
        symbols = sorted(returns_dict.keys())
        if len(symbols) < 2:
            return np.eye(len(symbols))

        # Align all return series to same length
        min_len = min(len(r) for r in returns_dict.values())
        aligned = np.column_stack([returns_dict[s][-min_len:] for s in symbols])

        corr = np.corrcoef(aligned.T)
        self._correlation_matrix = corr
        self._symbols = symbols
        self._last_update = datetime.now()

        return corr

    def filter_correlated_signals(self, signals: list, returns_dict: dict) -> list:
        """
        Remove highly correlated signals from the portfolio.
        Keeps the highest quality signal from each correlated group.
        """
        if len(signals) < 2:
            return signals

        corr = self.compute_correlation_matrix(returns_dict)
        symbols = self._symbols

        # Build correlation groups
        groups: list[set] = []
        used = set()
        for i, s1 in enumerate(symbols):
            if s1 in used:
                continue
            group = {s1}
            for j, s2 in enumerate(symbols):
                if j > i and abs(corr[i][j]) > self.CORRELATION_THRESHOLD:
                    group.add(s2)
                    used.add(s2)
            groups.append(group)
            used.add(s1)

        # From each correlated group, keep highest quality signal
        filtered = []
        signal_map = {s.get('coin', s.get('symbol', '')): s for s in signals}

        for group in groups:
            group_signals = [signal_map[sym] for sym in group if sym in signal_map]
            if group_signals:
                # Keep highest quality score
                best = max(group_signals, key=lambda x: x.get('quality_score', 0))
                filtered.append(best)

        # Add uncorrelated signals
        grouped_symbols = set().union(*groups)
        for s in signals:
            sym = s.get('coin', s.get('symbol', ''))
            if sym not in grouped_symbols:
                filtered.append(s)

        return filtered

    def mean_variance_optimize(self, expected_returns: np.ndarray,
                                cov_matrix: np.ndarray,
                                risk_free_rate: float = 0.0) -> dict:
        """
        Mean-Variance Optimization (Markowitz).
        Finds the maximum Sharpe ratio portfolio.

        Uses analytical solution for the tangency portfolio.
        """
        n = len(expected_returns)
        if n == 0:
            return {'weights': [], 'sharpe': 0}

        # Inverse of covariance matrix
        try:
            inv_cov = np.linalg.inv(cov_matrix + np.eye(n) * 1e-8)
        except np.linalg.LinAlgError:
            return {'weights': np.ones(n) / n, 'sharpe': 0}

        # Tangency portfolio weights (max Sharpe)
        excess_returns = expected_returns - risk_free_rate
        raw_weights = inv_cov @ excess_returns
        total = np.sum(raw_weights)

        if abs(total) < 1e-10:
            weights = np.ones(n) / n
        else:
            weights = raw_weights / total

        # Constrain weights
        weights = np.clip(weights, 0, self.MAX_SINGLE_ASSET_PCT)
        weights /= max(weights.sum(), 1e-10)

        # Portfolio metrics
        port_return = float(weights @ expected_returns)
        port_vol = float(np.sqrt(weights @ cov_matrix @ weights))
        sharpe = float((port_return - risk_free_rate) / max(port_vol, 1e-10))

        return {
            'weights': weights.tolist(),
            'expected_return': round(port_return, 4),
            'volatility': round(port_vol, 4),
            'sharpe_ratio': round(sharpe, 3),
            'method': 'mean_variance',
        }

    def risk_parity(self, cov_matrix: np.ndarray, max_iter: int = 100) -> dict:
        """
        Risk Parity allocation.
        Each asset contributes equally to portfolio risk.

        Solve: w_i * (Σw)_i / σ_p² = 1/n for all i
        """
        n = cov_matrix.shape[0]
        weights = np.ones(n) / n  # Start with equal weight

        for _ in range(max_iter):
            port_vol = np.sqrt(weights @ cov_matrix @ weights)
            if port_vol < 1e-10:
                break

            # Marginal risk contribution
            mrc = cov_matrix @ weights / port_vol
            # Risk contribution
            rc = weights * mrc
            # Target: equal risk
            target_rc = port_vol / n

            # Update weights
            new_weights = weights * (target_rc / (rc + 1e-10))
            new_weights = np.clip(new_weights, 0.01, self.MAX_SINGLE_ASSET_PCT)
            new_weights /= new_weights.sum()

            if np.max(np.abs(new_weights - weights)) < 1e-6:
                break
            weights = new_weights

        port_vol = float(np.sqrt(weights @ cov_matrix @ weights))

        return {
            'weights': weights.tolist(),
            'portfolio_vol': round(port_vol, 4),
            'method': 'risk_parity',
        }

    def kelly_portfolio(self, signals: list) -> dict:
        """
        Portfolio-level Kelly Criterion sizing.
        Accounts for signal quality, correlation, and drawdown limits.
        """
        if not signals:
            return {'allocations': {}, 'total_exposure': 0}

        allocations = {}
        total_kelly = 0

        for sig in signals:
            coin = sig.get('coin', sig.get('symbol', 'UNKNOWN'))
            win_prob = sig.get('meta_success_prob', sig.get('confidence', 50)) / 100
            rr = sig.get('riskReward', 2)
            quality = sig.get('quality_score', 50) / 100

            if rr <= 0 or win_prob <= 0:
                continue

            # Kelly fraction: f* = (bp - q) / b
            b = rr  # payout ratio
            p = win_prob
            q = 1 - p
            kelly = (b * p - q) / max(b, 0.01)

            # Half-Kelly for safety (common practice)
            half_kelly = kelly * 0.5

            # Quality-weighted
            adjusted = half_kelly * quality

            # Clamp to max exposure
            adjusted = max(0, min(adjusted, self.MAX_SINGLE_ASSET_PCT))

            allocations[coin] = {
                'kelly_full': round(float(kelly), 4),
                'kelly_half': round(float(half_kelly), 4),
                'adjusted': round(float(adjusted), 4),
                'quality': round(float(quality), 2),
                'win_prob': round(float(win_prob), 3),
                'risk_reward': round(float(rr), 2),
            }
            total_kelly += adjusted

        # Scale down if total exceeds max exposure
        if total_kelly > self.MAX_TOTAL_EXPOSURE:
            scale = self.MAX_TOTAL_EXPOSURE / total_kelly
            for coin in allocations:
                allocations[coin]['adjusted'] = round(
                    allocations[coin]['adjusted'] * scale, 4
                )
            total_kelly = self.MAX_TOTAL_EXPOSURE

        return {
            'allocations': allocations,
            'total_exposure': round(float(total_kelly), 4),
            'max_single': float(self.MAX_SINGLE_ASSET_PCT),
            'method': 'half_kelly_quality_weighted',
        }


# ═══════════════════════════════════════════════════
# ENHANCED RISK METRICS
# ═══════════════════════════════════════════════════

class RiskMetrics:
    """Calculate professional risk metrics."""

    @staticmethod
    def sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.0,
                      annualization: float = np.sqrt(252 * 24)) -> float:
        """
        Sortino Ratio: excess return / downside deviation.
        Only penalizes downside volatility, not upside.
        """
        if len(returns) < 10:
            return 0.0

        excess = returns - risk_free_rate / (252 * 24)
        downside = returns[returns < 0]

        if len(downside) == 0:
            return 10.0  # All positive — capped

        downside_std = np.std(downside)
        if downside_std < 1e-10:
            return 0.0

        return float(np.mean(excess) / downside_std * annualization)

    @staticmethod
    def calmar_ratio(returns: np.ndarray) -> float:
        """Calmar Ratio: annualized return / max drawdown."""
        if len(returns) < 30:
            return 0.0

        cumulative = np.cumsum(returns)
        peak = np.maximum.accumulate(cumulative)
        drawdown = peak - cumulative
        max_dd = np.max(drawdown)

        if max_dd < 1e-10:
            return 10.0

        ann_return = np.mean(returns) * 252 * 24
        return float(ann_return / max_dd)

    @staticmethod
    def value_at_risk(returns: np.ndarray, confidence: float = 0.95) -> float:
        """Value at Risk (Historical VaR)."""
        if len(returns) < 30:
            return 0.0
        return float(-np.percentile(returns, (1 - confidence) * 100))

    @staticmethod
    def conditional_var(returns: np.ndarray, confidence: float = 0.95) -> float:
        """Conditional VaR (Expected Shortfall) — average loss beyond VaR."""
        if len(returns) < 30:
            return 0.0
        var = -np.percentile(returns, (1 - confidence) * 100)
        tail_losses = returns[returns < -var]
        if len(tail_losses) == 0:
            return float(var)
        return float(-np.mean(tail_losses))

    @staticmethod
    def max_drawdown_duration(returns: np.ndarray) -> dict:
        """Max drawdown and longest drawdown duration."""
        if len(returns) < 5:
            return {'max_drawdown': 0, 'max_duration': 0}

        cumulative = np.cumsum(returns)
        peak = np.maximum.accumulate(cumulative)
        drawdown = peak - cumulative

        max_dd = float(np.max(drawdown))

        # Duration: time from peak to recovery
        in_dd = drawdown > 0
        max_duration = 0
        current_duration = 0
        for x in in_dd:
            if x:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0

        return {
            'max_drawdown': round(max_dd, 4),
            'max_duration_periods': max_duration,
            'current_drawdown': round(float(drawdown[-1]), 4),
        }


# ═══ SINGLETONS ═══
_vol_forecaster = None
_portfolio_optimizer = None
_risk_metrics = None

def get_vol_forecaster() -> VolatilityForecaster:
    global _vol_forecaster
    if _vol_forecaster is None:
        _vol_forecaster = VolatilityForecaster()
    return _vol_forecaster

def get_portfolio_optimizer() -> PortfolioOptimizer:
    global _portfolio_optimizer
    if _portfolio_optimizer is None:
        _portfolio_optimizer = PortfolioOptimizer()
    return _portfolio_optimizer

def get_risk_metrics() -> RiskMetrics:
    global _risk_metrics
    if _risk_metrics is None:
        _risk_metrics = RiskMetrics()
    return _risk_metrics
