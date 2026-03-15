"use client";
import { useRef, useEffect, useCallback } from "react";

const assets = [
    { coin: "BTC", name: "Bitcoin", amount: 1.24, avgPrice: 42500, currentPrice: 67842, allocation: 45.2, color: "#f7931a" },
    { coin: "ETH", name: "Ethereum", amount: 12.5, avgPrice: 2200, currentPrice: 3456, allocation: 23.1, color: "#627eea" },
    { coin: "SOL", name: "Solana", amount: 120, avgPrice: 95, currentPrice: 178.92, allocation: 11.5, color: "#9945ff" },
    { coin: "BNB", name: "BNB", amount: 8, avgPrice: 350, currentPrice: 612, allocation: 6.2, color: "#f3ba2f" },
    { coin: "AVAX", name: "Avalanche", amount: 200, avgPrice: 22, currentPrice: 38.76, allocation: 5.1, color: "#e84142" },
    { coin: "LINK", name: "Chainlink", amount: 350, avgPrice: 8.5, currentPrice: 14.89, allocation: 3.4, color: "#375bd2" },
    { coin: "DOT", name: "Polkadot", amount: 500, avgPrice: 5.2, currentPrice: 7.42, allocation: 2.5, color: "#e6007a" },
    { coin: "USDT", name: "Tether", amount: 4521, avgPrice: 1, currentPrice: 1, allocation: 3.0, color: "#26a17b" },
];

function DonutChart() {
    const canvasRef = useRef<HTMLCanvasElement>(null);

    const draw = useCallback(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.width = 200;
        canvas.height = 200;
        const cx = 100, cy = 100, r = 80, inner = 55;
        let start = -Math.PI / 2;

        assets.forEach((asset) => {
            const angle = (asset.allocation / 100) * Math.PI * 2;
            ctx.beginPath();
            ctx.arc(cx, cy, r, start, start + angle);
            ctx.arc(cx, cy, inner, start + angle, start, true);
            ctx.closePath();
            ctx.fillStyle = asset.color;
            ctx.fill();
            start += angle;
        });

        ctx.fillStyle = "var(--color-bg-card)";
        ctx.beginPath();
        ctx.arc(cx, cy, inner - 1, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "#f1f5f9";
        ctx.font = "bold 18px Inter";
        ctx.textAlign = "center";
        ctx.fillText("$125,482", cx, cy - 4);
        ctx.fillStyle = "#94a3b8";
        ctx.font = "12px Inter";
        ctx.fillText("Total Value", cx, cy + 16);
    }, []);

    useEffect(() => { draw(); }, [draw]);
    return <canvas ref={canvasRef} width={200} height={200} />;
}

function PortfolioChart() {
    const canvasRef = useRef<HTMLCanvasElement>(null);

    const draw = useCallback(() => {
        const canvas = canvasRef.current;
        if (!canvas || !canvas.parentElement) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = 200;
        const w = canvas.width, h = canvas.height;

        // Grid
        ctx.strokeStyle = "rgba(42, 45, 58, 0.4)";
        ctx.lineWidth = 0.5;
        for (let i = 0; i < 5; i++) {
            const y = (i / 4) * h;
            ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        }

        // Line
        // Deterministic sparkline
        function seededRng(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
        const rng = seededRng(271828);
        const points: number[] = [];
        let val = 40;
        for (let i = 0; i < 90; i++) {
            val += (rng() - 0.4) * 4;
            val = Math.max(10, Math.min(90, val));
            points.push(val);
        }

        const gradient = ctx.createLinearGradient(0, 0, 0, h);
        gradient.addColorStop(0, "rgba(99, 102, 241, 0.25)");
        gradient.addColorStop(1, "rgba(99, 102, 241, 0)");

        ctx.beginPath();
        points.forEach((p, i) => {
            const x = (i / (points.length - 1)) * w;
            const y = h - (p / 100) * h;
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.strokeStyle = "#6366f1";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
        ctx.fillStyle = gradient;
        ctx.fill();
    }, []);

    useEffect(() => {
        draw();
        window.addEventListener("resize", draw);
        return () => window.removeEventListener("resize", draw);
    }, [draw]);

    return <canvas ref={canvasRef} style={{ width: "100%", height: 200, display: "block" }} />;
}

export default function PortfolioContent() {
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
                <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                    <span className="gradient-text">Portfolio</span> Manager
                </h1>
                <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                    Track performance, manage allocations, and optimize your portfolio
                </p>
            </div>

            {/* Stats */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
                {[
                    { label: "Total Value", value: "$125,482", color: "var(--color-text-primary)", icon: "💰" },
                    { label: "Total P&L", value: "+$52,340", color: "#10b981", icon: "📈" },
                    { label: "24h Change", value: "+$2,340", color: "#10b981", icon: "⚡" },
                    { label: "Sharpe Ratio", value: "2.4", color: "#818cf8", icon: "📊" },
                    { label: "Max Drawdown", value: "-8.2%", color: "#ef4444", icon: "📉" },
                    { label: "Win Rate", value: "72%", color: "#10b981", icon: "🎯" },
                ].map((s, i) => (
                    <div key={i} className="stat-card" style={{ padding: 14 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                            <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{s.label}</span>
                            <span>{s.icon}</span>
                        </div>
                        <div style={{ fontSize: 20, fontWeight: 800, fontFamily: "var(--font-mono)", color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>

            {/* Chart + Donut */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 320px", gap: 16 }}>
                <div className="card" style={{ padding: 20 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                        <h3 style={{ fontSize: 16, fontWeight: 700 }}>Portfolio Value</h3>
                        <div className="tab-group">
                            {["1D", "1W", "1M", "3M", "1Y", "ALL"].map((t) => (
                                <button key={t} className={`tab ${t === "1M" ? "active" : ""}`} style={{ fontSize: 11 }}>{t}</button>
                            ))}
                        </div>
                    </div>
                    <PortfolioChart />
                </div>

                <div className="card" style={{ padding: 20, display: "flex", flexDirection: "column", alignItems: "center" }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16, alignSelf: "flex-start" }}>Allocation</h3>
                    <DonutChart />
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center", marginTop: 16 }}>
                        {assets.slice(0, 6).map((a) => (
                            <div key={a.coin} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11 }}>
                                <div style={{ width: 8, height: 8, borderRadius: 2, background: a.color }} />
                                <span style={{ color: "var(--color-text-muted)" }}>{a.coin} {a.allocation}%</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Asset Table */}
            <div className="card" style={{ padding: 20, overflow: "auto" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700 }}>Holdings</h3>
                    <div style={{ display: "flex", gap: 8 }}>
                        <button className="btn btn-primary btn-sm">AI Rebalance</button>
                        <button className="btn btn-secondary btn-sm">Export CSV</button>
                    </div>
                </div>
                <table className="table">
                    <thead>
                        <tr>
                            <th>Asset</th>
                            <th style={{ textAlign: "right" }}>Amount</th>
                            <th style={{ textAlign: "right" }}>Avg. Cost</th>
                            <th style={{ textAlign: "right" }}>Current Price</th>
                            <th style={{ textAlign: "right" }}>Value</th>
                            <th style={{ textAlign: "right" }}>P&L</th>
                            <th style={{ textAlign: "right" }}>Allocation</th>
                        </tr>
                    </thead>
                    <tbody>
                        {assets.map((a) => {
                            const value = a.amount * a.currentPrice;
                            const cost = a.amount * a.avgPrice;
                            const pnl = value - cost;
                            const pnlPct = ((value - cost) / cost) * 100;
                            return (
                                <tr key={a.coin}>
                                    <td>
                                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                            <div style={{ width: 32, height: 32, borderRadius: "50%", background: a.color, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 12, fontWeight: 700, color: "white" }}>
                                                {a.coin[0]}
                                            </div>
                                            <div>
                                                <div style={{ fontWeight: 600 }}>{a.coin}</div>
                                                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{a.name}</div>
                                            </div>
                                        </div>
                                    </td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>{a.amount.toLocaleString()}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>${a.avgPrice.toLocaleString()}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600 }}>${a.currentPrice.toLocaleString()}</td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600 }}>${value.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                                    <td style={{ textAlign: "right" }}>
                                        <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600, color: pnl >= 0 ? "#10b981" : "#ef4444" }}>
                                            {pnl >= 0 ? "+" : ""}${pnl.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                                        </span>
                                        <div style={{ fontSize: 11, fontFamily: "var(--font-mono)", color: pnlPct >= 0 ? "#10b981" : "#ef4444" }}>
                                            {pnlPct >= 0 ? "+" : ""}{pnlPct.toFixed(1)}%
                                        </div>
                                    </td>
                                    <td style={{ textAlign: "right" }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 8, justifyContent: "flex-end" }}>
                                            <div className="progress-bar" style={{ width: 60, height: 4 }}>
                                                <div className="progress-bar-fill" style={{ width: `${a.allocation}%`, background: a.color }} />
                                            </div>
                                            <span style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}>{a.allocation}%</span>
                                        </div>
                                    </td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
