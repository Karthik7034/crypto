"use client";
import { useState, useEffect, useRef, useMemo } from "react";
import dynamic from "next/dynamic";
import { useSearchParams } from "next/navigation";
import { ALL_COINS, fetchTicker, fetchOrderBook, fetchNews, formatPrice, formatVolume, formatChange, timeAgo } from "@/lib/api";
import AISignalPanel from "@/components/AISignalPanel";

const ProChart = dynamic(() => import("@/components/ProChart"), { ssr: false });

// ═══════════════════════════════════════════════════════
// LIVE ORDER BOOK — Binance WebSocket depth stream
// ═══════════════════════════════════════════════════════
function LiveOrderBook({ symbol }: { symbol: string }) {
    const [bids, setBids] = useState<{ price: number; qty: number }[]>([]);
    const [asks, setAsks] = useState<{ price: number; qty: number }[]>([]);
    const [spread, setSpread] = useState(0);
    const wsRef = useRef<WebSocket | null>(null);

    useEffect(() => {
        const loadInitial = async () => {
            const data = await fetchOrderBook(symbol, 20);
            if (data) {
                setBids(data.bids);
                setAsks(data.asks);
                if (data.bids[0] && data.asks[0]) setSpread(data.asks[0].price - data.bids[0].price);
            }
        };
        loadInitial();

        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${symbol.toLowerCase()}@depth20@1000ms`);
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.bids && data.asks) {
                    const newBids = data.bids.slice(0, 15).map((b: string[]) => ({ price: parseFloat(b[0]), qty: parseFloat(b[1]) }));
                    const newAsks = data.asks.slice(0, 15).map((a: string[]) => ({ price: parseFloat(a[0]), qty: parseFloat(a[1]) }));
                    setBids(newBids);
                    setAsks(newAsks);
                    if (newBids[0] && newAsks[0]) setSpread(newAsks[0].price - newBids[0].price);
                }
            } catch { /* noop */ }
        };
        wsRef.current = ws;
        return () => ws.close();
    }, [symbol]);

    const maxQty = Math.max(...bids.map(b => b.qty), ...asks.map(a => a.qty), 0.001);

    return (
        <div style={{ display: "flex", flexDirection: "column", height: "100%", overflow: "hidden" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 12px", borderBottom: "1px solid var(--color-border)" }}>
                <span style={{ fontSize: 13, fontWeight: 700 }}>Order Book</span>
                <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                    <div className="live-dot" style={{ width: 5, height: 5 }} />
                    <span style={{ fontSize: 9, color: "#10b981", fontWeight: 600 }}>LIVE</span>
                </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", padding: "4px 12px", fontSize: 10, color: "var(--color-text-muted)", fontWeight: 600 }}>
                <span>Price</span><span style={{ textAlign: "right" }}>Size</span><span style={{ textAlign: "right" }}>Total</span>
            </div>
            <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column" }}>
                {/* Asks reversed */}
                <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "flex-end", overflow: "hidden" }}>
                    {[...asks].reverse().slice(0, 12).map((ask, i) => (
                        <div key={`a${i}`} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", padding: "1px 12px", fontSize: 11, position: "relative" }}>
                            <div style={{ position: "absolute", right: 0, top: 0, bottom: 0, width: `${(ask.qty / maxQty) * 100}%`, background: "rgba(246,70,93,0.06)" }} />
                            <span style={{ fontFamily: "var(--font-mono)", color: "#f6465d", zIndex: 1 }}>{formatPrice(ask.price)}</span>
                            <span style={{ fontFamily: "var(--font-mono)", textAlign: "right", zIndex: 1 }}>{ask.qty.toFixed(4)}</span>
                            <span style={{ fontFamily: "var(--font-mono)", textAlign: "right", color: "var(--color-text-muted)", zIndex: 1, fontSize: 10 }}>{(ask.price * ask.qty).toFixed(1)}</span>
                        </div>
                    ))}
                </div>
                {/* Spread */}
                <div style={{ padding: "6px 12px", textAlign: "center", borderTop: "1px solid var(--color-border)", borderBottom: "1px solid var(--color-border)", background: "var(--color-bg-secondary)" }}>
                    <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>
                        Spread: <span style={{ fontFamily: "var(--font-mono)", color: "#f59e0b" }}>{formatPrice(spread)}</span>
                        {" "}({asks[0]?.price ? ((spread / asks[0].price) * 100).toFixed(3) : '0'}%)
                    </span>
                </div>
                {/* Bids */}
                <div style={{ flex: 1, overflow: "hidden" }}>
                    {bids.slice(0, 12).map((bid, i) => (
                        <div key={`b${i}`} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", padding: "1px 12px", fontSize: 11, position: "relative" }}>
                            <div style={{ position: "absolute", right: 0, top: 0, bottom: 0, width: `${(bid.qty / maxQty) * 100}%`, background: "rgba(14,203,129,0.06)" }} />
                            <span style={{ fontFamily: "var(--font-mono)", color: "#0ecb81", zIndex: 1 }}>{formatPrice(bid.price)}</span>
                            <span style={{ fontFamily: "var(--font-mono)", textAlign: "right", zIndex: 1 }}>{bid.qty.toFixed(4)}</span>
                            <span style={{ fontFamily: "var(--font-mono)", textAlign: "right", color: "var(--color-text-muted)", zIndex: 1, fontSize: 10 }}>{(bid.price * bid.qty).toFixed(1)}</span>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}

// ═══════════════════════════════════════════════════════
// LIVE TRADE STREAM — Binance WebSocket
// ═══════════════════════════════════════════════════════
function LiveTrades({ symbol }: { symbol: string }) {
    const [trades, setTrades] = useState<{ price: number; qty: number; time: number; isBuy: boolean; id: number }[]>([]);
    useEffect(() => {
        setTrades([]);
        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${symbol.toLowerCase()}@trade`);
        ws.onmessage = (event) => {
            try {
                const d = JSON.parse(event.data);
                setTrades(prev => [{ price: parseFloat(d.p), qty: parseFloat(d.q), time: d.T, isBuy: !d.m, id: d.t }, ...prev].slice(0, 40));
            } catch { /* noop */ }
        };
        return () => ws.close();
    }, [symbol]);

    return (
        <div style={{ display: "flex", flexDirection: "column", height: "100%", overflow: "hidden" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 12px", borderBottom: "1px solid var(--color-border)" }}>
                <span style={{ fontSize: 13, fontWeight: 700 }}>Recent Trades</span>
                <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                    <div className="live-dot" style={{ width: 5, height: 5 }} />
                    <span style={{ fontSize: 9, color: "#10b981", fontWeight: 600 }}>STREAMING</span>
                </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", padding: "4px 12px", fontSize: 10, color: "var(--color-text-muted)", fontWeight: 600 }}>
                <span>Price</span><span style={{ textAlign: "right" }}>Amount</span><span style={{ textAlign: "right" }}>Time</span>
            </div>
            <div style={{ flex: 1, overflow: "auto" }}>
                {trades.map((t) => (
                    <div key={t.id} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", padding: "1px 12px", fontSize: 11 }}>
                        <span style={{ fontFamily: "var(--font-mono)", color: t.isBuy ? "#0ecb81" : "#f6465d" }}>{formatPrice(t.price)}</span>
                        <span style={{ fontFamily: "var(--font-mono)", textAlign: "right" }}>{t.qty.toFixed(4)}</span>
                        <span style={{ textAlign: "right", color: "var(--color-text-muted)", fontSize: 10 }}>{new Date(t.time).toLocaleTimeString()}</span>
                    </div>
                ))}
                {trades.length === 0 && <div style={{ padding: 20, textAlign: "center", color: "var(--color-text-muted)", fontSize: 12 }}>Waiting for trades...</div>}
            </div>
        </div>
    );
}

// ═══════════════════════════════════════════════════════
// COIN SELECTOR — 100+ coins with search + sort
// ═══════════════════════════════════════════════════════
function CoinSelector({ selected, onSelect, isOpen, onClose }: { selected: string; onSelect: (s: string) => void; isOpen: boolean; onClose: () => void }) {
    const [search, setSearch] = useState("");
    const [tickers, setTickers] = useState<Map<string, { price: number; changePercent: number; volume: number }>>(new Map());
    const [sortBy, setSortBy] = useState<"name" | "change" | "volume">("name");

    useEffect(() => {
        if (!isOpen) return;
        const load = async () => {
            try {
                const res = await fetch("https://api.binance.com/api/v3/ticker/24hr");
                const data = await res.json();
                const map = new Map<string, { price: number; changePercent: number; volume: number }>();
                const symbolSet = new Set(ALL_COINS.map(c => c.symbol));
                data.filter((t: Record<string, string>) => symbolSet.has(t.symbol)).forEach((t: Record<string, string>) => {
                    map.set(t.symbol, { price: parseFloat(t.lastPrice), changePercent: parseFloat(t.priceChangePercent), volume: parseFloat(t.quoteVolume) });
                });
                setTickers(map);
            } catch { /* noop */ }
        };
        load();
    }, [isOpen]);

    const filtered = useMemo(() => {
        let coins = ALL_COINS.filter(c =>
            c.name.toLowerCase().includes(search.toLowerCase()) ||
            c.shortName.toLowerCase().includes(search.toLowerCase())
        );
        coins.sort((a, b) => {
            const ta = tickers.get(a.symbol);
            const tb = tickers.get(b.symbol);
            if (sortBy === "change") return (tb?.changePercent || 0) - (ta?.changePercent || 0);
            if (sortBy === "volume") return (tb?.volume || 0) - (ta?.volume || 0);
            return a.shortName.localeCompare(b.shortName);
        });
        return coins;
    }, [search, tickers, sortBy]);


    if (!isOpen) return null;

    return (
        <>
            <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.6)", zIndex: 9998 }} onClick={onClose} />
            <div onClick={e => e.stopPropagation()} style={{ position: "fixed", top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 520, maxHeight: "80vh", background: "var(--color-bg-card)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", zIndex: 9999, display: "flex", flexDirection: "column", boxShadow: "0 25px 60px rgba(0,0,0,0.6)" }}>
                <div style={{ padding: 16, borderBottom: "1px solid var(--color-border)" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                        <h3 style={{ fontSize: 16, fontWeight: 700, margin: 0, color: "var(--color-text-primary)" }}>Select Coin <span style={{ fontSize: 12, color: "var(--color-text-muted)", fontWeight: 400 }}>({ALL_COINS.length} available)</span></h3>
                        <button onClick={onClose} style={{ background: "none", border: "none", color: "var(--color-text-muted)", cursor: "pointer", fontSize: 18, padding: "4px 8px" }}>✕</button>
                    </div>
                    <input
                        className="input"
                        placeholder="Search coins... (e.g. ETH, Solana, DOGE)"
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                        autoFocus
                        ref={el => { if (el) setTimeout(() => el.focus(), 100); }}
                        style={{ fontSize: 13 }}
                    />
                    <div style={{ display: "flex", gap: 4, marginTop: 8 }}>
                        {(["name", "change", "volume"] as const).map(s => (
                            <button key={s} onClick={() => setSortBy(s)}
                                style={{
                                    padding: "4px 10px", fontSize: 11, borderRadius: 4, border: "none", cursor: "pointer", textTransform: "capitalize",
                                    background: sortBy === s ? "var(--color-primary)" : "var(--color-bg-secondary)",
                                    color: sortBy === s ? "white" : "var(--color-text-muted)"
                                }}>
                                {s === "name" ? "A-Z" : s === "change" ? "📈 Change" : "📊 Volume"}
                            </button>
                        ))}
                    </div>
                </div>
                <div style={{ flex: 1, overflow: "auto", padding: "4px 0" }}>
                    {filtered.map(coin => {
                        const t = tickers.get(coin.symbol);
                        const isUp = (t?.changePercent || 0) >= 0;
                        return (
                            <div
                                key={coin.symbol}
                                role="button"
                                tabIndex={0}
                                onClick={() => { onSelect(coin.symbol); onClose(); }}
                                onKeyDown={e => { if (e.key === "Enter") { onSelect(coin.symbol); onClose(); } }}
                                style={{
                                    display: "grid", gridTemplateColumns: "1fr 100px 80px 80px", gap: 8, alignItems: "center",
                                    width: "100%", padding: "10px 16px", cursor: "pointer", textAlign: "left",
                                    color: "var(--color-text-primary)",
                                    background: selected === coin.symbol ? "rgba(79,70,229,0.15)" : "transparent",
                                    borderLeft: selected === coin.symbol ? "3px solid var(--color-primary)" : "3px solid transparent",
                                    borderBottom: "1px solid rgba(42,45,58,0.3)",
                                    transition: "background 0.15s",
                                }}
                                onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = selected === coin.symbol ? "rgba(79,70,229,0.25)" : "var(--color-bg-hover)"; }}
                                onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = selected === coin.symbol ? "rgba(79,70,229,0.15)" : "transparent"; }}
                            >
                                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                                    <span style={{ fontSize: 16, width: 24 }}>{coin.icon}</span>
                                    <div>
                                        <div style={{ fontWeight: 600, fontSize: 13, color: "var(--color-text-primary)" }}>{coin.shortName}</div>
                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{coin.name}</div>
                                    </div>
                                </div>
                                <div style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--color-text-primary)" }}>
                                    {t ? `$${formatPrice(t.price)}` : "—"}
                                </div>
                                <div style={{ textAlign: "right" }}>
                                    {t ? (
                                        <span style={{
                                            fontSize: 11, fontWeight: 600, fontFamily: "var(--font-mono)", padding: "2px 6px", borderRadius: 3,
                                            color: isUp ? "#0ecb81" : "#f6465d",
                                            background: isUp ? "rgba(14,203,129,0.1)" : "rgba(246,70,93,0.1)"
                                        }}>
                                            {formatChange(t.changePercent)}
                                        </span>
                                    ) : "—"}
                                </div>
                                <div style={{ textAlign: "right", fontSize: 10, color: "var(--color-text-muted)", fontFamily: "var(--font-mono)" }}>
                                    {t ? formatVolume(t.volume) : "—"}
                                </div>
                            </div>
                        );
                    })}
                    {filtered.length === 0 && (
                        <div style={{ padding: 32, textAlign: "center", color: "var(--color-text-muted)" }}>
                            No coins found for &quot;{search}&quot;
                        </div>
                    )}
                </div>
            </div>
        </>
    );

}

// ═══════════════════════════════════════════════════════
// NEWS PANEL — Real CryptoCompare feed
// ═══════════════════════════════════════════════════════
function NewsPanel() {
    const [news, setNews] = useState<{ id: string; title: string; source: string; url: string; image: string; time: number; categories: string }[]>([]);
    useEffect(() => {
        const load = async () => { const data = await fetchNews(); setNews(data); };
        load();
        const interval = setInterval(load, 120000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="card" style={{ padding: 0, overflow: "hidden", display: "flex", flexDirection: "column", height: "100%" }}>
            <div style={{ padding: "10px 14px", borderBottom: "1px solid var(--color-border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 13, fontWeight: 700 }}>📰 Live News</span>
                <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                    <div className="live-dot" style={{ width: 5, height: 5 }} />
                    <span style={{ fontSize: 9, color: "#10b981" }}>Auto-refresh</span>
                </div>
            </div>
            <div style={{ flex: 1, overflow: "auto" }}>
                {news.length === 0 && <div style={{ padding: 20, textAlign: "center", color: "var(--color-text-muted)", fontSize: 12 }}>Loading news...</div>}
                {news.map(article => (
                    <a key={article.id} href={article.url} target="_blank" rel="noopener noreferrer"
                        style={{ display: "block", padding: "10px 14px", borderBottom: "1px solid rgba(42,45,58,0.3)", textDecoration: "none", transition: "background 0.15s" }}>
                        <div style={{ display: "flex", gap: 8 }}>
                            {article.image && (
                                <img src={article.image} alt="" style={{ width: 44, height: 44, borderRadius: 6, objectFit: "cover", flexShrink: 0 }}
                                    onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }} />
                            )}
                            <div style={{ flex: 1, minWidth: 0 }}>
                                <p style={{ fontSize: 11, color: "var(--color-text-primary)", lineHeight: 1.4, margin: 0, display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                                    {article.title}
                                </p>
                                <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 4, fontSize: 10, color: "var(--color-text-muted)" }}>
                                    <span>{article.source}</span>
                                    <span>·</span>
                                    <span>{timeAgo(article.time)}</span>
                                </div>
                            </div>
                        </div>
                    </a>
                ))}
            </div>
        </div>
    );
}

// ═══════════════════════════════════════════════════════
// MAIN TRADE CONTENT
// ═══════════════════════════════════════════════════════
export default function TradeContent() {
    const searchParams = useSearchParams();
    const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
    const [showCoinSelector, setShowCoinSelector] = useState(false);
    const [orderType, setOrderType] = useState("limit");
    const [side, setSide] = useState<"buy" | "sell">("buy");
    const [ticker, setTicker] = useState<{ price: number; changePercent: number; high: number; low: number; volume: number } | null>(null);
    const [bottomTab, setBottomTab] = useState<"orderbook" | "trades" | "news">("orderbook");

    // Read symbol from URL query param (?symbol=ETHUSDT)
    useEffect(() => {
        const urlSymbol = searchParams.get("symbol");
        if (urlSymbol) {
            const upper = urlSymbol.toUpperCase();
            // Ensure it ends with USDT
            const symbol = upper.endsWith("USDT") ? upper : upper + "USDT";
            // Verify this coin exists in our list
            const found = ALL_COINS.find(c => c.symbol === symbol);
            if (found) {
                setSelectedSymbol(symbol);
            }
        }
    }, [searchParams]);

    const coin = ALL_COINS.find(c => c.symbol === selectedSymbol);
    const displayPair = selectedSymbol.replace("USDT", "/USDT");

    // Fetch ticker for the selected symbol
    useEffect(() => {
        const poll = async () => {
            const t = await fetchTicker(selectedSymbol);
            if (t) setTicker({ price: t.price, changePercent: t.changePercent, high: t.high, low: t.low, volume: t.volume });
        };
        poll();
        const interval = setInterval(poll, 3000);
        return () => clearInterval(interval);
    }, [selectedSymbol]);

    const isUp = (ticker?.changePercent || 0) >= 0;

    return (
        <div style={{ display: "flex", flexDirection: "column", height: "calc(100vh - 112px)", gap: 0 }}>
            {/* ═══ TOP BAR ═══ */}
            <div style={{ display: "flex", alignItems: "center", gap: 16, padding: "10px 0", borderBottom: "1px solid var(--color-border)" }}>
                <button onClick={() => setShowCoinSelector(true)}
                    style={{ display: "flex", alignItems: "center", gap: 8, background: "none", border: "none", cursor: "pointer", padding: "6px 12px", borderRadius: "var(--radius-md)", transition: "background 0.15s" }}>
                    <span style={{ fontSize: 20 }}>{coin?.icon}</span>
                    <span style={{ fontSize: 20, fontWeight: 800, color: "var(--color-text-primary)" }}>{displayPair}</span>
                    <span style={{ fontSize: 14, color: "var(--color-text-muted)" }}>▾</span>
                </button>

                {ticker && (
                    <>
                        <span style={{ fontSize: 22, fontWeight: 800, fontFamily: "var(--font-mono)", color: isUp ? "#0ecb81" : "#f6465d" }}>
                            ${formatPrice(ticker.price)}
                        </span>
                        <span className={`badge ${isUp ? "badge-success" : "badge-danger"}`}>
                            {formatChange(ticker.changePercent)}
                        </span>
                    </>
                )}

                <div style={{ marginLeft: "auto", display: "flex", gap: 16 }} className="hide-mobile">
                    {ticker && (
                        <>
                            <div style={{ textAlign: "center" }}>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>24h High</div>
                                <div style={{ fontSize: 13, fontWeight: 600, fontFamily: "var(--font-mono)", color: "#0ecb81" }}>${formatPrice(ticker.high)}</div>
                            </div>
                            <div style={{ textAlign: "center" }}>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>24h Low</div>
                                <div style={{ fontSize: 13, fontWeight: 600, fontFamily: "var(--font-mono)", color: "#f6465d" }}>${formatPrice(ticker.low)}</div>
                            </div>
                            <div style={{ textAlign: "center" }}>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>24h Volume</div>
                                <div style={{ fontSize: 13, fontWeight: 600, fontFamily: "var(--font-mono)" }}>{formatVolume(ticker.volume)}</div>
                            </div>
                        </>
                    )}
                </div>
            </div>

            {/* ═══ MAIN GRID ═══ */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 280px", gap: 0, flex: 1, minHeight: 0 }}>
                {/* Left: Chart + Bottom panels */}
                <div style={{ display: "flex", flexDirection: "column", minHeight: 0, borderRight: "1px solid var(--color-border)" }}>
                    {/* ProChart */}
                    <div style={{ flex: "1 1 500px", minHeight: 400 }}>
                        <ProChart symbol={selectedSymbol} />
                    </div>

                    {/* Bottom: Orderbook / Trades / News tabs */}
                    <div style={{ height: 300, display: "flex", flexDirection: "column", borderTop: "1px solid var(--color-border)" }}>
                        <div style={{ display: "flex", gap: 0, borderBottom: "1px solid var(--color-border)", padding: "0 8px", flexShrink: 0 }}>
                            {(["orderbook", "trades", "news"] as const).map(tab => (
                                <button key={tab} onClick={() => setBottomTab(tab)}
                                    style={{
                                        padding: "8px 16px", fontSize: 12, fontWeight: 600, border: "none", cursor: "pointer", textTransform: "capitalize",
                                        background: "transparent",
                                        color: bottomTab === tab ? "var(--color-text-primary)" : "var(--color-text-muted)",
                                        borderBottom: bottomTab === tab ? "2px solid var(--color-primary)" : "2px solid transparent",
                                    }}>
                                    {tab === "orderbook" ? "📊 Order Book" : tab === "trades" ? "⚡ Trades" : "📰 News"}
                                </button>
                            ))}
                        </div>
                        <div style={{ flex: 1, minHeight: 0, overflow: "hidden" }}>
                            {bottomTab === "orderbook" && <LiveOrderBook symbol={selectedSymbol} />}
                            {bottomTab === "trades" && <LiveTrades symbol={selectedSymbol} />}
                            {bottomTab === "news" && <NewsPanel />}
                        </div>
                    </div>
                </div>

                {/* Right: Order Panel */}
                <div style={{ display: "flex", flexDirection: "column", overflow: "auto", padding: 16, gap: 16 }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700 }}>Place Order</h3>

                    {/* Buy / Sell */}
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
                        <button className={`btn ${side === "buy" ? "btn-success" : "btn-ghost"}`} style={{ fontSize: 14 }} onClick={() => setSide("buy")}>Buy / Long</button>
                        <button className={`btn ${side === "sell" ? "btn-danger" : "btn-ghost"}`} style={{ fontSize: 14 }} onClick={() => setSide("sell")}>Sell / Short</button>
                    </div>

                    {/* Order type */}
                    <div className="tab-group">
                        {["market", "limit", "stop", "trailing"].map(t => (
                            <button key={t} className={`tab ${orderType === t ? "active" : ""}`} style={{ fontSize: 11, textTransform: "capitalize" }} onClick={() => setOrderType(t)}>{t}</button>
                        ))}
                    </div>

                    {/* Fields */}
                    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                        {orderType !== "market" && (
                            <div>
                                <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>
                                    {orderType === "trailing" ? "Trailing Distance" : "Price"}
                                </label>
                                <input className="input" type="number" placeholder={ticker ? formatPrice(ticker.price) : "0.00"} style={{ fontFamily: "var(--font-mono)" }} />
                            </div>
                        )}
                        <div>
                            <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Amount ({coin?.shortName})</label>
                            <input className="input" type="number" placeholder="0.00" style={{ fontFamily: "var(--font-mono)" }} />
                        </div>
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 4 }}>
                            {["25%", "50%", "75%", "100%"].map(pct => (
                                <button key={pct} className="btn btn-ghost btn-sm" style={{ fontSize: 11 }}>{pct}</button>
                            ))}
                        </div>
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                            <div>
                                <label style={{ fontSize: 11, color: "#f6465d", marginBottom: 4, display: "block" }}>Stop Loss</label>
                                <input className="input" type="number" placeholder={ticker ? formatPrice(ticker.price * 0.95) : "0"} style={{ fontFamily: "var(--font-mono)", fontSize: 12 }} />
                            </div>
                            <div>
                                <label style={{ fontSize: 11, color: "#0ecb81", marginBottom: 4, display: "block" }}>Take Profit</label>
                                <input className="input" type="number" placeholder={ticker ? formatPrice(ticker.price * 1.05) : "0"} style={{ fontFamily: "var(--font-mono)", fontSize: 12 }} />
                            </div>
                        </div>
                        <div>
                            <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Leverage</label>
                            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 4 }}>
                                {["1x", "2x", "5x", "10x", "20x"].map(l => (
                                    <button key={l} className={`btn btn-ghost btn-sm ${l === "1x" ? "active" : ""}`} style={{ fontSize: 11 }}>{l}</button>
                                ))}
                            </div>
                        </div>
                        <div style={{ padding: 12, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", fontSize: 12, display: "flex", flexDirection: "column", gap: 6 }}>
                            <div style={{ display: "flex", justifyContent: "space-between" }}>
                                <span style={{ color: "var(--color-text-muted)" }}>Est. Cost</span>
                                <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600 }}>$0.00</span>
                            </div>
                            <div style={{ display: "flex", justifyContent: "space-between" }}>
                                <span style={{ color: "var(--color-text-muted)" }}>Fee (0.1%)</span>
                                <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600 }}>$0.00</span>
                            </div>
                        </div>
                        <button className={`btn ${side === "buy" ? "btn-success" : "btn-danger"} btn-lg`} style={{ width: "100%" }}>
                            {side === "buy" ? `Buy / Long ${coin?.shortName} 🚀` : `Sell / Short ${coin?.shortName} 📉`}
                        </button>
                    </div>

                    {/* AI Signal Panel */}
                    <AISignalPanel symbol={selectedSymbol} />

                    {/* Coin count badge */}
                    <div style={{ marginTop: "auto", padding: 12, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", textAlign: "center" }}>
                        <button onClick={() => setShowCoinSelector(true)} className="btn btn-ghost btn-sm" style={{ fontSize: 11, width: "100%" }}>
                            🔍 Browse {ALL_COINS.length}+ coins
                        </button>
                    </div>
                </div>
            </div>

            {/* Coin Selector Modal */}
            <CoinSelector selected={selectedSymbol} onSelect={setSelectedSymbol} isOpen={showCoinSelector} onClose={() => setShowCoinSelector(false)} />
        </div>
    );
}
