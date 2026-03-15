"""
Real-Time News Intelligence Engine
===================================
Aggregates crypto news from multiple sources, performs NLP sentiment analysis,
and generates per-coin news impact scores that feed into signal predictions.

Sources: CoinGecko News, Binance News, CryptoCompare (free tiers)
"""

import requests
import time
import re
from datetime import datetime, timezone

# ═══════════════════════════════════════════════════════
# COIN ALIASES (for matching news to coins)
# ═══════════════════════════════════════════════════════
COIN_ALIASES = {
    'BTC': ['bitcoin', 'btc', 'satoshi', 'sats'],
    'ETH': ['ethereum', 'eth', 'ether', 'vitalik'],
    'SOL': ['solana', 'sol'],
    'BNB': ['binance', 'bnb', 'binance coin'],
    'XRP': ['ripple', 'xrp'],
    'DOGE': ['dogecoin', 'doge', 'shiba'],
    'ADA': ['cardano', 'ada'],
    'AVAX': ['avalanche', 'avax'],
    'DOT': ['polkadot', 'dot'],
    'LINK': ['chainlink', 'link'],
    'MATIC': ['polygon', 'matic', 'pol'],
    'UNI': ['uniswap', 'uni'],
    'ATOM': ['cosmos', 'atom'],
    'NEAR': ['near', 'near protocol'],
}

# ═══════════════════════════════════════════════════════
# SENTIMENT LEXICON (weighted keywords)
# ═══════════════════════════════════════════════════════
BULLISH_KEYWORDS = {
    # Strong bullish (weight 3)
    'surge': 3, 'soar': 3, 'breakout': 3, 'all-time high': 3, 'ath': 3,
    'moon': 3, 'parabolic': 3, 'explosive': 3, 'institutional adoption': 3,
    # Medium bullish (weight 2)
    'rally': 2, 'bullish': 2, 'pump': 2, 'approved': 2, 'partnership': 2,
    'upgrade': 2, 'milestone': 2, 'record': 2, 'launch': 2, 'adoption': 2,
    'etf approved': 2, 'inflow': 2, 'accumulation': 2, 'buy signal': 2,
    # Light bullish (weight 1)
    'gain': 1, 'rise': 1, 'up': 1, 'higher': 1, 'positive': 1,
    'growth': 1, 'recovery': 1, 'support': 1, 'momentum': 1,
    'integration': 1, 'expansion': 1, 'innovation': 1, 'optimism': 1,
}

BEARISH_KEYWORDS = {
    # Strong bearish (weight 3)
    'crash': 3, 'collapse': 3, 'hack': 3, 'exploit': 3, 'rug pull': 3,
    'fraud': 3, 'ponzi': 3, 'bankrupt': 3, 'insolvency': 3,
    # Medium bearish (weight 2)
    'plunge': 2, 'dump': 2, 'bearish': 2, 'ban': 2, 'lawsuit': 2,
    'sec': 2, 'warning': 2, 'liquidat': 2, 'sell-off': 2, 'decline': 2,
    'scam': 2, 'fear': 2, 'outflow': 2, 'sell signal': 2, 'regulation': 2,
    # Light bearish (weight 1)
    'drop': 1, 'down': 1, 'lower': 1, 'risk': 1, 'concern': 1,
    'volatility': 1, 'correction': 1, 'resistance': 1, 'weak': 1,
    'uncertainty': 1, 'delay': 1, 'reject': 1,
}


def _score_text(text: str) -> tuple:
    """Score text sentiment using weighted keyword analysis. Returns (score, label, reasons)."""
    lower = text.lower()
    bull_score = 0
    bear_score = 0
    bull_reasons = []
    bear_reasons = []

    for word, weight in BULLISH_KEYWORDS.items():
        if word in lower:
            bull_score += weight
            if weight >= 2:
                bull_reasons.append(word)

    for word, weight in BEARISH_KEYWORDS.items():
        if word in lower:
            bear_score += weight
            if weight >= 2:
                bear_reasons.append(word)

    net = bull_score - bear_score
    if net > 3:
        return (min(1.0, net / 10.0), 'very_bullish', bull_reasons)
    elif net > 0:
        return (min(0.5, net / 10.0), 'bullish', bull_reasons)
    elif net < -3:
        return (max(-1.0, net / 10.0), 'very_bearish', bear_reasons)
    elif net < 0:
        return (max(-0.5, net / 10.0), 'bearish', bear_reasons)
    else:
        return (0.0, 'neutral', [])


def _match_coins(text: str) -> list:
    """Match text content to relevant coins."""
    lower = text.lower()
    matched = []
    for coin, aliases in COIN_ALIASES.items():
        for alias in aliases:
            if alias in lower:
                matched.append(coin)
                break
    return matched


def _time_decay(published_ts: int) -> float:
    """Calculate time decay factor. Recent news = higher weight."""
    now = time.time()
    hours_ago = (now - published_ts) / 3600
    if hours_ago < 1:
        return 1.0   # Last hour = full weight
    elif hours_ago < 4:
        return 0.85
    elif hours_ago < 12:
        return 0.6
    elif hours_ago < 24:
        return 0.4
    elif hours_ago < 48:
        return 0.2
    else:
        return 0.1


def _format_time_ago(ts: int) -> str:
    """Format timestamp as human-readable time ago."""
    now = time.time()
    diff = now - ts
    if diff < 60:
        return f"{int(diff)}s ago"
    elif diff < 3600:
        return f"{int(diff / 60)}m ago"
    elif diff < 86400:
        return f"{diff / 3600:.1f}h ago"
    else:
        return f"{diff / 86400:.1f}d ago"


# ═══════════════════════════════════════════════════════
# NEWS FETCHERS (multiple sources)
# ═══════════════════════════════════════════════════════

def fetch_coingecko_news() -> list:
    """Fetch from CoinGecko News API (free, no key needed)."""
    try:
        r = requests.get(
            'https://api.coingecko.com/api/v3/news?page=1',
            timeout=15,
            headers={'User-Agent': 'NexusAI/1.0', 'Accept': 'application/json'}
        )
        if r.status_code != 200:
            print(f"  [News] CoinGecko news status: {r.status_code}")
            return []
        data = r.json()
        articles = data.get('data', []) if isinstance(data, dict) else data
        if not isinstance(articles, list):
            return []
        results = []
        for a in articles[:30]:
            title = a.get('title', '')
            desc = a.get('description', '')[:500]
            full_text = f"{title} {desc}"
            score, label, reasons = _score_text(full_text)
            coins = _match_coins(full_text)

            # Parse timestamp
            updated = a.get('updated_at', '') or a.get('created_at', '')
            try:
                if isinstance(updated, (int, float)):
                    pub_time = int(updated)
                else:
                    dt = datetime.fromisoformat(str(updated).replace('Z', '+00:00'))
                    pub_time = int(dt.timestamp())
            except Exception:
                pub_time = int(time.time())

            source_name = ''
            author = a.get('author', '')
            if isinstance(author, dict):
                source_name = author.get('name', 'CoinGecko')
            elif isinstance(author, str):
                source_name = author or 'CoinGecko'
            else:
                source_name = 'CoinGecko'

            results.append({
                'title': title,
                'source': source_name,
                'url': a.get('url', ''),
                'published_at': pub_time * 1000,
                'time_ago': _format_time_ago(pub_time),
                'sentiment': label,
                'score': round(score, 3),
                'reasons': reasons[:3],
                'coins': coins,
                'impact': 'high' if abs(score) > 0.5 else 'medium' if abs(score) > 0.2 else 'low',
                'time_decay': round(_time_decay(pub_time), 2),
                'source_api': 'coingecko',
            })
        return results
    except Exception as e:
        print(f"  [News] CoinGecko news error: {e}")
        return []


def fetch_binance_news() -> list:
    """Fetch from Binance news/announcements."""
    try:
        r = requests.get(
            'https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=20',
            timeout=10,
            headers={'User-Agent': 'NexusAI/1.0'}
        )
        if r.status_code != 200:
            return []
        data = r.json()
        catalogs = data.get('data', {}).get('catalogs', [])
        results = []
        for cat in catalogs:
            for a in cat.get('articles', []):
                title = a.get('title', '')
                score, label, reasons = _score_text(title)
                coins = _match_coins(title)
                pub_time = a.get('releaseDate', int(time.time() * 1000)) // 1000
                results.append({
                    'title': title,
                    'source': 'Binance',
                    'url': f"https://www.binance.com/en/support/announcement/{a.get('code', '')}",
                    'published_at': pub_time * 1000,
                    'time_ago': _format_time_ago(pub_time),
                    'sentiment': label,
                    'score': round(score, 3),
                    'reasons': reasons[:3],
                    'coins': coins,
                    'impact': 'high' if abs(score) > 0.5 else 'medium' if abs(score) > 0.2 else 'low',
                    'time_decay': round(_time_decay(pub_time), 2),
                    'source_api': 'binance',
                })
        return results[:20]
    except Exception as e:
        print(f"  [News] Binance news error: {e}")
        return []


def fetch_coingecko_trending() -> list:
    """Fetch trending coins from CoinGecko (free API)."""
    try:
        r = requests.get(
            'https://api.coingecko.com/api/v3/search/trending',
            timeout=10
        )
        if r.status_code != 200:
            return []
        data = r.json()
        trending = []
        for item in data.get('coins', [])[:10]:
            coin = item.get('item', {})
            trending.append({
                'name': coin.get('name', ''),
                'symbol': coin.get('symbol', '').upper(),
                'rank': coin.get('market_cap_rank', 0),
                'score': coin.get('score', 0),
                'price_change_24h': coin.get('data', {}).get('price_change_percentage_24h', {}).get('usd', 0),
            })
        return trending
    except Exception as e:
        print(f"  [News] CoinGecko trending error: {e}")
        return []


def fetch_cryptopanic_news() -> list:
    """Fetch from CryptoPanic free RSS-style endpoint."""
    try:
        r = requests.get(
            'https://cryptopanic.com/api/free/v1/posts/?auth_token=free&public=true&kind=news',
            timeout=10,
            headers={'User-Agent': 'NexusAI/1.0'}
        )
        if r.status_code != 200:
            return []
        posts = r.json().get('results', [])[:20]
        results = []
        for p in posts:
            title = p.get('title', '')
            score, label, reasons = _score_text(title)
            coins_raw = p.get('currencies', [])
            coins = [c.get('code', '').upper() for c in coins_raw if c.get('code')]
            if not coins:
                coins = _match_coins(title)

            pub_str = p.get('published_at', '')
            try:
                dt = datetime.fromisoformat(pub_str.replace('Z', '+00:00'))
                pub_time = int(dt.timestamp())
            except Exception:
                pub_time = int(time.time())

            results.append({
                'title': title,
                'source': p.get('source', {}).get('title', 'CryptoPanic'),
                'url': p.get('url', ''),
                'published_at': pub_time * 1000,
                'time_ago': _format_time_ago(pub_time),
                'sentiment': label,
                'score': round(score, 3),
                'reasons': reasons[:3],
                'coins': coins,
                'impact': 'high' if abs(score) > 0.5 else 'medium' if abs(score) > 0.2 else 'low',
                'time_decay': round(_time_decay(pub_time), 2),
                'source_api': 'cryptopanic',
            })
        return results
    except Exception as e:
        print(f"  [News] CryptoPanic error: {e}")
        return []


# ═══════════════════════════════════════════════════════
# AGGREGATE NEWS INTELLIGENCE
# ═══════════════════════════════════════════════════════

def fetch_all_news() -> dict:
    """
    Aggregate news from all sources, deduplicate, score, and return
    both the full feed and per-coin intelligence summaries.
    """
    # Fetch from all sources
    cg_news = fetch_coingecko_news()
    bn_news = fetch_binance_news()
    cp_news = fetch_cryptopanic_news()
    trending = fetch_coingecko_trending()
    print(f"  [News] CoinGecko: {len(cg_news)}, Binance: {len(bn_news)}, CryptoPanic: {len(cp_news)}")

    # Combine and deduplicate by title similarity
    all_news = []
    seen_titles = set()
    for article in cg_news + bn_news + cp_news:
        # Simple dedup: normalize title
        key = re.sub(r'[^a-z0-9]', '', article['title'].lower())[:50]
        if key not in seen_titles:
            seen_titles.add(key)
            all_news.append(article)

    # Sort by recency
    all_news.sort(key=lambda x: x.get('published_at', 0), reverse=True)
    all_news = all_news[:50]  # Keep top 50

    # ── Per-coin sentiment aggregation ──
    coin_sentiment = {}
    for coin in COIN_ALIASES.keys():
        coin_articles = [a for a in all_news if coin in a.get('coins', [])]
        if not coin_articles:
            coin_sentiment[coin] = {
                'score': 0, 'label': 'neutral', 'count': 0,
                'bullish_count': 0, 'bearish_count': 0,
                'top_headlines': [], 'impact': 'none',
            }
            continue

        # Weighted average (time decay)
        total_weight = 0
        weighted_score = 0
        bullish_count = 0
        bearish_count = 0
        for a in coin_articles:
            w = a.get('time_decay', 0.5)
            weighted_score += a['score'] * w
            total_weight += w
            if a['score'] > 0:
                bullish_count += 1
            elif a['score'] < 0:
                bearish_count += 1

        avg_score = weighted_score / max(total_weight, 0.01)

        if avg_score > 0.3:
            label = 'very_bullish'
        elif avg_score > 0.1:
            label = 'bullish'
        elif avg_score < -0.3:
            label = 'very_bearish'
        elif avg_score < -0.1:
            label = 'bearish'
        else:
            label = 'neutral'

        # Impact level based on volume of news
        if len(coin_articles) >= 5:
            impact = 'high'
        elif len(coin_articles) >= 2:
            impact = 'medium'
        else:
            impact = 'low'

        top_headlines = [
            {'title': a['title'], 'sentiment': a['sentiment'], 'score': a['score'], 'time_ago': a['time_ago']}
            for a in coin_articles[:3]
        ]

        coin_sentiment[coin] = {
            'score': round(avg_score, 3),
            'label': label,
            'count': len(coin_articles),
            'bullish_count': bullish_count,
            'bearish_count': bearish_count,
            'top_headlines': top_headlines,
            'impact': impact,
        }

    # ── Overall market sentiment ──
    if all_news:
        total_score = sum(a['score'] * a.get('time_decay', 0.5) for a in all_news)
        total_weight = sum(a.get('time_decay', 0.5) for a in all_news)
        market_score = total_score / max(total_weight, 0.01)
        bullish_total = sum(1 for a in all_news if a['score'] > 0)
        bearish_total = sum(1 for a in all_news if a['score'] < 0)
    else:
        market_score = 0
        bullish_total = 0
        bearish_total = 0

    return {
        'articles': all_news,
        'coin_sentiment': coin_sentiment,
        'trending': trending,
        'market_overview': {
            'score': round(market_score, 3),
            'label': 'bullish' if market_score > 0.1 else 'bearish' if market_score < -0.1 else 'neutral',
            'total_articles': len(all_news),
            'bullish_count': bullish_total,
            'bearish_count': bearish_total,
            'neutral_count': len(all_news) - bullish_total - bearish_total,
            'sources': list(set(a.get('source_api', '') for a in all_news)),
        },
        'updated_at': int(time.time() * 1000),
    }


def get_coin_news_impact(symbol: str, news_data: dict) -> dict:
    """
    Get news impact for a specific coin to feed into signal predictions.
    Returns adjustment factors for the prediction engine.
    """
    coin = symbol.replace('USDT', '')
    sentiment = news_data.get('coin_sentiment', {}).get(coin, {})

    score = sentiment.get('score', 0)
    count = sentiment.get('count', 0)
    impact = sentiment.get('impact', 'none')

    # Calculate confidence adjustment (-5 to +5)
    if impact == 'high' and abs(score) > 0.3:
        confidence_adj = round(score * 8, 1)  # ±2.4 max
    elif impact == 'medium':
        confidence_adj = round(score * 4, 1)
    else:
        confidence_adj = round(score * 2, 1)

    # Speed adjustment (hot news = faster moves)
    speed_mult = 1.0
    if count >= 5:
        speed_mult = 1.3  # lots of news = volatile
    elif count >= 3:
        speed_mult = 1.15

    return {
        'sentiment_score': score,
        'sentiment_label': sentiment.get('label', 'neutral'),
        'news_count': count,
        'bullish_news': sentiment.get('bullish_count', 0),
        'bearish_news': sentiment.get('bearish_count', 0),
        'confidence_adjustment': confidence_adj,
        'speed_multiplier': speed_mult,
        'impact': impact,
        'top_headlines': sentiment.get('top_headlines', []),
    }


if __name__ == '__main__':
    print("Fetching news intelligence...")
    data = fetch_all_news()
    print(f"Total articles: {len(data['articles'])}")
    print(f"Market sentiment: {data['market_overview']}")
    print(f"\nPer-coin sentiment:")
    for coin, s in data['coin_sentiment'].items():
        if s['count'] > 0:
            print(f"  {coin}: {s['label']} ({s['score']}) — {s['count']} articles")
