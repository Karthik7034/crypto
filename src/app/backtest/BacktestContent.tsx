"use client";
import { useState, useRef, useEffect, useCallback } from "react";

const strategies = [
    { id: "grid", name: "Grid Trading", desc: "Profit from range-bound markets", icon: "📐" },
    { id: "dca", name: "Smart DCA", desc: "AI-optimized dollar cost averaging", icon: "📊" },
    { id: "momentum", name: "Momentum", desc: "Ride strong directional trends", icon: "🚀" },
    { id: "mean_rev", name: "Mean Reversion", desc: "Trade bounces from extremes", icon: "🔄" },
    { id: "breakout", name: "Breakout", desc: "Capture explosive moves", icon: "💥" },
    { id: "ai_ensemble", name: "AI Ensemble", desc: "Multi-model ML predictions", icon: "🧠" },
];

const backtestResults = {
    totalReturn: 47.3,
    annualReturn: 94.6,
    sharpe: 2.41,
    sortino: 3.12,
    maxDrawdown: -12.4,
    winRate: 68,
    profitFactor: 2.34,
    totalTrades: 342,
    avgWin: 3.2,
    avgLoss: -1.4,
    bestTrade: 18.4,
    worstTrade: -6.2,
    avgHoldTime: "4.2h",
    calmarRatio: 7.63,
    expectancy: 1.42,
    recoveryFactor: 3.82,
};

const monthlyReturns = [
    { month: "Jan", ret: 8.2 }, { month: "Feb", ret: -2.1 }, { month: "Mar", ret: 12.4 },
    { month: "Apr", ret: 5.6 }, { month: "May", ret: -4.3 }, { month: "Jun", ret: 9.1 },
    { month: "Jul", ret: 3.8 }, { month: "Aug", ret: -1.5 }, { month: "Sep", ret: 7.2 },
    { month: "Oct", ret: 11.3 }, { month: "Nov", ret: -3.7 }, { month: "Dec", ret: 6.4 },
];

const tradeHistory = [
    { id: 1, pair: "BTC/USDT", side: "LONG", entry: 42300, exit: 44850, pnl: 6.03, duration: "2h 14m", date: "2024-01-15" },
    { id: 2, pair: "ETH/USDT", side: "LONG", entry: 2240, exit: 2380, pnl: 6.25, duration: "5h 30m", date: "2024-01-16" },
    { id: 3, pair: "SOL/USDT", side: "SHORT", entry: 98.5, exit: 95.2, pnl: 3.35, duration: "1h 45m", date: "2024-01-18" },
    { id: 4, pair: "BTC/USDT", side: "LONG", entry: 43100, exit: 42500, pnl: -1.39, duration: "45m", date: "2024-01-20" },
    { id: 5, pair: "ETH/USDT", side: "SHORT", entry: 2310, exit: 2280, pnl: 1.30, duration: "3h 10m", date: "2024-01-22" },
    { id: 6, pair: "BTC/USDT", side: "LONG", entry: 41800, exit: 43200, pnl: 3.35, duration: "6h 20m", date: "2024-01-24" },
    { id: 7, pair: "SOL/USDT", side: "LONG", entry: 92.4, exit: 89.3, pnl: -3.35, duration: "2h 55m", date: "2024-01-26" },
    { id: 8, pair: "BTC/USDT", side: "LONG", entry: 43500, exit: 45100, pnl: 3.68, duration: "4h 10m", date: "2024-01-28" },
];

function EquityCurveChart() {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const draw = useCallback(() => {
        const canvas = canvasRef.current;
        if (!canvas || !canvas.parentElement) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = 260;
        const w = canvas.width, h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        ctx.strokeStyle = "rgba(42, 45, 58, 0.4)";
        ctx.lineWidth = 0.5;
        for (let i = 0; i < 6; i++) {
            const y = (i / 5) * h;
            ctx.beginPath(); ctx.moveTo(40, y); ctx.lineTo(w, y); ctx.stroke();
            ctx.fillStyle = "#64748b";
            ctx.font = "10px JetBrains Mono";
            ctx.fillText(`$${(10000 + (5 - i) * 2000).toLocaleString()}`, 0, y + 4);
        }

        function seededRng(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
        const rng = seededRng(161803);
        const points: number[] = [];
        let val = 30;
        for (let i = 0; i < 180; i++) {
            val += (rng() - 0.38) * 2.5;
            val = Math.max(5, Math.min(95, val));
            points.push(val);
        }

        const gradient = ctx.createLinearGradient(0, 0, 0, h);
        gradient.addColorStop(0, "rgba(16, 185, 129, 0.2)");
        gradient.addColorStop(1, "rgba(16, 185, 129, 0)");

        ctx.beginPath();
        points.forEach((p, i) => {
            const x = 40 + (i / (points.length - 1)) * (w - 50);
            const y = h - (p / 100) * h;
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.strokeStyle = "#10b981";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.lineTo(w - 10, h); ctx.lineTo(40, h); ctx.closePath();
        ctx.fillStyle = gradient;
        ctx.fill();

        // Drawdown shading
        let peak = points[0];
        ctx.beginPath();
        let started = false;
        points.forEach((p, i) => {
            if (p > peak) peak = p;
            if (p < peak * 0.95) {
                const x = 40 + (i / (points.length - 1)) * (w - 50);
                const y = h - (p / 100) * h;
                if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
            }
        });
        if (started) {
            ctx.strokeStyle = "rgba(239, 68, 68, 0.3)";
            ctx.lineWidth = 1;
            ctx.stroke();
        }
    }, []);

    useEffect(() => {
        draw();
        window.addEventListener("resize", draw);
        return () => window.removeEventListener("resize", draw);
    }, [draw]);

    return <canvas ref={canvasRef} style={{ width: "100%", height: 260, display: "block" }} />;
}

function DrawdownChart() {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const draw = useCallback(() => {
        const canvas = canvasRef.current;
        if (!canvas || !canvas.parentElement) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = 100;
        const w = canvas.width, h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        function seededRng2(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
        const rng2 = seededRng2(577215);
        const points: number[] = [];
        let dd = 0;
        for (let i = 0; i < 180; i++) {
            dd += (rng2() - 0.6) * 2;
            dd = Math.min(0, Math.max(-15, dd));
            if (rng2() > 0.95) dd = dd * 0.5;
            points.push(dd);
        }

        ctx.beginPath();
        points.forEach((p, i) => {
            const x = (i / (points.length - 1)) * w;
            const y = (-p / 15) * h;
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.lineTo(w, 0); ctx.lineTo(0, 0); ctx.closePath();
        ctx.fillStyle = "rgba(239, 68, 68, 0.15)";
        ctx.fill();
        ctx.beginPath();
        points.forEach((p, i) => {
            const x = (i / (points.length - 1)) * w;
            const y = (-p / 15) * h;
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.strokeStyle = "#ef4444";
        ctx.lineWidth = 1.5;
        ctx.stroke();
    }, []);

    useEffect(() => {
        draw();
        window.addEventListener("resize", draw);
        return () => window.removeEventListener("resize", draw);
    }, [draw]);

    return <canvas ref={canvasRef} style={{ width: "100%", height: 100, display: "block" }} />;
}

export default function BacktestContent() {
    const [selectedStrategy, setSelectedStrategy] = useState("grid");
    const [running, setRunning] = useState(false);
    const [hasResults, setHasResults] = useState(true);
    const [activeTab, setActiveTab] = useState("results");

    const runBacktest = () => {
        setRunning(true);
        setHasResults(false);
        setTimeout(() => { setRunning(false); setHasResults(true); }, 2000);
    };

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                        <span className="gradient-text">Backtesting</span> Lab
                    </h1>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                        Test strategies against historical data with production-grade simulation
                    </p>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                    <button className="btn btn-secondary">📥 Import Strategy</button>
                    <button className="btn btn-secondary">📤 Export Results</button>
                </div>
            </div>

            {/* Config + Results Grid */}
            <div style={{ display: "grid", gridTemplateColumns: "340px 1fr", gap: 16 }}>
                {/* Configuration Panel */}
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {/* Strategy Selection */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Strategy</h3>
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                            {strategies.map((s) => (
                                <button
                                    key={s.id}
                                    onClick={() => setSelectedStrategy(s.id)}
                                    className={selectedStrategy === s.id ? "gradient-border" : ""}
                                    style={{
                                        padding: 10,
                                        borderRadius: "var(--radius-md)",
                                        background: selectedStrategy === s.id ? "var(--color-bg-elevated)" : "var(--color-bg-secondary)",
                                        border: selectedStrategy === s.id ? "none" : "1px solid var(--color-border)",
                                        cursor: "pointer",
                                        textAlign: "left",
                                        transition: "all 0.2s",
                                    }}
                                >
                                    <div style={{ fontSize: 18 }}>{s.icon}</div>
                                    <div style={{ fontSize: 12, fontWeight: 600, marginTop: 4 }}>{s.name}</div>
                                    <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{s.desc}</div>
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Parameters */}
                    <div className="card" style={{ padding: 16 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Parameters</h3>
                        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                            <div>
                                <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Trading Pair</label>
                                <select className="input" style={{ fontSize: 13 }}>
                                    <option>BTC/USDT</option><option>ETH/USDT</option><option>SOL/USDT</option>
                                    <option>BNB/USDT</option><option>XRP/USDT</option>
                                </select>
                            </div>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                                <div>
                                    <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Start Date</label>
                                    <input className="input" type="date" defaultValue="2024-01-01" style={{ fontSize: 12 }} />
                                </div>
                                <div>
                                    <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>End Date</label>
                                    <input className="input" type="date" defaultValue="2024-06-30" style={{ fontSize: 12 }} />
                                </div>
                            </div>
                            <div>
                                <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Initial Capital</label>
                                <input className="input" type="number" defaultValue={10000} style={{ fontFamily: "var(--font-mono)" }} />
                            </div>
                            <div>
                                <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Timeframe</label>
                                <div className="tab-group">
                                    {["1m", "5m", "15m", "1H", "4H", "1D"].map((tf) => (
                                        <button key={tf} className={`tab ${tf === "4H" ? "active" : ""}`} style={{ fontSize: 11, padding: "4px 8px" }}>{tf}</button>
                                    ))}
                                </div>
                            </div>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                                <div>
                                    <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Leverage</label>
                                    <select className="input" style={{ fontSize: 13 }}>
                                        <option>1x</option><option>2x</option><option>3x</option><option>5x</option><option>10x</option>
                                    </select>
                                </div>
                                <div>
                                    <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Fee (%)</label>
                                    <input className="input" type="number" defaultValue={0.1} step={0.01} style={{ fontFamily: "var(--font-mono)", fontSize: 13 }} />
                                </div>
                            </div>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                                <div>
                                    <label style={{ fontSize: 12, color: "#ef4444", marginBottom: 4, display: "block" }}>Stop Loss (%)</label>
                                    <input className="input" type="number" defaultValue={2} style={{ fontFamily: "var(--font-mono)", fontSize: 13 }} />
                                </div>
                                <div>
                                    <label style={{ fontSize: 12, color: "#10b981", marginBottom: 4, display: "block" }}>Take Profit (%)</label>
                                    <input className="input" type="number" defaultValue={5} style={{ fontFamily: "var(--font-mono)", fontSize: 13 }} />
                                </div>
                            </div>

                            {/* Slippage + Optimization */}
                            <div>
                                <label style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 4, display: "block" }}>Slippage (bps)</label>
                                <input className="input" type="number" defaultValue={5} style={{ fontFamily: "var(--font-mono)", fontSize: 13 }} />
                            </div>

                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 13 }}>
                                <span>Monte Carlo (1000 runs)</span>
                                <div style={{ width: 40, height: 22, borderRadius: 11, background: "#10b981", cursor: "pointer", padding: 2 }}>
                                    <div style={{ width: 18, height: 18, borderRadius: "50%", background: "white", marginLeft: 18 }} />
                                </div>
                            </div>

                            <button className="btn btn-primary btn-lg" style={{ width: "100%" }} onClick={runBacktest} disabled={running}>
                                {running ? (
                                    <><span style={{ display: "inline-block", animation: "spin-slow 1s linear infinite" }}>⏳</span> Running Backtest...</>
                                ) : (
                                    <>🚀 Run Backtest</>
                                )}
                            </button>
                        </div>
                    </div>
                </div>

                {/* Results Panel */}
                {hasResults && (
                    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                        {/* Stats Grid */}
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10 }}>
                            {[
                                { label: "Total Return", value: `+${backtestResults.totalReturn}%`, color: "#10b981", icon: "📈" },
                                { label: "Annual Return", value: `+${backtestResults.annualReturn}%`, color: "#10b981", icon: "📊" },
                                { label: "Sharpe Ratio", value: backtestResults.sharpe.toString(), color: "#818cf8", icon: "⚡" },
                                { label: "Max Drawdown", value: `${backtestResults.maxDrawdown}%`, color: "#ef4444", icon: "📉" },
                                { label: "Win Rate", value: `${backtestResults.winRate}%`, color: "#10b981", icon: "🎯" },
                                { label: "Profit Factor", value: backtestResults.profitFactor.toString(), color: "#06b6d4", icon: "💰" },
                                { label: "Total Trades", value: backtestResults.totalTrades.toString(), icon: "🔢" },
                                { label: "Avg Hold Time", value: backtestResults.avgHoldTime, icon: "⏱️" },
                            ].map((s, i) => (
                                <div key={i} className="stat-card" style={{ padding: 14 }}>
                                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                                        <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{s.label}</span>
                                        <span style={{ fontSize: 14 }}>{s.icon}</span>
                                    </div>
                                    <div style={{ fontSize: 20, fontWeight: 800, fontFamily: "var(--font-mono)", color: s.color || "var(--color-text-primary)" }}>{s.value}</div>
                                </div>
                            ))}
                        </div>

                        {/* Tabs */}
                        <div className="tab-group" style={{ width: "fit-content" }}>
                            {["results", "trades", "analysis"].map((t) => (
                                <button key={t} className={`tab ${activeTab === t ? "active" : ""}`} onClick={() => setActiveTab(t)} style={{ textTransform: "capitalize" }}>{t}</button>
                            ))}
                        </div>

                        {activeTab === "results" && (
                            <>
                                {/* Equity Curve */}
                                <div className="card" style={{ padding: 20 }}>
                                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Equity Curve</h3>
                                    <EquityCurveChart />
                                </div>

                                {/* Drawdown + Monthly Returns */}
                                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                                    <div className="card" style={{ padding: 20 }}>
                                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Drawdown</h3>
                                        <DrawdownChart />
                                    </div>
                                    <div className="card" style={{ padding: 20 }}>
                                        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Monthly Returns</h3>
                                        <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 6 }}>
                                            {monthlyReturns.map((m) => (
                                                <div
                                                    key={m.month}
                                                    style={{
                                                        padding: 8,
                                                        borderRadius: "var(--radius-sm)",
                                                        background: m.ret >= 0 ? "rgba(16, 185, 129, 0.1)" : "rgba(239, 68, 68, 0.1)",
                                                        textAlign: "center",
                                                    }}
                                                >
                                                    <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{m.month}</div>
                                                    <div style={{ fontSize: 14, fontWeight: 700, fontFamily: "var(--font-mono)", color: m.ret >= 0 ? "#10b981" : "#ef4444" }}>
                                                        {m.ret >= 0 ? "+" : ""}{m.ret}%
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                </div>

                                {/* Advanced Stats */}
                                <div className="card" style={{ padding: 20 }}>
                                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Advanced Metrics</h3>
                                    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 16 }}>
                                        {[
                                            { label: "Sortino Ratio", value: backtestResults.sortino },
                                            { label: "Calmar Ratio", value: backtestResults.calmarRatio },
                                            { label: "Expectancy", value: `$${backtestResults.expectancy}` },
                                            { label: "Recovery Factor", value: backtestResults.recoveryFactor },
                                            { label: "Avg Win", value: `+${backtestResults.avgWin}%` },
                                            { label: "Avg Loss", value: `${backtestResults.avgLoss}%` },
                                        ].map((m, i) => (
                                            <div key={i}>
                                                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{m.label}</div>
                                                <div style={{ fontSize: 18, fontWeight: 700, fontFamily: "var(--font-mono)" }}>{m.value}</div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            </>
                        )}

                        {activeTab === "trades" && (
                            <div className="card" style={{ padding: 20, overflow: "auto" }}>
                                <table className="table">
                                    <thead>
                                        <tr>
                                            <th>#</th><th>Date</th><th>Pair</th><th>Side</th><th style={{ textAlign: "right" }}>Entry</th><th style={{ textAlign: "right" }}>Exit</th><th style={{ textAlign: "right" }}>P&L</th><th style={{ textAlign: "right" }}>Duration</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {tradeHistory.map((t) => (
                                            <tr key={t.id}>
                                                <td style={{ color: "var(--color-text-muted)" }}>{t.id}</td>
                                                <td style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}>{t.date}</td>
                                                <td style={{ fontWeight: 600 }}>{t.pair}</td>
                                                <td><span className={`badge ${t.side === "LONG" ? "badge-success" : "badge-danger"}`} style={{ fontSize: 9 }}>{t.side}</span></td>
                                                <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>${t.entry.toLocaleString()}</td>
                                                <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>${t.exit.toLocaleString()}</td>
                                                <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600, color: t.pnl >= 0 ? "#10b981" : "#ef4444" }}>
                                                    {t.pnl >= 0 ? "+" : ""}{t.pnl}%
                                                </td>
                                                <td style={{ textAlign: "right", fontSize: 12, color: "var(--color-text-muted)" }}>{t.duration}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        )}

                        {activeTab === "analysis" && (
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                                <div className="card" style={{ padding: 20 }}>
                                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16 }}>Win/Loss Distribution</h3>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                        {[
                                            { label: "Big Wins (>5%)", pct: 15, color: "#10b981" },
                                            { label: "Small Wins (1-5%)", pct: 38, color: "#34d399" },
                                            { label: "Breakeven", pct: 12, color: "#f59e0b" },
                                            { label: "Small Losses (1-3%)", pct: 25, color: "#fbbf24" },
                                            { label: "Big Losses (>3%)", pct: 10, color: "#ef4444" },
                                        ].map((d) => (
                                            <div key={d.label}>
                                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
                                                    <span style={{ color: "var(--color-text-secondary)" }}>{d.label}</span>
                                                    <span style={{ fontWeight: 600, fontFamily: "var(--font-mono)", color: d.color }}>{d.pct}%</span>
                                                </div>
                                                <div className="progress-bar"><div className="progress-bar-fill" style={{ width: `${d.pct * 2}%`, background: d.color }} /></div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                                <div className="card" style={{ padding: 20 }}>
                                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16 }}>Performance by Day</h3>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                        {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((day, i) => {
                                            const ret = [2.1, 3.4, -0.5, 4.2, 1.8, 0.3, -1.2][i];
                                            return (
                                                <div key={day} style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 13 }}>
                                                    <span style={{ width: 80, color: "var(--color-text-muted)" }}>{day}</span>
                                                    <div className="progress-bar" style={{ flex: 1, height: 6 }}>
                                                        <div className="progress-bar-fill" style={{ width: `${Math.abs(ret) * 10}%`, background: ret >= 0 ? "#10b981" : "#ef4444" }} />
                                                    </div>
                                                    <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600, color: ret >= 0 ? "#10b981" : "#ef4444", width: 50, textAlign: "right" }}>
                                                        {ret >= 0 ? "+" : ""}{ret}%
                                                    </span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
