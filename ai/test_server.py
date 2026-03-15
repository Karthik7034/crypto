import requests
import json

# Test health
r = requests.get('http://127.0.0.1:5000/api/health')
print("Health:", json.dumps(r.json(), indent=2))

# Test BTC prediction
r = requests.get('http://127.0.0.1:5000/api/prediction/BTC')
d = r.json()['data']
print(f"\nBTC: {d['signal']} (confidence={d['confidence']}%)")
print(f"  Ensemble accuracy: {d['ensemble_accuracy']:.2%}")
print(f"  High-conf accuracy: {d['high_conf_accuracy']:.2%}")
print(f"  Entry: {d['entry']} | SL: {d['stopLoss']} | TP1: {d['tp1']} | TP2: {d['tp2']}")
print(f"  Buy prob: {d['probabilities']['buy']:.1%} | Sell prob: {d['probabilities']['sell']:.1%}")
print(f"  Agreement: {d['agreement']}%")
print(f"  Models: {list(d['models'].keys())}")
print(f"  Reasoning:")
for r_item in d.get('reasoning', []):
    print(f"    {r_item['direction']:8s} | {r_item['name']}: {r_item['value']}")

# Count all signals
r = requests.get('http://127.0.0.1:5000/api/predictions')
preds = r.json()['data']
print(f"\nAll {len(preds)} predictions:")
for sym, p in sorted(preds.items(), key=lambda x: x[1].get('confidence', 0), reverse=True):
    if p.get('signal', 'HOLD') != 'HOLD':
        print(f"  {sym:12s}: {p['signal']:12s} conf={p['confidence']}%")
    else:
        print(f"  {sym:12s}: HOLD")
