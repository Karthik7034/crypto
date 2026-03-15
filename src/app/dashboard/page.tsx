'use client';

import React, { useState, useEffect, useMemo, useRef } from 'react';
import dynamic from 'next/dynamic';
import { useRouter } from 'next/navigation';
import { useStore } from '@/store/store';
import { COINS, CATEGORIES, getCoin, formatPrice, formatVol, formatPct } from '@/lib/coins';
import { getAllTickers, getDepth, getNews, getFearGreed, getGlobal } from '@/lib/binance';

const Chart = dynamic(() => import('@/components/Chart'), { ssr: false });

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type TickerMap = Map<string, any>;

export default function Dashboard() {
    const router = useRouter();
    const store = useStore();
    const {
        selectedSymbol, setSelectedSymbol,
        timeframe, setTimeframe,
        rightPanelTab, setRightPanelTab,
        bottomPanelTab, setBottomPanelTab,
        watchlist, addToWatchlist, removeFromWatchlist,
        activeModal, openModal, closeModal,
    } = store;

    // Data states
    const [tickers, setTickers] = useState<TickerMap>(new Map());
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [orderbook, setOrderbook] = useState<any>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [trades, setTrades] = useState<any[]>([]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [news, setNews] = useState<any[]>([]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [fearGreed, setFearGreed] = useState<any>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const [globalData, setGlobalData] = useState<any>(null);
    const [clock, setClock] = useState('');

    // Coin list state
    const [coinSearch, setCoinSearch] = useState('');
    const [coinCategory, setCoinCategory] = useState('All');
    const [coinSort, setCoinSort] = useState<'name' | 'price' | 'change' | 'volume'>('name');
    const [coinSortDir, setCoinSortDir] = useState<'asc' | 'desc'>('asc');
    const [activePage, setActivePage] = useState('dashboard');

    // Flash tracking
    const prevPrices = useRef<Map<string, number>>(new Map());
    const [flashes, setFlashes] = useState<Map<string, string>>(new Map());

    // Clock
    useEffect(() => {
        const interval = setInterval(() => setClock(new Date().toLocaleTimeString()), 1000);
        return () => clearInterval(interval);
    }, []);

    // Tickers — update every 3 seconds
    useEffect(() => {
        const load = async () => {
            const data = await getAllTickers();
            const map = new TickerMapClass();
            const newFlashes = new Map<string, string>();

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            data.forEach((t: any) => {
                map.set(t.symbol, t);
                const prev = prevPrices.current.get(t.symbol);
                if (prev && prev !== t.price) {
                    newFlashes.set(t.symbol, t.price > prev ? 'up' : 'down');
                }
                prevPrices.current.set(t.symbol, t.price);
            });

            setTickers(map);
            if (newFlashes.size > 0) {
                setFlashes(newFlashes);
                setTimeout(() => setFlashes(new Map()), 500);
            }
        };
        load();
        const i = setInterval(load, 3000);
        return () => clearInterval(i);
    }, []);

    // Order book
    useEffect(() => {
        const load = async () => {
            const d = await getDepth(selectedSymbol);
            if (d) setOrderbook(d);
        };
        load();
        const i = setInterval(load, 2000);
        return () => clearInterval(i);
    }, [selectedSymbol]);

    // Trades WebSocket
    useEffect(() => {
        setTrades([]);
        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${selectedSymbol.toLowerCase()}@trade`);
        ws.onmessage = (e) => {
            try {
                const d = JSON.parse(e.data);
                setTrades(prev => [
                    { price: +d.p, qty: +d.q, time: d.T, buy: !d.m, id: d.t },
                    ...prev,
                ].slice(0, 50));
            } catch { /* noop */ }
        };
        return () => ws.close();
    }, [selectedSymbol]);

    // News
    useEffect(() => {
        getNews().then(d => setNews(d));
        const i = setInterval(() => getNews().then(d => setNews(d)), 120000);
        return () => clearInterval(i);
    }, []);

    // Global
    useEffect(() => {
        getFearGreed().then(d => setFearGreed(d));
        getGlobal().then(d => setGlobalData(d));
    }, []);

    // Filtered & sorted coins
    const filteredCoins = useMemo(() => {
        let coins = COINS.filter(c => {
            const matchSearch = coinSearch === '' ||
                c.name.toLowerCase().includes(coinSearch.toLowerCase()) ||
                c.short.toLowerCase().includes(coinSearch.toLowerCase());
            const matchCategory = coinCategory === 'All' || c.category === coinCategory;
            return matchSearch && matchCategory;
        });

        coins.sort((a, b) => {
            const ta = tickers.get(a.symbol);
            const tb = tickers.get(b.symbol);
            let cmp = 0;
            switch (coinSort) {
                case 'name': cmp = a.short.localeCompare(b.short); break;
                case 'price': cmp = (ta?.price || 0) - (tb?.price || 0); break;
                case 'change': cmp = (ta?.change || 0) - (tb?.change || 0); break;
                case 'volume': cmp = (ta?.volume || 0) - (tb?.volume || 0); break;
            }
            return coinSortDir === 'asc' ? cmp : -cmp;
        });

        return coins;
    }, [coinSearch, coinCategory, coinSort, coinSortDir, tickers]);

    const handleCoinClick = (symbol: string) => setSelectedSymbol(symbol);

    const handleSortClick = (col: typeof coinSort) => {
        if (coinSort === col) {
            setCoinSortDir(prev => prev === 'asc' ? 'desc' : 'asc');
        } else {
            setCoinSort(col);
            setCoinSortDir(col === 'name' ? 'asc' : 'desc');
        }
    };

    const handleWatchlistToggle = (symbol: string, e: React.MouseEvent) => {
        e.stopPropagation();
        if (watchlist.includes(symbol)) removeFromWatchlist(symbol);
        else addToWatchlist(symbol);
    };

    const handleNavigation = (page: string) => {
        setActivePage(page);
        switch (page) {
            case 'dashboard': break;
            case 'trade': router.push('/trade'); break;
            case 'signals': router.push('/signals'); break;
            case 'portfolio': router.push('/portfolio'); break;
            case 'news': router.push('/news'); break;
            case 'bots': router.push('/bots'); break;
            case 'ai-chat': router.push('/ai-chat'); break;
            case 'settings': router.push('/settings'); break;
        }
    };

    const currentTicker = tickers.get(selectedSymbol);
    const currentCoin = getCoin(selectedSymbol);
    const isUp = (currentTicker?.change || 0) >= 0;

    const timeAgo = (t: number) => {
        const s = Math.floor((Date.now() - t) / 1000);
        if (s < 60) return 'now';
        if (s < 3600) return `${Math.floor(s / 60)}m`;
        if (s < 86400) return `${Math.floor(s / 3600)}h`;
        return `${Math.floor(s / 86400)}d`;
    };

    const pages = [
        { id: 'dashboard', label: 'Dashboard', icon: '📊' },
        { id: 'trade', label: 'Trade', icon: '💱' },
        { id: 'signals', label: 'Signals', icon: '📡' },
        { id: 'portfolio', label: 'Portfolio', icon: '💼' },
        { id: 'news', label: 'News', icon: '📰' },
        { id: 'bots', label: 'Bots', icon: '🤖' },
    ];

    const TIMEFRAMES = ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '12h', '1d', '3d', '1w', '1M'];

    return (
        <div style={{ height: '100vh', display: 'flex', flexDirection: 'column', background: '#0b0e11', color: 'white', overflow: 'hidden', userSelect: 'none' }}>

            {/* ═══ TOP HEADER BAR ═══ */}
            <header style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '4px 12px', background: '#0f1318', borderBottom: '1px solid #1e222d', flexShrink: 0, zIndex: 30 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                    <h1 style={{ fontSize: 16, fontWeight: 700, cursor: 'pointer', margin: 0 }} onClick={() => handleNavigation('dashboard')}>
                        <span style={{ color: '#60a5fa' }}>⚡ NexusAI</span>
                    </h1>

                    {/* Navigation — ALL CLICKABLE */}
                    <nav style={{ display: 'flex', gap: 2 }}>
                        {pages.map(p => (
                            <button key={p.id} onClick={() => handleNavigation(p.id)}
                                style={{
                                    padding: '4px 12px', fontSize: 11, borderRadius: 4, border: 'none', cursor: 'pointer', transition: 'all 0.15s',
                                    background: activePage === p.id ? '#2563eb' : 'transparent',
                                    color: activePage === p.id ? 'white' : '#9ca3af',
                                }}
                                onMouseEnter={e => { if (activePage !== p.id) (e.currentTarget as HTMLElement).style.background = '#1f2937'; }}
                                onMouseLeave={e => { if (activePage !== p.id) (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                            >
                                {p.icon} {p.label}
                            </button>
                        ))}
                    </nav>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    {globalData && (
                        <div style={{ display: 'flex', alignItems: 'center', gap: 12, fontSize: 10, color: '#6b7280' }}>
                            <span>MCap: <span style={{ color: 'white' }}>${(globalData.total_market_cap?.usd / 1e12).toFixed(2)}T</span></span>
                            <span>BTC: <span style={{ color: '#f97316' }}>{globalData.market_cap_percentage?.btc?.toFixed(1)}%</span></span>
                            {fearGreed && (
                                <span>F&G: <span style={{
                                    fontWeight: 700,
                                    color: +fearGreed.value <= 30 ? '#ef4444' : +fearGreed.value <= 50 ? '#eab308' : '#22c55e',
                                }}>{fearGreed.value}</span></span>
                            )}
                        </div>
                    )}

                    <button onClick={() => openModal('notifications')} style={{ padding: 6, color: '#9ca3af', background: 'none', border: 'none', cursor: 'pointer', borderRadius: 4, transition: 'all 0.15s' }}
                        onMouseEnter={e => (e.currentTarget.style.background = '#1f2937')} onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}>
                        🔔
                    </button>
                    <button onClick={() => openModal('settings')} style={{ padding: 6, color: '#9ca3af', background: 'none', border: 'none', cursor: 'pointer', borderRadius: 4, transition: 'all 0.15s' }}
                        onMouseEnter={e => (e.currentTarget.style.background = '#1f2937')} onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}>
                        ⚙️
                    </button>
                    <span style={{ fontSize: 10, color: '#4b5563', fontFamily: 'monospace', width: 64, textAlign: 'right' }}>{clock}</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                        <div style={{ width: 6, height: 6, background: '#22c55e', borderRadius: '50%', animation: 'pulse 2s infinite' }} />
                        <span style={{ fontSize: 10, color: '#22c55e' }}>Live</span>
                    </div>
                </div>
            </header>

            {/* ═══ MAIN ═══ */}
            <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>

                {/* ═══ LEFT SIDEBAR — COIN LIST ═══ */}
                <div style={{ width: 240, flexShrink: 0, borderRight: '1px solid #1e222d', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                    {/* Search */}
                    <div style={{ padding: 8, borderBottom: '1px solid #1e222d', flexShrink: 0 }}>
                        <div style={{ position: 'relative' }}>
                            <span style={{ position: 'absolute', left: 8, top: 6, color: '#6b7280', fontSize: 12 }}>🔍</span>
                            <input type="text" placeholder="Search coins..." value={coinSearch} onChange={(e) => setCoinSearch(e.target.value)}
                                style={{ width: '100%', paddingLeft: 28, paddingRight: coinSearch ? 24 : 8, padding: '6px 8px 6px 28px', background: 'rgba(31,41,55,0.5)', border: '1px solid #374151', borderRadius: 4, fontSize: 11, color: 'white', outline: 'none' }}
                            />
                            {coinSearch && (
                                <button onClick={() => setCoinSearch('')}
                                    style={{ position: 'absolute', right: 6, top: 6, color: '#6b7280', background: 'none', border: 'none', cursor: 'pointer', fontSize: 11 }}>
                                    ✕
                                </button>
                            )}
                        </div>

                        {/* Category tabs — ALL CLICKABLE */}
                        <div style={{ display: 'flex', gap: 2, marginTop: 6, overflowX: 'auto', paddingBottom: 2 }} className="no-scrollbar">
                            {CATEGORIES.map(cat => (
                                <button key={cat} onClick={() => setCoinCategory(cat)}
                                    style={{
                                        padding: '2px 8px', fontSize: 9, borderRadius: 4, whiteSpace: 'nowrap', border: 'none', cursor: 'pointer', transition: 'all 0.15s',
                                        background: coinCategory === cat ? '#2563eb' : 'transparent',
                                        color: coinCategory === cat ? 'white' : '#9ca3af',
                                    }}>
                                    {cat}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Sort headers — ALL CLICKABLE */}
                    <div style={{ display: 'grid', gridTemplateColumns: '5fr 3fr 4fr', padding: '4px 8px', fontSize: 9, color: '#6b7280', borderBottom: '1px solid #1e222d', flexShrink: 0 }}>
                        <button onClick={() => handleSortClick('name')} style={{ textAlign: 'left', background: 'none', border: 'none', color: '#6b7280', cursor: 'pointer', fontSize: 9 }}>
                            Coin {coinSort === 'name' && (coinSortDir === 'asc' ? '↑' : '↓')}
                        </button>
                        <button onClick={() => handleSortClick('price')} style={{ textAlign: 'right', background: 'none', border: 'none', color: '#6b7280', cursor: 'pointer', fontSize: 9 }}>
                            Price {coinSort === 'price' && (coinSortDir === 'asc' ? '↑' : '↓')}
                        </button>
                        <button onClick={() => handleSortClick('change')} style={{ textAlign: 'right', background: 'none', border: 'none', color: '#6b7280', cursor: 'pointer', fontSize: 9 }}>
                            24h {coinSort === 'change' && (coinSortDir === 'asc' ? '↑' : '↓')}
                        </button>
                    </div>

                    {/* Coin list — ALL CLICKABLE */}
                    <div style={{ flex: 1, overflowY: 'auto' }}>
                        {filteredCoins.map(coin => {
                            const t = tickers.get(coin.symbol);
                            const sel = selectedSymbol === coin.symbol;
                            const up = (t?.change || 0) >= 0;
                            const flash = flashes.get(coin.symbol);
                            const inWatchlist = watchlist.includes(coin.symbol);

                            return (
                                <div key={coin.symbol} onClick={() => handleCoinClick(coin.symbol)} role="button" tabIndex={0}
                                    onKeyDown={e => { if (e.key === 'Enter') handleCoinClick(coin.symbol); }}
                                    style={{
                                        display: 'grid', gridTemplateColumns: '5fr 3fr 4fr', gap: 2, padding: '6px 8px', fontSize: 11,
                                        borderBottom: '1px solid rgba(30,34,45,0.3)', cursor: 'pointer', transition: 'all 0.15s',
                                        background: sel ? 'rgba(37,99,235,0.1)' : flash === 'up' ? 'rgba(34,197,94,0.05)' : flash === 'down' ? 'rgba(239,68,68,0.05)' : 'transparent',
                                        borderLeft: sel ? '2px solid #2563eb' : '2px solid transparent',
                                    }}
                                    onMouseEnter={e => { if (!sel) (e.currentTarget as HTMLElement).style.background = 'rgba(31,41,55,0.4)'; }}
                                    onMouseLeave={e => { if (!sel) (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                                >
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                                        <span role="button" tabIndex={0}
                                            onClick={(e) => handleWatchlistToggle(coin.symbol, e)}
                                            onKeyDown={e => { if (e.key === 'Enter') handleWatchlistToggle(coin.symbol, e as unknown as React.MouseEvent); }}
                                            style={{ cursor: 'pointer', fontSize: 10, color: inWatchlist ? '#eab308' : '#4b5563', transition: 'color 0.15s' }}>
                                            {inWatchlist ? '★' : '☆'}
                                        </span>
                                        <span style={{ fontSize: 10 }}>{coin.icon}</span>
                                        <div style={{ lineHeight: 1.2 }}>
                                            <div style={{ color: 'white', fontWeight: 500 }}>{coin.short}</div>
                                            <div style={{ fontSize: 8, color: '#6b7280' }}>{coin.name}</div>
                                        </div>
                                    </div>
                                    <div style={{ textAlign: 'right', alignSelf: 'center', fontFamily: 'monospace' }}>
                                        {t ? (
                                            <span style={{ color: flash === 'up' ? '#22c55e' : flash === 'down' ? '#ef4444' : 'white' }}>
                                                {formatPrice(t.price)}
                                            </span>
                                        ) : <span style={{ color: '#4b5563' }}>—</span>}
                                    </div>
                                    <div style={{ textAlign: 'right', alignSelf: 'center' }}>
                                        {t ? (
                                            <span style={{
                                                padding: '1px 4px', borderRadius: 3, fontSize: 9, fontWeight: 500,
                                                color: up ? '#22c55e' : '#ef4444',
                                                background: up ? 'rgba(34,197,94,0.1)' : 'rgba(239,68,68,0.1)',
                                            }}>
                                                {formatPct(t.change)}
                                            </span>
                                        ) : <span style={{ color: '#4b5563' }}>—</span>}
                                    </div>
                                </div>
                            );
                        })}
                        {filteredCoins.length === 0 && (
                            <div style={{ padding: 24, textAlign: 'center', color: '#6b7280', fontSize: 12 }}>No coins found</div>
                        )}
                    </div>

                    <div style={{ padding: '4px 8px', borderTop: '1px solid #1e222d', fontSize: 9, color: '#6b7280', flexShrink: 0 }}>
                        {filteredCoins.length} coins
                    </div>
                </div>

                {/* ═══ CENTER — CHART + BOTTOM PANEL ═══ */}
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                    {/* Symbol info bar */}
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '6px 12px', borderBottom: '1px solid #1e222d', flexShrink: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                            <span style={{ color: 'white', fontWeight: 700 }}>{currentCoin?.icon} {selectedSymbol.replace('USDT', '/USDT')}</span>
                            {currentTicker && (
                                <>
                                    <span style={{ fontSize: 18, fontWeight: 800, fontFamily: 'monospace', color: isUp ? '#22c55e' : '#ef4444' }}>
                                        ${formatPrice(currentTicker.price)}
                                    </span>
                                    <span style={{
                                        fontSize: 11, padding: '2px 8px', borderRadius: 4,
                                        color: isUp ? '#22c55e' : '#ef4444',
                                        background: isUp ? 'rgba(34,197,94,0.1)' : 'rgba(239,68,68,0.1)',
                                    }}>
                                        {formatPct(currentTicker.change)}
                                    </span>
                                    <span style={{ fontSize: 10, color: '#6b7280' }}>
                                        H: <span style={{ color: '#22c55e' }}>${formatPrice(currentTicker.high)}</span>
                                        {' '}L: <span style={{ color: '#ef4444' }}>${formatPrice(currentTicker.low)}</span>
                                        {' '}Vol: <span style={{ color: 'white' }}>{formatVol(currentTicker.volume)}</span>
                                    </span>
                                </>
                            )}
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <button onClick={() => { if (watchlist.includes(selectedSymbol)) removeFromWatchlist(selectedSymbol); else addToWatchlist(selectedSymbol); }}
                                style={{ padding: '4px 8px', fontSize: 11, borderRadius: 4, border: 'none', cursor: 'pointer', transition: 'all 0.15s', color: watchlist.includes(selectedSymbol) ? '#eab308' : '#9ca3af', background: watchlist.includes(selectedSymbol) ? 'rgba(234,179,8,0.1)' : 'transparent' }}>
                                {watchlist.includes(selectedSymbol) ? '★ Saved' : '☆ Watch'}
                            </button>
                            <button onClick={() => openModal('alert')} style={{ padding: '4px 8px', fontSize: 11, color: '#9ca3af', background: 'none', border: 'none', cursor: 'pointer', borderRadius: 4 }}>🔔 Alert</button>
                            <button onClick={() => router.push('/trade')} style={{ padding: '4px 8px', fontSize: 11, background: '#2563eb', color: 'white', border: 'none', cursor: 'pointer', borderRadius: 4, transition: 'all 0.15s' }}>Trade</button>
                        </div>
                    </div>

                    {/* Timeframe bar — ALL CLICKABLE */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: 2, padding: '4px 12px', borderBottom: '1px solid #1e222d', flexShrink: 0, overflowX: 'auto' }}>
                        {TIMEFRAMES.map(tf => (
                            <button key={tf} onClick={() => setTimeframe(tf)}
                                style={{
                                    padding: '3px 8px', fontSize: 10, borderRadius: 4, border: 'none', cursor: 'pointer', transition: 'all 0.15s',
                                    background: timeframe === tf ? '#2563eb' : 'transparent',
                                    color: timeframe === tf ? 'white' : '#9ca3af',
                                }}>
                                {tf.toUpperCase()}
                            </button>
                        ))}
                    </div>

                    {/* Chart */}
                    <div style={{ flex: 1, minHeight: 0 }}>
                        <Chart symbol={selectedSymbol} timeframe={timeframe} />
                    </div>

                    {/* ═══ BOTTOM PANEL ═══ */}
                    <div style={{ height: 200, flexShrink: 0, borderTop: '1px solid #1e222d', display: 'flex', flexDirection: 'column' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 2, padding: '4px 12px', borderBottom: '1px solid #1e222d', flexShrink: 0 }}>
                            {[
                                { id: 'positions', label: '📋 Positions' },
                                { id: 'orders', label: '📝 Orders' },
                                { id: 'history', label: '📜 History' },
                                { id: 'assets', label: '💰 Assets' },
                            ].map(tab => (
                                <button key={tab.id} onClick={() => setBottomPanelTab(tab.id)}
                                    style={{
                                        padding: '4px 12px', fontSize: 10, borderRadius: 4, border: 'none', cursor: 'pointer', transition: 'all 0.15s',
                                        background: bottomPanelTab === tab.id ? '#374151' : 'transparent',
                                        color: bottomPanelTab === tab.id ? 'white' : '#9ca3af',
                                    }}>
                                    {tab.label}
                                </button>
                            ))}
                        </div>
                        <div style={{ flex: 1, overflow: 'auto', padding: 12 }}>
                            {bottomPanelTab === 'positions' && (
                                <div style={{ textAlign: 'center', color: '#6b7280', fontSize: 12, paddingTop: 24 }}>
                                    <p style={{ marginBottom: 8 }}>No open positions</p>
                                    <button onClick={() => router.push('/trade')} style={{ padding: '6px 16px', background: '#2563eb', color: 'white', border: 'none', borderRadius: 4, fontSize: 12, cursor: 'pointer' }}>Open a Trade</button>
                                </div>
                            )}
                            {bottomPanelTab === 'orders' && (
                                <div style={{ textAlign: 'center', color: '#6b7280', fontSize: 12, paddingTop: 24 }}>
                                    <p style={{ marginBottom: 8 }}>No open orders</p>
                                    <button onClick={() => router.push('/trade')} style={{ padding: '6px 16px', background: '#2563eb', color: 'white', border: 'none', borderRadius: 4, fontSize: 12, cursor: 'pointer' }}>Place an Order</button>
                                </div>
                            )}
                            {bottomPanelTab === 'history' && <div style={{ textAlign: 'center', color: '#6b7280', fontSize: 12, paddingTop: 24 }}>No trade history yet</div>}
                            {bottomPanelTab === 'assets' && (
                                <div style={{ textAlign: 'center', color: '#6b7280', fontSize: 12, paddingTop: 24 }}>
                                    <p style={{ marginBottom: 8 }}>Connect an exchange to see your assets</p>
                                    <button onClick={() => openModal('connect')} style={{ padding: '6px 16px', background: '#16a34a', color: 'white', border: 'none', borderRadius: 4, fontSize: 12, cursor: 'pointer' }}>Connect Exchange</button>
                                </div>
                            )}
                        </div>
                    </div>
                </div>

                {/* ═══ RIGHT PANEL ═══ */}
                <div style={{ width: 280, flexShrink: 0, borderLeft: '1px solid #1e222d', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                    <div style={{ display: 'flex', borderBottom: '1px solid #1e222d', flexShrink: 0 }}>
                        {[
                            { id: 'orderbook', label: 'Book' },
                            { id: 'trades', label: 'Trades' },
                            { id: 'news', label: 'News' },
                            { id: 'info', label: 'Info' },
                        ].map(tab => (
                            <button key={tab.id} onClick={() => setRightPanelTab(tab.id)}
                                style={{
                                    flex: 1, padding: 8, fontSize: 10, border: 'none', cursor: 'pointer', transition: 'all 0.15s',
                                    background: 'transparent',
                                    color: rightPanelTab === tab.id ? 'white' : '#9ca3af',
                                    borderBottom: rightPanelTab === tab.id ? '2px solid #2563eb' : '2px solid transparent',
                                }}>
                                {tab.label}
                            </button>
                        ))}
                    </div>

                    <div style={{ flex: 1, overflowY: 'auto' }}>
                        {/* ORDER BOOK */}
                        {rightPanelTab === 'orderbook' && orderbook && (
                            <div>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '4px 8px', fontSize: 9, color: '#6b7280', borderBottom: '1px solid #1e222d' }}>
                                    <span>Price</span><span style={{ textAlign: 'right' }}>Amount</span><span style={{ textAlign: 'right' }}>Total</span>
                                </div>
                                {[...orderbook.asks].reverse().slice(0, 12).map((a: number[], i: number) => {
                                    const maxQ = Math.max(...orderbook.asks.map((x: number[]) => x[1]), 0.001);
                                    return (
                                        <div key={`a${i}`} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '1px 8px', fontSize: 10, position: 'relative', cursor: 'pointer' }}>
                                            <div style={{ position: 'absolute', right: 0, top: 0, bottom: 0, background: 'rgba(239,68,68,0.08)', width: `${(a[1] / maxQ) * 100}%` }} />
                                            <span style={{ position: 'relative', color: '#ef4444', fontFamily: 'monospace' }}>{formatPrice(a[0])}</span>
                                            <span style={{ position: 'relative', color: '#d1d5db', fontFamily: 'monospace', textAlign: 'right' }}>{a[1].toFixed(4)}</span>
                                            <span style={{ position: 'relative', color: '#6b7280', fontFamily: 'monospace', textAlign: 'right' }}>{(a[0] * a[1]).toFixed(1)}</span>
                                        </div>
                                    );
                                })}
                                {orderbook.asks[0] && orderbook.bids[0] && (
                                    <div style={{ padding: '4px 8px', textAlign: 'center', borderTop: '1px solid #1e222d', borderBottom: '1px solid #1e222d', background: 'rgba(17,24,39,0.5)' }}>
                                        <span style={{ fontSize: 10, color: '#eab308', fontFamily: 'monospace' }}>Spread: {formatPrice(orderbook.asks[0][0] - orderbook.bids[0][0])}</span>
                                    </div>
                                )}
                                {orderbook.bids.slice(0, 12).map((b: number[], i: number) => {
                                    const maxQ = Math.max(...orderbook.bids.map((x: number[]) => x[1]), 0.001);
                                    return (
                                        <div key={`b${i}`} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '1px 8px', fontSize: 10, position: 'relative', cursor: 'pointer' }}>
                                            <div style={{ position: 'absolute', right: 0, top: 0, bottom: 0, background: 'rgba(34,197,94,0.08)', width: `${(b[1] / maxQ) * 100}%` }} />
                                            <span style={{ position: 'relative', color: '#22c55e', fontFamily: 'monospace' }}>{formatPrice(b[0])}</span>
                                            <span style={{ position: 'relative', color: '#d1d5db', fontFamily: 'monospace', textAlign: 'right' }}>{b[1].toFixed(4)}</span>
                                            <span style={{ position: 'relative', color: '#6b7280', fontFamily: 'monospace', textAlign: 'right' }}>{(b[0] * b[1]).toFixed(1)}</span>
                                        </div>
                                    );
                                })}
                            </div>
                        )}

                        {/* TRADES */}
                        {rightPanelTab === 'trades' && (
                            <div>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '4px 8px', fontSize: 9, color: '#6b7280', borderBottom: '1px solid #1e222d' }}>
                                    <span>Price</span><span style={{ textAlign: 'right' }}>Qty</span><span style={{ textAlign: 'right' }}>Time</span>
                                </div>
                                {trades.map(t => (
                                    <div key={t.id} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '1px 8px', fontSize: 10 }}>
                                        <span style={{ fontFamily: 'monospace', color: t.buy ? '#22c55e' : '#ef4444' }}>{formatPrice(t.price)}</span>
                                        <span style={{ color: '#d1d5db', fontFamily: 'monospace', textAlign: 'right' }}>{t.qty.toFixed(4)}</span>
                                        <span style={{ color: '#6b7280', textAlign: 'right' }}>{new Date(t.time).toLocaleTimeString()}</span>
                                    </div>
                                ))}
                                {trades.length === 0 && <div style={{ padding: 16, textAlign: 'center', color: '#6b7280', fontSize: 12 }}>Waiting...</div>}
                            </div>
                        )}

                        {/* NEWS */}
                        {rightPanelTab === 'news' && (
                            <div>
                                {news.map(n => (
                                    <a key={n.id} href={n.url} target="_blank" rel="noopener noreferrer"
                                        style={{ display: 'block', padding: '8px', borderBottom: '1px solid rgba(30,34,45,0.3)', textDecoration: 'none', transition: 'background 0.15s' }}
                                        onMouseEnter={e => (e.currentTarget.style.background = 'rgba(31,41,55,0.3)')} onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}>
                                        <p style={{ fontSize: 11, color: 'white', lineHeight: 1.4, margin: 0, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                                            {n.title}
                                        </p>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
                                            <span style={{ fontSize: 9, color: '#6b7280' }}>{n.source}</span>
                                            <span style={{ fontSize: 9, color: '#4b5563' }}>•</span>
                                            <span style={{ fontSize: 9, color: '#6b7280' }}>{timeAgo(n.time)} ago</span>
                                        </div>
                                    </a>
                                ))}
                                {news.length === 0 && <div style={{ padding: 16, textAlign: 'center', color: '#6b7280', fontSize: 12 }}>Loading news...</div>}
                            </div>
                        )}

                        {/* INFO */}
                        {rightPanelTab === 'info' && currentTicker && currentCoin && (
                            <div style={{ padding: 12 }}>
                                <div style={{ textAlign: 'center', marginBottom: 12 }}>
                                    <span style={{ fontSize: 32 }}>{currentCoin.icon}</span>
                                    <h3 style={{ color: 'white', fontWeight: 700, marginTop: 4, marginBottom: 2 }}>{currentCoin.name}</h3>
                                    <p style={{ color: '#6b7280', fontSize: 11 }}>{currentCoin.category}</p>
                                </div>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                                    {[
                                        ['Price', `$${formatPrice(currentTicker.price)}`, 'white'],
                                        ['24h Change', formatPct(currentTicker.change), isUp ? '#22c55e' : '#ef4444'],
                                        ['24h High', `$${formatPrice(currentTicker.high)}`, '#22c55e'],
                                        ['24h Low', `$${formatPrice(currentTicker.low)}`, '#ef4444'],
                                        ['Volume', `$${formatVol(currentTicker.volume)}`, 'white'],
                                    ].map(([label, value, color]) => (
                                        <div key={label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                                            <span style={{ color: '#9ca3af' }}>{label}</span>
                                            <span style={{ color: color as string, fontFamily: 'monospace' }}>{value}</span>
                                        </div>
                                    ))}
                                </div>
                                <button onClick={() => router.push('/trade')}
                                    style={{ width: '100%', padding: 8, marginTop: 12, background: '#2563eb', color: 'white', border: 'none', borderRadius: 4, fontSize: 12, cursor: 'pointer', transition: 'all 0.15s' }}>
                                    Trade {currentCoin.short}
                                </button>
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* ═══ MODALS ═══ */}
            {activeModal && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 50, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16 }} onClick={closeModal}>
                    <div style={{ position: 'absolute', inset: 0, background: 'rgba(0,0,0,0.6)' }} />
                    <div style={{ position: 'relative', background: '#1a1f2e', border: '1px solid #374151', borderRadius: 12, boxShadow: '0 25px 60px rgba(0,0,0,0.5)', width: '100%', maxWidth: 420, maxHeight: '80vh', overflow: 'auto' }}
                        onClick={(e) => e.stopPropagation()}>

                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', borderBottom: '1px solid #374151' }}>
                            <h2 style={{ color: 'white', fontSize: 14, fontWeight: 600, margin: 0 }}>
                                {activeModal === 'trade' && `💱 Trade ${selectedSymbol.replace('USDT', '/USDT')}`}
                                {activeModal === 'alert' && '🔔 Set Alert'}
                                {activeModal === 'settings' && '⚙️ Settings'}
                                {activeModal === 'notifications' && '🔔 Notifications'}
                                {activeModal === 'connect' && '🔗 Connect Exchange'}
                            </h2>
                            <button onClick={closeModal} style={{ color: '#9ca3af', background: 'none', border: 'none', fontSize: 16, cursor: 'pointer' }}>✕</button>
                        </div>

                        {activeModal === 'trade' && (
                            <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
                                <div style={{ display: 'flex', gap: 8 }}>
                                    <button style={{ flex: 1, padding: 8, background: '#16a34a', color: 'white', border: 'none', borderRadius: 4, fontSize: 14, fontWeight: 500, cursor: 'pointer' }}>Buy</button>
                                    <button style={{ flex: 1, padding: 8, background: '#dc2626', color: 'white', border: 'none', borderRadius: 4, fontSize: 14, fontWeight: 500, cursor: 'pointer' }}>Sell</button>
                                </div>
                                <div>
                                    <label style={{ fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }}>Order Type</label>
                                    <select style={{ width: '100%', background: '#1f2937', border: '1px solid #374151', borderRadius: 4, padding: '8px 12px', fontSize: 13, color: 'white' }}>
                                        <option>Market</option><option>Limit</option><option>Stop Loss</option><option>Stop Limit</option>
                                    </select>
                                </div>
                                <div>
                                    <label style={{ fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }}>Amount (USDT)</label>
                                    <input type="number" placeholder="100" style={{ width: '100%', background: '#1f2937', border: '1px solid #374151', borderRadius: 4, padding: '8px 12px', fontSize: 13, color: 'white', outline: 'none' }} />
                                </div>
                                <div style={{ display: 'flex', gap: 8 }}>
                                    {['25%', '50%', '75%', '100%'].map(pct => (
                                        <button key={pct} style={{ flex: 1, padding: 4, background: '#1f2937', color: '#d1d5db', border: 'none', borderRadius: 4, fontSize: 11, cursor: 'pointer' }}>{pct}</button>
                                    ))}
                                </div>
                                <p style={{ fontSize: 10, color: '#6b7280' }}>Price: ${currentTicker ? formatPrice(currentTicker.price) : '—'}</p>
                                <button style={{ width: '100%', padding: 10, background: '#2563eb', color: 'white', border: 'none', borderRadius: 4, fontSize: 14, fontWeight: 500, cursor: 'pointer' }}>Connect Exchange to Trade</button>
                            </div>
                        )}

                        {activeModal === 'alert' && (
                            <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
                                <div>
                                    <label style={{ fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }}>Condition</label>
                                    <select style={{ width: '100%', background: '#1f2937', border: '1px solid #374151', borderRadius: 4, padding: '8px 12px', fontSize: 13, color: 'white' }}>
                                        <option>Price goes above</option><option>Price goes below</option><option>Price change % above</option><option>Volume spike</option>
                                    </select>
                                </div>
                                <div>
                                    <label style={{ fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }}>Value</label>
                                    <input type="number" placeholder="Enter price..." style={{ width: '100%', background: '#1f2937', border: '1px solid #374151', borderRadius: 4, padding: '8px 12px', fontSize: 13, color: 'white', outline: 'none' }} />
                                </div>
                                <button onClick={() => { store.addAlert({ symbol: selectedSymbol, type: 'price' }); closeModal(); }}
                                    style={{ width: '100%', padding: 10, background: '#2563eb', color: 'white', border: 'none', borderRadius: 4, fontSize: 14, fontWeight: 500, cursor: 'pointer' }}>Create Alert</button>
                            </div>
                        )}

                        {activeModal === 'settings' && (
                            <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 16 }}>
                                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                    <span style={{ fontSize: 13, color: 'white' }}>Dark Mode</span>
                                    <button onClick={store.toggleTheme}
                                        style={{ width: 40, height: 20, borderRadius: 10, background: store.theme === 'dark' ? '#2563eb' : '#4b5563', border: 'none', cursor: 'pointer', position: 'relative' }}>
                                        <div style={{ width: 16, height: 16, background: 'white', borderRadius: '50%', position: 'absolute', top: 2, transition: 'transform 0.2s', transform: store.theme === 'dark' ? 'translateX(20px)' : 'translateX(2px)' }} />
                                    </button>
                                </div>
                                <div>
                                    <label style={{ fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }}>Default Timeframe</label>
                                    <select value={timeframe} onChange={(e) => setTimeframe(e.target.value)}
                                        style={{ width: '100%', background: '#1f2937', border: '1px solid #374151', borderRadius: 4, padding: '8px 12px', fontSize: 13, color: 'white' }}>
                                        {TIMEFRAMES.map(tf => <option key={tf} value={tf}>{tf}</option>)}
                                    </select>
                                </div>
                            </div>
                        )}

                        {activeModal === 'notifications' && (
                            <div style={{ padding: 16 }}>
                                {store.notifications.length === 0 ? (
                                    <p style={{ textAlign: 'center', color: '#6b7280', fontSize: 13, padding: 24 }}>No notifications yet</p>
                                ) : (
                                    store.notifications.map((n: { id: string; message: string }) => (
                                        <div key={n.id} style={{ padding: 8, borderBottom: '1px solid #1e222d', fontSize: 13, color: 'white' }}>{n.message}</div>
                                    ))
                                )}
                            </div>
                        )}

                        {activeModal === 'connect' && (
                            <div style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 8 }}>
                                {['Binance', 'Coinbase', 'Kraken', 'OKX', 'Bybit', 'KuCoin'].map(ex => (
                                    <button key={ex} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%', padding: '12px 16px', background: '#1f2937', border: 'none', borderRadius: 8, cursor: 'pointer', transition: 'all 0.15s' }}
                                        onMouseEnter={e => (e.currentTarget.style.background = '#374151')} onMouseLeave={e => (e.currentTarget.style.background = '#1f2937')}>
                                        <span style={{ color: 'white', fontSize: 13 }}>{ex}</span>
                                        <span style={{ fontSize: 11, color: '#60a5fa' }}>Connect →</span>
                                    </button>
                                ))}
                                <p style={{ fontSize: 10, color: '#6b7280', textAlign: 'center', marginTop: 8 }}>We never ask for withdrawal permissions. Read-only + Trade only.</p>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

// Helper class for Map
class TickerMapClass extends Map<string, unknown> { }
