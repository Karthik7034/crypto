"""
NexusAI — Advanced Backtesting Engine
=======================================
Professional backtesting with:
  - Walk-Forward Optimization
  - Monte Carlo Simulation
  - Stress Testing (extreme volatility scenarios)
  - Regime-stratified analysis
  - Bootstrap confidence intervals

Validates strategies under realistic conditions.
"""

import numpy as np
import pandas as pd
from datetime import datetime
from typing import Optional
import json
import os


class MonteCarloEngine:
    """
    Monte Carlo simulation for strategy robustness testing.

    Generates thousands of randomized trade sequences
    to estimate confidence intervals for key metrics.
    """

    def simulate(self, trade_returns: list, n_simulations: int = 5000,
                 n_trades_per_sim: Optional[int] = None) -> dict:
        """
        Run Monte Carlo simulation on historical trade returns.

        Args:
            trade_returns: List of per-trade R returns (e.g., [1.5, -1.0, 2.0, ...])
            n_simulations: Number of random simulations
            n_trades_per_sim: Trades per simulation (default: same as input)

        Returns: Distribution statistics and confidence intervals
        """
        if len(trade_returns) < 10:
            return {'error': 'Need at least 10 trades for Monte Carlo'}

        returns = np.array(trade_returns, dtype=float)
        n_trades = n_trades_per_sim or len(returns)

        # Run simulations — randomly resample trade returns
        sim_total_returns = np.zeros(n_simulations)
        sim_max_drawdowns = np.zeros(n_simulations)
        sim_win_rates = np.zeros(n_simulations)
        sim_profit_factors = np.zeros(n_simulations)
        sim_sharpes = np.zeros(n_simulations)

        for i in range(n_simulations):
            # Random resample with replacement
            sampled = np.random.choice(returns, size=n_trades, replace=True)

            # Total return
            sim_total_returns[i] = np.sum(sampled)

            # Win rate
            sim_win_rates[i] = np.mean(sampled > 0) * 100

            # Max drawdown
            cumulative = np.cumsum(sampled)
            peak = np.maximum.accumulate(cumulative)
            dd = peak - cumulative
            sim_max_drawdowns[i] = np.max(dd) if len(dd) > 0 else 0

            # Profit factor
            gross_profit = np.sum(sampled[sampled > 0])
            gross_loss = abs(np.sum(sampled[sampled < 0]))
            sim_profit_factors[i] = gross_profit / max(gross_loss, 0.01)

            # Sharpe
            if np.std(sampled) > 0:
                sim_sharpes[i] = np.mean(sampled) / np.std(sampled) * np.sqrt(252)

        # Calculate percentiles
        percentiles = [5, 10, 25, 50, 75, 90, 95]

        return {
            'n_simulations': n_simulations,
            'n_trades': n_trades,
            'total_return': {
                'mean': round(float(np.mean(sim_total_returns)), 2),
                'std': round(float(np.std(sim_total_returns)), 2),
                'percentiles': {
                    f'p{p}': round(float(np.percentile(sim_total_returns, p)), 2)
                    for p in percentiles
                },
                'prob_positive': round(float(np.mean(sim_total_returns > 0)) * 100, 1),
            },
            'max_drawdown': {
                'mean': round(float(np.mean(sim_max_drawdowns)), 2),
                'percentiles': {
                    f'p{p}': round(float(np.percentile(sim_max_drawdowns, p)), 2)
                    for p in percentiles
                },
                'worst_case_95': round(float(np.percentile(sim_max_drawdowns, 95)), 2),
            },
            'win_rate': {
                'mean': round(float(np.mean(sim_win_rates)), 1),
                'percentiles': {
                    f'p5': round(float(np.percentile(sim_win_rates, 5)), 1),
                    f'p50': round(float(np.percentile(sim_win_rates, 50)), 1),
                    f'p95': round(float(np.percentile(sim_win_rates, 95)), 1),
                },
            },
            'profit_factor': {
                'mean': round(float(np.mean(sim_profit_factors)), 2),
                'percentiles': {
                    f'p5': round(float(np.percentile(sim_profit_factors, 5)), 2),
                    f'p50': round(float(np.percentile(sim_profit_factors, 50)), 2),
                    f'p95': round(float(np.percentile(sim_profit_factors, 95)), 2),
                },
                'prob_above_1': round(float(np.mean(sim_profit_factors > 1)) * 100, 1),
            },
            'sharpe': {
                'mean': round(float(np.mean(sim_sharpes)), 2),
                'percentiles': {
                    f'p5': round(float(np.percentile(sim_sharpes, 5)), 2),
                    f'p50': round(float(np.percentile(sim_sharpes, 50)), 2),
                    f'p95': round(float(np.percentile(sim_sharpes, 95)), 2),
                },
            },
            'ruin_probability': round(float(np.mean(sim_total_returns < -len(returns) * 0.5)) * 100, 2),
            'timestamp': datetime.now().isoformat(),
        }


class StressTestEngine:
    """
    Stress testing under extreme market conditions.

    Simulates:
    - Flash crash scenarios
    - Extended bear markets
    - High volatility regimes
    - Liquidity droughts
    - Black swan events
    """

    SCENARIOS = {
        'flash_crash': {
            'name': 'Flash Crash',
            'description': 'Sudden 15-30% drop in 1-2 hours',
            'return_shock': -0.20,
            'vol_multiplier': 5.0,
            'duration_hours': 2,
        },
        'bear_market': {
            'name': 'Extended Bear Market',
            'description': 'Sustained downtrend for 30 days',
            'return_shock': -0.05,
            'vol_multiplier': 2.0,
            'duration_hours': 720,
        },
        'high_volatility': {
            'name': 'Extreme Volatility',
            'description': '3x normal volatility for 7 days',
            'return_shock': 0,
            'vol_multiplier': 3.0,
            'duration_hours': 168,
        },
        'liquidity_crisis': {
            'name': 'Liquidity Crisis',
            'description': 'Thin orderbooks, 5x normal spreads',
            'return_shock': -0.08,
            'vol_multiplier': 4.0,
            'duration_hours': 48,
        },
        'black_swan': {
            'name': 'Black Swan Event',
            'description': 'Terra/FTX-level event: -50% drawdown',
            'return_shock': -0.40,
            'vol_multiplier': 8.0,
            'duration_hours': 72,
        },
    }

    def run_stress_test(self, trade_returns: list, scenario_name: str = 'flash_crash') -> dict:
        """
        Apply stress scenario to historical returns and measure impact.
        """
        scenario = self.SCENARIOS.get(scenario_name, self.SCENARIOS['flash_crash'])
        returns = np.array(trade_returns, dtype=float)

        if len(returns) < 10:
            return {'error': 'Need at least 10 trades for stress test'}

        # Original metrics
        original = self._calc_metrics(returns)

        # Apply stress: scale returns and add shock
        stressed_returns = returns * scenario['vol_multiplier']
        # Add shock to a portion of trades
        shock_trades = max(1, int(len(stressed_returns) * 0.1))
        stressed_returns[:shock_trades] += scenario['return_shock']

        stressed = self._calc_metrics(stressed_returns)

        return {
            'scenario': scenario,
            'original': original,
            'stressed': stressed,
            'impact': {
                'total_return_change': round(float(stressed['total_return'] - original['total_return']), 2),
                'max_dd_increase': round(float(stressed['max_drawdown'] - original['max_drawdown']), 2),
                'win_rate_change': round(float(stressed['win_rate'] - original['win_rate']), 1),
                'survives': stressed['total_return'] > -len(returns) * 0.5,
            },
        }

    def run_all_stress_tests(self, trade_returns: list) -> dict:
        """Run all predefined stress scenarios."""
        results = {}
        for name in self.SCENARIOS:
            results[name] = self.run_stress_test(trade_returns, name)

        # Summary
        survival_count = sum(1 for r in results.values()
                             if isinstance(r, dict) and r.get('impact', {}).get('survives', False))

        return {
            'scenarios': results,
            'survival_rate': f'{survival_count}/{len(self.SCENARIOS)}',
            'worst_case_dd': max(
                r.get('stressed', {}).get('max_drawdown', 0)
                for r in results.values() if isinstance(r, dict)
            ),
        }

    def _calc_metrics(self, returns: np.ndarray) -> dict:
        """Calculate basic metrics for a return series."""
        cumulative = np.cumsum(returns)
        peak = np.maximum.accumulate(cumulative)
        dd = peak - cumulative

        wins = np.sum(returns > 0)
        total = len(returns)

        return {
            'total_return': round(float(np.sum(returns)), 2),
            'win_rate': round(float(wins / max(total, 1)) * 100, 1),
            'max_drawdown': round(float(np.max(dd)) if len(dd) > 0 else 0, 2),
            'sharpe': round(float(np.mean(returns) / max(np.std(returns), 1e-10) * np.sqrt(252)), 2),
            'avg_return': round(float(np.mean(returns)), 4),
        }


class WalkForwardValidator:
    """
    Walk-Forward Optimization with expanding/sliding window.

    Tests strategy robustness by training on past data,
    testing on future data, then sliding forward.
    """

    def validate(self, signals_with_outcomes: list, window_size: int = 50,
                 step_size: int = 10) -> dict:
        """
        Walk-forward analysis of signal quality over time.

        Args:
            signals_with_outcomes: List of dicts with 'quality_score', 'outcome', 'profit_r'
            window_size: Number of signals per window
            step_size: How many signals to slide forward

        Returns: Walk-forward performance analysis
        """
        if len(signals_with_outcomes) < window_size + step_size:
            return {'error': f'Need at least {window_size + step_size} signals'}

        windows = []
        n = len(signals_with_outcomes)

        for start in range(0, n - window_size, step_size):
            window = signals_with_outcomes[start:start + window_size]

            # In-sample: first 70% of window
            is_size = int(window_size * 0.7)
            in_sample = window[:is_size]
            out_sample = window[is_size:]

            # Calculate metrics for each
            is_wins = sum(1 for s in in_sample if s.get('outcome') == 'tp1_hit')
            is_total = sum(1 for s in in_sample if s.get('outcome') in ('tp1_hit', 'sl_hit'))

            os_wins = sum(1 for s in out_sample if s.get('outcome') == 'tp1_hit')
            os_total = sum(1 for s in out_sample if s.get('outcome') in ('tp1_hit', 'sl_hit'))

            is_wr = round(is_wins / max(is_total, 1) * 100, 1)
            os_wr = round(os_wins / max(os_total, 1) * 100, 1)

            # Overfitting ratio: if in-sample >> out-sample, likely overfit
            overfit_ratio = round((is_wr - os_wr) / max(is_wr, 1), 3) if is_wr > 0 else 0

            # Average quality score
            avg_quality = round(np.mean([s.get('quality_score', 0) for s in window]), 1)

            windows.append({
                'window_start': start,
                'window_end': start + window_size,
                'in_sample_wr': is_wr,
                'out_sample_wr': os_wr,
                'overfit_ratio': overfit_ratio,
                'avg_quality': avg_quality,
                'total_signals': len(window),
            })

        # Summary
        avg_is_wr = round(np.mean([w['in_sample_wr'] for w in windows]), 1)
        avg_os_wr = round(np.mean([w['out_sample_wr'] for w in windows]), 1)
        avg_overfit = round(np.mean([w['overfit_ratio'] for w in windows]), 3)

        return {
            'windows': windows,
            'summary': {
                'n_windows': len(windows),
                'avg_in_sample_wr': avg_is_wr,
                'avg_out_sample_wr': avg_os_wr,
                'avg_overfit_ratio': avg_overfit,
                'is_robust': avg_overfit < 0.15 and avg_os_wr > 45,
                'degradation_pct': round(float((avg_is_wr - avg_os_wr) / max(avg_is_wr, 1) * 100), 1),
            },
            'timestamp': datetime.now().isoformat(),
        }


# ═══ SINGLETONS ═══
_mc_engine = None
_stress_engine = None
_wf_validator = None

def get_monte_carlo() -> MonteCarloEngine:
    global _mc_engine
    if _mc_engine is None:
        _mc_engine = MonteCarloEngine()
    return _mc_engine

def get_stress_tester() -> StressTestEngine:
    global _stress_engine
    if _stress_engine is None:
        _stress_engine = StressTestEngine()
    return _stress_engine

def get_walkforward_validator() -> WalkForwardValidator:
    global _wf_validator
    if _wf_validator is None:
        _wf_validator = WalkForwardValidator()
    return _wf_validator
