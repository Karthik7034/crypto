import requests
import json

r = requests.get('http://localhost:5000/api/prediction/BTCUSDT')
d = r.json()['data']

print(f"Signal: {d['signal']}")
print(f"Confidence: {d['confidence']}%")
print(f"Buy Prob: {d['probabilities']['buy']:.1%}")
print(f"Sell Prob: {d['probabilities']['sell']:.1%}")
print(f"Ensemble Accuracy: {d['ensemble_accuracy']:.2%}")
print(f"High-Conf Accuracy: {d['high_conf_accuracy']:.2%}")
print(f"Agreement: {d['agreement']}%")
print(f"Price: ${d['price']}")
print("Reasoning:")
for reason in d['reasoning']:
    print(f"  {reason['direction']:8s} | {reason['factor']}: {reason['value']}")
print()

# Also show all symbols
r2 = requests.get('http://localhost:5000/api/predictions')
all_data = r2.json()['data']
print("All Predictions:")
for symbol, pred in all_data.items():
    print(f"  {symbol}: {pred['signal']} (conf: {pred['confidence']}%) Buy={pred['probabilities']['buy']:.1%}")
