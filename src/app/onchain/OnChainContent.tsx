"use client";
import { useState, useRef, useEffect, useCallback } from "react";

const networkMetrics = [
    { label: "Active Addresses", value: "1.24M", change: 8.2, icon: "👥" },
    { label: "Daily Transactions", value: "412K", change: 3.4, icon: "📦" },
    { label: "Hash Rate", value: "642 EH/s", change: 2.1, icon: "⛏️" },
    { label: "Avg Block Time", value: "9.8 min", change: -0.5, icon: "⏱️" },
    { label: "Mempool Size", value: "12.4 MB", change: -15.3, icon: "📊" },
    { label: "Gas Price (ETH)", value: "24 Gwei", change: -8.1, icon: "⛽" },
];

const defiProtocols = [
    { name: "Lido", chain: "Ethereum", tvl: "$32.4B", tvlChange: 2.1, category: "Staking", apy: "3.8%" },
    { name: "Aave", chain: "Multi", tvl: "$12.8B", tvlChange: 5.4, category: "Lending", apy: "4.2%" },
    { name: "Uniswap", chain: "Multi", tvl: "$6.2B", tvlChange: -1.2, category: "DEX", apy: "—" },
    { name: "MakerDAO", chain: "Ethereum", tvl: "$8.1B", tvlChange: 1.8, category: "CDP", apy: "5.0%" },
    { name: "Curve", chain: "Multi", tvl: "$4.5B", tvlChange: -0.8, category: "DEX", apy: "2.1%" },
    { name: "Raydium", chain: "Solana", tvl: "$1.8B", tvlChange: 12.3, category: "DEX", apy: "8.5%" },
    { name: "Jupiter", chain: "Solana", tvl: "$2.1B", tvlChange: 8.7, category: "Aggregator", apy: "—" },
    { name: "Compound", chain: "Ethereum", tvl: "$3.2B", tvlChange: 0.4, category: "Lending", apy: "3.5%" },
];

const tokenUnlocks = [
    { token: "ARB", date: "Mar 16, 2024", amount: "92.6M tokens", value: "$148M", pctSupply: 7.5, daysUntil: 13 },
    { token: "OP", date: "Mar 29, 2024", amount: "24.1M tokens", value: "$96M", pctSupply: 2.4, daysUntil: 26 },
    { token: "APT", date: "Apr 12, 2024", amount: "11.3M tokens", value: "$124M", pctSupply: 3.1, daysUntil: 40 },
    { token: "SUI", date: "Apr 3, 2024", amount: "64.2M tokens", value: "$108M", pctSupply: 5.2, daysUntil: 31 },
    { token: "DYDX", date: "Apr 1, 2024", amount: "33.3M tokens", value: "$99M", pctSupply: 6.8, daysUntil: 29 },
];

const chainComparison = [
    { chain: "Bitcoin", tps: 7, tvl: "$—", fees24h: "$32M", activeAddr: "1.2M", health: 95 },
    { chain: "Ethereum", tps: 15, tvl: "$62B", fees24h: "$8.4M", activeAddr: "580K", health: 88 },
    { chain: "Solana", tps: 4000, tvl: "$4.8B", fees24h: "$1.2M", activeAddr: "420K", health: 82 },
    { chain: "BNB Chain", tps: 160, tvl: "$5.2B", fees24h: "$540K", activeAddr: "1.1M", health: 85 },
    { chain: "Arbitrum", tps: 40, tvl: "$3.1B", fees24h: "$320K", activeAddr: "310K", health: 90 },
    { chain: "Polygon", tps: 65, tvl: "$1.2B", fees24h: "$180K", activeAddr: "380K", health: 78 },
];

function MetricChart({ color }: { color: string }) {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const draw = useCallback(() => {
        const canvas = canvasRef.current;
        if (!canvas || !canvas.parentElement) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = 80;
        const w = canvas.width, h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        function seededRng(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
        const rng = seededRng(color.length * 7919);
        const points: number[] = [];
        let val = 50;
        for (let i = 0; i < 60; i++) {
            val += (rng() - 0.4) * 5;
            val = Math.max(10, Math.min(90, val));
            points.push(val);
        }
        ctx.beginPath();
        points.forEach((p, i) => {
            const x = (i / (points.length - 1)) * w;
            const y = h - (p / 100) * h;
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
        const g = ctx.createLinearGradient(0, 0, 0, h);
        g.addColorStop(0, color.replace(")", ", 0.15)").replace("rgb", "rgba"));
        g.addColorStop(1, "transparent");
        ctx.fillStyle = g;
        ctx.fill();
    }, [color]);

    useEffect(() => {
        draw();
        window.addEventListener("resize", draw);
        return () => window.removeEventListener("resize", draw);
    }, [draw]);

    return <canvas ref={canvasRef} style={{ width: "100%", height: 80, display: "block" }} />;
}

export default function OnChainContent() {
    const [activeTab, setActiveTab] = useState("overview");

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
                <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                    ⛓️ <span className="gradient-text">On-Chain</span> Analytics
                </h1>
                <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                    Deep blockchain metrics, DeFi analytics, token unlocks, and network health monitoring
                </p>
            </div>

            {/* Network Metrics */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
                {networkMetrics.map((m, i) => (
                    <div key={i} className="stat-card" style={{ padding: 14 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                            <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{m.label}</span>
                            <span>{m.icon}</span>
                        </div>
                        <div style={{ fontSize: 20, fontWeight: 800, fontFamily: "var(--font-mono)" }}>{m.value}</div>
                        <div style={{ fontSize: 11, fontWeight: 600, color: m.change >= 0 ? "#10b981" : "#ef4444" }}>
                            {m.change >= 0 ? "↑" : "↓"} {Math.abs(m.change)}%
                        </div>
                    </div>
                ))}
            </div>

            {/* Tabs */}
            <div className="tab-group" style={{ width: "fit-content" }}>
                {["overview", "defi", "unlocks", "chains"].map((t) => (
                    <button key={t} className={`tab ${activeTab === t ? "active" : ""}`} onClick={() => setActiveTab(t)} style={{ textTransform: "capitalize" }}>{t}</button>
                ))}
            </div>

            {activeTab === "overview" && (
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16 }}>
                    {[
                        { title: "Active Addresses (30d)", color: "rgb(16, 185, 129)" },
                        { title: "Transaction Volume", color: "rgb(99, 102, 241)" },
                        { title: "Network Fees", color: "rgb(245, 158, 11)" },
                    ].map((chart, i) => (
                        <div key={i} className="card" style={{ padding: 20 }}>
                            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>{chart.title}</h3>
                            <MetricChart color={chart.color} />
                        </div>
                    ))}

                    {/* MVRV, NUPL, Puell Multiple */}
                    <div className="card" style={{ padding: 20 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16 }}>Bitcoin MVRV Z-Score</h3>
                        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                            <div style={{ fontSize: 32, fontWeight: 800, fontFamily: "var(--font-mono)", color: "#f59e0b" }}>1.84</div>
                            <div>
                                <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>Zone: <span style={{ color: "#f59e0b", fontWeight: 600 }}>Moderate</span></div>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Historical avg: 1.5</div>
                            </div>
                        </div>
                        <div className="progress-bar" style={{ height: 8, borderRadius: 4 }}>
                            <div style={{ width: "37%", height: "100%", borderRadius: 4, background: "linear-gradient(90deg, #10b981, #f59e0b)" }} />
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--color-text-muted)", marginTop: 4 }}>
                            <span>🟢 Undervalued</span><span>🟡 Fair Value</span><span>🔴 Overheated</span>
                        </div>
                    </div>

                    <div className="card" style={{ padding: 20 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16 }}>NUPL (Net Unrealized P/L)</h3>
                        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                            <div style={{ fontSize: 32, fontWeight: 800, fontFamily: "var(--font-mono)", color: "#10b981" }}>0.52</div>
                            <div>
                                <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>Phase: <span style={{ color: "#10b981", fontWeight: 600 }}>Belief</span></div>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Optimism increasing</div>
                            </div>
                        </div>
                        <div style={{ display: "flex", gap: 4, marginTop: 8 }}>
                            {[
                                { label: "Capitulation", color: "#ef4444", active: false },
                                { label: "Hope", color: "#f59e0b", active: false },
                                { label: "Belief", color: "#10b981", active: true },
                                { label: "Euphoria", color: "#6366f1", active: false },
                            ].map((p) => (
                                <div key={p.label} style={{ flex: 1, padding: "6px 4px", borderRadius: 4, background: p.active ? `${p.color}20` : "var(--color-bg-secondary)", border: p.active ? `1px solid ${p.color}` : "1px solid transparent", textAlign: "center" }}>
                                    <div style={{ fontSize: 9, fontWeight: 600, color: p.active ? p.color : "var(--color-text-muted)" }}>{p.label}</div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="card" style={{ padding: 20 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16 }}>Puell Multiple</h3>
                        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                            <div style={{ fontSize: 32, fontWeight: 800, fontFamily: "var(--font-mono)", color: "#06b6d4" }}>1.12</div>
                            <div>
                                <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>Miner: <span style={{ color: "#06b6d4", fontWeight: 600 }}>Healthy</span></div>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Revenue sustainable</div>
                            </div>
                        </div>
                        <MetricChart color="rgb(6, 182, 212)" />
                    </div>
                </div>
            )}

            {activeTab === "defi" && (
                <div className="card" style={{ padding: 20, overflow: "auto" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                        <h3 style={{ fontSize: 16, fontWeight: 700 }}>DeFi Protocols — Total TVL: $89.2B</h3>
                        <div className="tab-group">
                            {["All", "DEX", "Lending", "Staking"].map((c) => (
                                <button key={c} className={`tab ${c === "All" ? "active" : ""}`} style={{ fontSize: 11 }}>{c}</button>
                            ))}
                        </div>
                    </div>
                    <table className="table">
                        <thead><tr><th>Protocol</th><th>Chain</th><th>Category</th><th style={{ textAlign: "right" }}>TVL</th><th style={{ textAlign: "right" }}>24h Change</th><th style={{ textAlign: "right" }}>APY</th></tr></thead>
                        <tbody>
                            {defiProtocols.map((p, i) => (
                                <tr key={i}>
                                    <td style={{ fontWeight: 600, fontSize: 14 }}>{p.name}</td>
                                    <td><span className="tag" style={{ fontSize: 10 }}>{p.chain}</span></td>
                                    <td><span className="badge badge-primary" style={{ fontSize: 9 }}>{p.category}</span></td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600 }}>{p.tvl}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", color: p.tvlChange >= 0 ? "#10b981" : "#ef4444" }}>
                                        {p.tvlChange >= 0 ? "+" : ""}{p.tvlChange}%
                                    </td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", color: p.apy !== "—" ? "#10b981" : "var(--color-text-muted)" }}>{p.apy}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {activeTab === "unlocks" && (
                <div className="card" style={{ padding: 20 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>⏰ Upcoming Token Unlocks</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                        {tokenUnlocks.map((u, i) => (
                            <div key={i} style={{ padding: 16, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", display: "flex", alignItems: "center", gap: 16, borderLeft: `3px solid ${u.daysUntil <= 14 ? "#ef4444" : u.daysUntil <= 30 ? "#f59e0b" : "#10b981"}` }}>
                                <div style={{ width: 56, height: 56, borderRadius: "var(--radius-md)", background: "var(--color-bg-tertiary)", display: "flex", alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
                                    <div style={{ fontSize: 18, fontWeight: 800 }}>{u.daysUntil}</div>
                                    <div style={{ fontSize: 9, color: "var(--color-text-muted)" }}>DAYS</div>
                                </div>
                                <div style={{ flex: 1 }}>
                                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                                        <span style={{ fontSize: 16, fontWeight: 700 }}>{u.token}</span>
                                        <span className="tag" style={{ fontSize: 10 }}>{u.date}</span>
                                    </div>
                                    <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>{u.amount}</div>
                                </div>
                                <div style={{ textAlign: "right" }}>
                                    <div style={{ fontSize: 16, fontWeight: 700, fontFamily: "var(--font-mono)" }}>{u.value}</div>
                                    <div style={{ fontSize: 12, color: "#ef4444" }}>{u.pctSupply}% of supply</div>
                                </div>
                                <button className="btn btn-ghost btn-sm">Set Alert</button>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {activeTab === "chains" && (
                <div className="card" style={{ padding: 20, overflow: "auto" }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>Chain Comparison</h3>
                    <table className="table">
                        <thead><tr><th>Chain</th><th style={{ textAlign: "right" }}>TPS</th><th style={{ textAlign: "right" }}>TVL</th><th style={{ textAlign: "right" }}>24h Fees</th><th style={{ textAlign: "right" }}>Active Addresses</th><th style={{ textAlign: "right" }}>Health</th></tr></thead>
                        <tbody>
                            {chainComparison.map((c, i) => (
                                <tr key={i}>
                                    <td style={{ fontWeight: 600 }}>{c.chain}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>{c.tps.toLocaleString()}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600 }}>{c.tvl}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>{c.fees24h}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>{c.activeAddr}</td>
                                    <td style={{ textAlign: "right" }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 6, justifyContent: "flex-end" }}>
                                            <div className="progress-bar" style={{ width: 50, height: 4 }}>
                                                <div className="progress-bar-fill" style={{ width: `${c.health}%`, background: c.health >= 90 ? "#10b981" : c.health >= 80 ? "#f59e0b" : "#ef4444" }} />
                                            </div>
                                            <span style={{ fontSize: 12, fontWeight: 600, fontFamily: "var(--font-mono)", color: c.health >= 90 ? "#10b981" : c.health >= 80 ? "#f59e0b" : "#ef4444" }}>{c.health}%</span>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
