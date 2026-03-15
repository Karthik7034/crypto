"use client";
import { useState } from "react";

const botTemplates = [
    { type: "DCA", name: "Smart DCA", desc: "AI-optimized dollar cost averaging. Buy more in dips, less in peaks.", icon: "📊", difficulty: "Beginner", color: "#10b981" },
    { type: "Grid", name: "Grid Trading", desc: "Profit from sideways markets. Place orders at grid intervals.", icon: "📐", difficulty: "Intermediate", color: "#06b6d4" },
    { type: "Momentum", name: "Momentum Rider", desc: "Ride strong trends with AI-detected breakouts.", icon: "🚀", difficulty: "Intermediate", color: "#f59e0b" },
    { type: "Arbitrage", name: "Cross-Exchange Arb", desc: "Exploit price differences across exchanges.", icon: "⚡", difficulty: "Advanced", color: "#8b5cf6" },
    { type: "Mean Reversion", name: "Mean Reversion", desc: "Trade bounces from statistical extremes.", icon: "🔄", difficulty: "Advanced", color: "#ec4899" },
    { type: "AI Strategy", name: "Full AI Agent", desc: "Fully autonomous RL-powered trading agent.", icon: "🧠", difficulty: "Expert", color: "#6366f1" },
];

const activeBots = [
    { id: 1, name: "BTC Grid Master", type: "Grid", pair: "BTC/USDT", exchange: "Binance", status: "running", pnl: 2847.32, pnlPct: 4.2, trades: 342, winRate: 68, runtime: "14d 6h", invested: 25000 },
    { id: 2, name: "ETH DCA Stack", type: "DCA", pair: "ETH/USDT", exchange: "Coinbase", status: "running", pnl: 1523.45, pnlPct: 5.1, trades: 89, winRate: 75, runtime: "28d 12h", invested: 15000 },
    { id: 3, name: "SOL Momentum V2", type: "Momentum", pair: "SOL/USDT", exchange: "OKX", status: "running", pnl: 892.12, pnlPct: 1.8, trades: 156, winRate: 62, runtime: "7d 3h", invested: 10000 },
    { id: 4, name: "Multi Arb Scanner", type: "Arbitrage", pair: "Multi", exchange: "Multi", status: "running", pnl: 456.78, pnlPct: 0.9, trades: 1234, winRate: 71, runtime: "21d 8h", invested: 50000 },
    { id: 5, name: "AI Trader Alpha", type: "AI Strategy", pair: "BTC/USDT", exchange: "Binance", status: "paused", pnl: -234.56, pnlPct: -1.2, trades: 45, winRate: 51, runtime: "5d 14h", invested: 20000 },
];

export default function BotsContent() {
    const [activeTab, setActiveTab] = useState("active");
    const [creating, setCreating] = useState(false);

    const totalPnl = activeBots.reduce((s, b) => s + b.pnl, 0);

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                        AI <span className="gradient-text">Trading Bots</span>
                    </h1>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                        Deploy, manage, and optimize automated trading strategies
                    </p>
                </div>
                <button className="btn btn-primary" onClick={() => setCreating(!creating)}>
                    + Create Bot
                </button>
            </div>

            {/* Stats */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 12 }}>
                {[
                    { label: "Total Bot P&L", value: `$${totalPnl.toLocaleString(undefined, { maximumFractionDigits: 0 })}`, color: totalPnl >= 0 ? "#10b981" : "#ef4444", icon: "💰" },
                    { label: "Active Bots", value: activeBots.filter((b) => b.status === "running").length.toString(), icon: "🤖", color: "#06b6d4" },
                    { label: "Total Trades", value: activeBots.reduce((s, b) => s + b.trades, 0).toLocaleString(), icon: "📊" },
                    { label: "Avg Win Rate", value: `${Math.round(activeBots.reduce((s, b) => s + b.winRate, 0) / activeBots.length)}%`, icon: "🎯", color: "#10b981" },
                    { label: "Total Invested", value: `$${activeBots.reduce((s, b) => s + b.invested, 0).toLocaleString()}`, icon: "💎" },
                ].map((s, i) => (
                    <div key={i} className="stat-card" style={{ padding: 16 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                            <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{s.label}</span>
                            <span style={{ fontSize: 16 }}>{s.icon}</span>
                        </div>
                        <div style={{ fontSize: 22, fontWeight: 800, fontFamily: "var(--font-mono)", color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>

            {/* Bot Templates (Create) */}
            {creating && (
                <div style={{ animation: "slide-up 0.3s ease" }}>
                    <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 16 }}>Choose a Strategy</h2>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                        {botTemplates.map((t) => (
                            <div key={t.type} className="card" style={{ padding: 24, cursor: "pointer", position: "relative", overflow: "hidden" }}>
                                <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 3, background: t.color }} />
                                <div style={{ fontSize: 36, marginBottom: 12 }}>{t.icon}</div>
                                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 4 }}>{t.name}</h3>
                                <p style={{ fontSize: 13, color: "var(--color-text-secondary)", marginBottom: 12, lineHeight: 1.5 }}>{t.desc}</p>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <span className="badge" style={{ background: `${t.color}20`, color: t.color, border: `1px solid ${t.color}30` }}>
                                        {t.difficulty}
                                    </span>
                                    <button className="btn btn-primary btn-sm">Configure →</button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Tabs */}
            <div className="tab-group" style={{ width: "fit-content" }}>
                {["active", "paused", "completed", "all"].map((t) => (
                    <button key={t} className={`tab ${activeTab === t ? "active" : ""}`} onClick={() => setActiveTab(t)} style={{ textTransform: "capitalize" }}>
                        {t}
                    </button>
                ))}
            </div>

            {/* Active Bots */}
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                {activeBots
                    .filter((b) => activeTab === "all" || b.status === activeTab || (activeTab === "active" && b.status === "running"))
                    .map((bot) => (
                        <div key={bot.id} className="card" style={{ padding: 20 }}>
                            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                                {/* Status indicator */}
                                <div
                                    style={{
                                        width: 48,
                                        height: 48,
                                        borderRadius: "var(--radius-md)",
                                        background: bot.status === "running" ? "rgba(16, 185, 129, 0.1)" : "rgba(245, 158, 11, 0.1)",
                                        display: "flex",
                                        alignItems: "center",
                                        justifyContent: "center",
                                        fontSize: 22,
                                        position: "relative",
                                    }}
                                >
                                    🤖
                                    {bot.status === "running" && (
                                        <div className="live-dot" style={{ position: "absolute", top: 2, right: 2, width: 8, height: 8 }} />
                                    )}
                                </div>

                                {/* Info */}
                                <div style={{ flex: 1 }}>
                                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                                        <span style={{ fontSize: 16, fontWeight: 700 }}>{bot.name}</span>
                                        <span className={`badge ${bot.status === "running" ? "badge-success" : "badge-warning"}`}>
                                            {bot.status}
                                        </span>
                                        <span className="tag" style={{ fontSize: 10 }}>{bot.type}</span>
                                    </div>
                                    <div style={{ fontSize: 12, color: "var(--color-text-muted)", marginTop: 2 }}>
                                        {bot.pair} • {bot.exchange} • Running for {bot.runtime}
                                    </div>
                                </div>

                                {/* Metrics */}
                                <div style={{ display: "flex", gap: 24 }}>
                                    <div style={{ textAlign: "center" }}>
                                        <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>P&L</div>
                                        <div style={{ fontSize: 16, fontWeight: 700, fontFamily: "var(--font-mono)", color: bot.pnl >= 0 ? "#10b981" : "#ef4444" }}>
                                            {bot.pnl >= 0 ? "+" : ""}${Math.abs(bot.pnl).toLocaleString(undefined, { maximumFractionDigits: 0 })}
                                        </div>
                                        <div style={{ fontSize: 11, color: bot.pnlPct >= 0 ? "#10b981" : "#ef4444", fontFamily: "var(--font-mono)" }}>
                                            {bot.pnlPct >= 0 ? "+" : ""}{bot.pnlPct}%
                                        </div>
                                    </div>
                                    <div style={{ textAlign: "center" }}>
                                        <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Trades</div>
                                        <div style={{ fontSize: 16, fontWeight: 700, fontFamily: "var(--font-mono)" }}>{bot.trades}</div>
                                    </div>
                                    <div style={{ textAlign: "center" }}>
                                        <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Win Rate</div>
                                        <div style={{ fontSize: 16, fontWeight: 700, fontFamily: "var(--font-mono)", color: bot.winRate >= 65 ? "#10b981" : "#f59e0b" }}>
                                            {bot.winRate}%
                                        </div>
                                    </div>
                                </div>

                                {/* Actions */}
                                <div style={{ display: "flex", gap: 6 }}>
                                    {bot.status === "running" ? (
                                        <button className="btn btn-secondary btn-sm">⏸ Pause</button>
                                    ) : (
                                        <button className="btn btn-success btn-sm">▶ Resume</button>
                                    )}
                                    <button className="btn btn-ghost btn-sm">⚙</button>
                                    <button className="btn btn-ghost btn-sm" style={{ color: "#ef4444" }}>✕</button>
                                </div>
                            </div>
                        </div>
                    ))}
            </div>
        </div>
    );
}
