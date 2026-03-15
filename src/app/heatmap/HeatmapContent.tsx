"use client";
import { useState, useEffect } from "react";

interface CoinStrength {
    symbol: string; price: number;
    change_1h: number; change_4h: number; change_24h: number; change_7d: number;
    volume_usd: number; strength: number; trend: string;
}
interface SectorCoin {
    symbol: string; price: number; change_24h: number; change_1h: number; change_7d: number; volume_usd: number;
}
interface Sector {
    name: string; icon: string; color: string; avg_change_24h: number;
    coins: SectorCoin[]; best_performer: string; worst_performer: string;
}
interface VolumeAnomaly {
    ratio: number; today_vol?: number; avg_vol?: number; label: string;
}
interface MarketBreadth {
    gainers: number; losers: number; unchanged: number;
    total_volume_usd: number; btc_dominance_proxy: number;
}
interface HeatmapData {
    sectors: Sector[];
    strength_matrix: CoinStrength[];
    volume_anomalies: Record<string, VolumeAnomaly>;
    correlation: Record<string, Record<string, number>>;
    market_breadth: MarketBreadth;
    updated_at: number;
}

const fmtVol = (v: number) => {
    if (v >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
    if (v >= 1e6) return `$${(v / 1e6).toFixed(0)}M`;
    return `$${(v / 1e3).toFixed(0)}K`;
};
const chgColor = (v: number) => v > 2 ? '#10b981' : v > 0 ? '#34d399' : v > -2 ? '#ef4444' : '#dc2626';
const chgBg = (v: number) => v > 3 ? 'rgba(16,185,129,0.2)' : v > 0 ? 'rgba(16,185,129,0.08)' : v > -3 ? 'rgba(239,68,68,0.08)' : 'rgba(239,68,68,0.2)';
const corrColor = (v: number) => {
    if (v >= 0.8) return '#10b981';
    if (v >= 0.5) return '#34d399';
    if (v >= 0.2) return '#6ee7b7';
    if (v >= -0.2) return '#6b7280';
    if (v >= -0.5) return '#fca5a5';
    return '#ef4444';
};
const corrBg = (v: number) => {
    if (v >= 0.8) return 'rgba(16,185,129,0.35)';
    if (v >= 0.5) return 'rgba(16,185,129,0.2)';
    if (v >= 0.2) return 'rgba(16,185,129,0.08)';
    if (v >= -0.2) return 'rgba(107,114,128,0.06)';
    if (v >= -0.5) return 'rgba(239,68,68,0.08)';
    return 'rgba(239,68,68,0.25)';
};
const volLabel = (l: string) => {
    if (l === 'extreme') return { text: '🔥 EXTREME', color: '#ef4444' };
    if (l === 'very_high') return { text: '⚡ Very High', color: '#f59e0b' };
    if (l === 'high') return { text: '📈 High', color: '#10b981' };
    if (l === 'low') return { text: '📉 Low', color: '#6b7280' };
    return { text: '✅ Normal', color: '#6b7280' };
};

export default function HeatmapContent() {
    const [data, setData] = useState<HeatmapData | null>(null);
    const [loading, setLoading] = useState(true);
    const [tab, setTab] = useState<'sectors' | 'strength' | 'correlation' | 'volume'>('sectors');

    useEffect(() => {
        const fetchHeatmap = async () => {
            try {
                const res = await fetch('/api/heatmap');
                const json = await res.json();
                if (json.success !== false && json.sectors) {
                    setData(json as HeatmapData);
                }
            } catch { /* ignore */ }
            setLoading(false);
        };
        fetchHeatmap();
        const iv = setInterval(fetchHeatmap, 300000);
        return () => clearInterval(iv);
    }, []);

    if (loading) {
        return (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 400 }}>
                <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: 40, marginBottom: 12 }}>🗺️</div>
                    <div style={{ fontSize: 16, fontWeight: 700 }}>Generating Market Heatmap...</div>
                    <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginTop: 4 }}>
                        Analyzing sectors, correlations, and volume anomalies from Binance
                    </div>
                </div>
            </div>
        );
    }

    if (!data) {
        return (
            <div style={{ textAlign: 'center', padding: 40 }}>
                <div style={{ fontSize: 40, marginBottom: 12 }}>⚠️</div>
                <div style={{ fontSize: 16, fontWeight: 700 }}>Heatmap Unavailable</div>
                <div style={{ fontSize: 12, color: 'var(--color-text-muted)', marginTop: 4 }}>
                    AI server needs to complete its first prediction cycle.
                </div>
            </div>
        );
    }

    const mb = data.market_breadth;
    const corrCoins = Object.keys(data.correlation || {});

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div>
                <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                    🗺️ <span className="gradient-text">Market Heatmap</span>
                </h1>
                <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                    Real-time sector performance, coin strength, correlation matrix & volume anomalies
                </p>
            </div>

            {/* ═══ MARKET BREADTH ═══ */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>🟢 Gainers</div>
                    <div style={{ fontSize: 26, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#10b981' }}>{mb.gainers}</div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>🔴 Losers</div>
                    <div style={{ fontSize: 26, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#ef4444' }}>{mb.losers}</div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>📊 Breadth</div>
                    <div style={{ fontSize: 20, fontWeight: 800, color: mb.gainers > mb.losers ? '#10b981' : '#ef4444' }}>
                        {mb.gainers + mb.losers > 0 ? Math.round(mb.gainers / (mb.gainers + mb.losers) * 100) : 50}%
                    </div>
                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>bullish ratio</div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>💰 Total Volume</div>
                    <div style={{ fontSize: 20, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#6366f1' }}>
                        {fmtVol(mb.total_volume_usd)}
                    </div>
                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>24h USDT</div>
                </div>
                <div className="stat-card" style={{ padding: 14 }}>
                    <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 4 }}>₿ BTC Dominance</div>
                    <div style={{ fontSize: 20, fontWeight: 800, fontFamily: 'var(--font-mono)', color: '#f7931a' }}>
                        {mb.btc_dominance_proxy}%
                    </div>
                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>volume share</div>
                </div>
            </div>

            {/* ═══ TAB SELECTOR ═══ */}
            <div className="tab-group" style={{ alignSelf: 'flex-start' }}>
                {[
                    { label: '🏗️ Sectors', value: 'sectors' as const },
                    { label: '💪 Strength', value: 'strength' as const },
                    { label: '🔗 Correlation', value: 'correlation' as const },
                    { label: '📊 Volume', value: 'volume' as const },
                ].map(t => (
                    <button key={t.value} className={`tab ${tab === t.value ? 'active' : ''}`}
                        onClick={() => setTab(t.value)} style={{ fontSize: 13, padding: '8px 16px' }}>
                        {t.label}
                    </button>
                ))}
            </div>

            {/* ═══ SECTOR PERFORMANCE ═══ */}
            {tab === 'sectors' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                    {data.sectors.map((sector, si) => (
                        <div key={si} className="card" style={{ padding: 16, borderLeft: `3px solid ${sector.color}` }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                                    <span style={{ fontSize: 24 }}>{sector.icon}</span>
                                    <div>
                                        <div style={{ fontSize: 16, fontWeight: 800 }}>{sector.name}</div>
                                        <div style={{ fontSize: 11, color: 'var(--color-text-muted)' }}>
                                            {sector.coins.length} coins tracked
                                        </div>
                                    </div>
                                </div>
                                <div style={{ textAlign: 'right' }}>
                                    <div style={{
                                        fontSize: 24, fontWeight: 800, fontFamily: 'var(--font-mono)',
                                        color: chgColor(sector.avg_change_24h),
                                    }}>
                                        {sector.avg_change_24h > 0 ? '+' : ''}{sector.avg_change_24h}%
                                    </div>
                                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)' }}>avg 24h change</div>
                                </div>
                            </div>
                            {/* Coin tiles */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: 8 }}>
                                {sector.coins.map((coin, ci) => (
                                    <div key={ci} style={{
                                        padding: '10px 12px', borderRadius: 8,
                                        background: chgBg(coin.change_24h),
                                        border: `1px solid ${chgColor(coin.change_24h)}22`,
                                    }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                            <span style={{ fontSize: 14, fontWeight: 800 }}>{coin.symbol}</span>
                                            <span style={{ fontSize: 13, fontWeight: 700, fontFamily: 'var(--font-mono)', color: chgColor(coin.change_24h) }}>
                                                {coin.change_24h > 0 ? '+' : ''}{coin.change_24h}%
                                            </span>
                                        </div>
                                        <div style={{ fontSize: 11, fontFamily: 'var(--font-mono)', color: 'var(--color-text-secondary)', marginTop: 4 }}>
                                            ${coin.price < 1 ? coin.price.toFixed(4) : coin.price < 100 ? coin.price.toFixed(2) : coin.price.toLocaleString()}
                                        </div>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 4, fontSize: 9, color: 'var(--color-text-muted)' }}>
                                            <span>1h: <span style={{ color: chgColor(coin.change_1h) }}>{coin.change_1h > 0 ? '+' : ''}{coin.change_1h}%</span></span>
                                            <span>7d: <span style={{ color: chgColor(coin.change_7d) }}>{coin.change_7d > 0 ? '+' : ''}{coin.change_7d}%</span></span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* ═══ STRENGTH MATRIX ═══ */}
            {tab === 'strength' && (
                <div className="card" style={{ padding: 16, overflowX: 'auto' }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 12 }}>💪 Coin Strength Matrix</h3>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                        <thead>
                            <tr style={{ borderBottom: '2px solid var(--color-border)' }}>
                                <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>#</th>
                                <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>COIN</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>PRICE</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>1H</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>4H</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>24H</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>7D</th>
                                <th style={{ padding: '8px 12px', textAlign: 'center', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>STRENGTH</th>
                                <th style={{ padding: '8px 12px', textAlign: 'center', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>TREND</th>
                                <th style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)', fontSize: 11, fontWeight: 600 }}>VOLUME</th>
                            </tr>
                        </thead>
                        <tbody>
                            {data.strength_matrix.map((coin, i) => {
                                const trendEmoji = coin.trend === 'strong_up' ? '🟢🟢' : coin.trend === 'up' ? '🟢' :
                                    coin.trend === 'down' ? '🔴' : coin.trend === 'strong_down' ? '🔴🔴' : '🟡';
                                return (
                                    <tr key={i} style={{ borderBottom: '1px solid var(--color-border)' }}
                                        onMouseEnter={e => { e.currentTarget.style.background = 'rgba(255,255,255,0.03)'; }}
                                        onMouseLeave={e => { e.currentTarget.style.background = 'transparent'; }}>
                                        <td style={{ padding: '10px 12px', color: 'var(--color-text-muted)', fontSize: 11 }}>{i + 1}</td>
                                        <td style={{ padding: '10px 12px', fontWeight: 800, fontSize: 14 }}>{coin.symbol}</td>
                                        <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'var(--font-mono)' }}>
                                            ${coin.price < 1 ? coin.price.toFixed(4) : coin.price.toLocaleString()}
                                        </td>
                                        {[coin.change_1h, coin.change_4h, coin.change_24h, coin.change_7d].map((c, ci) => (
                                            <td key={ci} style={{
                                                padding: '10px 12px', textAlign: 'right', fontFamily: 'var(--font-mono)',
                                                fontWeight: 700, color: chgColor(c), background: chgBg(c),
                                            }}>
                                                {c > 0 ? '+' : ''}{c}%
                                            </td>
                                        ))}
                                        <td style={{ padding: '10px 12px', textAlign: 'center' }}>
                                            <div style={{
                                                display: 'inline-block', padding: '2px 10px', borderRadius: 12,
                                                background: coin.strength > 60 ? 'rgba(16,185,129,0.15)' : coin.strength > 40 ? 'rgba(245,158,11,0.15)' : 'rgba(239,68,68,0.15)',
                                                color: coin.strength > 60 ? '#10b981' : coin.strength > 40 ? '#f59e0b' : '#ef4444',
                                                fontWeight: 800, fontFamily: 'var(--font-mono)', fontSize: 12,
                                            }}>
                                                {coin.strength.toFixed(0)}
                                            </div>
                                        </td>
                                        <td style={{ padding: '10px 12px', textAlign: 'center', fontSize: 12 }}>
                                            {trendEmoji} {coin.trend.replace('_', ' ')}
                                        </td>
                                        <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--color-text-muted)' }}>
                                            {fmtVol(coin.volume_usd)}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            )}

            {/* ═══ CORRELATION MATRIX ═══ */}
            {tab === 'correlation' && corrCoins.length > 0 && (
                <div className="card" style={{ padding: 16, overflowX: 'auto' }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 4 }}>🔗 7-Day Price Correlation Matrix</h3>
                    <p style={{ fontSize: 11, color: 'var(--color-text-muted)', marginBottom: 12 }}>
                        Based on hourly returns. Green = positively correlated, Red = negatively correlated.
                    </p>
                    <table style={{ borderCollapse: 'collapse', fontSize: 11 }}>
                        <thead>
                            <tr>
                                <th style={{ padding: '6px 10px', fontSize: 10, color: 'var(--color-text-muted)' }}></th>
                                {corrCoins.map(c => (
                                    <th key={c} style={{ padding: '6px 10px', fontSize: 10, fontWeight: 700, textAlign: 'center' }}>{c}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {corrCoins.map(c1 => (
                                <tr key={c1}>
                                    <td style={{ padding: '6px 10px', fontWeight: 700, fontSize: 10 }}>{c1}</td>
                                    {corrCoins.map(c2 => {
                                        const v = data.correlation[c1]?.[c2] ?? 0;
                                        return (
                                            <td key={c2} style={{
                                                padding: '6px 10px', textAlign: 'center',
                                                background: c1 === c2 ? 'rgba(99,102,241,0.15)' : corrBg(v),
                                                color: c1 === c2 ? '#818cf8' : corrColor(v),
                                                fontWeight: 700, fontFamily: 'var(--font-mono)',
                                                borderRadius: 2,
                                            }}>
                                                {v.toFixed(2)}
                                            </td>
                                        );
                                    })}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {/* ═══ VOLUME ANOMALIES ═══ */}
            {tab === 'volume' && (
                <div className="card" style={{ padding: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 4 }}>📊 Volume Anomaly Detection</h3>
                    <p style={{ fontSize: 11, color: 'var(--color-text-muted)', marginBottom: 12 }}>
                        Comparing today&apos;s volume vs 20-day average. Extreme ratios often precede big moves.
                    </p>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 10 }}>
                        {Object.entries(data.volume_anomalies)
                            .sort(([, a], [, b]) => b.ratio - a.ratio)
                            .map(([coin, va]) => {
                                const vl = volLabel(va.label);
                                const barWidth = Math.min(100, va.ratio * 33);
                                return (
                                    <div key={coin} style={{
                                        padding: '12px 14px', borderRadius: 8,
                                        background: 'rgba(255,255,255,0.03)',
                                        border: va.label === 'extreme' ? '1px solid rgba(239,68,68,0.3)' :
                                            va.label === 'very_high' ? '1px solid rgba(245,158,11,0.2)' : '1px solid rgba(255,255,255,0.06)',
                                    }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                                            <span style={{ fontSize: 15, fontWeight: 800 }}>{coin}</span>
                                            <span style={{ fontSize: 10, color: vl.color, fontWeight: 700 }}>{vl.text}</span>
                                        </div>
                                        {/* Volume bar */}
                                        <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden', marginBottom: 6 }}>
                                            <div style={{
                                                height: '100%', borderRadius: 3, width: `${barWidth}%`,
                                                background: va.ratio > 2 ? 'linear-gradient(90deg, #f59e0b, #ef4444)' :
                                                    va.ratio > 1.5 ? '#10b981' : '#6b7280',
                                                transition: 'width 0.5s',
                                            }} />
                                        </div>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--color-text-muted)' }}>
                                            <span>Ratio: <strong style={{ color: va.ratio > 2 ? '#ef4444' : va.ratio > 1.5 ? '#f59e0b' : 'inherit' }}>{va.ratio}x</strong></span>
                                            {va.today_vol && va.avg_vol && (
                                                <span>{fmtVol(va.today_vol)} / avg {fmtVol(va.avg_vol)}</span>
                                            )}
                                        </div>
                                    </div>
                                );
                            })}
                    </div>
                </div>
            )}
        </div>
    );
}
