import sys
sys.path.insert(0, '.')
from news_engine import fetch_coingecko_news, fetch_binance_news, fetch_cryptopanic_news, fetch_all_news

print("Testing CoinGecko News...")
arts = fetch_coingecko_news()
print(f"CoinGecko: {len(arts)} articles")
for a in arts[:3]:
    print(f"  {a['title'][:70]}... [{a['sentiment']}]")

print("\nTesting Binance News...")
bn = fetch_binance_news()
print(f"Binance: {len(bn)} articles")
for a in bn[:3]:
    print(f"  {a['title'][:70]}... [{a['sentiment']}]")

print("\nTesting CryptoPanic...")
cp = fetch_cryptopanic_news()
print(f"CryptoPanic: {len(cp)} articles")

print("\nTesting full aggregation...")
data = fetch_all_news()
print(f"Total articles: {len(data['articles'])}")
print(f"Market overview: {data['market_overview']}")
print(f"Trending: {len(data['trending'])}")
for coin, s in data['coin_sentiment'].items():
    if s['count'] > 0:
        print(f"  {coin}: {s['label']} ({s['score']}) - {s['count']} articles")
