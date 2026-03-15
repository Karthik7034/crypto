"""
REAL BACKTESTING ENGINE
Tests AI signals against historical data.
Shows actual P&L, not fake numbers.
"""

import numpy as np
import pandas as pd
import json
import os
from datetime import datetime

from data import fetch_binance
from features import build_features, feature_columns
from predict import get_predictor

RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'trained')


def backtest_symbol(symbol, days=90):
    """Backtest trained model on last N days of data."""
    print(f'\nBacktesting {symbol} ({days} days)...')

    predictor = get_predictor(symbol)
    if not predictor.loaded:
        print(f'  No trained model for {symbol}')
        return None

    df = fetch_binance(symbol, '1h', min(days, 400))
    if len(df) < 300:
        print(f'  Not enough data')
        return None

    df = build_features(df)
    avail = [f for f in predictor.features if f in df.columns]
    if len(avail) < 20:
        print(f'  Not enough features available')
        return None

    # Build feature matrix for all rows
    feature_data = {}
    for f in predictor.features:
        if f in df.columns:
            feature_data[f] = df[f].values
        else:
            feature_data[f] = np.zeros(len(df))

    X_all = pd.DataFrame(feature_data)[predictor.features].values
    X_all = predictor.scaler.transform(X_all)
    X_all = np.nan_to_num(X_all, nan=0, posinf=0, neginf=0)

    # Use last 30% as test
    test_start = int(len(X_all) * 0.7)
    trades = []

    for i in range(test_start, len(X_all) - 3):
        X = X_all[i:i+1]

        # Get ensemble probability
        probs = []
        for name, model in predictor.models.items():
            try:
                p = model.predict_proba(X)[0][1]
                w = predictor.weights.get(name, 0.25)
                probs.append(w * p)
            except Exception:
                pass

        if not probs:
            continue

        buy_prob = sum(probs)
        confidence = abs(buy_prob - 0.5) * 200

        # Only trade high confidence signals
        if confidence < 20:
            continue

        entry_price = float(df.iloc[i]['close'])
        is_buy = buy_prob > 0.5

        # Check next 3 candles for outcome
        future_prices = df.iloc[i+1:i+4]['close'].values.astype(float)
        if len(future_prices) < 3:
            continue

        exit_price = float(future_prices[-1])
        max_price = float(max(future_prices))
        min_price = float(min(future_prices))

        if is_buy:
            pnl = (exit_price / entry_price - 1) * 100
            max_favorable = (max_price / entry_price - 1) * 100
            max_adverse = (min_price / entry_price - 1) * 100
        else:
            pnl = (entry_price / exit_price - 1) * 100
            max_favorable = (entry_price / min_price - 1) * 100
            max_adverse = (entry_price / max_price - 1) * 100

        trades.append({
            'entry_time': str(df.iloc[i]['timestamp']),
            'direction': 'BUY' if is_buy else 'SELL',
            'entry': round(entry_price, 2),
            'exit': round(exit_price, 2),
            'pnl_pct': round(pnl, 4),
            'confidence': round(confidence, 1),
            'buy_prob': round(float(buy_prob), 4),
            'max_favorable': round(max_favorable, 4),
            'max_adverse': round(max_adverse, 4),
            'win': pnl > 0,
        })

    if not trades:
        print(f'  No trades generated')
        return None

    # Calculate statistics
    wins = [t for t in trades if t['win']]
    losses = [t for t in trades if not t['win']]
    pnls = [t['pnl_pct'] for t in trades]
    win_pnls = [t['pnl_pct'] for t in wins]
    loss_pnls = [abs(t['pnl_pct']) for t in losses]

    # Stats at different confidence levels
    conf_stats = {}
    for min_conf in [20, 30, 40, 50, 60, 70]:
        filtered = [t for t in trades if t['confidence'] >= min_conf]
        if len(filtered) >= 5:
            f_wins = [t for t in filtered if t['win']]
            conf_stats[str(min_conf)] = {
                'trades': len(filtered),
                'wins': len(f_wins),
                'win_rate': round(len(f_wins) / len(filtered) * 100, 1),
                'avg_pnl': round(float(np.mean([t['pnl_pct'] for t in filtered])), 4),
                'total_pnl': round(float(sum(t['pnl_pct'] for t in filtered)), 2),
            }

    result = {
        'symbol': symbol,
        'period': f'{days} days',
        'total_trades': len(trades),
        'wins': len(wins),
        'losses': len(losses),
        'win_rate': round(len(wins) / len(trades) * 100, 2),
        'total_pnl': round(float(sum(pnls)), 2),
        'avg_pnl': round(float(np.mean(pnls)), 4),
        'avg_win': round(float(np.mean(win_pnls)), 4) if win_pnls else 0,
        'avg_loss': round(float(np.mean(loss_pnls)), 4) if loss_pnls else 0,
        'best_trade': round(float(max(pnls)), 4),
        'worst_trade': round(float(min(pnls)), 4),
        'profit_factor': round(
            float(sum(win_pnls) / sum(loss_pnls)) if loss_pnls and sum(loss_pnls) > 0 else 0, 2
        ),
        'sharpe': round(
            float(np.mean(pnls) / (np.std(pnls) + 1e-10) * np.sqrt(252)), 2
        ),
        'max_drawdown': round(float(_max_drawdown(pnls)), 2),
        'confidence_breakdown': conf_stats,
        'backtested_at': datetime.now().isoformat(),
    }

    # Monthly breakdown
    monthly = {}
    for t in trades:
        month = t['entry_time'][:7]
        if month not in monthly:
            monthly[month] = {'trades': 0, 'wins': 0, 'pnl': 0.0}
        monthly[month]['trades'] += 1
        if t['win']:
            monthly[month]['wins'] += 1
        monthly[month]['pnl'] += t['pnl_pct']

    for m in monthly:
        monthly[m]['pnl'] = round(monthly[m]['pnl'], 2)
        monthly[m]['win_rate'] = round(monthly[m]['wins'] / monthly[m]['trades'] * 100, 1)

    result['monthly'] = monthly

    print(f'  Trades: {len(trades)} | Win rate: {result["win_rate"]:.1f}%')
    print(f'  Total P&L: {result["total_pnl"]:+.2f}% | PF: {result["profit_factor"]:.2f}')
    print(f'  Sharpe: {result["sharpe"]:.2f} | Max DD: {result["max_drawdown"]:.2f}%')

    if conf_stats:
        best_conf = max(conf_stats.items(), key=lambda x: x[1]['win_rate'])
        print(f'  Best conf level: >={best_conf[0]}% -> {best_conf[1]["win_rate"]:.1f}% WR ({best_conf[1]["trades"]} trades)')

    return result


def _max_drawdown(pnls):
    """Calculate maximum drawdown from list of P&L percentages."""
    cumulative = np.cumsum(pnls)
    peak = np.maximum.accumulate(cumulative)
    drawdown = peak - cumulative
    return float(np.max(drawdown)) if len(drawdown) > 0 else 0


def backtest_all():
    """Backtest all trained symbols."""
    print('BACKTESTING ALL MODELS')
    print('=' * 60)

    results = {}
    trained_dir = os.path.join(os.path.dirname(__file__), 'trained')

    # Find all trained symbols
    symbols = set()
    if os.path.exists(trained_dir):
        for f in os.listdir(trained_dir):
            if f.endswith('_scaler.joblib'):
                symbols.add(f.replace('_scaler.joblib', ''))

    for symbol in sorted(symbols):
        try:
            result = backtest_symbol(symbol, 90)
            if result:
                results[symbol] = result
        except Exception as e:
            print(f'  Error backtesting {symbol}: {e}')

    # Save
    path = os.path.join(trained_dir, 'backtest_results.json')
    with open(path, 'w') as f:
        json.dump(results, f, indent=2, default=str)

    # Summary
    print(f'\n{"=" * 60}')
    print('BACKTEST SUMMARY')
    print(f'{"=" * 60}')

    if results:
        avg_wr = float(np.mean([r['win_rate'] for r in results.values()]))
        avg_pf = float(np.mean([r['profit_factor'] for r in results.values()]))
        total_pnl = float(sum(r['total_pnl'] for r in results.values()))

        print(f'\n  Symbols tested:     {len(results)}')
        print(f'  Average win rate:   {avg_wr:.1f}%')
        print(f'  Average PF:         {avg_pf:.2f}')
        print(f'  Total P&L:          {total_pnl:+.2f}%')

        for sym, r in sorted(results.items(), key=lambda x: x[1]['win_rate'], reverse=True):
            print(f'  {sym:12s}: WR={r["win_rate"]:5.1f}% | PnL={r["total_pnl"]:+7.2f}% | PF={r["profit_factor"]:4.2f} | Trades={r["total_trades"]}')

    return results


if __name__ == '__main__':
    backtest_all()
