"""Quick backtest runner - uses cached data."""
import json, os, sys
import numpy as np
import pandas as pd
import joblib

TRAINED = os.path.join(os.path.dirname(__file__), 'trained')

def backtest_one(symbol):
    prefix = os.path.join(TRAINED, symbol)
    scaler = joblib.load(f'{prefix}_scaler.joblib')
    features = json.load(open(f'{prefix}_features.json'))
    results = json.load(open(f'{prefix}_results.json'))
    
    models = {}
    for name in ['xgboost', 'lightgbm', 'random_forest', 'gradient_boosting']:
        p = f'{prefix}_{name}.joblib'
        if os.path.exists(p):
            models[name] = joblib.load(p)
    
    weights = results.get('ensemble_weights', {})
    
    # Load cached data
    from data import fetch_binance
    from features import build_features
    
    df = fetch_binance(symbol, '1h', 90)
    if len(df) < 200:
        return None
    
    df = build_features(df)
    
    # Build features
    feat_data = {}
    for f in features:
        feat_data[f] = df[f].values if f in df.columns else np.zeros(len(df))
    
    X = pd.DataFrame(feat_data)[features].values
    X = scaler.transform(X)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
    
    # Backtest last 30%
    start = int(len(X) * 0.7)
    trades = []
    
    for i in range(start, len(X) - 3):
        probs = []
        for name, model in models.items():
            try:
                p = model.predict_proba(X[i:i+1])[0][1]
                probs.append(weights.get(name, 0.25) * p)
            except: pass
        
        if not probs: continue
        buy_prob = sum(probs)
        conf = abs(buy_prob - 0.5) * 200
        if conf < 20: continue
        
        entry = float(df.iloc[i]['close'])
        is_buy = buy_prob > 0.5
        future = df.iloc[i+1:i+4]['close'].values.astype(float)
        if len(future) < 3: continue
        
        exit_p = float(future[-1])
        pnl = ((exit_p/entry - 1) if is_buy else (entry/exit_p - 1)) * 100
        trades.append({'pnl': pnl, 'conf': conf, 'win': pnl > 0})
    
    if not trades: return None
    
    wins = [t for t in trades if t['win']]
    pnls = [t['pnl'] for t in trades]
    win_pnls = [t['pnl'] for t in wins]
    loss_pnls = [abs(t['pnl']) for t in trades if not t['win']]
    
    return {
        'symbol': symbol,
        'total_trades': len(trades),
        'wins': len(wins),
        'losses': len(trades) - len(wins),
        'win_rate': round(len(wins)/len(trades)*100, 2),
        'total_pnl': round(sum(pnls), 2),
        'avg_pnl': round(float(np.mean(pnls)), 4),
        'profit_factor': round(sum(win_pnls)/(sum(loss_pnls)+1e-10), 2),
        'sharpe': round(float(np.mean(pnls)/(np.std(pnls)+1e-10)*np.sqrt(252)), 2),
        'max_drawdown': round(float(np.max(np.maximum.accumulate(np.cumsum(pnls)) - np.cumsum(pnls))), 2),
    }

if __name__ == '__main__':
    symbols = set()
    for f in os.listdir(TRAINED):
        if f.endswith('_scaler.joblib'):
            symbols.add(f.replace('_scaler.joblib', ''))
    
    all_results = {}
    for sym in sorted(symbols):
        print(f'Backtesting {sym}...', end=' ')
        try:
            r = backtest_one(sym)
            if r:
                all_results[sym] = r
                print(f'WR={r["win_rate"]:.1f}% PnL={r["total_pnl"]:+.2f}% PF={r["profit_factor"]:.2f}')
            else:
                print('No trades')
        except Exception as e:
            print(f'Error: {e}')
    
    with open(os.path.join(TRAINED, 'backtest_results.json'), 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f'\nSaved backtest results for {len(all_results)} coins')
    if all_results:
        avg_wr = np.mean([r['win_rate'] for r in all_results.values()])
        total_pnl = sum(r['total_pnl'] for r in all_results.values())
        print(f'Avg WR: {avg_wr:.1f}% | Total PnL: {total_pnl:+.2f}%')
