"use client";
import { useState, useEffect, useCallback } from "react";

/* eslint-disable @typescript-eslint/no-explicit-any */

// ============================================================
// TYPES
// ============================================================
interface MLSignal {
    id: string; symbol: string; coin: string; coinName: string;
    direction: string; confidence: number;
    entryPrice: number; stopLoss: number;
    takeProfit1: number; takeProfit2: number; takeProfit3: number;
    riskReward: number; timeframe: string; timeframeLabel?: string; timestamp: number;
    indicators: { name: string; value: number; signal: string; description: string }[];
    reasoning: string[]; scores: Record<string, number>;
    qualityScore?: number;
    marketRegime?: string;
    regimeWarning?: string | null;
    fundingRate?: number | null;
    volatility?: {
        atrPct: number; range24h: number; regime: string; factor: number;
    };
    risk?: {
        slDistancePct: number; tp1DistancePct: number;
        liquidationDistances: Record<string, number>;
        maxSafeLeverage: number;
    };
    mlData?: {
        signal: string; buyProb: number; sellProb: number;
        agreement: number; modelVotes: string;
        models: Record<string, { buy: number; sell: number }>;
        modelAccuracies: Record<string, number>;
        ensembleAccuracy: number; highConfAccuracy: number; veryHighConfAccuracy: number;
        topFeatures: Record<string, number>;
        trainingData: { rows: number; features: number; trained_at: string; walk_forward_splits: number; method?: string };
        calibration: Record<string, any>; confidenceThresholds: Record<string, any>;
    };
    // v2.1 Enhanced fields
    signalStrength?: number;
    tradeGrade?: string;
    entryZone?: { low: number; high: number } | null;
    tpProbabilities?: { tp1: number; tp2: number; tp3: number; sl_hit: number } | null;
    expectedMove?: { '1h': number; '4h': number; '1d': number } | null;
    timeframeBreakdown?: { tf: string; trend: string; strength: string }[];
    tfAlignment?: string;
    regimeDisplay?: string;
    regimeConfidence?: string;
    aiSummary?: string;
    keyReasons?: string[];
    riskWarnings?: string[];
    accTier?: string;
    version?: string;
    confluenceScore?: number;
    alphaFlow?: number;
    // v2.2 Live derivatives
    signalType?: string;
    tradeDuration?: string;
    fundingStatus?: string | null;
    openInterest?: { change_1h_pct: number; change_4h_pct: number; rising: boolean } | null;
    orderbookImbalance?: { ratio: number; pressure: string; bid_wall: boolean; ask_wall: boolean } | null;
    longShortRatio?: { long_pct: number; short_pct: number; ratio: number; crowded: string } | null;
    whaleActivity?: boolean;
    marketStructure?: { structure: string; last_bos: string; swing_high: number; swing_low: number } | null;
    // v3 Institutional fields
    metaSuccessProb?: number;
    tradeQualityScore?: number;
    tradeRejected?: boolean;
    rejectReasons?: string[];
    liquidityTargets?: { above: number; below: number; poc: number; primary_target: string } | null;
    slMethod?: string;
    slDetails?: { structure_stop: number; atr_stop: number; liq_invalidation: number; chosen: string } | null;
    whaleBehavior?: string;
    volatilityForecast?: { '1h': number; '4h': number; '1d': number; too_low: boolean } | null;
    // v3 Quantitative fields
    expectedValue?: number;
    evRMultiple?: number;
    evWeighted?: number;
    positionSizing?: {
        kelly_fraction: number; kelly_half: number; vol_scale_factor: number;
        recommended_pct: number; recommended_size_10k: number; max_portfolio_exposure: number;
    } | null;
    performanceMetrics?: {
        win_rate: number; profit_factor: number; sharpe_ratio: number;
        max_drawdown: number; expectancy_r: number; avg_r_multiple: number;
        walk_forward_win_rate: number;
    } | null;
    signalRank?: number;
    lowConviction?: boolean;
    regimeStrategy?: string;
    // v3.1 Elite features
    timeToTp?: {
        tp1_hours: number; tp2_hours: number; tp3_hours: number;
        tp1_price: number; tp2_price: number; tp3_price: number;
        tp1_dist_pct: number; tp2_dist_pct: number; tp3_dist_pct: number;
        tp1_range: [number, number]; tp2_range: [number, number]; tp3_range: [number, number];
        tp1_prob: number; tp2_prob: number; tp3_prob: number;
        all_tp_hours: number; all_tp_prob: number;
        speed: string; speed_factor: number; hourly_velocity_pct: number;
    } | null;
    signalRiskMeter?: { score: number; level: string; factors: string[] } | null;
    signalReliability?: { win_rate: number; avg_rr: number; trades_tested: number; available: boolean } | null;
    signalExpiry?: { hours: number; expires_at: string } | null;
    // v3.2 Liquidity + Orderbook + Volatility
    liquidationClusters?: {
        long_liqs: { leverage: number; price: number; distance_pct: number }[];
        short_liqs: { leverage: number; price: number; distance_pct: number }[];
        nearest_long_liq: number | null;
        nearest_short_liq: number | null;
        major_long_zone: number | null;
        major_short_zone: number | null;
    } | null;
    deepOrderbook?: {
        ratio: number;
        bid_volume_usd: number;
        ask_volume_usd: number;
        pressure: string;
        bid_walls: { price: number; qty: number; usd: number }[];
        ask_walls: { price: number; qty: number; usd: number }[];
        largest_bid_wall_usd: number;
        largest_ask_wall_usd: number;
    } | null;
    volatilityBreakout?: {
        squeeze: boolean;
        breakout_prob: number;
        direction_bias: string;
        expected_move_pct: number;
        squeeze_duration: number;
        est_breakout_bars: number;
        bb_width: number;
        atr_ratio: number;
    } | null;
}

interface SentimentItem { title: string; source: string; sentiment: string; score: number; url: string }
interface FearGreed { value: number; label: string }
interface BacktestData { [sym: string]: { win_rate: number; total_pnl: number; profit_factor: number; sharpe: number; total_trades: number; max_drawdown: number; confidence_breakdown?: Record<string, any>; monthly?: Record<string, any> } }

// ============================================================
// HELPERS
// ============================================================
const fp = (p: number) => {
    if (!p) return "0";
    if (p >= 10000) return p.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    if (p >= 1) return p.toFixed(4);
    return p.toFixed(6);
};
const pct = (v: number) => `${(v * 100).toFixed(1)}%`;

const DIR: Record<string, { bg: string; color: string; label: string }> = {
    STRONG_BUY: { bg: "linear-gradient(135deg,#10b981,#059669)", color: "#10b981", label: "STRONG BUY" },
    BUY: { bg: "linear-gradient(135deg,#34d399,#10b981)", color: "#34d399", label: "BUY" },
    HOLD: { bg: "linear-gradient(135deg,#f59e0b,#d97706)", color: "#f59e0b", label: "HOLD" },
    SELL: { bg: "linear-gradient(135deg,#f87171,#ef4444)", color: "#ef4444", label: "SELL" },
    STRONG_SELL: { bg: "linear-gradient(135deg,#ef4444,#dc2626)", color: "#dc2626", label: "STRONG SELL" },
};

const CARD: React.CSSProperties = { background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 12, padding: 16 };
const GLASS: React.CSSProperties = { ...CARD, backdropFilter: "blur(12px)", background: "rgba(17,17,27,0.7)" };

// Mobile-responsive CSS injected globally
const MOBILE_CSS = `
  @media (max-width: 640px) {
    .signals-header { flex-direction: column !important; align-items: flex-start !important; gap: 10px !important; }
    .signals-statsbar { grid-template-columns: repeat(2, 1fr) !important; }
    .signal-card-header { flex-wrap: wrap !important; gap: 8px !important; }
    .signal-card-center { order: -1; width: 100%; justify-content: flex-start !important; }
    .signal-card-right { width: 100%; display: flex !important; justify-content: space-between !important; align-items: center !important; text-align: left !important; }
    .signal-card-right div { margin: 0 !important; }
    .pos-grid { grid-template-columns: repeat(2, 1fr) !important; }
    .score-grid { grid-template-columns: repeat(2, 1fr) !important; }
    .tab-bar { overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .tab-bar button { white-space: nowrap; flex-shrink: 0; }
    .position-sizing-bar { flex-wrap: wrap !important; gap: 8px !important; }
    .leverage-btns { flex-wrap: wrap !important; }
    .detail-panel { position: fixed !important; bottom: 0 !important; left: 0 !important; right: 0 !important; top: auto !important; max-height: 85vh !important; border-radius: 16px 16px 0 0 !important; z-index: 1000; }
    .detail-panel-overlay { display: block !important; }
    .signals-layout { flex-direction: column !important; }
    h1 { font-size: 22px !important; }
  }
  @media (max-width: 400px) {
    .signals-statsbar { grid-template-columns: repeat(2, 1fr) !important; }
    .signal-coin-logo { width: 36px !important; height: 36px !important; font-size: 14px !important; }
  }
`;

// ============================================================
// MAIN COMPONENT
// ============================================================
export default function SignalsContent() {
    const [signals, setSignals] = useState<MLSignal[]>([]);
    const [sentiment, setSentiment] = useState<SentimentItem[]>([]);
    const [fearGreed, setFearGreed] = useState<FearGreed | null>(null);
    const [backtest, setBacktest] = useState<BacktestData>({});
    const [meta, setMeta] = useState<Record<string, string>>({});
    const [learning, setLearning] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState<"signals" | "models" | "backtest" | "sentiment" | "learning">("signals");
    const [expandedId, setExpandedId] = useState<string | null>(null);
    const [selectedSignal, setSelectedSignal] = useState<MLSignal | null>(null);

    // Inject mobile CSS once
    useEffect(() => {
        const id = "signals-mobile-css";
        if (!document.getElementById(id)) {
            const style = document.createElement("style");
            style.id = id;
            style.textContent = MOBILE_CSS;
            document.head.appendChild(style);
        }
    }, []);
    const [filterDir, setFilterDir] = useState("ALL");
    const [filterSearch, setFilterSearch] = useState("");
    const [minConf, setMinConf] = useState(0);
    const [minRR, setMinRR] = useState(2.0);
    // Position sizing
    const [capital, setCapital] = useState(50000);
    const [riskPct, setRiskPct] = useState(2);
    const [leverage, setLeverage] = useState(10);
    const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
    const [countdown, setCountdown] = useState(30);

    const SIGNALS_CACHE_KEY = `nexus_signals_v3_full`;

    // Load from cache on mount for instant display
    useEffect(() => {
        try {
            const cached = localStorage.getItem(SIGNALS_CACHE_KEY);
            if (cached) {
                const data = JSON.parse(cached);
                if (data.signals?.length > 0) setSignals(data.signals);
                if (data.meta) setMeta(data.meta);
                if (data.sentiment) setSentiment(data.sentiment);
                if (data.fearGreed) setFearGreed(data.fearGreed);
                if (data.backtest) setBacktest(data.backtest);
            }
        } catch { /* ignore */ }
    }, []);

    const fetchData = useCallback(async () => {
        setLoading(true);
        try {
            const res = await fetch("/api/signals", { cache: "no-store" });
            const data = await res.json();
            if (data.signals) {
                setSignals(data.signals);
                // Cache for instant load on next visit
                if (data.signals.length > 0) {
                    try {
                        localStorage.setItem(SIGNALS_CACHE_KEY, JSON.stringify({
                            signals: data.signals,
                            meta: data.meta,
                            sentiment: data.sentiment,
                            fearGreed: data.fearGreed,
                            backtest: data.backtest,
                        }));
                    } catch { /* storage full */ }
                }
            }
            if (data.sentiment) setSentiment(data.sentiment);
            if (data.fearGreed) setFearGreed(data.fearGreed);
            if (data.backtest) setBacktest(data.backtest);
            if (data.learning) setLearning(data.learning);
            if (data.meta) setMeta(data.meta);
            setLastUpdated(new Date());
            setCountdown(30);
        } catch { /* offline */ }
        setLoading(false);
    }, []);

    useEffect(() => {
        fetchData();
        // Retry every 10s if no signals yet, otherwise 30s for live prices
        const i = setInterval(fetchData, signals.length === 0 ? 10000 : 30000);
        return () => clearInterval(i);
    }, [fetchData, signals.length]);

    // Live countdown ticker
    useEffect(() => {
        const t = setInterval(() => setCountdown(c => Math.max(0, c - 1)), 1000);
        return () => clearInterval(t);
    }, []);

    const filtered = signals.filter(s => {
        if (filterDir === "BUY" && !s.direction.includes("BUY")) return false;
        if (filterDir === "SELL" && !s.direction.includes("SELL")) return false;
        if (filterDir === "HOLD" && s.direction !== "HOLD") return false;
        if (filterSearch && !s.coin.toLowerCase().includes(filterSearch.toLowerCase()) && !s.coinName.toLowerCase().includes(filterSearch.toLowerCase())) return false;
        if (s.confidence < minConf) return false;
        if (s.riskReward < minRR) return false;
        return true;
    });

    const buyCount = signals.filter(s => s.direction.includes("BUY")).length;
    const sellCount = signals.filter(s => s.direction.includes("SELL")).length;
    const holdCount = signals.filter(s => s.direction === "HOLD").length;
    const avgConf = signals.length ? Math.round(signals.reduce((a, s) => a + s.confidence, 0) / signals.length) : 0;
    const avgRR = signals.length ? (signals.reduce((a, s) => a + (s.riskReward || 0), 0) / signals.length).toFixed(1) : "0";
    const isML = meta.source === "real_ml";
    const isStarting = meta.source === "starting";

    // Top 3 signals by quality score
    const top3Ids = new Set(filtered.slice(0, 3).map(s => s.id));

    // Position sizing calculator
    const riskAmount = capital * (riskPct / 100);
    const calcPositionSize = (sig: MLSignal) => {
        const slDist = sig.risk?.slDistancePct || 2;
        const posSize = riskAmount / (slDist / 100);
        const leveragedPos = posSize;
        const requiredMargin = leveragedPos / leverage;
        const liqDist = sig.risk?.liquidationDistances?.[String(leverage)] || (100 / leverage * 0.95);
        const isSLSafe = slDist < liqDist * 0.6;
        return { posSize: Math.round(posSize), margin: Math.round(requiredMargin), liqDist: liqDist.toFixed(1), isSLSafe, slDist: slDist.toFixed(2) };
    };

    // ============================================================
    // RENDER
    // ============================================================
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* HEADER */}
            <div className="signals-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                        AI Trading <span className="gradient-text">Signals</span>
                        {isML && <span style={{ fontSize: 12, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", color: "#fff", padding: "3px 10px", borderRadius: 20, marginLeft: 10, fontWeight: 600 }}>v3 QUANT ENGINE</span>}
                    </h1>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 13, marginTop: 4 }}>
                        {isML ? `${meta.engine} — ${meta.features}, EV-filtered` : "Real-time AI analysis powered by Binance data"}
                    </p>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <button className="btn btn-primary btn-sm" onClick={fetchData} disabled={loading}>
                        {loading ? "⏳ Analyzing..." : "⟳ Refresh Now"}
                    </button>
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 2 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
                            <div className="live-dot" />
                            <span style={{ fontSize: 12, fontWeight: 600, color: "#10b981" }}>
                                {loading ? "Fetching..." : `Refresh in ${countdown}s`}
                            </span>
                        </div>
                        {lastUpdated && (
                            <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>
                                Updated {lastUpdated.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
                            </span>
                        )}
                    </div>
                </div>
            </div>

            {/* STATS BAR */}
            <div className="signals-statsbar" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 10 }}>
                {[
                    { label: "Active Signals", value: `${filtered.length} / 20`, icon: "📡", color: "#6366f1" },
                    { label: "Buy / Sell", value: `${buyCount} Long / ${sellCount} Short`, icon: buyCount > sellCount ? "🟢" : "🔴", color: buyCount > sellCount ? "#10b981" : "#ef4444" },
                    { label: "Min Confidence", value: `${avgConf}% avg`, icon: "🎯", color: "#818cf8" },
                    { label: "Min R:R", value: `${avgRR}x`, icon: "📐", color: "#f59e0b" },
                    { label: "Consensus", value: isML ? "3/4+ Models" : "Browser AI", icon: "🧠", color: isML ? "#6366f1" : "#f59e0b" },
                    { label: "Data Source", value: "Binance Live", icon: "📡", color: "#10b981" },
                    { label: "Fear & Greed", value: fearGreed ? `${fearGreed.value} ${fearGreed.label}` : "N/A", icon: fearGreed && fearGreed.value > 50 ? "🟢" : "🔴", color: fearGreed && fearGreed.value > 50 ? "#10b981" : "#ef4444" },
                ].map((s, i) => (
                    <div key={i} style={{ ...GLASS, display: "flex", alignItems: "center", gap: 10, padding: "12px 14px" }}>
                        <span style={{ fontSize: 22 }}>{s.icon}</span>
                        <div>
                            <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase", letterSpacing: 0.5 }}>{s.label}</div>
                            <div style={{ fontSize: 15, fontWeight: 700, color: s.color }}>{s.value}</div>
                        </div>
                    </div>
                ))}
            </div>

            {/* POSITION SIZING CALCULATOR */}
            <div style={{ ...GLASS, padding: 16 }}>
                <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
                    💰 Risk-Based Position Sizing
                    <span style={{ fontSize: 10, color: "var(--color-text-muted)", fontWeight: 400 }}>Risk per trade: ₹{riskAmount.toLocaleString()}</span>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
                    <div>
                        <label style={{ fontSize: 10, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Capital (₹)</label>
                        <input type="number" value={capital} onChange={e => setCapital(Number(e.target.value))} style={{ width: "100%", padding: "6px 10px", borderRadius: 6, border: "1px solid var(--color-border)", background: "var(--color-surface)", color: "#fff", fontSize: 13, fontWeight: 600 }} />
                    </div>
                    <div>
                        <label style={{ fontSize: 10, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Risk Per Trade (%)</label>
                        <div style={{ display: "flex", gap: 4 }}>
                            {[1, 2, 3, 5].map(r => (
                                <button key={r} onClick={() => setRiskPct(r)} style={{
                                    flex: 1, padding: "6px 0", borderRadius: 6, border: "1px solid var(--color-border)", cursor: "pointer", fontWeight: 600, fontSize: 12,
                                    background: riskPct === r ? "#6366f1" : "var(--color-surface)", color: riskPct === r ? "#fff" : "var(--color-text-muted)",
                                }}>{r}%</button>
                            ))}
                        </div>
                    </div>
                    <div>
                        <label style={{ fontSize: 10, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Leverage</label>
                        <div style={{ display: "flex", gap: 4 }}>
                            {[3, 5, 10, 20].map(l => (
                                <button key={l} onClick={() => setLeverage(l)} style={{
                                    flex: 1, padding: "6px 0", borderRadius: 6, border: "1px solid var(--color-border)", cursor: "pointer", fontWeight: 600, fontSize: 12,
                                    background: leverage === l ? "#f59e0b" : "var(--color-surface)", color: leverage === l ? "#000" : "var(--color-text-muted)",
                                }}>{l}x</button>
                            ))}
                        </div>
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Max Risk / Trade</div>
                        <div style={{ fontSize: 18, fontWeight: 800, color: "#f59e0b" }}>₹{riskAmount.toLocaleString()}</div>
                        <div style={{ fontSize: 9, color: riskPct > 3 ? "#ef4444" : "#10b981" }}>{riskPct > 3 ? "⚠️ High risk!" : "✅ Conservative"}</div>
                    </div>
                </div>
            </div>

            {/* TABS */}
            <div style={{ display: "flex", gap: 4, background: "var(--color-surface)", borderRadius: 10, padding: 4, border: "1px solid var(--color-border)" }}>
                {(["signals", "models", "backtest", "sentiment", "learning"] as const).map(tab => (
                    <button key={tab} onClick={() => setActiveTab(tab)} style={{
                        flex: 1, padding: "10px 16px", borderRadius: 8, border: "none", cursor: "pointer", fontWeight: 600, fontSize: 13, textTransform: "uppercase", letterSpacing: 0.5,
                        background: activeTab === tab ? "linear-gradient(135deg,#6366f1,#8b5cf6)" : "transparent",
                        color: activeTab === tab ? "#fff" : "var(--color-text-muted)",
                    }}>
                        {{ signals: "📡 Signals", models: "🧠 ML Models", backtest: "📊 Backtest", sentiment: "📰 Sentiment", learning: "🧬 AI Learning" }[tab]}
                    </button>
                ))}
            </div>

            {/* TAB CONTENT */}
            {activeTab === "signals" && (
                <>
                    {/* FILTERS */}
                    <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
                        <input placeholder="🔍 Search coin..." value={filterSearch} onChange={e => setFilterSearch(e.target.value)}
                            style={{ flex: 1, minWidth: 160, padding: "8px 14px", borderRadius: 8, border: "1px solid var(--color-border)", background: "var(--color-surface)", color: "var(--color-text)", fontSize: 13 }} />
                        {["ALL", "BUY", "SELL", "HOLD"].map(d => (
                            <button key={d} onClick={() => setFilterDir(d)} style={{
                                padding: "8px 14px", borderRadius: 8, border: "1px solid var(--color-border)", cursor: "pointer", fontWeight: 600, fontSize: 12,
                                background: filterDir === d ? (d === "BUY" ? "#10b981" : d === "SELL" ? "#ef4444" : d === "HOLD" ? "#f59e0b" : "#6366f1") : "var(--color-surface)",
                                color: filterDir === d ? "#fff" : "var(--color-text-muted)",
                            }}>{{ ALL: "All", BUY: "🟢 Long", SELL: "🔴 Short", HOLD: "🟡 Hold" }[d]}</button>
                        ))}
                        <select value={minConf} onChange={e => setMinConf(Number(e.target.value))}
                            style={{ padding: "8px 12px", borderRadius: 8, border: "1px solid var(--color-border)", background: "var(--color-surface)", color: "var(--color-text)", fontSize: 13 }}>
                            <option value={0}>All Confidence</option>
                            <option value={50}>≥ 50%</option>
                            <option value={60}>≥ 60%</option>
                            <option value={70}>≥ 70%</option>
                            <option value={80}>≥ 80%</option>
                        </select>
                        <select value={minRR} onChange={e => setMinRR(Number(e.target.value))}
                            style={{ padding: "8px 12px", borderRadius: 8, border: "1px solid var(--color-border)", background: "var(--color-surface)", color: "var(--color-text)", fontSize: 13 }}>
                            <option value={0}>All R:R</option>
                            <option value={1.5}>≥ 1.5x R:R</option>
                            <option value={2.0}>≥ 2.0x R:R</option>
                            <option value={2.5}>≥ 2.5x R:R</option>
                            <option value={3.0}>≥ 3.0x R:R</option>
                        </select>
                    </div>

                    {/* ═══ MARKET INTELLIGENCE PANEL ═══ */}
                    {signals.length > 0 && (
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 12 }}>
                            {/* Market Regime Overview */}
                            <div style={{ ...GLASS, padding: 14 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", color: "var(--color-text-muted)", marginBottom: 8, letterSpacing: 0.5 }}>🌍 Market Regime</div>
                                {(() => {
                                    const regimes = signals.reduce((acc: Record<string, number>, s) => {
                                        const r = s.marketRegime || s.regimeDisplay || "unknown";
                                        acc[r] = (acc[r] || 0) + 1;
                                        return acc;
                                    }, {});
                                    const dominant = Object.entries(regimes).sort((a, b) => b[1] - a[1])[0];
                                    const regimeColor = (r: string) => r.toLowerCase().includes("up") || r.toLowerCase().includes("trend") ? "#10b981" : r.toLowerCase().includes("down") ? "#ef4444" : r.toLowerCase().includes("rang") ? "#f59e0b" : r.toLowerCase().includes("vol") ? "#818cf8" : "#6b7280";
                                    return (
                                        <>
                                            <div style={{ fontSize: 18, fontWeight: 800, color: regimeColor(dominant?.[0] || ""), marginBottom: 6 }}>
                                                {dominant?.[0] === "unknown" ? "Mixed" : dominant?.[0]?.replace(/_/g, " ").toUpperCase() || "N/A"}
                                            </div>
                                            <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
                                                {Object.entries(regimes).map(([regime, count]) => (
                                                    <span key={regime} style={{ fontSize: 9, padding: "2px 6px", borderRadius: 4, background: `${regimeColor(regime)}15`, color: regimeColor(regime), fontWeight: 600 }}>
                                                        {regime.replace(/_/g, " ")}: {count}
                                                    </span>
                                                ))}
                                            </div>
                                        </>
                                    );
                                })()}
                            </div>

                            {/* Whale Activity Monitor */}
                            <div style={{ ...GLASS, padding: 14 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", color: "var(--color-text-muted)", marginBottom: 8, letterSpacing: 0.5 }}>🐳 Whale Activity</div>
                                {(() => {
                                    const whaleSignals = signals.filter(s => s.whaleActivity);
                                    const accumulating = signals.filter(s => s.whaleBehavior === "accumulation");
                                    const distributing = signals.filter(s => s.whaleBehavior === "distribution");
                                    return (
                                        <>
                                            <div style={{ fontSize: 15, fontWeight: 800, color: whaleSignals.length > 0 ? "#f59e0b" : "#6b7280", marginBottom: 4 }}>
                                                {whaleSignals.length > 0 ? `${whaleSignals.length} Coins Active` : "No Activity"}
                                            </div>
                                            {accumulating.length > 0 && <div style={{ fontSize: 10, color: "#10b981", fontWeight: 600 }}>🟢 Accumulation: {accumulating.map(s => s.coin).join(", ")}</div>}
                                            {distributing.length > 0 && <div style={{ fontSize: 10, color: "#ef4444", fontWeight: 600, marginTop: 2 }}>🔴 Distribution: {distributing.map(s => s.coin).join(", ")}</div>}
                                            {whaleSignals.length === 0 && <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>No significant whale transactions detected</div>}
                                        </>
                                    );
                                })()}
                            </div>

                            {/* Funding Rate Monitor */}
                            <div style={{ ...GLASS, padding: 14 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", color: "var(--color-text-muted)", marginBottom: 8, letterSpacing: 0.5 }}>💰 Funding Rates</div>
                                {(() => {
                                    const funded = signals.filter(s => s.fundingRate != null && s.fundingRate !== 0);
                                    const avgFunding = funded.length > 0 ? funded.reduce((a, s) => a + (s.fundingRate || 0), 0) / funded.length : 0;
                                    const overheated = funded.filter(s => Math.abs(s.fundingRate || 0) > 0.0005);
                                    return (
                                        <>
                                            <div style={{ fontSize: 15, fontWeight: 800, color: Math.abs(avgFunding) > 0.0005 ? "#ef4444" : Math.abs(avgFunding) > 0.0001 ? "#f59e0b" : "#10b981", marginBottom: 4 }}>
                                                {avgFunding > 0 ? "+" : ""}{(avgFunding * 100).toFixed(4)}%
                                            </div>
                                            <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>
                                                {avgFunding > 0.0003 ? "⚠️ Over-leveraged longs" : avgFunding < -0.0003 ? "⚠️ Over-leveraged shorts" : "✅ Neutral sentiment"}
                                            </div>
                                            {overheated.length > 0 && <div style={{ fontSize: 9, color: "#f59e0b", marginTop: 2 }}>Extreme: {overheated.map(s => s.coin).join(", ")}</div>}
                                        </>
                                    );
                                })()}
                            </div>

                            {/* Live Performance (from Learning) */}
                            <div style={{ ...GLASS, padding: 14 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", color: "var(--color-text-muted)", marginBottom: 8, letterSpacing: 0.5 }}>📊 Live Performance</div>
                                {learning ? (
                                    <>
                                        <div style={{ display: "flex", gap: 12, alignItems: "baseline" }}>
                                            <div style={{ fontSize: 18, fontWeight: 800, color: (learning.overall?.win_rate || 0) >= 55 ? "#10b981" : (learning.overall?.win_rate || 0) >= 45 ? "#f59e0b" : "#ef4444" }}>
                                                {learning.overall?.win_rate || 0}%
                                            </div>
                                            <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Win Rate</span>
                                        </div>
                                        <div style={{ display: "flex", gap: 8, fontSize: 10, marginTop: 4 }}>
                                            <span style={{ color: "#10b981" }}>✓ {learning.overall?.wins || 0}W</span>
                                            <span style={{ color: "#ef4444" }}>✗ {learning.overall?.losses || 0}L</span>
                                            <span style={{ color: "#f59e0b" }}>⏱ {learning.overall?.expired || 0}E</span>
                                            <span style={{ color: "#818cf8" }}>⏳ {learning.overall?.pending || 0}P</span>
                                        </div>
                                        <div style={{ fontSize: 9, color: "var(--color-text-muted)", marginTop: 2 }}>
                                            PF: {learning.overall?.profit_factor || 0} · Sharpe: {learning.overall?.sharpe_ratio || 0}
                                        </div>
                                    </>
                                ) : (
                                    <>
                                        <div style={{ fontSize: 15, fontWeight: 800, color: "#818cf8", marginBottom: 4 }}>Initializing</div>
                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>AI tracking signal outcomes...</div>
                                    </>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ SIGNAL RANKING TABLE ═══ */}
                    {filtered.length > 0 && (
                        <div style={{ ...GLASS, padding: 14 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                                <div style={{ fontSize: 13, fontWeight: 700 }}>🏆 Signal Ranking — Top Signals by Quality</div>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{filtered.length} active signals</div>
                            </div>
                            <div style={{ overflowX: "auto" }}>
                                <table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}>
                                    <thead>
                                        <tr style={{ borderBottom: "1px solid var(--color-border)" }}>
                                            <th style={{ textAlign: "left", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Rank</th>
                                            <th style={{ textAlign: "left", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Coin</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Signal</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Quality</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Conf</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>R:R</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>EV</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Regime</th>
                                            <th style={{ textAlign: "center", padding: "6px 8px", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10 }}>Strategy</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {filtered.slice(0, 10).map((sig, idx) => {
                                            const d = DIR[sig.direction] || DIR.HOLD;
                                            const qScore = sig.qualityScore || 0;
                                            const qLabel = qScore >= 90 ? "Elite" : qScore >= 80 ? "High" : qScore >= 70 ? "Good" : qScore >= 60 ? "Moderate" : "Low";
                                            const qColor = qScore >= 90 ? "#10b981" : qScore >= 80 ? "#06b6d4" : qScore >= 70 ? "#6366f1" : qScore >= 60 ? "#f59e0b" : "#ef4444";
                                            return (
                                                <tr key={sig.id} onClick={() => setSelectedSignal(sig)} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)", cursor: "pointer", transition: "background 0.15s" }}
                                                    onMouseEnter={e => (e.currentTarget.style.background = "rgba(99,102,241,0.06)")}
                                                    onMouseLeave={e => (e.currentTarget.style.background = "transparent")}>
                                                    <td style={{ padding: "8px 8px", fontWeight: 800, color: idx < 3 ? ["#fbbf24","#94a3b8","#cd7f32"][idx] : "var(--color-text-muted)" }}>
                                                        {idx < 3 ? ["🥇","🥈","🥉"][idx] : `#${idx + 1}`}
                                                    </td>
                                                    <td style={{ padding: "8px 8px", fontWeight: 700 }}>{sig.coin}</td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center" }}>
                                                        <span style={{ background: d.bg, color: "#fff", padding: "2px 8px", borderRadius: 4, fontSize: 10, fontWeight: 700 }}>{d.label}</span>
                                                    </td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center" }}>
                                                        <span style={{ fontWeight: 800, color: qColor }}>{qScore}</span>
                                                        <span style={{ fontSize: 9, color: qColor, marginLeft: 4 }}>{qLabel}</span>
                                                    </td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center", fontWeight: 700, color: d.color }}>{sig.confidence}%</td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center", fontWeight: 600, color: sig.riskReward >= 2.5 ? "#10b981" : "#f59e0b" }}>{sig.riskReward}x</td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center", fontWeight: 700, color: (sig.evRMultiple || 0) > 0 ? "#10b981" : "#ef4444" }}>
                                                        {(sig.evRMultiple || 0) > 0 ? "+" : ""}{sig.evRMultiple?.toFixed(2) || "0"}R
                                                    </td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center", fontSize: 10, color: "var(--color-text-muted)" }}>
                                                        {(sig.marketRegime || sig.regimeDisplay || "—").replace(/_/g, " ")}
                                                    </td>
                                                    <td style={{ padding: "8px 8px", textAlign: "center" }}>
                                                        <span style={{ fontSize: 9, padding: "2px 6px", borderRadius: 4,
                                                            background: sig.signalType === "trend-following" ? "rgba(16,185,129,0.1)" : sig.signalType === "counter-trend" ? "rgba(239,68,68,0.1)" : sig.signalType === "momentum" ? "rgba(99,102,241,0.1)" : "rgba(255,255,255,0.04)",
                                                            color: sig.signalType === "trend-following" ? "#10b981" : sig.signalType === "counter-trend" ? "#ef4444" : sig.signalType === "momentum" ? "#818cf8" : "var(--color-text-muted)",
                                                            fontWeight: 600 }}>
                                                            {sig.signalType || sig.regimeStrategy || "adaptive"}
                                                        </span>
                                                    </td>
                                                </tr>
                                            );
                                        })}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}

                    {/* SIGNALS + DETAIL PANEL */}
                    <div style={{ display: "grid", gridTemplateColumns: selectedSignal ? "1fr 380px" : "1fr", gap: 16 }}>
                        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                            {loading && signals.length === 0 && <div style={{ textAlign: "center", padding: 60, color: "var(--color-text-muted)" }}>⏳ Loading ML predictions... <br /><span style={{ fontSize: 11, marginTop: 8, display: "inline-block" }}>Auto-retrying every 10 seconds</span></div>}
                            {!loading && signals.length === 0 && (
                                <div style={{ textAlign: "center", padding: 60, color: "var(--color-text-muted)" }}>
                                    {isStarting ? (
                                        <><div style={{ fontSize: 28, marginBottom: 12 }}>🚀</div><div style={{ fontSize: 16, fontWeight: 600, color: "#6366f1", marginBottom: 8 }}>AI Server Starting Automatically...</div><div style={{ fontSize: 12 }}>Downloading market data & running ML predictions for 20 coins</div><div style={{ fontSize: 11, marginTop: 8, color: "#f59e0b" }}>This takes ~90 seconds on first load. Auto-retrying every 10s.</div><div style={{ width: 200, height: 4, background: "rgba(255,255,255,0.06)", borderRadius: 2, margin: "16px auto 0", overflow: "hidden" }}><div style={{ height: "100%", width: "60%", background: "linear-gradient(90deg, #6366f1, #8b5cf6)", borderRadius: 2, animation: "pulse 2s infinite" }} /></div></>
                                    ) : isML ? (
                                        <>⏳ AI server is warming up... Predictions will appear shortly.<br /><span style={{ fontSize: 11, marginTop: 8, display: "inline-block" }}>Auto-retrying every 10 seconds</span></>
                                    ) : (
                                        <>🚀 AI server starting automatically... Please wait.<br /><span style={{ fontSize: 11, marginTop: 8, display: "inline-block" }}>Auto-retrying every 10 seconds</span></>
                                    )}
                                </div>
                            )}
                            {!loading && signals.length > 0 && filtered.length === 0 && <div style={{ textAlign: "center", padding: 60, color: "var(--color-text-muted)" }}>No signals match current filters. Try lowering R:R or confidence thresholds.</div>}
                            {filtered.map((sig, idx) => <SignalCard key={sig.id} sig={sig} expanded={expandedId === sig.id} onToggle={() => setExpandedId(expandedId === sig.id ? null : sig.id)} onSelect={() => setSelectedSignal(sig)} rank={idx + 1} isTop3={top3Ids.has(sig.id)} calcPos={calcPositionSize(sig)} leverage={leverage} />)}
                        </div>
                        {selectedSignal && <DetailPanel sig={selectedSignal} onClose={() => setSelectedSignal(null)} />}
                    </div>
                </>
            )}

            {activeTab === "models" && <ModelsTab signals={signals} meta={meta} />}
            {activeTab === "backtest" && <BacktestTab data={backtest} />}
            {activeTab === "sentiment" && <SentimentTab news={sentiment} fearGreed={fearGreed} />}
            {activeTab === "learning" && <LearningTab data={learning} />}

            {/* DISCLAIMER */}
            <div style={{ ...GLASS, padding: 12, fontSize: 11, color: "var(--color-text-muted)", textAlign: "center", opacity: 0.7 }}>
                ⚠️ AI signals are for educational purposes only. Not financial advice. Past performance does not guarantee future results. Always do your own research.
            </div>
        </div>
    );
}

// ============================================================
// SIGNAL CARD
// ============================================================
function SignalCard({ sig, expanded, onToggle, onSelect, rank, isTop3, calcPos, leverage }: {
    sig: MLSignal; expanded: boolean; onToggle: () => void; onSelect: () => void;
    rank?: number; isTop3?: boolean;
    calcPos?: { posSize: number; margin: number; liqDist: string; isSLSafe: boolean; slDist: string };
    leverage?: number;
}) {
    const dir = DIR[sig.direction] || DIR.HOLD;
    const ml = sig.mlData;
    const rankColors: Record<number, string> = { 1: "#fbbf24", 2: "#94a3b8", 3: "#cd7f32" };
    const rankLabels: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
    const tfColors: Record<string, string> = { "5m": "#ef4444", "15m": "#f59e0b", "1h": "#6366f1", "4h": "#10b981" };
    const volColors: Record<string, string> = { extreme: "#ef4444", high: "#f59e0b", normal: "#6366f1", low: "#10b981" };

    return (
        <div style={{ ...CARD, cursor: "pointer", transition: "all 0.2s", border: expanded ? `1px solid ${dir.color}` : isTop3 ? `1px solid ${rankColors[rank || 0] || "var(--color-border)"}` : "1px solid var(--color-border)", position: "relative" }} onClick={onSelect}>
            {/* TOP 3 RANK BADGE */}
            {isTop3 && rank && rank <= 3 && (
                <div style={{ position: "absolute", top: -8, left: 12, background: rankColors[rank], color: "#000", fontWeight: 800, fontSize: 10, padding: "2px 10px", borderRadius: 10, zIndex: 1 }}>
                    {rankLabels[rank]} #{rank} QUALITY
                </div>
            )}

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginTop: isTop3 ? 4 : 0 }}>
                {/* LEFT: Coin + Direction + Badges */}
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <div style={{ width: 44, height: 44, borderRadius: 12, background: dir.bg, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 14, color: "#fff" }}>
                        {sig.coin.slice(0, 3)}
                    </div>
                    <div>
                        <div style={{ fontWeight: 700, fontSize: 16 }}>{sig.coin}<span style={{ color: "var(--color-text-muted)", fontWeight: 400 }}>/USDT</span></div>
                        <div style={{ display: "flex", gap: 5, alignItems: "center", marginTop: 2, flexWrap: "wrap" }}>
                            <span style={{ background: dir.bg, color: "#fff", padding: "2px 8px", borderRadius: 6, fontSize: 10, fontWeight: 700 }}>{dir.label}</span>
                            {/* TRADE GRADE */}
                            {sig.tradeGrade && sig.tradeGrade !== 'N/A' && (
                                <span style={{ background: sig.tradeGrade.startsWith('A') ? 'rgba(16,185,129,0.15)' : sig.tradeGrade.startsWith('B') ? 'rgba(99,102,241,0.15)' : 'rgba(245,158,11,0.15)', color: sig.tradeGrade.startsWith('A') ? '#10b981' : sig.tradeGrade.startsWith('B') ? '#818cf8' : '#f59e0b', padding: '2px 8px', borderRadius: 4, fontSize: 10, fontWeight: 800, border: `1px solid ${sig.tradeGrade.startsWith('A') ? '#10b98130' : sig.tradeGrade.startsWith('B') ? '#818cf830' : '#f59e0b30'}` }}>
                                    Grade {sig.tradeGrade}
                                </span>
                            )}
                            {/* REGIME DISPLAY */}
                            {sig.regimeDisplay && sig.regimeDisplay !== 'NORMAL' && (
                                <span style={{ background: sig.regimeDisplay.includes('UP') ? 'rgba(16,185,129,0.12)' : sig.regimeDisplay.includes('DOWN') ? 'rgba(239,68,68,0.12)' : 'rgba(245,158,11,0.12)', color: sig.regimeDisplay.includes('UP') ? '#10b981' : sig.regimeDisplay.includes('DOWN') ? '#ef4444' : '#f59e0b', padding: '2px 6px', borderRadius: 4, fontSize: 9, fontWeight: 700 }}>
                                    {sig.regimeDisplay}
                                </span>
                            )}
                            {/* TF ALIGNMENT */}
                            {sig.tfAlignment && sig.tfAlignment !== '0/0' && (
                                <span style={{ background: 'rgba(99,102,241,0.12)', color: '#818cf8', padding: '2px 6px', borderRadius: 4, fontSize: 9, fontWeight: 600 }}>
                                    TF: {sig.tfAlignment}
                                </span>
                            )}
                            {ml && <span style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Models: {ml.modelVotes} agree</span>}
                            {/* LOW CONVICTION WARNING */}
                            {sig.lowConviction && (
                                <span style={{ background: 'rgba(245,158,11,0.15)', color: '#f59e0b', padding: '2px 6px', borderRadius: 4, fontSize: 9, fontWeight: 700, border: '1px solid rgba(245,158,11,0.3)' }}>
                                    ⚠ LOW CONVICTION
                                </span>
                            )}
                        </div>
                    </div>
                </div>

                {/* CENTER: Quality + Confidence + Signal Strength + Meta */}
                <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                    {/* QUALITY SCORE with Label */}
                    {sig.qualityScore !== undefined && (
                        <div style={{ textAlign: "center" }}>
                            <div style={{ fontSize: 22, fontWeight: 800, color: sig.qualityScore >= 90 ? "#10b981" : sig.qualityScore >= 80 ? "#06b6d4" : sig.qualityScore >= 70 ? "#6366f1" : sig.qualityScore >= 60 ? "#f59e0b" : "#ef4444" }}>
                                {sig.qualityScore}
                            </div>
                            <div style={{ fontSize: 8, fontWeight: 700, textTransform: "uppercase", letterSpacing: 0.3,
                                color: sig.qualityScore >= 90 ? "#10b981" : sig.qualityScore >= 80 ? "#06b6d4" : sig.qualityScore >= 70 ? "#6366f1" : sig.qualityScore >= 60 ? "#f59e0b" : "#ef4444" }}>
                                {sig.qualityScore >= 90 ? "Elite" : sig.qualityScore >= 80 ? "High" : sig.qualityScore >= 70 ? "Good" : sig.qualityScore >= 60 ? "Moderate" : "Low"}
                            </div>
                        </div>
                    )}
                    {/* CONFIDENCE RING */}
                    <div style={{ textAlign: "center" }}>
                        <div style={{ position: "relative", width: 52, height: 52 }}>
                            <svg width="52" height="52" viewBox="0 0 52 52">
                                <circle cx="26" cy="26" r="22" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="4" />
                                <circle cx="26" cy="26" r="22" fill="none" stroke={dir.color} strokeWidth="4"
                                    strokeDasharray={`${sig.confidence * 1.382} 138.2`} strokeLinecap="round"
                                    transform="rotate(-90 26 26)" style={{ transition: "stroke-dasharray 0.5s" }} />
                            </svg>
                            <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 13, color: dir.color }}>
                                {sig.confidence}%
                            </div>
                        </div>
                        <div style={{ fontSize: 8, color: "var(--color-text-muted)", marginTop: 1 }}>CONF</div>
                    </div>
                    {/* META-MODEL PROBABILITY */}
                    {sig.metaSuccessProb !== undefined && sig.metaSuccessProb > 0 && (
                        <div style={{ textAlign: "center", minWidth: 48 }}>
                            <div style={{ fontSize: 14, fontWeight: 800, color: sig.metaSuccessProb >= 70 ? "#10b981" : sig.metaSuccessProb >= 55 ? "#f59e0b" : "#ef4444" }}>
                                {sig.metaSuccessProb.toFixed(0)}%
                            </div>
                            <div style={{ fontSize: 8, color: "var(--color-text-muted)" }}>META</div>
                        </div>
                    )}
                    {/* SIGNAL STRENGTH BAR */}
                    {sig.signalStrength !== undefined && sig.signalStrength > 0 && (
                        <div style={{ textAlign: "center", minWidth: 60 }}>
                            <div style={{ fontSize: 12, fontWeight: 700, color: sig.signalStrength >= 70 ? '#10b981' : sig.signalStrength >= 40 ? '#f59e0b' : '#ef4444' }}>{sig.signalStrength}%</div>
                            <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', marginTop: 3, width: 60, overflow: 'hidden' }}>
                                <div style={{ height: '100%', borderRadius: 3, width: `${sig.signalStrength}%`, background: sig.signalStrength >= 70 ? '#10b981' : sig.signalStrength >= 40 ? '#f59e0b' : '#ef4444', transition: 'width 0.5s' }} />
                            </div>
                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)', marginTop: 1 }}>STRENGTH</div>
                        </div>
                    )}
                </div>

                {/* RIGHT: Price + TP/SL + R:R + EV */}
                <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 15, fontWeight: 700 }}>${fp(sig.entryPrice)}</div>
                    <div style={{ fontSize: 11, color: "#10b981" }}>TP1: ${fp(sig.takeProfit1)}</div>
                    <div style={{ fontSize: 11, color: "#ef4444" }}>SL: ${fp(sig.stopLoss)}</div>
                    <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end', alignItems: 'center' }}>
                        <div style={{ fontSize: 10, fontWeight: 700, color: sig.riskReward >= 2.5 ? "#10b981" : sig.riskReward >= 2.0 ? "#f59e0b" : "#ef4444" }}>
                            R:R {sig.riskReward}x
                        </div>
                        {/* EXPECTED VALUE BADGE */}
                        {sig.expectedValue !== undefined && sig.expectedValue !== 0 && (
                            <div style={{ fontSize: 10, fontWeight: 800, padding: '1px 6px', borderRadius: 4,
                                background: sig.expectedValue > 0.3 ? 'rgba(16,185,129,0.15)' : sig.expectedValue > 0 ? 'rgba(245,158,11,0.12)' : 'rgba(239,68,68,0.12)',
                                color: sig.expectedValue > 0.3 ? '#10b981' : sig.expectedValue > 0 ? '#f59e0b' : '#ef4444',
                                border: `1px solid ${sig.expectedValue > 0.3 ? '#10b98130' : sig.expectedValue > 0 ? '#f59e0b30' : '#ef444430'}` }}>
                                EV: {sig.evRMultiple !== undefined && sig.evRMultiple > 0 ? '+' : ''}{sig.evRMultiple?.toFixed(2) || '0.00'}R
                            </div>
                        )}
                    </div>
                    {/* STRATEGY + DURATION */}
                    {(sig.signalType || sig.tradeDuration) && (
                        <div style={{ display: 'flex', gap: 4, justifyContent: 'flex-end', marginTop: 2 }}>
                            {sig.signalType && (
                                <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3,
                                    background: sig.signalType === 'trend-following' ? 'rgba(16,185,129,0.1)' : sig.signalType === 'counter-trend' ? 'rgba(239,68,68,0.1)' : sig.signalType === 'momentum' ? 'rgba(99,102,241,0.1)' : 'rgba(255,255,255,0.05)',
                                    color: sig.signalType === 'trend-following' ? '#10b981' : sig.signalType === 'counter-trend' ? '#ef4444' : sig.signalType === 'momentum' ? '#818cf8' : '#6b7280',
                                    fontWeight: 600 }}>
                                    {sig.signalType}
                                </span>
                            )}
                            {sig.tradeDuration && (
                                <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: 'rgba(99,102,241,0.08)', color: '#818cf8', fontWeight: 600 }}>
                                    ⏱ {sig.tradeDuration}
                                </span>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* POSITION SIZING BAR + LIQUIDATION WARNING */}
            {calcPos && (
                <div className="pos-grid" style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 8, marginTop: 10, padding: "8px 10px", background: "rgba(255,255,255,0.02)", borderRadius: 8 }}>
                    <div>
                        <div style={{ fontSize: 9, color: "var(--color-text-muted)" }}>Position Size</div>
                        <div style={{ fontSize: 12, fontWeight: 700 }}>₹{calcPos.posSize.toLocaleString()}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: 9, color: "var(--color-text-muted)" }}>Margin ({leverage}x)</div>
                        <div style={{ fontSize: 12, fontWeight: 700 }}>₹{calcPos.margin.toLocaleString()}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: 9, color: "#10b981" }}>SL Distance</div>
                        <div style={{ fontSize: 12, fontWeight: 700, color: "#10b981" }}>{calcPos.slDist}%</div>
                    </div>
                    <div>
                        <div style={{ fontSize: 9, color: "#ef4444" }}>Liquidation</div>
                        <div style={{ fontSize: 12, fontWeight: 700, color: "#ef4444" }}>{calcPos.liqDist}%</div>
                    </div>
                    <div>
                        <div style={{ fontSize: 9, color: "var(--color-text-muted)" }}>Safety</div>
                        <div style={{ fontSize: 12, fontWeight: 700, color: calcPos.isSLSafe ? "#10b981" : "#ef4444" }}>
                            {calcPos.isSLSafe ? "✅ Safe" : "⚠️ Risky"}
                        </div>
                    </div>
                </div>
            )}

            {/* LIQUIDATION WARNING */}
            {calcPos && !calcPos.isSLSafe && (
                <div style={{ marginTop: 6, padding: "6px 10px", borderRadius: 6, background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", fontSize: 10, color: "#ef4444", display: "flex", alignItems: "center", gap: 6 }}>
                    🔴 <strong>WARNING:</strong> SL ({calcPos.slDist}%) is too close to liquidation ({calcPos.liqDist}%). Reduce leverage or widen SL.
                </div>
            )}
            {/* REGIME WARNING */}
            {sig.regimeWarning && (
                <div style={{ marginTop: 6, padding: "6px 10px", borderRadius: 6, background: "rgba(245,158,11,0.08)", border: "1px solid rgba(245,158,11,0.25)", fontSize: 10, color: "#f59e0b", display: "flex", alignItems: "center", gap: 6 }}>
                    ⚠️ {sig.regimeWarning}
                </div>
            )}

            {/* SCORE BARS */}
            {sig.scores && (
                <div className="score-grid" style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8, marginTop: 12 }}>
                    {Object.entries(sig.scores).filter(([k]) => k !== "overall").map(([key, val]) => (
                        <div key={key}>
                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, marginBottom: 2 }}>
                                <span style={{ textTransform: "capitalize", color: "var(--color-text-muted)" }}>{key}</span>
                                <span style={{ fontWeight: 600 }}>{val}</span>
                            </div>
                            <div style={{ height: 4, borderRadius: 2, background: "rgba(255,255,255,0.06)" }}>
                                <div style={{ height: "100%", borderRadius: 2, width: `${val}%`, background: val >= 60 ? "#10b981" : val >= 40 ? "#f59e0b" : "#ef4444", transition: "width 0.5s" }} />
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* ML MODEL VOTES (if available) */}
            {ml && Object.keys(ml.models).length > 0 && (
                <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
                    {Object.entries(ml.models).map(([name, prob]) => {
                        const isBull = prob.buy > 0.5;
                        return (
                            <div key={name} style={{ fontSize: 10, padding: "3px 8px", borderRadius: 6, background: isBull ? "rgba(16,185,129,0.15)" : "rgba(239,68,68,0.15)", color: isBull ? "#10b981" : "#ef4444", fontWeight: 600 }}>
                                {name.replace("_", " ")}: {(prob.buy * 100).toFixed(0)}% buy
                            </div>
                        );
                    })}
                </div>
            )}

            {/* EXPAND TOGGLE */}
            <div onClick={e => { e.stopPropagation(); onToggle(); }} style={{ textAlign: "center", marginTop: 8, fontSize: 11, color: "var(--color-text-muted)", cursor: "pointer" }}>
                {expanded ? "▲ Hide Details" : "▼ Show AI Reasoning & Indicators"}
            </div>

            {/* EXPANDED DETAILS */}
            {expanded && (
                <div style={{ marginTop: 12, borderTop: "1px solid var(--color-border)", paddingTop: 12 }}>
                    {/* AI SUMMARY (human-readable) */}
                    {sig.aiSummary && (
                        <div style={{ marginBottom: 10, padding: '8px 12px', borderRadius: 8, background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.12)', fontSize: 12, color: '#c7d2fe' }}>
                            🤖 <b>AI Summary:</b> {sig.aiSummary}
                        </div>
                    )}

                    {/* MULTI-TIMEFRAME TABLE */}
                    {sig.timeframeBreakdown && sig.timeframeBreakdown.length > 0 && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>📊 Multi-Timeframe Confirmation</div>
                            <div style={{ display: 'flex', gap: 6 }}>
                                {sig.timeframeBreakdown.map((t, i) => (
                                    <div key={i} style={{ flex: 1, textAlign: 'center', padding: '6px 8px', borderRadius: 6, background: t.trend === 'bullish' ? 'rgba(16,185,129,0.08)' : t.trend === 'bearish' ? 'rgba(239,68,68,0.08)' : 'rgba(255,255,255,0.03)', border: `1px solid ${t.trend === 'bullish' ? 'rgba(16,185,129,0.2)' : t.trend === 'bearish' ? 'rgba(239,68,68,0.2)' : 'rgba(255,255,255,0.06)'}` }}>
                                        <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>{t.tf}</div>
                                        <div style={{ fontSize: 13, fontWeight: 700, color: t.trend === 'bullish' ? '#10b981' : t.trend === 'bearish' ? '#ef4444' : '#6b7280', marginTop: 2 }}>
                                            {t.trend === 'bullish' ? '▲' : t.trend === 'bearish' ? '▼' : '—'} {t.trend}
                                        </div>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)', marginTop: 1 }}>{t.strength}</div>
                                    </div>
                                ))}
                            </div>
                            {sig.tfAlignment && <div style={{ fontSize: 10, color: '#818cf8', fontWeight: 600, marginTop: 4 }}>Signal Alignment: {sig.tfAlignment} timeframes</div>}
                        </div>
                    )}

                    {/* TP/SL PROBABILITY */}
                    {sig.tpProbabilities && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>🎯 TP/SL Hit Probability</div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6 }}>
                                {[
                                    { label: 'TP1 (1.5:1)', prob: sig.tpProbabilities.tp1, color: '#10b981' },
                                    { label: 'TP2 (2.5:1)', prob: sig.tpProbabilities.tp2, color: '#06b6d4' },
                                    { label: 'TP3 (4:1)', prob: sig.tpProbabilities.tp3, color: '#818cf8' },
                                    { label: 'Stop Loss', prob: sig.tpProbabilities.sl_hit, color: '#ef4444' },
                                ].map((p, i) => (
                                    <div key={i} style={{ textAlign: 'center', padding: '6px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>{p.label}</div>
                                        <div style={{ fontSize: 16, fontWeight: 800, color: p.color, marginTop: 2 }}>{p.prob}%</div>
                                        <div style={{ height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.06)', marginTop: 3, overflow: 'hidden' }}>
                                            <div style={{ height: '100%', borderRadius: 2, width: `${p.prob}%`, background: p.color }} />
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* ═══ TIME TO TP PREDICTION — VISUAL ROADMAP ═══ */}
                    {sig.timeToTp && sig.timeToTp.tp1_hours > 0 && (() => {
                        const tt = sig.timeToTp!;
                        const fmtH = (h: number) => h < 1 ? `${Math.round(h * 60)}m` : h < 24 ? `${h}h` : `${(h / 24).toFixed(1)}d`;
                        const tps = [
                            { label: 'TP1', price: tt.tp1_price, dist: tt.tp1_dist_pct, hours: tt.tp1_hours, range: tt.tp1_range, prob: tt.tp1_prob, alloc: '50%', color: '#10b981', bg: 'rgba(16,185,129,0.06)' },
                            { label: 'TP2', price: tt.tp2_price, dist: tt.tp2_dist_pct, hours: tt.tp2_hours, range: tt.tp2_range, prob: tt.tp2_prob, alloc: '30%', color: '#06b6d4', bg: 'rgba(6,182,212,0.06)' },
                            { label: 'TP3', price: tt.tp3_price, dist: tt.tp3_dist_pct, hours: tt.tp3_hours, range: tt.tp3_range, prob: tt.tp3_prob, alloc: '20%', color: '#818cf8', bg: 'rgba(129,140,248,0.06)' },
                        ];
                        return (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>⏱️ Estimated Time to All TPs</div>
                                <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                                    <span style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>Velocity: {tt.hourly_velocity_pct}%/h</span>
                                    <span style={{ fontSize: 8, padding: '1px 6px', borderRadius: 3, fontWeight: 700,
                                        background: tt.speed === 'explosive' ? 'rgba(239,68,68,0.15)' : tt.speed === 'fast' ? 'rgba(16,185,129,0.12)' : tt.speed === 'moderate' ? 'rgba(245,158,11,0.12)' : 'rgba(107,114,128,0.12)',
                                        color: tt.speed === 'explosive' ? '#ef4444' : tt.speed === 'fast' ? '#10b981' : tt.speed === 'moderate' ? '#f59e0b' : '#6b7280' }}>
                                        {tt.speed === 'explosive' ? '🔥 Explosive' : tt.speed === 'fast' ? '⚡ Fast' : tt.speed === 'moderate' ? '📊 Normal' : tt.speed === 'slow' ? '🐢 Slow' : '🧊 Crawl'}
                                    </span>
                                </div>
                            </div>
                            {/* TP Rows */}
                            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                                {tps.map((tp, i) => (
                                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 10px', borderRadius: 6,
                                        background: tp.bg, border: `1px solid ${tp.color}22`, position: 'relative', overflow: 'hidden' }}>
                                        {/* Timeline dot + connector */}
                                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 12, flexShrink: 0 }}>
                                            <div style={{ width: 10, height: 10, borderRadius: '50%', background: tp.color, border: `2px solid ${tp.color}`, boxShadow: `0 0 8px ${tp.color}66` }} />
                                            {i < 2 && <div style={{ width: 2, height: 16, background: `${tp.color}33`, marginTop: -2 }} />}
                                        </div>
                                        {/* Label + Allocation */}
                                        <div style={{ width: 45, flexShrink: 0 }}>
                                            <div style={{ fontSize: 12, fontWeight: 800, color: tp.color }}>{tp.label}</div>
                                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>{tp.alloc} close</div>
                                        </div>
                                        {/* Price */}
                                        <div style={{ width: 75, flexShrink: 0 }}>
                                            <div style={{ fontSize: 11, fontWeight: 700 }}>${fp(tp.price)}</div>
                                            <div style={{ fontSize: 8, color: tp.color }}>{tp.dist}% away</div>
                                        </div>
                                        {/* Time estimate */}
                                        <div style={{ flex: 1, textAlign: 'center' }}>
                                            <div style={{ fontSize: 16, fontWeight: 800, color: tp.color }}>~{fmtH(tp.hours)}</div>
                                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>{fmtH(tp.range[0])} – {fmtH(tp.range[1])}</div>
                                        </div>
                                        {/* Hit Probability Bar */}
                                        <div style={{ width: 80, flexShrink: 0 }}>
                                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 8, marginBottom: 2 }}>
                                                <span style={{ color: 'var(--color-text-muted)' }}>Hit Prob</span>
                                                <span style={{ fontWeight: 700, color: tp.prob > 70 ? '#10b981' : tp.prob > 50 ? '#f59e0b' : '#ef4444' }}>{tp.prob}%</span>
                                            </div>
                                            <div style={{ height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
                                                <div style={{ height: '100%', borderRadius: 2, width: `${tp.prob}%`, background: tp.color, transition: 'width 0.5s' }} />
                                            </div>
                                        </div>
                                    </div>
                                ))}
                                {/* All TPs Combined Row */}
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 10px', borderRadius: 6,
                                    background: 'linear-gradient(90deg, rgba(16,185,129,0.04), rgba(6,182,212,0.04), rgba(129,140,248,0.04))',
                                    border: '1px solid rgba(129,140,248,0.15)', marginTop: 2 }}>
                                    <div style={{ display: 'flex', alignItems: 'center', width: 12, flexShrink: 0, justifyContent: 'center' }}>
                                        <div style={{ width: 10, height: 10, borderRadius: 2, background: 'linear-gradient(135deg, #10b981, #818cf8)', boxShadow: '0 0 8px rgba(129,140,248,0.5)' }} />
                                    </div>
                                    <div style={{ width: 45, flexShrink: 0 }}>
                                        <div style={{ fontSize: 11, fontWeight: 800, color: '#c7d2fe' }}>ALL</div>
                                        <div style={{ fontSize: 7, color: 'var(--color-text-muted)' }}>Full journey</div>
                                    </div>
                                    <div style={{ width: 75, flexShrink: 0 }}>
                                        <div style={{ fontSize: 10, fontWeight: 600, color: 'var(--color-text-muted)' }}>→ ${fp(tt.tp3_price)}</div>
                                        <div style={{ fontSize: 8, color: '#818cf8' }}>{tt.tp3_dist_pct}% total</div>
                                    </div>
                                    <div style={{ flex: 1, textAlign: 'center' }}>
                                        <div style={{ fontSize: 16, fontWeight: 800, background: 'linear-gradient(90deg, #10b981, #818cf8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                                            ~{fmtH(tt.all_tp_hours)}
                                        </div>
                                        <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>total estimated</div>
                                    </div>
                                    <div style={{ width: 80, flexShrink: 0 }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 8, marginBottom: 2 }}>
                                            <span style={{ color: 'var(--color-text-muted)' }}>All Hit</span>
                                            <span style={{ fontWeight: 700, color: tt.all_tp_prob > 50 ? '#10b981' : tt.all_tp_prob > 30 ? '#f59e0b' : '#ef4444' }}>{tt.all_tp_prob}%</span>
                                        </div>
                                        <div style={{ height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
                                            <div style={{ height: '100%', borderRadius: 2, width: `${tt.all_tp_prob}%`,
                                                background: 'linear-gradient(90deg, #10b981, #818cf8)', transition: 'width 0.5s' }} />
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        );
                    })()}

                    {/* ═══ SIGNAL RISK METER + EXPIRY ═══ */}
                    <div style={{ display: 'flex', gap: 8, marginBottom: 10 }}>
                        {/* RISK METER */}
                        {sig.signalRiskMeter && (
                            <div style={{ flex: 1, padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                                <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 4 }}>🛡️ Risk Level</div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                    <div style={{ fontSize: 18, fontWeight: 800,
                                        color: sig.signalRiskMeter.level === 'Low' ? '#10b981' : sig.signalRiskMeter.level === 'Medium' ? '#f59e0b' : '#ef4444' }}>
                                        {sig.signalRiskMeter.level}
                                    </div>
                                    <div style={{ flex: 1 }}>
                                        <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
                                            <div style={{ height: '100%', borderRadius: 3, width: `${sig.signalRiskMeter.score}%`,
                                                background: sig.signalRiskMeter.score < 25 ? '#10b981' : sig.signalRiskMeter.score < 50 ? '#f59e0b' : '#ef4444',
                                                transition: 'width 0.5s' }} />
                                        </div>
                                        <div style={{ fontSize: 8, color: 'var(--color-text-muted)', marginTop: 2 }}>{sig.signalRiskMeter.score}/100</div>
                                    </div>
                                </div>
                                {sig.signalRiskMeter.factors.length > 0 && (
                                    <div style={{ marginTop: 4 }}>
                                        {sig.signalRiskMeter.factors.map((f, i) => (
                                            <div key={i} style={{ fontSize: 9, color: '#f59e0b', marginTop: 1 }}>⚠ {f}</div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        )}
                        {/* SIGNAL EXPIRATION */}
                        {sig.signalExpiry && (
                            <div style={{ width: 120, padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', textAlign: 'center' }}>
                                <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 4 }}>⏰ Expires In</div>
                                <div style={{ fontSize: 20, fontWeight: 800, color: '#818cf8' }}>{sig.signalExpiry.hours}h</div>
                                <div style={{ fontSize: 8, color: 'var(--color-text-muted)', marginTop: 2 }}>Auto-invalidates</div>
                            </div>
                        )}
                    </div>

                    {/* ═══ DERIVATIVES INTELLIGENCE ═══ */}
                    {(sig.fundingRate !== null || sig.orderbookImbalance || sig.whaleActivity || sig.liquidityTargets) && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>📡 Derivatives Intelligence</div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 6 }}>
                                {/* FUNDING RATE */}
                                {sig.fundingRate !== undefined && sig.fundingRate !== null && (
                                    <div style={{ padding: '6px 8px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Funding Rate</div>
                                        <div style={{ fontSize: 13, fontWeight: 700, color: sig.fundingRate > 0.001 ? '#ef4444' : sig.fundingRate < -0.001 ? '#10b981' : '#6b7280' }}>
                                            {sig.fundingRate > 0 ? '+' : ''}{(sig.fundingRate * 100).toFixed(4)}%
                                        </div>
                                        <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>{sig.fundingStatus || 'neutral'}</div>
                                    </div>
                                )}
                                {/* ORDERBOOK */}
                                {sig.orderbookImbalance && (
                                    <div style={{ padding: '6px 8px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Orderbook</div>
                                        <div style={{ fontSize: 13, fontWeight: 700, color: sig.orderbookImbalance.pressure.includes('buy') ? '#10b981' : sig.orderbookImbalance.pressure.includes('sell') ? '#ef4444' : '#6b7280' }}>
                                            {sig.orderbookImbalance.ratio.toFixed(2)}x {sig.orderbookImbalance.pressure.replace(/_/g, ' ')}
                                        </div>
                                        <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>
                                            {sig.orderbookImbalance.bid_wall ? '🟢 Bid wall' : ''} {sig.orderbookImbalance.ask_wall ? '🔴 Ask wall' : ''}
                                        </div>
                                    </div>
                                )}
                                {/* WHALE ACTIVITY */}
                                {sig.whaleActivity && (
                                    <div style={{ padding: '6px 8px', borderRadius: 6, background: 'rgba(139,92,246,0.08)', border: '1px solid rgba(139,92,246,0.15)' }}>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>🐳 Whale Activity</div>
                                        <div style={{ fontSize: 13, fontWeight: 700, color: '#8b5cf6' }}>
                                            {sig.whaleBehavior === 'accumulation' ? '🟢 Accumulating' : sig.whaleBehavior === 'distribution' ? '🔴 Distributing' : '🟡 Active'}
                                        </div>
                                    </div>
                                )}
                                {/* LIQUIDITY TARGETS */}
                                {sig.liquidityTargets && (
                                    <div style={{ padding: '6px 8px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                        <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>💧 Liquidity Pools</div>
                                        <div style={{ fontSize: 10, color: '#10b981' }}>Above: ${fp(sig.liquidityTargets.above)}</div>
                                        <div style={{ fontSize: 10, color: '#ef4444' }}>Below: ${fp(sig.liquidityTargets.below)}</div>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ LIQUIDATION CLUSTERS HEATMAP ═══ */}
                    {sig.liquidationClusters && (sig.liquidationClusters.long_liqs?.length > 0 || sig.liquidationClusters.short_liqs?.length > 0) && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>🔥 Liquidation Clusters</div>
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                                {/* LONG LIQUIDATIONS (below price) */}
                                <div style={{ padding: '8px 10px', borderRadius: 6, background: 'rgba(239,68,68,0.06)', border: '1px solid rgba(239,68,68,0.12)' }}>
                                    <div style={{ fontSize: 9, fontWeight: 600, color: '#ef4444', marginBottom: 6 }}>🔴 Long Liquidation Zones</div>
                                    {sig.liquidationClusters.long_liqs.filter((_: unknown, i: number) => [1, 2, 3].includes(i)).map((liq: { leverage: number; price: number; distance_pct: number }, i: number) => (
                                        <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 3 }}>
                                            <span style={{ fontSize: 9, color: 'var(--color-text-muted)', width: 30 }}>{liq.leverage}x</span>
                                            <div style={{ flex: 1, height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.06)', margin: '0 4px', overflow: 'hidden' }}>
                                                <div style={{ height: '100%', borderRadius: 2, width: `${Math.min(100, 100 - liq.distance_pct * 5)}%`,
                                                    background: `rgba(239,68,68,${0.3 + liq.leverage / 150})` }} />
                                            </div>
                                            <span style={{ fontSize: 9, fontWeight: 600, color: '#ef4444', width: 65, textAlign: 'right' }}>${fp(liq.price)}</span>
                                        </div>
                                    ))}
                                </div>
                                {/* SHORT LIQUIDATIONS (above price) */}
                                <div style={{ padding: '8px 10px', borderRadius: 6, background: 'rgba(16,185,129,0.06)', border: '1px solid rgba(16,185,129,0.12)' }}>
                                    <div style={{ fontSize: 9, fontWeight: 600, color: '#10b981', marginBottom: 6 }}>🟢 Short Liquidation Zones</div>
                                    {sig.liquidationClusters.short_liqs.filter((_: unknown, i: number) => [1, 2, 3].includes(i)).map((liq: { leverage: number; price: number; distance_pct: number }, i: number) => (
                                        <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 3 }}>
                                            <span style={{ fontSize: 9, color: 'var(--color-text-muted)', width: 30 }}>{liq.leverage}x</span>
                                            <div style={{ flex: 1, height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.06)', margin: '0 4px', overflow: 'hidden' }}>
                                                <div style={{ height: '100%', borderRadius: 2, width: `${Math.min(100, 100 - liq.distance_pct * 5)}%`,
                                                    background: `rgba(16,185,129,${0.3 + liq.leverage / 150})` }} />
                                            </div>
                                            <span style={{ fontSize: 9, fontWeight: 600, color: '#10b981', width: 65, textAlign: 'right' }}>${fp(liq.price)}</span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                            {sig.liquidationClusters.nearest_long_liq && sig.liquidationClusters.nearest_short_liq && (
                                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 4, fontSize: 9, color: 'var(--color-text-muted)' }}>
                                    <span>⚡ Nearest Long Liq: <b style={{ color: '#ef4444' }}>${fp(sig.liquidationClusters.nearest_long_liq)}</b></span>
                                    <span>⚡ Nearest Short Liq: <b style={{ color: '#10b981' }}>${fp(sig.liquidationClusters.nearest_short_liq)}</b></span>
                                </div>
                            )}
                        </div>
                    )}

                    {/* ═══ DEEP ORDERBOOK ANALYSIS ═══ */}
                    {sig.deepOrderbook && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>📕 Deep Orderbook (500 Levels)</div>
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                                <div style={{ padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Bid Volume (Support)</div>
                                    <div style={{ fontSize: 14, fontWeight: 700, color: '#10b981' }}>${(sig.deepOrderbook.bid_volume_usd / 1e6).toFixed(1)}M</div>
                                </div>
                                <div style={{ padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Ask Volume (Resistance)</div>
                                    <div style={{ fontSize: 14, fontWeight: 700, color: '#ef4444' }}>${(sig.deepOrderbook.ask_volume_usd / 1e6).toFixed(1)}M</div>
                                </div>
                            </div>
                            {/* Imbalance Bar */}
                            <div style={{ marginTop: 6 }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 9, color: 'var(--color-text-muted)', marginBottom: 2 }}>
                                    <span>Buyers</span>
                                    <span style={{ fontWeight: 700, color: sig.deepOrderbook.pressure.includes('buy') ? '#10b981' : sig.deepOrderbook.pressure.includes('sell') ? '#ef4444' : '#6b7280' }}>
                                        {sig.deepOrderbook.ratio.toFixed(2)}x {sig.deepOrderbook.pressure.replace(/_/g, ' ')}
                                    </span>
                                    <span>Sellers</span>
                                </div>
                                <div style={{ height: 8, borderRadius: 4, display: 'flex', overflow: 'hidden', background: 'rgba(255,255,255,0.06)' }}>
                                    <div style={{ width: `${Math.min(85, sig.deepOrderbook.ratio / (sig.deepOrderbook.ratio + 1) * 100)}%`, background: 'linear-gradient(90deg, #10b981, #059669)', borderRadius: '4px 0 0 4px', transition: 'width 0.5s' }} />
                                    <div style={{ flex: 1, background: 'linear-gradient(90deg, #dc2626, #ef4444)', borderRadius: '0 4px 4px 0' }} />
                                </div>
                            </div>
                            {/* Whale Walls */}
                            {(sig.deepOrderbook.bid_walls.length > 0 || sig.deepOrderbook.ask_walls.length > 0) && (
                                <div style={{ marginTop: 6, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                                    {sig.deepOrderbook.bid_walls.length > 0 && (
                                        <div style={{ padding: '4px 8px', borderRadius: 4, background: 'rgba(16,185,129,0.08)' }}>
                                            <div style={{ fontSize: 8, color: '#10b981', fontWeight: 700, marginBottom: 2 }}>🟢 Bid Walls (Support)</div>
                                            {sig.deepOrderbook.bid_walls.slice(0, 2).map((w: { price: number; usd: number }, i: number) => (
                                                <div key={i} style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>
                                                    ${fp(w.price)} — <b style={{ color: '#10b981' }}>${(w.usd / 1000).toFixed(0)}K</b>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                    {sig.deepOrderbook.ask_walls.length > 0 && (
                                        <div style={{ padding: '4px 8px', borderRadius: 4, background: 'rgba(239,68,68,0.08)' }}>
                                            <div style={{ fontSize: 8, color: '#ef4444', fontWeight: 700, marginBottom: 2 }}>🔴 Ask Walls (Resistance)</div>
                                            {sig.deepOrderbook.ask_walls.slice(0, 2).map((w: { price: number; usd: number }, i: number) => (
                                                <div key={i} style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>
                                                    ${fp(w.price)} — <b style={{ color: '#ef4444' }}>${(w.usd / 1000).toFixed(0)}K</b>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    )}

                    {/* ═══ VOLATILITY BREAKOUT DETECTOR ═══ */}
                    {sig.volatilityBreakout && (
                        <div style={{ marginBottom: 10, padding: '10px 12px', borderRadius: 8,
                            background: sig.volatilityBreakout.squeeze
                                ? 'linear-gradient(135deg, rgba(245,158,11,0.08), rgba(239,68,68,0.08))'
                                : 'rgba(255,255,255,0.03)',
                            border: sig.volatilityBreakout.squeeze ? '1px solid rgba(245,158,11,0.15)' : '1px solid rgba(255,255,255,0.06)',
                            position: 'relative', overflow: 'hidden'
                        }}>
                            {sig.volatilityBreakout.squeeze && (
                                <div style={{ position: 'absolute', top: 0, right: 0, padding: '2px 8px', borderRadius: '0 8px 0 6px',
                                    background: 'rgba(245,158,11,0.25)', fontSize: 8, fontWeight: 800, color: '#f59e0b', letterSpacing: 1 }}>
                                    ⚡ SQUEEZE ACTIVE
                                </div>
                            )}
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>
                                💥 Volatility Breakout {sig.volatilityBreakout.squeeze ? 'IMMINENT' : 'Monitor'}
                            </div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6, marginBottom: 6 }}>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Breakout Prob</div>
                                    <div style={{ fontSize: 18, fontWeight: 800, color: sig.volatilityBreakout.breakout_prob > 60 ? '#f59e0b' : sig.volatilityBreakout.breakout_prob > 30 ? '#06b6d4' : '#6b7280' }}>
                                        {sig.volatilityBreakout.breakout_prob}%
                                    </div>
                                </div>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Expected Move</div>
                                    <div style={{ fontSize: 18, fontWeight: 800, color: '#818cf8' }}>
                                        {sig.volatilityBreakout.expected_move_pct}%
                                    </div>
                                </div>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Direction</div>
                                    <div style={{ fontSize: 14, fontWeight: 800, marginTop: 2,
                                        color: sig.volatilityBreakout.direction_bias === 'bullish' ? '#10b981' : sig.volatilityBreakout.direction_bias === 'bearish' ? '#ef4444' : '#6b7280' }}>
                                        {sig.volatilityBreakout.direction_bias === 'bullish' ? '🟢 Bull' : sig.volatilityBreakout.direction_bias === 'bearish' ? '🔴 Bear' : '⚪ Neutral'}
                                    </div>
                                </div>
                            </div>
                            {/* Probability bar */}
                            <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
                                <div style={{ height: '100%', borderRadius: 3, width: `${sig.volatilityBreakout.breakout_prob}%`,
                                    background: sig.volatilityBreakout.breakout_prob > 60 ? 'linear-gradient(90deg, #f59e0b, #ef4444)' :
                                        sig.volatilityBreakout.breakout_prob > 30 ? 'linear-gradient(90deg, #06b6d4, #818cf8)' : '#6b7280',
                                    transition: 'width 0.5s' }} />
                            </div>
                            {sig.volatilityBreakout.squeeze && sig.volatilityBreakout.squeeze_duration > 0 && (
                                <div style={{ marginTop: 4, fontSize: 9, color: '#f59e0b' }}>
                                    🔥 Squeeze active for {sig.volatilityBreakout.squeeze_duration} candles — Breakout expected within ~{sig.volatilityBreakout.est_breakout_bars} candles
                                </div>
                            )}
                        </div>
                    )}

                    {/* ═══ SIGNAL RELIABILITY SCORE ═══ */}
                    {sig.signalReliability?.available && (
                        <div style={{ marginBottom: 10, padding: '8px 12px', borderRadius: 8, background: 'linear-gradient(135deg, rgba(99,102,241,0.08), rgba(139,92,246,0.08))', border: '1px solid rgba(99,102,241,0.15)' }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 4, color: '#c7d2fe' }}>⭐ Historical Reliability Score</div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div>
                                    <span style={{ fontSize: 20, fontWeight: 800, color: sig.signalReliability.win_rate >= 60 ? '#10b981' : sig.signalReliability.win_rate >= 50 ? '#f59e0b' : '#ef4444' }}>
                                        {sig.signalReliability.win_rate}%
                                    </span>
                                    <span style={{ fontSize: 10, color: 'var(--color-text-muted)', marginLeft: 6 }}>Win Rate</span>
                                </div>
                                <div style={{ textAlign: 'right' }}>
                                    <div style={{ fontSize: 11, fontWeight: 600 }}>Avg R:R {sig.signalReliability.avg_rr}</div>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>{sig.signalReliability.trades_tested} trades tested</div>
                                </div>
                            </div>
                        </div>
                    )}
                    <div style={{ display: 'flex', gap: 8, marginBottom: 10 }}>
                        {sig.entryZone && (
                            <div style={{ flex: 1, padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 4 }}>📍 Entry Zone</div>
                                <div style={{ fontSize: 12, fontWeight: 600 }}>${fp(sig.entryZone.low)} – ${fp(sig.entryZone.high)}</div>
                            </div>
                        )}
                        {sig.expectedMove && (
                            <div style={{ flex: 1, padding: '8px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                                <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 4 }}>📈 Expected Move</div>
                                <div style={{ display: 'flex', gap: 8, fontSize: 11 }}>
                                    <span>1h: <b style={{ color: '#f59e0b' }}>{sig.expectedMove['1h']}%</b></span>
                                    <span>4h: <b style={{ color: '#06b6d4' }}>{sig.expectedMove['4h']}%</b></span>
                                    <span>1d: <b style={{ color: '#818cf8' }}>{sig.expectedMove['1d']}%</b></span>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* KEY REASONS (enhanced summary) */}
                    {sig.keyReasons && sig.keyReasons.length > 0 && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>🧠 AI Reasoning</div>
                            {sig.keyReasons.map((r, i) => <div key={i} style={{ fontSize: 12, padding: '3px 0', color: 'var(--color-text)' }}>{r}</div>)}
                        </div>
                    )}
                    {/* Fallback to old reasoning */}
                    {(!sig.keyReasons || sig.keyReasons.length === 0) && sig.reasoning.length > 0 && (
                        <div style={{ marginBottom: 10 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>AI Reasoning</div>
                            {sig.reasoning.map((r, i) => <div key={i} style={{ fontSize: 12, padding: '3px 0', color: 'var(--color-text)' }}>{r}</div>)}
                        </div>
                    )}

                    {/* RISK WARNINGS */}
                    {sig.riskWarnings && sig.riskWarnings.length > 0 && (
                        <div style={{ marginBottom: 10 }}>
                            {sig.riskWarnings.map((w, i) => (
                                <div key={i} style={{ padding: '5px 8px', borderRadius: 6, background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.15)', fontSize: 11, color: '#f59e0b', marginBottom: 4 }}>{w}</div>
                            ))}
                        </div>
                    )}

                    {sig.indicators.length > 0 && (
                        <div>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", color: "var(--color-text-muted)" }}>Indicator Breakdown</div>
                            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 6 }}>
                                {sig.indicators.map((ind, i) => (
                                    <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "4px 8px", borderRadius: 6, background: "rgba(255,255,255,0.03)" }}>
                                        <span>{ind.name}</span>
                                        <span style={{ fontWeight: 600, color: ind.signal === "bullish" ? "#10b981" : ind.signal === "bearish" ? "#ef4444" : "var(--color-text-muted)" }}>
                                            {typeof ind.value === "number" ? ind.value.toFixed(4) : ind.value} ({ind.signal})
                                        </span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                    {ml && ml.ensembleAccuracy > 0 && (
                        <div style={{ marginTop: 10, display: "flex", gap: 12, flexWrap: "wrap", padding: "8px 10px", background: "rgba(255,255,255,0.03)", borderRadius: 6 }}>
                            <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Walk-Forward (out-of-sample)</div>
                            <div style={{ fontSize: 11 }}>📊 WF: <b style={{ color: "#10b981" }}>{pct(ml.ensembleAccuracy)}</b></div>
                            <div style={{ fontSize: 11 }}>🏷️ Training: <b style={{ color: "#818cf8" }}>{ml.trainingData?.method || 'triple_barrier'}</b></div>
                        </div>
                    )}

                    {/* ★ EXPECTED VALUE + KELLY SIZING (expanded) ★ */}
                    {sig.expectedValue !== undefined && sig.expectedValue !== 0 && (
                        <div style={{ marginTop: 10, padding: '8px 10px', borderRadius: 6, background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.12)' }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>💰 Expected Value Analysis</div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                                <div style={{ textAlign: 'center', padding: '4px 0', borderRadius: 4, background: 'rgba(255,255,255,0.03)' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>EV (TP1)</div>
                                    <div style={{ fontSize: 16, fontWeight: 800, color: sig.expectedValue > 0 ? '#10b981' : '#ef4444' }}>
                                        {sig.evRMultiple !== undefined && sig.evRMultiple > 0 ? '+' : ''}{sig.evRMultiple?.toFixed(2) || '0'}R
                                    </div>
                                </div>
                                <div style={{ textAlign: 'center', padding: '4px 0', borderRadius: 4, background: 'rgba(255,255,255,0.03)' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>EV (Weighted)</div>
                                    <div style={{ fontSize: 16, fontWeight: 800, color: (sig.evWeighted ?? 0) > 0 ? '#10b981' : '#ef4444' }}>
                                        {(sig.evWeighted ?? 0) > 0 ? '+' : ''}{sig.evWeighted?.toFixed(3) || '0'}R
                                    </div>
                                </div>
                                <div style={{ textAlign: 'center', padding: '4px 0', borderRadius: 4, background: 'rgba(255,255,255,0.03)' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Verdict</div>
                                    <div style={{ fontSize: 14, fontWeight: 800, color: sig.expectedValue > 0.3 ? '#10b981' : sig.expectedValue > 0 ? '#f59e0b' : '#ef4444' }}>
                                        {sig.expectedValue > 0.3 ? '✅ TRADE' : sig.expectedValue > 0 ? '⚡ EDGE' : '❌ SKIP'}
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* ★ KELLY POSITION SIZING (expanded) ★ */}
                    {sig.positionSizing && sig.positionSizing.kelly_half > 0 && (
                        <div style={{ marginTop: 10, padding: '8px 10px', borderRadius: 6, background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.12)' }}>
                            <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>📐 Kelly Criterion Sizing</div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>½ Kelly</div>
                                    <div style={{ fontSize: 14, fontWeight: 800, color: '#f59e0b' }}>{sig.positionSizing.recommended_pct}%</div>
                                </div>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Vol Scale</div>
                                    <div style={{ fontSize: 14, fontWeight: 800, color: sig.positionSizing.vol_scale_factor < 0.7 ? '#ef4444' : '#10b981' }}>{sig.positionSizing.vol_scale_factor}x</div>
                                </div>
                                <div style={{ textAlign: 'center' }}>
                                    <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>$10k Size</div>
                                    <div style={{ fontSize: 14, fontWeight: 800, color: '#818cf8' }}>${sig.positionSizing.recommended_size_10k}</div>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

// ============================================================
// DETAIL PANEL (right sidebar)
// ============================================================
function DetailPanel({ sig, onClose }: { sig: MLSignal; onClose: () => void }) {
    const dir = DIR[sig.direction] || DIR.HOLD;
    const ml = sig.mlData;
    return (
        <div style={{ ...CARD, position: "sticky", top: 20, maxHeight: "80vh", overflowY: "auto" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                <h3 style={{ fontSize: 18, fontWeight: 700 }}>{sig.coin}/USDT</h3>
                <button onClick={onClose} style={{ background: "none", border: "none", color: "var(--color-text-muted)", cursor: "pointer", fontSize: 18 }}>✕</button>
            </div>

            {/* Signal Header */}
            <div style={{ textAlign: "center", padding: "12px 0" }}>
                <div style={{ display: "flex", justifyContent: "center", gap: 8, alignItems: "center" }}>
                    <div style={{ display: "inline-block", padding: "6px 20px", borderRadius: 10, background: dir.bg, color: "#fff", fontWeight: 800, fontSize: 16 }}>{dir.label}</div>
                    {sig.tradeGrade && sig.tradeGrade !== 'N/A' && (
                        <div style={{ padding: '5px 12px', borderRadius: 8, background: sig.tradeGrade.startsWith('A') ? 'rgba(16,185,129,0.12)' : 'rgba(99,102,241,0.12)', border: `1px solid ${sig.tradeGrade.startsWith('A') ? '#10b98130' : '#818cf830'}`, fontWeight: 800, fontSize: 14, color: sig.tradeGrade.startsWith('A') ? '#10b981' : '#818cf8' }}>
                            {sig.tradeGrade}
                        </div>
                    )}
                </div>
                <div style={{ fontSize: 36, fontWeight: 800, marginTop: 6, color: dir.color }}>{sig.confidence}%</div>
                <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Confidence (agreement × strength × accuracy)</div>
                {/* EV in Detail Panel */}
                {sig.expectedValue !== undefined && sig.expectedValue !== 0 && (
                    <div style={{ marginTop: 6, display: 'flex', justifyContent: 'center', gap: 12 }}>
                        <div style={{ padding: '3px 10px', borderRadius: 6, fontSize: 11, fontWeight: 800,
                            background: sig.expectedValue > 0 ? 'rgba(16,185,129,0.12)' : 'rgba(239,68,68,0.12)',
                            color: sig.expectedValue > 0 ? '#10b981' : '#ef4444' }}>
                            EV: {sig.evRMultiple !== undefined && sig.evRMultiple > 0 ? '+' : ''}{sig.evRMultiple?.toFixed(2)}R
                        </div>
                        {sig.signalRank !== undefined && sig.signalRank > 0 && (
                            <div style={{ padding: '3px 10px', borderRadius: 6, fontSize: 11, fontWeight: 800, background: 'rgba(99,102,241,0.12)', color: '#818cf8' }}>
                                Rank: {sig.signalRank.toFixed(0)}
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Signal Strength Bar */}
            {sig.signalStrength !== undefined && sig.signalStrength > 0 && (
                <div style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, marginBottom: 4 }}>
                        <span style={{ color: 'var(--color-text-muted)' }}>Signal Strength</span>
                        <span style={{ fontWeight: 700, color: sig.signalStrength >= 70 ? '#10b981' : sig.signalStrength >= 40 ? '#f59e0b' : '#ef4444' }}>{sig.signalStrength}%</span>
                    </div>
                    <div style={{ height: 8, borderRadius: 4, background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
                        <div style={{ height: '100%', borderRadius: 4, width: `${sig.signalStrength}%`, background: `linear-gradient(90deg, ${sig.signalStrength >= 70 ? '#10b981' : sig.signalStrength >= 40 ? '#f59e0b' : '#ef4444'}, ${sig.signalStrength >= 70 ? '#34d399' : sig.signalStrength >= 40 ? '#facc15' : '#f87171'})`, transition: 'width 0.5s' }} />
                    </div>
                </div>
            )}

            {/* Entry Zone */}
            {sig.entryZone && (
                <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 8, padding: '8px 12px', marginBottom: 8 }}>
                    <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 4 }}>📍 ENTRY ZONE</div>
                    <div style={{ fontSize: 14, fontWeight: 700, color: '#fff' }}>${fp(sig.entryZone.low)} – ${fp(sig.entryZone.high)}</div>
                </div>
            )}

            {/* Price Levels with TP Probability */}
            <div style={{ background: "rgba(255,255,255,0.03)", borderRadius: 8, padding: 12, marginBottom: 12 }}>
                {[
                    { label: "Stop Loss", value: sig.stopLoss, color: "#ef4444", prob: sig.tpProbabilities?.sl_hit },
                    { label: "TP1 (1.5:1)", value: sig.takeProfit1, color: "#10b981", prob: sig.tpProbabilities?.tp1 },
                    { label: "TP2 (2.5:1)", value: sig.takeProfit2, color: "#06b6d4", prob: sig.tpProbabilities?.tp2 },
                    { label: "TP3 (4:1)", value: sig.takeProfit3, color: "#818cf8", prob: sig.tpProbabilities?.tp3 },
                ].map((p, i) => (
                    <div key={i} style={{ display: "flex", justifyContent: "space-between", alignItems: 'center', padding: "5px 0", borderBottom: i < 3 ? "1px solid var(--color-border)" : "none" }}>
                        <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{p.label}</span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span style={{ fontSize: 12, fontWeight: 700, color: p.color }}>${fp(p.value)}</span>
                            {p.prob !== undefined && (
                                <span style={{ fontSize: 10, fontWeight: 600, color: p.color, opacity: 0.8 }}>({p.prob}%)</span>
                            )}
                        </div>
                    </div>
                ))}
            </div>

            {/* Multi-TF Alignment */}
            {sig.timeframeBreakdown && sig.timeframeBreakdown.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                    <div style={{ fontSize: 10, fontWeight: 700, marginBottom: 6, textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>📊 Timeframe Alignment: {sig.tfAlignment}</div>
                    <div style={{ display: 'flex', gap: 4 }}>
                        {sig.timeframeBreakdown.map((t, i) => (
                            <div key={i} style={{ flex: 1, textAlign: 'center', padding: '4px', borderRadius: 4, background: t.trend === 'bullish' ? 'rgba(16,185,129,0.1)' : t.trend === 'bearish' ? 'rgba(239,68,68,0.1)' : 'rgba(255,255,255,0.03)' }}>
                                <div style={{ fontSize: 9, fontWeight: 700, color: 'var(--color-text-muted)' }}>{t.tf}</div>
                                <div style={{ fontSize: 11, fontWeight: 700, color: t.trend === 'bullish' ? '#10b981' : t.trend === 'bearish' ? '#ef4444' : '#6b7280' }}>
                                    {t.trend === 'bullish' ? '▲' : t.trend === 'bearish' ? '▼' : '—'}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Expected Move */}
            {sig.expectedMove && (
                <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 8, padding: '8px 12px', marginBottom: 12 }}>
                    <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 6 }}>📈 EXPECTED MOVE</div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        {[{tf: '1h', val: sig.expectedMove['1h']}, {tf: '4h', val: sig.expectedMove['4h']}, {tf: '1d', val: sig.expectedMove['1d']}].map((m, i) => (
                            <div key={i} style={{ textAlign: 'center' }}>
                                <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>{m.tf}</div>
                                <div style={{ fontSize: 14, fontWeight: 700, color: '#f59e0b' }}>{m.val}%</div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Market Regime */}
            {sig.regimeDisplay && (
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 10px', borderRadius: 6, background: 'rgba(255,255,255,0.03)', marginBottom: 12, fontSize: 11 }}>
                    <span style={{ color: 'var(--color-text-muted)' }}>Market Regime</span>
                    <span style={{ fontWeight: 700, color: sig.regimeDisplay.includes('UP') ? '#10b981' : sig.regimeDisplay.includes('DOWN') ? '#ef4444' : '#f59e0b' }}>
                        {sig.regimeDisplay} ({sig.regimeConfidence})
                    </span>
                </div>
            )}

            {/* Risk Warnings */}
            {sig.riskWarnings && sig.riskWarnings.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                    {sig.riskWarnings.map((w, i) => (
                        <div key={i} style={{ padding: '5px 8px', borderRadius: 6, background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.15)', fontSize: 10, color: '#f59e0b', marginBottom: 3 }}>{w}</div>
                    ))}
                </div>
            )}

            {/* Signal Type + Duration */}
            {(sig.signalType || sig.tradeDuration) && (
                <div style={{ display: 'flex', gap: 6, marginBottom: 12 }}>
                    {sig.signalType && (
                        <div style={{ flex: 1, textAlign: 'center', padding: '5px 8px', borderRadius: 6, background: sig.signalType === 'trend-following' ? 'rgba(16,185,129,0.08)' : sig.signalType === 'counter-trend' ? 'rgba(239,68,68,0.08)' : 'rgba(245,158,11,0.08)', border: `1px solid ${sig.signalType === 'trend-following' ? 'rgba(16,185,129,0.2)' : sig.signalType === 'counter-trend' ? 'rgba(239,68,68,0.2)' : 'rgba(245,158,11,0.2)'}` }}>
                            <div style={{ fontSize: 9, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Type</div>
                            <div style={{ fontSize: 11, fontWeight: 700, color: sig.signalType === 'trend-following' ? '#10b981' : sig.signalType === 'counter-trend' ? '#ef4444' : '#f59e0b' }}>{sig.signalType}</div>
                        </div>
                    )}
                    {sig.tradeDuration && (
                        <div style={{ flex: 1, textAlign: 'center', padding: '5px 8px', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                            <div style={{ fontSize: 9, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Duration</div>
                            <div style={{ fontSize: 11, fontWeight: 700, color: '#818cf8' }}>⏱️ {sig.tradeDuration}</div>
                        </div>
                    )}
                </div>
            )}

            {/* LIVE DERIVATIVES DATA */}
            {(sig.orderbookImbalance || sig.longShortRatio || sig.fundingStatus || sig.openInterest) && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>📡 Live Derivatives Data</div>
                    
                    {/* Orderbook Imbalance */}
                    {sig.orderbookImbalance && (
                        <div style={{ marginBottom: 6 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, marginBottom: 2 }}>
                                <span style={{ color: 'var(--color-text-muted)' }}>Orderbook</span>
                                <span style={{ fontWeight: 600, color: sig.orderbookImbalance.ratio > 1.2 ? '#10b981' : sig.orderbookImbalance.ratio < 0.83 ? '#ef4444' : 'var(--color-text)' }}>
                                    {sig.orderbookImbalance.ratio}x ({sig.orderbookImbalance.pressure})
                                </span>
                            </div>
                            <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden', display: 'flex' }}>
                                <div style={{ height: '100%', width: `${sig.orderbookImbalance.ratio / (sig.orderbookImbalance.ratio + 1) * 100}%`, background: '#10b981' }} />
                                <div style={{ height: '100%', flex: 1, background: '#ef4444' }} />
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 8, color: 'var(--color-text-muted)', marginTop: 1 }}>
                                <span>Bids</span><span>Asks</span>
                            </div>
                        </div>
                    )}
                    
                    {/* Long/Short Ratio */}
                    {sig.longShortRatio && (
                        <div style={{ marginBottom: 6 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, marginBottom: 2 }}>
                                <span style={{ color: 'var(--color-text-muted)' }}>Long/Short</span>
                                <span style={{ fontWeight: 600, color: sig.longShortRatio.crowded === 'longs' ? '#ef4444' : sig.longShortRatio.crowded === 'shorts' ? '#10b981' : 'var(--color-text)' }}>
                                    {sig.longShortRatio.long_pct}% / {sig.longShortRatio.short_pct}%
                                </span>
                            </div>
                            <div style={{ height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden', display: 'flex' }}>
                                <div style={{ height: '100%', width: `${sig.longShortRatio.long_pct}%`, background: '#10b981', borderRadius: '3px 0 0 3px' }} />
                                <div style={{ height: '100%', width: `${sig.longShortRatio.short_pct}%`, background: '#ef4444', borderRadius: '0 3px 3px 0' }} />
                            </div>
                        </div>
                    )}
                    
                    {/* Funding + OI Row */}
                    <div style={{ display: 'flex', gap: 8, fontSize: 10 }}>
                        {sig.fundingStatus && (
                            <div style={{ flex: 1 }}>
                                <span style={{ color: 'var(--color-text-muted)' }}>Funding: </span>
                                <span style={{ fontWeight: 600, color: sig.fundingStatus.includes('overheated') ? '#ef4444' : sig.fundingStatus.includes('neutral') ? 'var(--color-text)' : '#f59e0b' }}>
                                    {sig.fundingRate != null ? `${(sig.fundingRate * 100).toFixed(4)}%` : 'N/A'}
                                </span>
                            </div>
                        )}
                        {sig.openInterest && (
                            <div style={{ flex: 1 }}>
                                <span style={{ color: 'var(--color-text-muted)' }}>OI 1h: </span>
                                <span style={{ fontWeight: 600, color: sig.openInterest.change_1h_pct > 1 ? '#10b981' : sig.openInterest.change_1h_pct < -1 ? '#ef4444' : 'var(--color-text)' }}>
                                    {sig.openInterest.change_1h_pct > 0 ? '+' : ''}{sig.openInterest.change_1h_pct}%
                                </span>
                            </div>
                        )}
                    </div>
                    
                    {/* Whale Activity */}
                    {sig.whaleActivity && (
                        <div style={{ marginTop: 4, fontSize: 10, color: '#f59e0b', fontWeight: 600 }}>🐳 Whale activity detected</div>
                    )}

                    {/* Market Structure */}
                    {sig.marketStructure && sig.marketStructure.structure !== 'unknown' && (
                        <div style={{ marginTop: 4, fontSize: 10, display: 'flex', justifyContent: 'space-between' }}>
                            <span style={{ color: 'var(--color-text-muted)' }}>Structure:</span>
                            <span style={{ fontWeight: 600, color: sig.marketStructure.structure === 'uptrend' ? '#10b981' : sig.marketStructure.structure === 'downtrend' ? '#ef4444' : '#f59e0b' }}>
                                {sig.marketStructure.structure} (BOS: {sig.marketStructure.last_bos})
                            </span>
                        </div>
                    )}
                </div>
            )}

            {/* ★ META-MODEL SUCCESS PROBABILITY ★ */}
            {sig.metaSuccessProb !== undefined && sig.metaSuccessProb > 0 && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>🎯 Meta-Model Trade Filter</div>
                    <div style={{ display: 'flex', gap: 8 }}>
                        <div style={{ flex: 1, textAlign: 'center', padding: '6px 0', borderRadius: 6, background: sig.metaSuccessProb >= 70 ? 'rgba(16,185,129,0.1)' : sig.metaSuccessProb >= 55 ? 'rgba(245,158,11,0.1)' : 'rgba(239,68,68,0.1)' }}>
                            <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Success Probability</div>
                            <div style={{ fontSize: 18, fontWeight: 800, color: sig.metaSuccessProb >= 70 ? '#10b981' : sig.metaSuccessProb >= 55 ? '#f59e0b' : '#ef4444' }}>
                                {sig.metaSuccessProb.toFixed(0)}%
                            </div>
                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>
                                {sig.metaSuccessProb >= 70 ? 'TRADE' : sig.metaSuccessProb >= 55 ? 'CAUTIOUS' : 'NO TRADE'}
                            </div>
                        </div>
                        <div style={{ flex: 1, textAlign: 'center', padding: '6px 0', borderRadius: 6, background: 'rgba(99,102,241,0.08)' }}>
                            <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Quality Score</div>
                            <div style={{ fontSize: 18, fontWeight: 800, color: '#818cf8' }}>
                                {sig.tradeQualityScore?.toFixed(0) || 0}
                            </div>
                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>/ 100</div>
                        </div>
                        {/* Expected Value in detail panel */}
                        {sig.expectedValue !== undefined && sig.expectedValue !== 0 && (
                            <div style={{ flex: 1, textAlign: 'center', padding: '6px 0', borderRadius: 6, background: sig.expectedValue > 0 ? 'rgba(16,185,129,0.08)' : 'rgba(239,68,68,0.08)' }}>
                                <div style={{ fontSize: 9, color: 'var(--color-text-muted)' }}>Expected Value</div>
                                <div style={{ fontSize: 18, fontWeight: 800, color: sig.expectedValue > 0 ? '#10b981' : '#ef4444' }}>
                                    {sig.evRMultiple !== undefined && sig.evRMultiple > 0 ? '+' : ''}{sig.evRMultiple?.toFixed(2) || '0'}R
                                </div>
                                <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>per trade</div>
                            </div>
                        )}
                    </div>
                    {/* Progress bar */}
                    <div style={{ marginTop: 6, height: 5, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${sig.metaSuccessProb}%`, borderRadius: 3, background: `linear-gradient(90deg, ${sig.metaSuccessProb >= 70 ? '#10b981' : sig.metaSuccessProb >= 55 ? '#f59e0b' : '#ef4444'}, ${sig.metaSuccessProb >= 70 ? '#34d399' : sig.metaSuccessProb >= 55 ? '#fbbf24' : '#f87171'})`, transition: 'width 0.5s' }} />
                    </div>
                </div>
            )}

            {/* ★ KELLY POSITION SIZING (detail panel) ★ */}
            {sig.positionSizing && sig.positionSizing.kelly_half > 0 && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>📐 Optimal Position Sizing</div>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 }}>
                        {[
                            { label: 'Full Kelly', val: `${(sig.positionSizing.kelly_fraction * 100).toFixed(1)}%`, color: '#818cf8' },
                            { label: '½ Kelly (rec)', val: `${sig.positionSizing.recommended_pct}%`, color: '#f59e0b' },
                            { label: 'Vol Factor', val: `${sig.positionSizing.vol_scale_factor}x`, color: sig.positionSizing.vol_scale_factor < 0.7 ? '#ef4444' : '#10b981' },
                            { label: '$10k Position', val: `$${sig.positionSizing.recommended_size_10k}`, color: '#818cf8' },
                            { label: 'Max Exposure', val: `${sig.positionSizing.max_portfolio_exposure}%`, color: '#f59e0b' },
                            { label: 'Risk Budget', val: sig.positionSizing.recommended_pct > 3 ? '⚠️ HIGH' : '✅ SAFE', color: sig.positionSizing.recommended_pct > 3 ? '#ef4444' : '#10b981' },
                        ].map((s, i) => (
                            <div key={i} style={{ textAlign: 'center', padding: '4px 0', borderRadius: 4, background: 'rgba(255,255,255,0.03)' }}>
                                <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>{s.label}</div>
                                <div style={{ fontSize: 13, fontWeight: 800, color: s.color }}>{s.val}</div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* ★ PERFORMANCE METRICS (detail panel) ★ */}
            {sig.performanceMetrics && sig.performanceMetrics.win_rate > 0 && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>📊 Performance Metrics</div>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 }}>
                        {[
                            { label: 'Win Rate', val: `${sig.performanceMetrics.win_rate.toFixed(1)}%`, color: sig.performanceMetrics.win_rate > 50 ? '#10b981' : '#ef4444' },
                            { label: 'Profit Factor', val: sig.performanceMetrics.profit_factor.toFixed(2), color: sig.performanceMetrics.profit_factor > 1 ? '#10b981' : '#ef4444' },
                            { label: 'Sharpe', val: sig.performanceMetrics.sharpe_ratio.toFixed(2), color: sig.performanceMetrics.sharpe_ratio > 1 ? '#10b981' : '#f59e0b' },
                            { label: 'Expectancy', val: `${sig.performanceMetrics.expectancy_r > 0 ? '+' : ''}${sig.performanceMetrics.expectancy_r.toFixed(3)}R`, color: sig.performanceMetrics.expectancy_r > 0 ? '#10b981' : '#ef4444' },
                            { label: 'Max DD', val: `-${sig.performanceMetrics.max_drawdown.toFixed(1)}%`, color: '#ef4444' },
                            { label: 'Avg R', val: `${sig.performanceMetrics.avg_r_multiple > 0 ? '+' : ''}${sig.performanceMetrics.avg_r_multiple.toFixed(3)}`, color: sig.performanceMetrics.avg_r_multiple > 0 ? '#10b981' : '#ef4444' },
                        ].map((s, i) => (
                            <div key={i} style={{ textAlign: 'center', padding: '4px 0', borderRadius: 4, background: 'rgba(255,255,255,0.03)' }}>
                                <div style={{ fontSize: 8, color: 'var(--color-text-muted)' }}>{s.label}</div>
                                <div style={{ fontSize: 13, fontWeight: 800, color: s.color }}>{s.val}</div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* ★ LIQUIDITY TARGETS ★ */}
            {sig.liquidityTargets && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>💧 Liquidity Targets</div>
                    <div style={{ display: 'flex', gap: 8, fontSize: 10 }}>
                        <div style={{ flex: 1, padding: '4px 6px', borderRadius: 4, background: 'rgba(239,68,68,0.06)' }}>
                            <span style={{ color: 'var(--color-text-muted)' }}>Above: </span>
                            <span style={{ fontWeight: 700, color: '#ef4444' }}>${sig.liquidityTargets.above.toFixed(4)}</span>
                        </div>
                        <div style={{ flex: 1, padding: '4px 6px', borderRadius: 4, background: 'rgba(16,185,129,0.06)' }}>
                            <span style={{ color: 'var(--color-text-muted)' }}>Below: </span>
                            <span style={{ fontWeight: 700, color: '#10b981' }}>${sig.liquidityTargets.below.toFixed(4)}</span>
                        </div>
                    </div>
                    <div style={{ marginTop: 4, fontSize: 10, display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: 'var(--color-text-muted)' }}>POC (Vol Node):</span>
                        <span style={{ fontWeight: 600 }}>${sig.liquidityTargets.poc.toFixed(4)}</span>
                    </div>
                    <div style={{ marginTop: 2, fontSize: 9, color: '#818cf8', fontWeight: 600 }}>
                        Primary target: {sig.liquidityTargets.primary_target} sweep
                    </div>
                </div>
            )}

            {/* ★ SMART STOP-LOSS ★ */}
            {sig.slDetails && (
                <div style={{ marginBottom: 12, background: 'rgba(255,255,255,0.02)', borderRadius: 8, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', color: 'var(--color-text-muted)', marginBottom: 6 }}>🛡️ Smart Stop-Loss Engine</div>
                    {[
                        { label: 'Structure', price: sig.slDetails.structure_stop, chosen: sig.slDetails.chosen === 'structure' },
                        { label: 'ATR', price: sig.slDetails.atr_stop, chosen: sig.slDetails.chosen === 'atr' },
                        { label: 'Liquidity', price: sig.slDetails.liq_invalidation, chosen: sig.slDetails.chosen === 'liquidity' },
                    ].map(s => (
                        <div key={s.label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, padding: '2px 4px', borderRadius: 4, background: s.chosen ? 'rgba(16,185,129,0.08)' : 'transparent', border: s.chosen ? '1px solid rgba(16,185,129,0.2)' : '1px solid transparent', marginBottom: 2 }}>
                            <span style={{ color: s.chosen ? '#10b981' : 'var(--color-text-muted)' }}>
                                {s.chosen ? '✓ ' : ''}{s.label}
                            </span>
                            <span style={{ fontWeight: s.chosen ? 700 : 400 }}>${s.price.toFixed(4)}</span>
                        </div>
                    ))}
                    <div style={{ marginTop: 4, fontSize: 9, color: 'var(--color-text-muted)' }}>
                        Final SL: <b style={{ color: '#ef4444' }}>${sig.stopLoss?.toFixed(4)}</b> (chosen: {sig.slMethod})
                    </div>
                </div>
            )}

            {/* ★ VOLATILITY FORECAST ★ */}
            {sig.volatilityForecast && sig.volatilityForecast['4h'] > 0 && (
                <div style={{ marginBottom: 12, display: 'flex', gap: 6 }}>
                    {(['1h', '4h', '1d'] as const).map(tf => (
                        <div key={tf} style={{ flex: 1, textAlign: 'center', padding: '5px 0', borderRadius: 6, background: 'rgba(255,255,255,0.03)' }}>
                            <div style={{ fontSize: 8, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>{tf} vol</div>
                            <div style={{ fontSize: 12, fontWeight: 700, color: sig.volatilityForecast![tf] > 2 ? '#f59e0b' : '#818cf8' }}>
                                {sig.volatilityForecast![tf].toFixed(2)}%
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* ★ WHALE BEHAVIOR ★ */}
            {sig.whaleBehavior && sig.whaleBehavior !== 'none' && (
                <div style={{ marginBottom: 12, padding: '5px 8px', borderRadius: 6, background: sig.whaleBehavior === 'accumulation' ? 'rgba(16,185,129,0.08)' : sig.whaleBehavior === 'distribution' ? 'rgba(239,68,68,0.08)' : 'rgba(245,158,11,0.08)', border: `1px solid ${sig.whaleBehavior === 'accumulation' ? 'rgba(16,185,129,0.2)' : sig.whaleBehavior === 'distribution' ? 'rgba(239,68,68,0.2)' : 'rgba(245,158,11,0.2)'}`, fontSize: 11, fontWeight: 700 }}>
                    🐳 Whale {sig.whaleBehavior} {sig.whaleBehavior === 'accumulation' ? '(bullish bias)' : sig.whaleBehavior === 'distribution' ? '(bearish bias)' : '(neutral)'}
                </div>
            )}

            {/* Model Breakdown */}
            {ml && Object.keys(ml.models).length > 0 && (
                <div style={{ marginBottom: 12 }}>
                    <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 8, textTransform: "uppercase", color: "var(--color-text-muted)" }}>🧠 Model Predictions</div>
                    {Object.entries(ml.models).map(([name, prob]) => (
                        <div key={name} style={{ marginBottom: 6 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 2 }}>
                                <span style={{ textTransform: "capitalize" }}>{name.replace("_", " ")}</span>
                                <span style={{ fontWeight: 600, color: prob.buy > 0.5 ? "#10b981" : "#ef4444" }}>{(prob.buy * 100).toFixed(1)}% buy</span>
                            </div>
                            <div style={{ height: 6, borderRadius: 3, background: "rgba(255,255,255,0.06)", overflow: "hidden" }}>
                                <div style={{ height: "100%", width: `${prob.buy * 100}%`, borderRadius: 3, background: prob.buy > 0.5 ? "#10b981" : "#ef4444", transition: "width 0.5s" }} />
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Top Features */}
            {ml && ml.topFeatures && Object.keys(ml.topFeatures).length > 0 && (
                <div>
                    <div style={{ fontSize: 11, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", color: "var(--color-text-muted)" }}>🔬 Top Features</div>
                    {Object.entries(ml.topFeatures).slice(0, 8).map(([name, imp]) => (
                        <div key={name} style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "3px 0" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>{name}</span>
                            <span style={{ fontWeight: 600 }}>{(imp * 100).toFixed(1)}%</span>
                        </div>
                    ))}
                </div>
            )}

            <a href={`/chart/${sig.symbol}`} style={{ display: "block", textAlign: "center", marginTop: 16, padding: "10px 0", borderRadius: 8, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", color: "#fff", fontWeight: 700, fontSize: 13, textDecoration: "none" }}>
                📈 View Chart
            </a>
        </div>
    );
}

// ============================================================
// MODELS TAB
// ============================================================
function ModelsTab({ signals, meta }: { signals: MLSignal[]; meta: Record<string, string> }) {
    const firstML = signals.find(s => s.mlData && s.mlData.ensembleAccuracy > 0)?.mlData;
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ ...CARD }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>🧠 ML Model Architecture</h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12 }}>
                    {[
                        { name: "XGBoost", desc: "Gradient-boosted trees optimized for trading patterns", color: "#6366f1" },
                        { name: "LightGBM", desc: "Fast gradient boosting with leaf-wise growth", color: "#10b981" },
                        { name: "Random Forest", desc: "Ensemble of decision trees for robust predictions", color: "#f59e0b" },
                        { name: "Gradient Boosting", desc: "Sequential boosting for fine-grained accuracy", color: "#ef4444" },
                    ].map(m => (
                        <div key={m.name} style={{ ...GLASS, padding: 14 }}>
                            <div style={{ fontWeight: 700, color: m.color, marginBottom: 4 }}>{m.name}</div>
                            <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{m.desc}</div>
                        </div>
                    ))}
                </div>
            </div>
            <div style={{ ...CARD }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>📊 Training Pipeline v3</h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
                    {[
                        { label: "Engine", value: meta.engine || "NexusAI v3" },
                        { label: "Features", value: meta.features || "250+" },
                        { label: "Validation", value: meta.validation || "Walk-forward" },
                        { label: "Training Data", value: meta.trainingData || "120 days" },
                        { label: "Labeling", value: meta.labeling || "Triple Barrier (2:1 R:R)" },
                        { label: "Risk Mgmt", value: meta.riskManagement || "Kelly + Vol Scaling" },
                        { label: "Signal Filter", value: meta.calibration || "EV Engine + 10-Filter" },
                        { label: "Walk-Forward Acc", value: meta.ensembleAccuracy || "N/A" },
                    ].map((d, i) => (
                        <div key={i} style={{ padding: "8px 0", borderBottom: "1px solid var(--color-border)" }}>
                            <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase" }}>{d.label}</div>
                            <div style={{ fontSize: 14, fontWeight: 700, marginTop: 2 }}>{d.value}</div>
                        </div>
                    ))}
                </div>
            </div>
            {/* Per-coin model accuracies */}
            {signals.some(s => s.mlData?.modelAccuracies && Object.keys(s.mlData.modelAccuracies).length > 0) && (
                <div style={{ ...CARD }}>
                    <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>🎯 Per-Coin Model Accuracy</h3>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 10 }}>
                        {signals.filter(s => s.mlData?.ensembleAccuracy).map(s => (
                            <div key={s.symbol} style={{ ...GLASS, padding: 12 }}>
                                <div style={{ fontWeight: 700, marginBottom: 6 }}>{s.coin}</div>
                                <div style={{ fontSize: 12, color: "#10b981", fontWeight: 600 }}>Walk-Forward: {pct(s.mlData!.ensembleAccuracy)}</div>
                                {Object.entries(s.mlData!.modelAccuracies).map(([m, acc]) => (
                                    <div key={m} style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "2px 0" }}>
                                        <span style={{ color: "var(--color-text-muted)", textTransform: "capitalize" }}>{m.replace("_", " ")}</span>
                                        <span style={{ fontWeight: 600 }}>{pct(acc)}</span>
                                    </div>
                                ))}
                            </div>
                        ))}
                    </div>
                </div>
            )}
            {/* Feature importance from first signal */}
            {firstML?.topFeatures && Object.keys(firstML.topFeatures).length > 0 && (
                <div style={{ ...CARD }}>
                    <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>🔬 Feature Importance (Top 20)</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                        {Object.entries(firstML.topFeatures).map(([name, imp]) => {
                            const barW = Math.min(imp * 3000, 100);
                            return (
                                <div key={name} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                    <span style={{ width: 160, fontSize: 11, color: "var(--color-text-muted)", textAlign: "right" }}>{name}</span>
                                    <div style={{ flex: 1, height: 8, borderRadius: 4, background: "rgba(255,255,255,0.06)" }}>
                                        <div style={{ height: "100%", width: `${barW}%`, borderRadius: 4, background: "linear-gradient(90deg,#6366f1,#8b5cf6)" }} />
                                    </div>
                                    <span style={{ fontSize: 11, fontWeight: 600, width: 50 }}>{(imp * 100).toFixed(1)}%</span>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}
        </div>
    );
}

// ============================================================
// BACKTEST TAB
// ============================================================
function BacktestTab({ data }: { data: BacktestData }) {
    const symbols = Object.keys(data);
    if (symbols.length === 0) return (
        <div style={{ ...CARD, textAlign: "center", padding: 60 }}>
            <div style={{ fontSize: 48, marginBottom: 12 }}>📊</div>
            <h3 style={{ fontWeight: 700, marginBottom: 8 }}>No Backtest Data Yet</h3>
            <p style={{ color: "var(--color-text-muted)", fontSize: 13 }}>Run backtests to see real P&L: <code>cd ai && python backtest.py</code></p>
        </div>
    );

    const avgWR = symbols.reduce((a, s) => a + data[s].win_rate, 0) / symbols.length;
    const totalPnL = symbols.reduce((a, s) => a + data[s].total_pnl, 0);
    const avgPF = symbols.reduce((a, s) => a + data[s].profit_factor, 0) / symbols.length;
    const avgSharpe = symbols.reduce((a, s) => a + data[s].sharpe, 0) / symbols.length;

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 10 }}>
                {[
                    { label: "Avg Win Rate", value: `${avgWR.toFixed(1)}%`, color: avgWR > 50 ? "#10b981" : "#ef4444" },
                    { label: "Total P&L", value: `${totalPnL >= 0 ? "+" : ""}${totalPnL.toFixed(2)}%`, color: totalPnL >= 0 ? "#10b981" : "#ef4444" },
                    { label: "Profit Factor", value: avgPF.toFixed(2), color: avgPF > 1 ? "#10b981" : "#ef4444" },
                    { label: "Avg Sharpe", value: avgSharpe.toFixed(2), color: avgSharpe > 1 ? "#10b981" : "#f59e0b" },
                    { label: "Coins Tested", value: symbols.length.toString(), color: "#6366f1" },
                ].map((s, i) => (
                    <div key={i} style={{ ...GLASS, padding: 14, textAlign: "center" }}>
                        <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase", marginBottom: 4 }}>{s.label}</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>
            <div style={{ ...CARD }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>Per-Coin Performance</h3>
                <div style={{ overflowX: "auto" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                        <thead>
                            <tr style={{ borderBottom: "1px solid var(--color-border)" }}>
                                {["Symbol", "Win Rate", "P&L", "Trades", "Profit Factor", "Sharpe", "Max DD"].map(h => (
                                    <th key={h} style={{ padding: "8px 12px", textAlign: "left", color: "var(--color-text-muted)", fontWeight: 600, fontSize: 10, textTransform: "uppercase" }}>{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {symbols.sort((a, b) => data[b].win_rate - data[a].win_rate).map(sym => {
                                const d = data[sym];
                                return (
                                    <tr key={sym} style={{ borderBottom: "1px solid var(--color-border)" }}>
                                        <td style={{ padding: "8px 12px", fontWeight: 700 }}>{sym.replace("USDT", "")}</td>
                                        <td style={{ padding: "8px 12px", color: d.win_rate > 50 ? "#10b981" : "#ef4444", fontWeight: 600 }}>{d.win_rate.toFixed(1)}%</td>
                                        <td style={{ padding: "8px 12px", color: d.total_pnl >= 0 ? "#10b981" : "#ef4444", fontWeight: 600 }}>{d.total_pnl >= 0 ? "+" : ""}{d.total_pnl.toFixed(2)}%</td>
                                        <td style={{ padding: "8px 12px" }}>{d.total_trades}</td>
                                        <td style={{ padding: "8px 12px", color: d.profit_factor > 1 ? "#10b981" : "#ef4444" }}>{d.profit_factor.toFixed(2)}</td>
                                        <td style={{ padding: "8px 12px" }}>{d.sharpe.toFixed(2)}</td>
                                        <td style={{ padding: "8px 12px", color: "#ef4444" }}>-{d.max_drawdown.toFixed(2)}%</td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}

// ============================================================
// SENTIMENT TAB
// ============================================================
function SentimentTab({ news, fearGreed }: { news: SentimentItem[]; fearGreed: FearGreed | null }) {
    const bullish = news.filter(n => n.sentiment === "positive").length;
    const bearish = news.filter(n => n.sentiment === "negative").length;
    const neutral = news.filter(n => n.sentiment === "neutral").length;
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10 }}>
                {fearGreed && (
                    <div style={{ ...GLASS, padding: 20, textAlign: "center" }}>
                        <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase", marginBottom: 8 }}>Fear & Greed Index</div>
                        <div style={{ fontSize: 48, fontWeight: 800, color: fearGreed.value > 60 ? "#10b981" : fearGreed.value > 40 ? "#f59e0b" : "#ef4444" }}>{fearGreed.value}</div>
                        <div style={{ fontSize: 14, fontWeight: 600, color: "var(--color-text-muted)" }}>{fearGreed.label}</div>
                        <div style={{ height: 8, borderRadius: 4, background: "rgba(255,255,255,0.06)", marginTop: 10 }}>
                            <div style={{ height: "100%", width: `${fearGreed.value}%`, borderRadius: 4, background: `linear-gradient(90deg, #ef4444, #f59e0b ${fearGreed.value > 30 ? "50%" : "100%"}, #10b981)` }} />
                        </div>
                    </div>
                )}
                <div style={{ ...GLASS, padding: 20, textAlign: "center" }}>
                    <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase", marginBottom: 8 }}>News Sentiment</div>
                    <div style={{ display: "flex", justifyContent: "center", gap: 20 }}>
                        <div><div style={{ fontSize: 28, fontWeight: 800, color: "#10b981" }}>{bullish}</div><div style={{ fontSize: 10 }}>Bullish</div></div>
                        <div><div style={{ fontSize: 28, fontWeight: 800, color: "var(--color-text-muted)" }}>{neutral}</div><div style={{ fontSize: 10 }}>Neutral</div></div>
                        <div><div style={{ fontSize: 28, fontWeight: 800, color: "#ef4444" }}>{bearish}</div><div style={{ fontSize: 10 }}>Bearish</div></div>
                    </div>
                </div>
            </div>
            <div style={{ ...CARD }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>📰 Latest Crypto News</h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {news.slice(0, 15).map((n, i) => (
                        <a key={i} href={n.url} target="_blank" rel="noopener noreferrer" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 12px", borderRadius: 8, background: "rgba(255,255,255,0.02)", textDecoration: "none", color: "var(--color-text)", gap: 10, transition: "background 0.2s" }}>
                            <div style={{ flex: 1 }}>
                                <div style={{ fontSize: 12, fontWeight: 600 }}>{n.title}</div>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>{n.source}</div>
                            </div>
                            <span style={{
                                fontSize: 10, padding: "2px 8px", borderRadius: 6, fontWeight: 700, flexShrink: 0,
                                background: n.sentiment === "positive" ? "rgba(16,185,129,0.15)" : n.sentiment === "negative" ? "rgba(239,68,68,0.15)" : "rgba(255,255,255,0.05)",
                                color: n.sentiment === "positive" ? "#10b981" : n.sentiment === "negative" ? "#ef4444" : "var(--color-text-muted)"
                            }}>
                                {n.sentiment}
                            </span>
                        </a>
                    ))}
                </div>
            </div>
        </div>
    );
}

// ============================================================
// AI LEARNING TAB — Adaptive Self-Improving System Dashboard
// ============================================================
function LearningTab({ data }: { data: any }) {
    if (!data) {
        return (
            <div style={{ ...GLASS, padding: 40, textAlign: "center" }}>
                <div style={{ fontSize: 48, marginBottom: 16 }}>🧬</div>
                <h3 style={{ color: "#8b5cf6", marginBottom: 8 }}>Adaptive AI Learning System</h3>
                <p style={{ color: "var(--color-text-muted)", fontSize: 13, maxWidth: 500, margin: "0 auto" }}>
                    The AI is collecting trade outcome data to learn from. Signals will be tracked and outcomes recorded automatically.
                    Once enough data is collected (30+ outcomes), full analytics will appear here.
                </p>
                <div style={{ marginTop: 20, display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
                    {["Trade Outcome Tracking", "Feature Importance", "Model Drift Detection", "Auto-Retraining"].map(f => (
                        <span key={f} style={{ padding: "6px 14px", borderRadius: 20, background: "rgba(139,92,246,0.15)", color: "#a78bfa", fontSize: 11, fontWeight: 600 }}>✓ {f}</span>
                    ))}
                </div>
            </div>
        );
    }

    const overall = data.overall || {};
    const byRegime = data.by_regime || {};
    const confCal = data.confidence_calibration || [];
    const byCoin = data.by_coin || {};
    const bySignalType = data.by_signal_type || [];
    const topFeatures = data.top_features || [];
    const drift = data.drift_events || [];
    const retrain = data.retrain_status || {};
    const learningCurve = data.learning_curve || [];

    const StatBox = ({ label, value, sub, color }: { label: string; value: string | number; sub?: string; color?: string }) => (
        <div style={{ ...GLASS, padding: 14, textAlign: "center", minWidth: 100 }}>
            <div style={{ fontSize: 10, color: "var(--color-text-muted)", textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 4 }}>{label}</div>
            <div style={{ fontSize: 22, fontWeight: 800, color: color || "#fff" }}>{value}</div>
            {sub && <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>{sub}</div>}
        </div>
    );

    const ProgressBar = ({ value, max, color }: { value: number; max: number; color: string }) => (
        <div style={{ height: 6, borderRadius: 3, background: "rgba(255,255,255,0.06)", overflow: "hidden" }}>
            <div style={{ height: "100%", width: `${Math.min(100, (value / max) * 100)}%`, background: color, borderRadius: 3, transition: "width 0.6s ease" }} />
        </div>
    );

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {/* HEADER */}
            <div style={{ ...GLASS, padding: 20, display: "flex", alignItems: "center", gap: 16 }}>
                <div style={{ fontSize: 36 }}>🧬</div>
                <div style={{ flex: 1 }}>
                    <h3 style={{ margin: 0, fontSize: 18, fontWeight: 800 }}>
                        <span style={{ background: "linear-gradient(135deg,#8b5cf6,#06b6d4)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
                            Adaptive AI Learning System
                        </span>
                    </h3>
                    <p style={{ margin: "4px 0 0", fontSize: 12, color: "var(--color-text-muted)" }}>
                        Self-improving from every trade outcome • Triple barrier labeling • Model drift detection
                    </p>
                </div>
                <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>System Status</div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: "#10b981" }}>● Active</div>
                </div>
            </div>

            {/* OVERALL PERFORMANCE STATS */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: 10 }}>
                <StatBox label="Total Signals" value={overall.total_signals || 0} sub="Recorded" color="#8b5cf6" />
                <StatBox label="TP Hits" value={overall.wins || 0} sub="Winners" color="#10b981" />
                <StatBox label="SL Hits" value={overall.losses || 0} sub="Losers" color="#ef4444" />
                <StatBox label="Expired" value={overall.expired || 0} sub="Time barrier" color="#f59e0b" />
                <StatBox label="Win Rate" value={`${overall.win_rate || 0}%`} sub={`${overall.wins || 0}/${(overall.wins || 0) + (overall.losses || 0)}`} color={overall.win_rate >= 55 ? "#10b981" : overall.win_rate >= 45 ? "#f59e0b" : "#ef4444"} />
                <StatBox label="Avg Profit" value={`${overall.avg_profit_r || 0}R`} sub="Per trade" color={overall.avg_profit_r > 0 ? "#10b981" : "#ef4444"} />
                <StatBox label="Profit Factor" value={overall.profit_factor || 0} sub="Gross P/L ratio" color={overall.profit_factor > 1.5 ? "#10b981" : overall.profit_factor > 1 ? "#f59e0b" : "#ef4444"} />
                <StatBox label="Sharpe Ratio" value={overall.sharpe_ratio || 0} sub="Risk-adjusted" color={overall.sharpe_ratio > 1 ? "#10b981" : "#f59e0b"} />
            </div>

            {/* DETAILED METRICS ROW */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: 10 }}>
                <StatBox label="Total Profit" value={`${overall.total_profit_r || 0}R`} color={overall.total_profit_r > 0 ? "#10b981" : "#ef4444"} />
                <StatBox label="Max Drawdown" value={`-${overall.max_drawdown_r || 0}R`} color="#ef4444" />
                <StatBox label="Expectancy" value={`${overall.expectancy_r || 0}R`} sub="Per trade EV" color={overall.expectancy_r > 0 ? "#10b981" : "#ef4444"} />
                <StatBox label="Best Streak" value={`${overall.best_win_streak || 0}W`} color="#10b981" />
                <StatBox label="Worst Streak" value={`${overall.worst_loss_streak || 0}L`} color="#ef4444" />
                <StatBox label="Avg Duration" value={`${overall.avg_time_to_outcome_h || 0}h`} sub="To outcome" color="#06b6d4" />
                <StatBox label="Recent 50" value={`${overall.recent_50_win_rate || 0}%`} sub="Latest WR" color={overall.recent_50_win_rate >= 55 ? "#10b981" : "#f59e0b"} />
                <StatBox label="Pending" value={overall.pending || 0} sub="Awaiting outcome" color="#8b5cf6" />
            </div>

            {/* CONFIDENCE CALIBRATION + SIGNAL TYPES */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                {/* Confidence Calibration */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>📊 Confidence Calibration</h4>
                    <p style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 12 }}>Does higher confidence = higher win rate?</p>
                    {confCal.length === 0 ? (
                        <div style={{ textAlign: "center", padding: 20, color: "var(--color-text-muted)", fontSize: 12 }}>Collecting data...</div>
                    ) : confCal.map((c: any) => (
                        <div key={c.confidence_range} style={{ marginBottom: 10 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
                                <span style={{ fontWeight: 600 }}>{c.confidence_range}</span>
                                <span>
                                    <span style={{ color: c.win_rate >= 55 ? "#10b981" : c.win_rate >= 45 ? "#f59e0b" : "#ef4444", fontWeight: 700 }}>{c.win_rate}%</span>
                                    <span style={{ color: "var(--color-text-muted)", marginLeft: 8 }}>{c.total} trades</span>
                                </span>
                            </div>
                            <ProgressBar value={c.win_rate} max={100} color={c.win_rate >= 55 ? "#10b981" : c.win_rate >= 45 ? "#f59e0b" : "#ef4444"} />
                        </div>
                    ))}
                </div>

                {/* Signal Type Performance */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>📈 Signal Type Performance</h4>
                    <p style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 12 }}>Win rate by signal type & regime</p>
                    {bySignalType.length === 0 ? (
                        <div style={{ textAlign: "center", padding: 20, color: "var(--color-text-muted)", fontSize: 12 }}>Collecting data...</div>
                    ) : bySignalType.slice(0, 8).map((s: any, i: number) => (
                        <div key={i} style={{ marginBottom: 8, display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12, padding: "6px 8px", borderRadius: 6, background: "rgba(255,255,255,0.03)" }}>
                            <div>
                                <span style={{ fontWeight: 700, color: s.signal_type?.includes("BUY") ? "#10b981" : s.signal_type?.includes("SELL") ? "#ef4444" : "#f59e0b" }}>
                                    {s.signal_type}
                                </span>
                                <span style={{ color: "var(--color-text-muted)", marginLeft: 6, fontSize: 10 }}>{s.market_regime}</span>
                            </div>
                            <div>
                                <span style={{ color: s.win_rate >= 55 ? "#10b981" : "#f59e0b", fontWeight: 700 }}>{s.win_rate}%</span>
                                <span style={{ color: "var(--color-text-muted)", marginLeft: 6 }}>({s.total})</span>
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* PER-COIN PERFORMANCE + TOP FEATURES */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                {/* Per-coin */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>🪙 Per-Coin Performance</h4>
                    {Object.keys(byCoin).length === 0 ? (
                        <div style={{ textAlign: "center", padding: 20, color: "var(--color-text-muted)", fontSize: 12 }}>Collecting data...</div>
                    ) : (
                        <div style={{ maxHeight: 280, overflowY: "auto" }}>
                            <table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}>
                                <thead>
                                    <tr style={{ borderBottom: "1px solid var(--color-border)" }}>
                                        <th style={{ textAlign: "left", padding: "6px 4px", color: "var(--color-text-muted)", fontWeight: 600 }}>Coin</th>
                                        <th style={{ textAlign: "center", padding: "6px 4px", color: "var(--color-text-muted)", fontWeight: 600 }}>W/L</th>
                                        <th style={{ textAlign: "center", padding: "6px 4px", color: "var(--color-text-muted)", fontWeight: 600 }}>Win %</th>
                                        <th style={{ textAlign: "center", padding: "6px 4px", color: "var(--color-text-muted)", fontWeight: 600 }}>Avg R</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {Object.entries(byCoin).map(([coin, data]: [string, any]) => (
                                        <tr key={coin} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}>
                                            <td style={{ padding: "6px 4px", fontWeight: 600 }}>{coin.replace("USDT", "")}</td>
                                            <td style={{ padding: "6px 4px", textAlign: "center" }}>
                                                <span style={{ color: "#10b981" }}>{data.wins}</span>
                                                <span style={{ color: "var(--color-text-muted)" }}>/</span>
                                                <span style={{ color: "#ef4444" }}>{data.losses}</span>
                                            </td>
                                            <td style={{ padding: "6px 4px", textAlign: "center", fontWeight: 700, color: data.win_rate >= 55 ? "#10b981" : data.win_rate >= 45 ? "#f59e0b" : "#ef4444" }}>
                                                {data.win_rate}%
                                            </td>
                                            <td style={{ padding: "6px 4px", textAlign: "center", color: data.avg_r > 0 ? "#10b981" : "#ef4444" }}>
                                                {data.avg_r}R
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                {/* Top Features */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>🔬 Top Predictive Features</h4>
                    <p style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 12 }}>Features with highest impact on signal accuracy</p>
                    {topFeatures.length === 0 ? (
                        <div style={{ textAlign: "center", padding: 20, color: "var(--color-text-muted)", fontSize: 12 }}>Training feature importance...</div>
                    ) : topFeatures.slice(0, 12).map((f: any, i: number) => {
                        const maxImp = topFeatures[0]?.importance || 1;
                        return (
                            <div key={i} style={{ marginBottom: 6 }}>
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 2 }}>
                                    <span style={{ fontWeight: 600 }}>
                                        {i < 3 && <span style={{ marginRight: 4 }}>{["🥇", "🥈", "🥉"][i]}</span>}
                                        {f.feature}
                                    </span>
                                    <span style={{ color: "#06b6d4" }}>{(f.importance * 100).toFixed(2)}%</span>
                                </div>
                                <ProgressBar value={f.importance} max={maxImp} color={i === 0 ? "#8b5cf6" : i === 1 ? "#6366f1" : "#4f46e5"} />
                            </div>
                        );
                    })}
                </div>
            </div>

            {/* MARKET REGIME PERFORMANCE */}
            {Object.keys(byRegime).length > 0 && (
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>🌍 Performance by Market Regime</h4>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 10 }}>
                        {Object.entries(byRegime).map(([regime, data]: [string, any]) => (
                            <div key={regime} style={{ padding: 12, borderRadius: 8, background: "rgba(255,255,255,0.03)", textAlign: "center" }}>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)", textTransform: "uppercase", marginBottom: 4 }}>{regime}</div>
                                <div style={{ fontSize: 20, fontWeight: 800, color: data.win_rate >= 55 ? "#10b981" : data.win_rate >= 45 ? "#f59e0b" : "#ef4444" }}>
                                    {data.win_rate}%
                                </div>
                                <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>
                                    {data.wins}W / {data.losses}L · {data.avg_r}R avg
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* MODEL DRIFT + RETRAIN STATUS */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                {/* Drift Events */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>⚠️ Model Drift Detection</h4>
                    {drift.length === 0 ? (
                        <div style={{ textAlign: "center", padding: 20 }}>
                            <div style={{ fontSize: 28, marginBottom: 8 }}>✅</div>
                            <div style={{ color: "#10b981", fontWeight: 600, fontSize: 13 }}>No Drift Detected</div>
                            <div style={{ color: "var(--color-text-muted)", fontSize: 11, marginTop: 4 }}>Models are performing within expected parameters</div>
                        </div>
                    ) : drift.map((d: any, i: number) => (
                        <div key={i} style={{
                            padding: 10, borderRadius: 8, marginBottom: 8,
                            background: d.severity === "high" ? "rgba(239,68,68,0.1)" : "rgba(245,158,11,0.1)",
                            borderLeft: `3px solid ${d.severity === "high" ? "#ef4444" : "#f59e0b"}`,
                        }}>
                            <div style={{ fontSize: 12, fontWeight: 700, color: d.severity === "high" ? "#ef4444" : "#f59e0b" }}>
                                {d.severity === "high" ? "🔴" : "🟡"} {d.type?.replace("_", " ").toUpperCase()}
                            </div>
                            <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginTop: 2 }}>{d.details}</div>
                        </div>
                    ))}
                </div>

                {/* Retrain Status */}
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>🔄 Auto-Retrain Status</h4>
                    <div style={{ textAlign: "center", padding: 16 }}>
                        <div style={{ fontSize: 36, marginBottom: 8 }}>{retrain.retrain_needed ? "🔄" : "✅"}</div>
                        <div style={{
                            fontSize: 14, fontWeight: 700,
                            color: retrain.retrain_needed ? "#f59e0b" : "#10b981"
                        }}>
                            {retrain.retrain_needed ? "Retraining Recommended" : "Models Up-to-Date"}
                        </div>
                        {retrain.reasons && retrain.reasons.length > 0 && (
                            <div style={{ marginTop: 10, textAlign: "left" }}>
                                {retrain.reasons.map((r: string, i: number) => (
                                    <div key={i} style={{ fontSize: 11, color: "var(--color-text-muted)", padding: "3px 0" }}>
                                        • {r}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                    <div style={{ marginTop: 12, padding: 10, borderRadius: 8, background: "rgba(139,92,246,0.08)", fontSize: 11 }}>
                        <div style={{ fontWeight: 600, color: "#a78bfa", marginBottom: 4 }}>📋 Retrain Schedule</div>
                        <div style={{ color: "var(--color-text-muted)" }}>• Every 24 hours (time-based)</div>
                        <div style={{ color: "var(--color-text-muted)" }}>• Every 50 new trade outcomes</div>
                        <div style={{ color: "var(--color-text-muted)" }}>• On significant model drift</div>
                    </div>
                </div>
            </div>

            {/* LEARNING CURVE */}
            {learningCurve.length > 0 && (
                <div style={{ ...GLASS, padding: 16 }}>
                    <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>📈 Learning Curve (Win Rate Over Time)</h4>
                    <p style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 12 }}>Rolling 20-signal window — shows how the system improves</p>
                    <div style={{ display: "flex", alignItems: "flex-end", gap: 2, height: 100 }}>
                        {learningCurve.slice(-50).map((point: any, i: number) => {
                            const height = Math.max(4, point.win_rate);
                            const color = point.win_rate >= 60 ? "#10b981" : point.win_rate >= 50 ? "#f59e0b" : "#ef4444";
                            return (
                                <div key={i} title={`WR: ${point.win_rate}% | R: ${point.avg_r}`} style={{
                                    flex: 1, height: `${height}%`, borderRadius: "2px 2px 0 0",
                                    background: color, opacity: Math.max(0.3, i / 50),
                                    transition: "height 0.3s ease",
                                }} />
                            );
                        })}
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--color-text-muted)", marginTop: 4 }}>
                        <span>Oldest</span>
                        <span>Latest →</span>
                    </div>
                </div>
            )}

            {/* SYSTEM INFO */}
            <div style={{ ...GLASS, padding: 16, fontSize: 12 }}>
                <h4 style={{ margin: "0 0 12px", fontSize: 14, fontWeight: 700 }}>🧠 How the AI Learns</h4>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16 }}>
                    <div>
                        <div style={{ fontWeight: 700, color: "#8b5cf6", marginBottom: 6 }}>1️⃣ Record</div>
                        <div style={{ color: "var(--color-text-muted)", fontSize: 11, lineHeight: 1.5 }}>
                            Every signal is stored with full market conditions — price, volume, orderbook, funding rate, regime, model probabilities.
                        </div>
                    </div>
                    <div>
                        <div style={{ fontWeight: 700, color: "#06b6d4", marginBottom: 6 }}>2️⃣ Label</div>
                        <div style={{ color: "var(--color-text-muted)", fontSize: 11, lineHeight: 1.5 }}>
                            Triple Barrier Labeling: +1 (TP hit), -1 (SL hit), 0 (expired). Professional outcome classification used by quant firms.
                        </div>
                    </div>
                    <div>
                        <div style={{ fontWeight: 700, color: "#10b981", marginBottom: 6 }}>3️⃣ Improve</div>
                        <div style={{ color: "var(--color-text-muted)", fontSize: 11, lineHeight: 1.5 }}>
                            Feature importance shifts, confidence calibration adjusts, meta-model updates. Models retrain when drift detected.
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
