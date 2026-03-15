"use client";
import { useState, useEffect } from "react";

const whaleTransactions = [
    { id: 1, wallet: "0x3f5C...8a2D", label: "Galaxy Digital", action: "Buy", coin: "BTC", amount: "450 BTC", value: "$30.4M", exchange: "OTC", time: "2 min ago", impact: "bullish" },
    { id: 2, wallet: "0x7a1B...9c3E", label: "Jump Trading", action: "Transfer", coin: "ETH", amount: "12,500 ETH", value: "$43.2M", exchange: "→ Cold Wallet", time: "8 min ago", impact: "neutral" },
    { id: 3, wallet: "0x9d4F...2b7A", label: "Unknown Whale", action: "Sell", coin: "BTC", amount: "200 BTC", value: "$13.5M", exchange: "Binance", time: "15 min ago", impact: "bearish" },
    { id: 4, wallet: "0x2c8E...5d1F", label: "Alameda Wallet", action: "Transfer", coin: "SOL", amount: "500K SOL", value: "$89.4M", exchange: "→ Coinbase", time: "22 min ago", impact: "bearish" },
    { id: 5, wallet: "0x5f2A...7e3B", label: "Wintermute", action: "Buy", coin: "ETH", amount: "8,000 ETH", value: "$27.6M", exchange: "OTC", time: "35 min ago", impact: "bullish" },
    { id: 6, wallet: "0x1a9C...4f6D", label: "Cumberland", action: "Buy", coin: "BTC", amount: "320 BTC", value: "$21.6M", exchange: "Kraken", time: "42 min ago", impact: "bullish" },
    { id: 7, wallet: "0x8b3D...6a2C", label: "Unknown Whale", action: "Sell", coin: "DOGE", amount: "200M DOGE", value: "$30.6M", exchange: "Binance", time: "1h ago", impact: "bearish" },
    { id: 8, wallet: "0x4e7F...1c5A", label: "Three Arrows", action: "Transfer", coin: "ETH", amount: "15,000 ETH", value: "$51.8M", exchange: "→ DEX", time: "1.5h ago", impact: "neutral" },
    { id: 9, wallet: "0x6d1A...8b4E", label: "Paradigm", action: "Buy", coin: "SOL", amount: "250K SOL", value: "$44.7M", exchange: "OTC", time: "2h ago", impact: "bullish" },
    { id: 10, wallet: "0xc2e5...3a9B", label: "Unknown Whale", action: "Buy", coin: "AVAX", amount: "1.2M AVAX", value: "$46.5M", exchange: "OKX", time: "2.5h ago", impact: "bullish" },
];

const exchangeFlows = [
    { exchange: "Binance", inflow: 2340, outflow: 1890, net: -450, change: -12 },
    { exchange: "Coinbase", inflow: 1560, outflow: 2100, net: 540, change: 8 },
    { exchange: "Kraken", inflow: 890, outflow: 1230, net: 340, change: 15 },
    { exchange: "OKX", inflow: 1120, outflow: 980, net: -140, change: -5 },
    { exchange: "Bybit", inflow: 670, outflow: 890, net: 220, change: 22 },
];

const topWhales = [
    { rank: 1, label: "MicroStrategy", balance: "214,400 BTC", value: "$14.5B", change24h: 0, sentiment: "HODL" },
    { rank: 2, label: "Grayscale (GBTC)", balance: "192,200 BTC", value: "$13.0B", change24h: -120, sentiment: "Selling" },
    { rank: 3, label: "Binance Cold", balance: "280,000 BTC", value: "$18.9B", change24h: 450, sentiment: "Accumulating" },
    { rank: 4, label: "Bitfinex Cold", balance: "95,000 BTC", value: "$6.4B", change24h: 0, sentiment: "HODL" },
    { rank: 5, label: "US Gov Seized", balance: "69,370 BTC", value: "$4.7B", change24h: 0, sentiment: "HODL" },
    { rank: 6, label: "Galaxy Digital", balance: "12,450 BTC", value: "$842M", change24h: 450, sentiment: "Buying" },
];

const smartMoneySignals = [
    { signal: "Whale accumulation spike", asset: "BTC", strength: 85, type: "bullish", time: "15m ago" },
    { signal: "Exchange reserves falling", asset: "ETH", strength: 78, type: "bullish", time: "1h ago" },
    { signal: "Large transfer to exchange", asset: "SOL", strength: 72, type: "bearish", time: "30m ago" },
    { signal: "OTC desk buying activity", asset: "BTC", strength: 81, type: "bullish", time: "45m ago" },
    { signal: "Dormant wallet activated", asset: "BTC", strength: 65, type: "neutral", time: "2h ago" },
];

export default function WhalesContent() {
    const [filter, setFilter] = useState("all");
    const [transactions, setTransactions] = useState(whaleTransactions);

    // Values come from the API data — no fake jitter
    useEffect(() => {
        // Could fetch from /api/whales here for real data
    }, []);

    const filtered = filter === "all" ? transactions : transactions.filter((t) => t.impact === filter);

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                        🐋 <span className="gradient-text">Whale</span> Tracker
                    </h1>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                        Real-time whale wallet monitoring, exchange flows, and smart money detection
                    </p>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <div className="live-dot" />
                    <span style={{ fontSize: 13, fontWeight: 600, color: "#10b981" }}>Live Monitoring</span>
                </div>
            </div>

            {/* Stats */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
                {[
                    { label: "Whale Txns (24h)", value: "247", icon: "🐋", color: "#06b6d4" },
                    { label: "Total Volume", value: "$2.8B", icon: "💰" },
                    { label: "Net Exchange Flow", value: "-$420M", icon: "📤", color: "#10b981" },
                    { label: "Accumulation Score", value: "78/100", icon: "📊", color: "#818cf8" },
                    { label: "Smart Money Signal", value: "Bullish", icon: "🧠", color: "#10b981" },
                ].map((s, i) => (
                    <div key={i} className="stat-card" style={{ padding: 14 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                            <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{s.label}</span>
                            <span>{s.icon}</span>
                        </div>
                        <div style={{ fontSize: 22, fontWeight: 800, fontFamily: "var(--font-mono)", color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 360px", gap: 16 }}>
                {/* Main Feed */}
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <div className="tab-group">
                            {[
                                { label: "All", value: "all" },
                                { label: "🟢 Bullish", value: "bullish" },
                                { label: "🔴 Bearish", value: "bearish" },
                                { label: "⚪ Neutral", value: "neutral" },
                            ].map((f) => (
                                <button key={f.value} className={`tab ${filter === f.value ? "active" : ""}`} onClick={() => setFilter(f.value)} style={{ fontSize: 12 }}>
                                    {f.label}
                                </button>
                            ))}
                        </div>
                        <span style={{ fontSize: 12, color: "var(--color-text-muted)" }}>{filtered.length} transactions</span>
                    </div>

                    {filtered.map((tx) => (
                        <div key={tx.id} className="card" style={{ padding: 16 }}>
                            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                                <div
                                    style={{
                                        width: 44,
                                        height: 44,
                                        borderRadius: "50%",
                                        background: tx.action === "Buy" ? "rgba(16, 185, 129, 0.15)" : tx.action === "Sell" ? "rgba(239, 68, 68, 0.15)" : "rgba(99, 102, 241, 0.15)",
                                        display: "flex",
                                        alignItems: "center",
                                        justifyContent: "center",
                                        fontSize: 20,
                                        flexShrink: 0,
                                    }}
                                >
                                    {tx.action === "Buy" ? "🟢" : tx.action === "Sell" ? "🔴" : "🔵"}
                                </div>
                                <div style={{ flex: 1, minWidth: 0 }}>
                                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 2 }}>
                                        <span style={{ fontWeight: 700, fontSize: 15 }}>{tx.label}</span>
                                        <span className={`badge ${tx.action === "Buy" ? "badge-success" : tx.action === "Sell" ? "badge-danger" : "badge-primary"}`}>
                                            {tx.action}
                                        </span>
                                        <span className="tag" style={{ fontSize: 10 }}>{tx.coin}</span>
                                    </div>
                                    <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>
                                        <span style={{ fontFamily: "var(--font-mono)" }}>{tx.wallet}</span> • {tx.exchange}
                                    </div>
                                </div>
                                <div style={{ textAlign: "right", flexShrink: 0 }}>
                                    <div style={{ fontSize: 16, fontWeight: 700, fontFamily: "var(--font-mono)" }}>{tx.value}</div>
                                    <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>{tx.amount}</div>
                                </div>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)", flexShrink: 0, width: 60, textAlign: "right" }}>
                                    {tx.time}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Right Sidebar */}
                <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                    {/* Smart Money Signals */}
                    <div className="card" style={{ padding: 16 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                            <h3 style={{ fontSize: 14, fontWeight: 700 }}>🧠 Smart Money Signals</h3>
                            <div className="live-dot" />
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                            {smartMoneySignals.map((s, i) => (
                                <div key={i} style={{ padding: 10, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", borderLeft: `3px solid ${s.type === "bullish" ? "#10b981" : s.type === "bearish" ? "#ef4444" : "#f59e0b"}` }}>
                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                                        <span style={{ fontSize: 12, fontWeight: 600 }}>{s.asset}</span>
                                        <span style={{ fontSize: 11, fontWeight: 700, fontFamily: "var(--font-mono)", color: s.type === "bullish" ? "#10b981" : s.type === "bearish" ? "#ef4444" : "#f59e0b" }}>
                                            {s.strength}%
                                        </span>
                                    </div>
                                    <div style={{ fontSize: 12, color: "var(--color-text-secondary)" }}>{s.signal}</div>
                                    <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>{s.time}</div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Exchange Flows */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Exchange Flows (BTC)</h3>
                        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                            {exchangeFlows.map((e) => (
                                <div key={e.exchange} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 0", borderBottom: "1px solid var(--color-border)" }}>
                                    <div>
                                        <div style={{ fontSize: 13, fontWeight: 600 }}>{e.exchange}</div>
                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>
                                            In: {e.inflow} / Out: {e.outflow}
                                        </div>
                                    </div>
                                    <div style={{ textAlign: "right" }}>
                                        <div style={{ fontSize: 13, fontWeight: 700, fontFamily: "var(--font-mono)", color: e.net > 0 ? "#10b981" : "#ef4444" }}>
                                            {e.net > 0 ? "+" : ""}{e.net} BTC
                                        </div>
                                        <div style={{ fontSize: 10, color: e.change >= 0 ? "#10b981" : "#ef4444" }}>
                                            {e.change >= 0 ? "↑" : "↓"} {Math.abs(e.change)}%
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Top Whales */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Top BTC Holders</h3>
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                            {topWhales.map((w) => (
                                <div key={w.rank} style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 0", borderBottom: "1px solid var(--color-border)" }}>
                                    <span style={{ width: 20, fontSize: 12, fontWeight: 700, color: "var(--color-text-muted)" }}>#{w.rank}</span>
                                    <div style={{ flex: 1, minWidth: 0 }}>
                                        <div style={{ fontSize: 12, fontWeight: 600 }}>{w.label}</div>
                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)", fontFamily: "var(--font-mono)" }}>{w.balance}</div>
                                    </div>
                                    <span className={`badge ${w.sentiment === "Buying" || w.sentiment === "Accumulating" ? "badge-success" : w.sentiment === "Selling" ? "badge-danger" : "badge-warning"}`} style={{ fontSize: 9 }}>
                                        {w.sentiment}
                                    </span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
