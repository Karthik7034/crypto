"use client";
import { useState, useEffect } from "react";

interface NewsArticle {
    title: string;
    source: string;
    url: string;
    published_at: number;
    time_ago: string;
    sentiment: string;
    score: number;
    reasons: string[];
    coins: string[];
    impact: string;
    time_decay: number;
    source_api: string;
}

interface CoinSentiment {
    score: number;
    label: string;
    count: number;
    bullish_count: number;
    bearish_count: number;
    top_headlines: { title: string; sentiment: string; score: number; time_ago: string }[];
    impact: string;
}

interface TrendingCoin {
    name: string;
    symbol: string;
    rank: number;
    score: number;
    price_change_24h: number;
}

interface MarketOverview {
    score: number;
    label: string;
    total_articles: number;
    bullish_count: number;
    bearish_count: number;
    neutral_count: number;
    sources: string[];
}

interface NewsData {
    articles: NewsArticle[];
    coin_sentiment: Record<string, CoinSentiment>;
    trending: TrendingCoin[];
    market_overview: MarketOverview;
    updated_at: number;
}

const sentimentColor = (s: string) =>
    s.includes('bullish') ? '#10b981' : s.includes('bearish') ? '#ef4444' : '#f59e0b';
const sentimentIcon = (s: string) =>
    s.includes('very_bullish') ? '🟢🟢' : s.includes('bullish') ? '🟢' :
    s.includes('very_bearish') ? '🔴🔴' : s.includes('bearish') ? '🔴' : '⚪';
const impactBg = (i: string) =>
    i === 'high' ? 'rgba(239,68,68,0.12)' : i === 'medium' ? 'rgba(245,158,11,0.12)' : 'rgba(107,114,128,0.08)';
const impactColor = (i: string) =>
    i === 'high' ? '#ef4444' : i === 'medium' ? '#f59e0b' : '#6b7280';

export default function NewsContent() {
    const [data, setData] = useState<NewsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [filter, setFilter] = useState("all");
    const [impactFilter, setImpactFilter] = useState("all");
    const [coinFilter, setCoinFilter] = useState("all");

    useEffect(() => {
        const fetchNews = async () => {
            try {
                const res = await fetch('/api/news-intelligence');
                const json = await res.json();
                if (json.success !== false && json.articles) {
                    setData(json as NewsData);
                }
            } catch { /* ignore */ }
            setLoading(false);
        };
        fetchNews();
        const iv = setInterval(fetchNews, 300000); // Refresh every 5min
        return () => clearInterval(iv);
    }, []);

    if (loading) {
        return (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 400 }}>
                <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: 40, marginBottom: 12 }}>📡</div>
                    <div style={{ fontSize: 16, fontWeight: 700 }}>Fetching Live News Intelligence...</div>
                    <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginTop: 4 }}>
                        Aggregating from CryptoCompare, CryptoPanic & CoinGecko
                    </div>
                </div>
            </div>
        );
    }

    if (!data) {
        return (
            <div style={{ textAlign: 'center', padding: 40 }}>
                <div style={{ fontSize: 40, marginBottom: 12 }}>⚠️</div>
                <div style={{ fontSize: 16, fontWeight: 700 }}>News Intelligence Unavailable</div>
                <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginTop: 4 }}>
                    Make sure the AI server is running. News will appear after the next prediction cycle.
                </div>
            </div>
        );
    }

    const mkt = data.market_overview;
    const articles = data.articles.filter(a => {
        if (filter !== "all") {
            if (filter === "bullish" && !a.sentiment.includes('bullish')) return false;
            if (filter === "bearish" && !a.sentiment.includes('bearish')) return false;
            if (filter === "neutral" && a.sentiment !== 'neutral') return false;
        }
        if (impactFilter !== "all" && a.impact !== impactFilter) return false;
        if (coinFilter !== "all" && !a.coins.includes(coinFilter)) return false;
        return true;
    });

    const coinKeys = Object.keys(data.coin_sentiment).filter(c => data.coin_sentiment[c].count > 0);
    coinKeys.sort((a, b) => data.coin_sentiment[b].count - data.coin_sentiment[a].count);

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div>
                <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                    📡 <span className="gradient-text">Live News</span> Intelligence
                </h1>
                <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                    Real-time multi-source news aggregation with AI sentiment analysis • {mkt.total_articles} articles from {mkt.sources.length} sources
                </p>
            </div>

            {/* ═══ MARKET SENTIMENT OVERVIEW ═══ */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
                <div className="stat-card" style={{ padding: 14, borderLeft: `3px solid ${sentimentColor(mkt.label)}` }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>📊 Market Mood</div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: sentimentColor(mkt.label), textTransform: 'capitalize' }}>
                        {mkt.label}
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)', marginTop: 2 }}>
                        Score: {(mkt.score * 100).toFixed(0)}
                    </div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>📰 Total Articles</div>
                    <div style={{ fontSize: 22, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#6366f1' }}>
                        {mkt.total_articles}
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)', marginTop: 2 }}>Live feed</div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>🟢 Bullish</div>
                    <div style={{ fontSize: 22, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#10b981' }}>
                        {mkt.bullish_count}
                    </div>
                    <div style={{ fontSize: 10, color: '#10b981' }}>
                        {mkt.total_articles > 0 ? Math.round(mkt.bullish_count / mkt.total_articles * 100) : 0}% of news
                    </div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>🔴 Bearish</div>
                    <div style={{ fontSize: 22, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#ef4444' }}>
                        {mkt.bearish_count}
                    </div>
                    <div style={{ fontSize: 10, color: '#ef4444' }}>
                        {mkt.total_articles > 0 ? Math.round(mkt.bearish_count / mkt.total_articles * 100) : 0}% of news
                    </div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>⚪ Neutral</div>
                    <div style={{ fontSize: 22, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#f59e0b' }}>
                        {mkt.neutral_count}
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)' }}>
                        {mkt.total_articles > 0 ? Math.round(mkt.neutral_count / mkt.total_articles * 100) : 0}% of news
                    </div>
                </div>
            </div>

            {/* ═══ PER-COIN SENTIMENT BARS ═══ */}
            {coinKeys.length > 0 && (
                <div className="card" style={{ padding: 16 }}>
                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>🧠 Per-Coin News Sentiment</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 8 }}>
                        {coinKeys.map(coin => {
                            const cs = data.coin_sentiment[coin];
                            const pct = Math.min(100, Math.abs(cs.score) * 100 + 20);
                            return (
                                <div key={coin} style={{
                                    padding: '8px 12px', borderRadius: 8,
                                    background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)',
                                    cursor: 'pointer',
                                }} onClick={() => setCoinFilter(coinFilter === coin ? 'all' : coin)}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                                        <span style={{ fontSize: 13, fontWeight: 800 }}>{coin}</span>
                                        <span style={{ fontSize: 10, color: sentimentColor(cs.label), fontWeight: 700 }}>
                                            {sentimentIcon(cs.label)} {cs.label.replace('_', ' ')}
                                        </span>
                                    </div>
                                    <div style={{ height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.06)', overflow: 'hidden', marginBottom: 4 }}>
                                        <div style={{
                                            height: '100%', borderRadius: 2, width: `${pct}%`,
                                            background: sentimentColor(cs.label), transition: 'width 0.5s',
                                        }} />
                                    </div>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>
                                        {cs.count} articles • {cs.bullish_count}🟢 {cs.bearish_count}🔴
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {/* ═══ TRENDING + MAIN FEED ═══ */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 320px", gap: 16 }}>
                {/* News Feed */}
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {/* Filters */}
                    <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: 'wrap' }}>
                        <div className="tab-group">
                            {[
                                { label: "All", value: "all" },
                                { label: "🟢 Bullish", value: "bullish" },
                                { label: "🔴 Bearish", value: "bearish" },
                                { label: "⚪ Neutral", value: "neutral" },
                            ].map(f => (
                                <button key={f.value} className={`tab ${filter === f.value ? "active" : ""}`} onClick={() => setFilter(f.value)} style={{ fontSize: 12 }}>{f.label}</button>
                            ))}
                        </div>
                        <div className="tab-group">
                            {[
                                { label: "All Impact", value: "all" },
                                { label: "🔥 High", value: "high" },
                                { label: "Medium", value: "medium" },
                            ].map(f => (
                                <button key={f.value} className={`tab ${impactFilter === f.value ? "active" : ""}`} onClick={() => setImpactFilter(f.value)} style={{ fontSize: 12 }}>{f.label}</button>
                            ))}
                        </div>
                        {coinFilter !== 'all' && (
                            <button className="tab active" onClick={() => setCoinFilter('all')} style={{ fontSize: 11 }}>
                                ✕ {coinFilter}
                            </button>
                        )}
                        <span style={{ fontSize: 10, color: 'var(--color-text-muted)', marginLeft: 'auto' }}>
                            Showing {articles.length} of {data.articles.length}
                        </span>
                    </div>

                    {/* Articles */}
                    {articles.map((article, i) => (
                        <a key={i} href={article.url} target="_blank" rel="noreferrer" style={{ textDecoration: 'none', color: 'inherit' }}>
                            <div className="card" style={{ padding: 16, cursor: "pointer", transition: 'transform 0.15s, border-color 0.15s', borderLeft: `3px solid ${sentimentColor(article.sentiment)}` }}
                                onMouseEnter={e => { (e.currentTarget as HTMLDivElement).style.transform = 'translateX(4px)'; }}
                                onMouseLeave={e => { (e.currentTarget as HTMLDivElement).style.transform = 'translateX(0)'; }}>
                                <div style={{ display: "flex", gap: 12 }}>
                                    <div style={{
                                        width: 40, height: 40, borderRadius: 8,
                                        background: sentimentColor(article.sentiment) + '15',
                                        display: "flex", alignItems: "center", justifyContent: "center",
                                        fontSize: 18, flexShrink: 0,
                                    }}>
                                        {article.sentiment.includes('bullish') ? "📈" : article.sentiment.includes('bearish') ? "📉" : "➡️"}
                                    </div>
                                    <div style={{ flex: 1 }}>
                                        <h3 style={{ fontSize: 14, fontWeight: 700, lineHeight: 1.4, marginBottom: 6 }}>{article.title}</h3>
                                        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                                            <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{article.source}</span>
                                            <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>•</span>
                                            <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{article.time_ago}</span>
                                            <span style={{
                                                fontSize: 8, padding: '1px 6px', borderRadius: 3,
                                                background: sentimentColor(article.sentiment) + '20',
                                                color: sentimentColor(article.sentiment), fontWeight: 700,
                                            }}>
                                                {article.sentiment.replace('_', ' ').toUpperCase()}
                                            </span>
                                            <span style={{
                                                fontSize: 8, padding: '1px 6px', borderRadius: 3,
                                                background: impactBg(article.impact), color: impactColor(article.impact), fontWeight: 700,
                                            }}>
                                                {article.impact.toUpperCase()} IMPACT
                                            </span>
                                            {article.coins.map(c => (
                                                <span key={c} className="tag" style={{ fontSize: 9, fontWeight: 600, cursor: 'pointer' }}
                                                    onClick={(e) => { e.preventDefault(); setCoinFilter(c); }}>
                                                    {c}
                                                </span>
                                            ))}
                                            {article.reasons.length > 0 && (
                                                <span style={{ fontSize: 9, color: 'var(--color-text-muted)', fontStyle: 'italic' }}>
                                                    Keywords: {article.reasons.join(', ')}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                                        <div style={{
                                            fontSize: 18, fontWeight: 800,
                                            color: article.score > 0 ? '#10b981' : article.score < 0 ? '#ef4444' : '#6b7280',
                                        }}>
                                            {article.score > 0 ? '+' : ''}{(article.score * 100).toFixed(0)}
                                        </div>
                                        <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>sentiment</div>
                                    </div>
                                </div>
                            </div>
                        </a>
                    ))}
                    {articles.length === 0 && (
                        <div style={{ textAlign: 'center', padding: 40, color: 'var(--color-text-muted)' }}>
                            No articles match your filters
                        </div>
                    )}
                </div>

                {/* Right Sidebar */}
                <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                    {/* Sources */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 8 }}>📡 Live Data Sources</h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                            {['CryptoCompare', 'CryptoPanic', 'CoinGecko'].map(s => (
                                <div key={s} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12 }}>
                                    <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#10b981' }} />
                                    <span>{s}</span>
                                    <span style={{ fontSize: 9, color: '#10b981', marginLeft: 'auto' }}>● Online</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Trending Coins */}
                    {data.trending.length > 0 && (
                        <div className="card" style={{ padding: 16 }}>
                            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>🔥 Trending Coins</h3>
                            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                                {data.trending.map((t, i) => (
                                    <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 0", borderBottom: "1px solid var(--color-border)" }}>
                                        <span style={{ width: 20, fontSize: 11, fontWeight: 700, color: "var(--color-text-muted)" }}>#{i + 1}</span>
                                        <div style={{ flex: 1 }}>
                                            <div style={{ fontSize: 12, fontWeight: 600 }}>{t.symbol}</div>
                                            <div style={{ fontSize: 9, color: "var(--color-text-muted)" }}>{t.name}</div>
                                        </div>
                                        <div style={{
                                            fontSize: 11, fontWeight: 700, fontFamily: 'var(--font-mono)',
                                            color: t.price_change_24h >= 0 ? '#10b981' : '#ef4444',
                                        }}>
                                            {t.price_change_24h >= 0 ? '+' : ''}{typeof t.price_change_24h === 'number' ? t.price_change_24h.toFixed(1) : '0'}%
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Sentiment Breakdown */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>📊 Sentiment Distribution</h3>
                        <div style={{ height: 20, borderRadius: 10, overflow: 'hidden', display: 'flex', marginBottom: 8 }}>
                            <div style={{ width: `${mkt.total_articles > 0 ? mkt.bullish_count / mkt.total_articles * 100 : 33}%`, background: '#10b981', transition: 'width 0.5s' }} />
                            <div style={{ width: `${mkt.total_articles > 0 ? mkt.neutral_count / mkt.total_articles * 100 : 34}%`, background: '#f59e0b', transition: 'width 0.5s' }} />
                            <div style={{ width: `${mkt.total_articles > 0 ? mkt.bearish_count / mkt.total_articles * 100 : 33}%`, background: '#ef4444', transition: 'width 0.5s' }} />
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                            <span style={{ color: '#10b981' }}>🟢 {mkt.bullish_count} Bullish</span>
                            <span style={{ color: '#f59e0b' }}>⚪ {mkt.neutral_count} Neutral</span>
                            <span style={{ color: '#ef4444' }}>🔴 {mkt.bearish_count} Bearish</span>
                        </div>
                    </div>

                    {/* AI Summary */}
                    <div className="card" style={{ padding: 16 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                            <span style={{ fontSize: 18 }}>🧠</span>
                            <h3 style={{ fontSize: 14, fontWeight: 700 }}>AI News Summary</h3>
                        </div>
                        <div style={{
                            fontSize: 13, color: "var(--color-text-secondary)", lineHeight: 1.6, padding: 12,
                            background: "var(--color-bg-secondary)", borderRadius: 8,
                            borderLeft: `3px solid ${sentimentColor(mkt.label)}`,
                        }}>
                            <strong>Market Mood: {mkt.label.charAt(0).toUpperCase() + mkt.label.slice(1)}</strong><br />
                            Analyzed {mkt.total_articles} articles from {mkt.sources.length} sources.
                            {mkt.bullish_count > mkt.bearish_count
                                ? ` Bullish articles outnumber bearish ${mkt.bullish_count} to ${mkt.bearish_count}, suggesting positive market sentiment.`
                                : mkt.bearish_count > mkt.bullish_count
                                ? ` Bearish articles outnumber bullish ${mkt.bearish_count} to ${mkt.bullish_count}, indicating cautious market sentiment.`
                                : ` Market sentiment is balanced between bulls and bears.`}
                            {coinKeys.length > 0 && (
                                <><br />Most discussed: <strong>{coinKeys.slice(0, 3).join(', ')}</strong></>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
