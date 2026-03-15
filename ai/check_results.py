import json
import os

trained_dir = os.path.join(os.path.dirname(__file__), 'trained')

for f in sorted(os.listdir(trained_dir)):
    if f.endswith('_results.json'):
        symbol = f.replace('_results.json', '')
        with open(os.path.join(trained_dir, f)) as fh:
            r = json.load(fh)
        e = r.get('ensemble', {})
        print(f'\n{symbol} Training Results:')
        print(f'  Features: {r.get("feature_count", "?")} | Data rows: {r.get("data_rows", "?")}')
        print(f'  Ensemble accuracy:    {e.get("accuracy", 0):.2%}')
        print(f'  High-conf (>65%):     {e.get("high_conf_accuracy", 0):.2%} ({e.get("high_conf_count", 0)} preds)')
        print(f'  Very-high-conf (>75%): {e.get("very_high_conf_accuracy", 0):.2%} ({e.get("very_high_conf_count", 0)} preds)')
        
        for k, v in r.items():
            if isinstance(v, dict) and 'accuracy' in v and k not in ('ensemble',):
                print(f'  {k:20s}: {v["accuracy"]:.2%}')
        
        tf = r.get('top_features', {})
        if tf:
            top3 = list(tf.items())[:3]
            print(f'  Top features: {", ".join(f[0] for f in top3)}')
