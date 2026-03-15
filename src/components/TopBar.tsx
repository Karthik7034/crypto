"use client";
import { useState, useRef, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { usePriceContext } from "@/context/PriceContext";
import { ALL_COINS } from "@/lib/api";

const SYMBOLS = ["BTC", "ETH", "SOL", "BNB", "XRP", "ADA", "DOGE", "AVAX"];

const PAGES = [
    { path: "/dashboard", label: "Dashboard", icon: "📊", description: "Market overview & charts" },
    { path: "/trade", label: "Trade", icon: "💱", description: "Trading terminal" },
    { path: "/signals", label: "AI Signals", icon: "📡", description: "Live trading signals" },
    { path: "/bots", label: "Bots", icon: "🤖", description: "Automated trading" },
    { path: "/portfolio", label: "Portfolio", icon: "💼", description: "Track your holdings" },
    { path: "/backtest", label: "Backtest", icon: "📈", description: "Strategy backtesting" },
    { path: "/whales", label: "Whales", icon: "🐋", description: "Whale movements" },
    { path: "/onchain", label: "On-Chain", icon: "⛓", description: "On-chain analytics" },
    { path: "/news", label: "News", icon: "📰", description: "Crypto news feed" },
    { path: "/ai-chat", label: "AI Chat", icon: "🤖", description: "Chat with AI" },
    { path: "/academy", label: "Academy", icon: "🎓", description: "Learn crypto" },
    { path: "/settings", label: "Settings", icon: "⚙️", description: "App settings" },
];

export default function TopBar() {
    const { prices, isConnected } = usePriceContext();
    const router = useRouter();
    const [searchOpen, setSearchOpen] = useState(false);
    const [query, setQuery] = useState("");
    const [selectedIndex, setSelectedIndex] = useState(0);
    const inputRef = useRef<HTMLInputElement>(null);
    const containerRef = useRef<HTMLDivElement>(null);

    const priceList = SYMBOLS.map((symbol) => ({
        symbol,
        price: prices[symbol]?.price || 0,
        change: prices[symbol]?.changePercent || 0,
        direction: prices[symbol]?.direction || "neutral",
    })).filter((p) => p.price > 0);

    // Search results
    const results = useMemo(() => {
        if (!query.trim()) return { coins: ALL_COINS.slice(0, 8), pages: PAGES.slice(0, 4) };

        const q = query.toLowerCase();
        const coins = ALL_COINS.filter(
            c => c.name.toLowerCase().includes(q) || c.shortName.toLowerCase().includes(q) || c.symbol.toLowerCase().includes(q)
        ).slice(0, 10);

        const pages = PAGES.filter(
            p => p.label.toLowerCase().includes(q) || p.description.toLowerCase().includes(q)
        );

        return { coins, pages };
    }, [query]);

    const totalResults = results.coins.length + results.pages.length;

    // Keyboard navigation
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            // Ctrl+K to open search
            if ((e.ctrlKey || e.metaKey) && e.key === "k") {
                e.preventDefault();
                setSearchOpen(true);
                setQuery("");
                setSelectedIndex(0);
            }
            // Escape to close
            if (e.key === "Escape" && searchOpen) {
                setSearchOpen(false);
                setQuery("");
            }
        };
        window.addEventListener("keydown", handleKeyDown);
        return () => window.removeEventListener("keydown", handleKeyDown);
    }, [searchOpen]);

    // Focus input when search opens
    useEffect(() => {
        if (searchOpen) {
            setTimeout(() => inputRef.current?.focus(), 100);
        }
    }, [searchOpen]);

    // Click outside to close
    useEffect(() => {
        if (!searchOpen) return;
        const handleClick = (e: MouseEvent) => {
            if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
                setSearchOpen(false);
                setQuery("");
            }
        };
        document.addEventListener("mousedown", handleClick);
        return () => document.removeEventListener("mousedown", handleClick);
    }, [searchOpen]);

    const handleCoinClick = (symbol: string) => {
        setSearchOpen(false);
        setQuery("");
        router.push(`/trade?symbol=${symbol}`);
    };

    const handlePageClick = (path: string) => {
        setSearchOpen(false);
        setQuery("");
        router.push(path);
    };

    const handleInputKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === "ArrowDown") {
            e.preventDefault();
            setSelectedIndex(prev => Math.min(prev + 1, totalResults - 1));
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setSelectedIndex(prev => Math.max(prev - 1, 0));
        } else if (e.key === "Enter") {
            e.preventDefault();
            const idx = selectedIndex;
            if (idx < results.coins.length) {
                handleCoinClick(results.coins[idx].symbol);
            } else {
                const pageIdx = idx - results.coins.length;
                if (results.pages[pageIdx]) handlePageClick(results.pages[pageIdx].path);
            }
        }
    };

    return (
        <header
            style={{
                height: 56,
                background: "var(--color-bg-secondary)",
                borderBottom: "1px solid var(--color-border)",
                display: "flex",
                alignItems: "center",
                padding: "0 24px",
                gap: 16,
                position: "sticky",
                top: 0,
                zIndex: 40,
            }}
        >
            {/* Price Ticker */}
            <div style={{ flex: 1, overflow: "hidden", position: "relative", height: 32 }}>
                <div style={{ display: "flex", gap: 24, animation: "ticker-scroll 40s linear infinite", whiteSpace: "nowrap", position: "absolute", height: "100%", alignItems: "center" }}>
                    {[...priceList, ...priceList].map((p, i) => (
                        <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12 }}>
                            <span style={{ fontWeight: 600, color: "var(--color-text-primary)" }}>{p.symbol}</span>
                            <span style={{
                                fontFamily: "var(--font-mono)", fontWeight: 500,
                                color: p.direction === "up" ? "#10b981" : p.direction === "down" ? "#ef4444" : "var(--color-text-primary)",
                                transition: "color 0.3s ease",
                            }}>
                                ${p.price >= 1 ? p.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : p.price.toFixed(4)}
                            </span>
                            <span style={{ color: p.change >= 0 ? "#10b981" : "#ef4444", fontWeight: 600, fontFamily: "var(--font-mono)" }}>
                                {p.change >= 0 ? "+" : ""}{p.change.toFixed(2)}%
                            </span>
                            <span style={{ width: 1, height: 16, background: "var(--color-border)", marginLeft: 4 }} />
                        </div>
                    ))}
                </div>
            </div>

            {/* Search — FULLY FUNCTIONAL */}
            <div style={{ position: "relative" }} ref={containerRef}>
                <button
                    onClick={() => { setSearchOpen(!searchOpen); setQuery(""); setSelectedIndex(0); }}
                    className="btn btn-ghost btn-icon"
                    title="Search (Ctrl+K)"
                >
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="11" cy="11" r="8" /><path d="M21 21l-4.35-4.35" />
                    </svg>
                </button>

                {searchOpen && (
                    <>
                        {/* Backdrop */}
                        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.4)", zIndex: 9990 }} onClick={() => { setSearchOpen(false); setQuery(""); }} />

                        {/* Search Panel */}
                        <div style={{
                            position: "fixed", top: "15%", left: "50%", transform: "translateX(-50%)",
                            width: 520, maxHeight: "70vh",
                            background: "var(--color-bg-elevated)", border: "1px solid var(--color-border)",
                            borderRadius: 12, boxShadow: "0 25px 60px rgba(0,0,0,0.5)",
                            zIndex: 9991, display: "flex", flexDirection: "column", overflow: "hidden",
                        }}
                            onClick={e => e.stopPropagation()}
                        >
                            {/* Search Input */}
                            <div style={{ display: "flex", alignItems: "center", padding: "12px 16px", borderBottom: "1px solid var(--color-border)", gap: 8 }}>
                                <span style={{ fontSize: 16, color: "var(--color-text-muted)" }}>🔍</span>
                                <input
                                    ref={inputRef}
                                    type="text"
                                    value={query}
                                    onChange={e => { setQuery(e.target.value); setSelectedIndex(0); }}
                                    onKeyDown={handleInputKeyDown}
                                    placeholder="Search coins, pages, features... (Ctrl+K)"
                                    style={{
                                        flex: 1, background: "transparent", border: "none", outline: "none",
                                        fontSize: 14, color: "var(--color-text-primary)",
                                    }}
                                />
                                {query && (
                                    <button onClick={() => { setQuery(""); setSelectedIndex(0); }}
                                        style={{ background: "none", border: "none", color: "var(--color-text-muted)", cursor: "pointer", fontSize: 14 }}>
                                        ✕
                                    </button>
                                )}
                                <span style={{
                                    fontSize: 10, padding: "2px 6px", borderRadius: 4,
                                    background: "var(--color-bg-secondary)", color: "var(--color-text-muted)", border: "1px solid var(--color-border)",
                                }}>ESC</span>
                            </div>

                            {/* Results */}
                            <div style={{ flex: 1, overflow: "auto", maxHeight: 400 }}>
                                {/* Coins */}
                                {results.coins.length > 0 && (
                                    <div>
                                        <div style={{ padding: "8px 16px", fontSize: 10, fontWeight: 700, color: "var(--color-text-muted)", textTransform: "uppercase", letterSpacing: 1 }}>
                                            Coins {query && `(${results.coins.length})`}
                                        </div>
                                        {results.coins.map((coin, i) => {
                                            const p = prices[coin.shortName];
                                            const isSelected = i === selectedIndex;
                                            return (
                                                <div key={coin.symbol}
                                                    onClick={() => handleCoinClick(coin.symbol)}
                                                    role="button" tabIndex={0}
                                                    onKeyDown={e => { if (e.key === "Enter") handleCoinClick(coin.symbol); }}
                                                    style={{
                                                        display: "flex", alignItems: "center", gap: 10,
                                                        padding: "8px 16px", cursor: "pointer", transition: "background 0.1s",
                                                        background: isSelected ? "var(--color-bg-hover)" : "transparent",
                                                    }}
                                                    onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = "var(--color-bg-hover)"; setSelectedIndex(i); }}
                                                    onMouseLeave={e => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = "transparent"; }}
                                                >
                                                    <span style={{ fontSize: 16, width: 24, textAlign: "center" }}>{coin.icon}</span>
                                                    <div style={{ flex: 1 }}>
                                                        <div style={{ fontSize: 13, fontWeight: 600, color: "var(--color-text-primary)" }}>{coin.shortName}</div>
                                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{coin.name}</div>
                                                    </div>
                                                    {p && p.price > 0 ? (
                                                        <div style={{ textAlign: "right" }}>
                                                            <div style={{ fontSize: 12, fontFamily: "var(--font-mono)", color: "var(--color-text-primary)" }}>
                                                                ${p.price >= 1 ? p.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : p.price.toFixed(6)}
                                                            </div>
                                                            <div style={{
                                                                fontSize: 10, fontFamily: "var(--font-mono)",
                                                                color: (p.changePercent || 0) >= 0 ? "#0ecb81" : "#f6465d",
                                                            }}>
                                                                {(p.changePercent || 0) >= 0 ? "+" : ""}{(p.changePercent || 0).toFixed(2)}%
                                                            </div>
                                                        </div>
                                                    ) : (
                                                        <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>→</span>
                                                    )}
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}

                                {/* Pages */}
                                {results.pages.length > 0 && (
                                    <div>
                                        <div style={{ padding: "8px 16px", fontSize: 10, fontWeight: 700, color: "var(--color-text-muted)", textTransform: "uppercase", letterSpacing: 1, borderTop: results.coins.length > 0 ? "1px solid var(--color-border)" : "none" }}>
                                            Pages
                                        </div>
                                        {results.pages.map((page, i) => {
                                            const globalIdx = results.coins.length + i;
                                            const isSelected = globalIdx === selectedIndex;
                                            return (
                                                <div key={page.path}
                                                    onClick={() => handlePageClick(page.path)}
                                                    role="button" tabIndex={0}
                                                    onKeyDown={e => { if (e.key === "Enter") handlePageClick(page.path); }}
                                                    style={{
                                                        display: "flex", alignItems: "center", gap: 10,
                                                        padding: "8px 16px", cursor: "pointer", transition: "background 0.1s",
                                                        background: isSelected ? "var(--color-bg-hover)" : "transparent",
                                                    }}
                                                    onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = "var(--color-bg-hover)"; setSelectedIndex(globalIdx); }}
                                                    onMouseLeave={e => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = "transparent"; }}
                                                >
                                                    <span style={{ fontSize: 16, width: 24, textAlign: "center" }}>{page.icon}</span>
                                                    <div style={{ flex: 1 }}>
                                                        <div style={{ fontSize: 13, fontWeight: 600, color: "var(--color-text-primary)" }}>{page.label}</div>
                                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{page.description}</div>
                                                    </div>
                                                    <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>→</span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}

                                {/* No results */}
                                {results.coins.length === 0 && results.pages.length === 0 && (
                                    <div style={{ padding: 32, textAlign: "center", color: "var(--color-text-muted)" }}>
                                        <div style={{ fontSize: 24, marginBottom: 8 }}>🔍</div>
                                        <div style={{ fontSize: 13 }}>No results for &quot;{query}&quot;</div>
                                    </div>
                                )}
                            </div>

                            {/* Footer */}
                            <div style={{ padding: "8px 16px", borderTop: "1px solid var(--color-border)", display: "flex", gap: 16, fontSize: 10, color: "var(--color-text-muted)" }}>
                                <span>↑↓ Navigate</span>
                                <span>↵ Select</span>
                                <span>ESC Close</span>
                            </div>
                        </div>
                    </>
                )}
            </div>

            {/* Notifications */}
            <button className="btn btn-ghost btn-icon" style={{ position: "relative" }}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" />
                </svg>
                <span style={{ position: "absolute", top: 4, right: 4, width: 8, height: 8, borderRadius: "50%", background: "#ef4444", border: "2px solid var(--color-bg-secondary)" }} />
            </button>

            {/* Live Connection Status */}
            <div style={{
                display: "flex", alignItems: "center", gap: 6, padding: "6px 12px",
                borderRadius: "var(--radius-md)",
                background: isConnected ? "rgba(16, 185, 129, 0.1)" : "rgba(239, 68, 68, 0.1)",
                border: `1px solid ${isConnected ? "rgba(16, 185, 129, 0.2)" : "rgba(239, 68, 68, 0.2)"}`,
                fontSize: 12, fontWeight: 600, color: isConnected ? "#34d399" : "#f87171",
            }}>
                <div style={{
                    width: 6, height: 6, borderRadius: "50%",
                    background: isConnected ? "#10b981" : "#ef4444",
                    animation: isConnected ? "pulse 2s infinite" : "none",
                }} />
                {isConnected ? "Live" : "Connecting..."}
            </div>

            {/* Profile */}
            <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "4px 8px 4px 4px", borderRadius: "var(--radius-md)", cursor: "pointer", transition: "background 0.2s" }}
                onMouseEnter={(e) => { e.currentTarget.style.background = "var(--color-bg-hover)"; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = "transparent"; }}
            >
                <div style={{
                    width: 32, height: 32, borderRadius: "50%",
                    background: "linear-gradient(135deg, #6366f1, #06b6d4)",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: 13, fontWeight: 700, color: "white",
                }}>K</div>
                <div className="hide-mobile">
                    <div style={{ fontSize: 13, fontWeight: 600 }}>Karthik</div>
                    <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Pro Plan</div>
                </div>
            </div>
        </header>
    );
}
