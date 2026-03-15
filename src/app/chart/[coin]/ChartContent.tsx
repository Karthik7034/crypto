"use client";
import { useState, useEffect, useRef, useCallback } from "react";
/* eslint-disable @typescript-eslint/no-explicit-any */

// Lightweight Charts types & dynamic import
let LWC: any = null;

interface Candle { time: number; open: number; high: number; low: number; close: number; volume: number }
interface Signal { coin: string; direction: string; confidence: number; entryPrice: number; stopLoss: number; takeProfit1: number; takeProfit2: number; takeProfit3: number; riskReward: number; qualityScore: number; marketRegime: string; regimeWarning: string | null; confluenceScore: number; alphaFlow: number; reasoning: string[]; scores: Record<string, number>; mlData?: { modelVotes: string; models: Record<string, { buy: number; sell: number }> }; version?: string; }

const TIMEFRAMES = [
    { label: "1m", value: "1m" }, { label: "5m", value: "5m" }, { label: "15m", value: "15m" },
    { label: "1H", value: "1h" }, { label: "4H", value: "4h" }, { label: "1D", value: "1d" }, { label: "1W", value: "1w" },
];

const COIN_NAMES: Record<string, string> = {
    BTCUSDT: "Bitcoin", ETHUSDT: "Ethereum", SOLUSDT: "Solana", BNBUSDT: "BNB",
    XRPUSDT: "XRP", DOGEUSDT: "Dogecoin", ADAUSDT: "Cardano", AVAXUSDT: "Avalanche",
    DOTUSDT: "Polkadot", LINKUSDT: "Chainlink", MATICUSDT: "Polygon", UNIUSDT: "Uniswap",
    ATOMUSDT: "Cosmos", NEARUSDT: "NEAR", LTCUSDT: "Litecoin",
    APTUSDT: "Aptos", ARBUSDT: "Arbitrum", OPUSDT: "Optimism",
    INJUSDT: "Injective", SUIUSDT: "Sui",
};

const fp = (p: number) => { if (!p) return "0"; if (p >= 10000) return p.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); if (p >= 1) return p.toFixed(4); return p.toFixed(6); };

// ─── Technical Indicator Calculations ─────
function calcEMA(candles: Candle[], period: number): { time: number; value: number }[] {
    const k = 2 / (period + 1);
    const result: { time: number; value: number }[] = [];
    let ema = candles[0]?.close || 0;
    for (let i = 0; i < candles.length; i++) {
        ema = candles[i].close * k + ema * (1 - k);
        if (i >= period - 1) result.push({ time: candles[i].time, value: ema });
    }
    return result;
}

function calcBollingerBands(candles: Candle[], period = 20, mult = 2) {
    const upper: { time: number; value: number }[] = [];
    const lower: { time: number; value: number }[] = [];
    const mid: { time: number; value: number }[] = [];
    for (let i = period - 1; i < candles.length; i++) {
        const slice = candles.slice(i - period + 1, i + 1);
        const avg = slice.reduce((s, c) => s + c.close, 0) / period;
        const stddev = Math.sqrt(slice.reduce((s, c) => s + Math.pow(c.close - avg, 2), 0) / period);
        mid.push({ time: candles[i].time, value: avg });
        upper.push({ time: candles[i].time, value: avg + mult * stddev });
        lower.push({ time: candles[i].time, value: avg - mult * stddev });
    }
    return { upper, mid, lower };
}

function calcRSI(candles: Candle[], period = 14): { time: number; value: number }[] {
    const result: { time: number; value: number }[] = [];
    let avgGain = 0, avgLoss = 0;
    for (let i = 1; i < candles.length; i++) {
        const change = candles[i].close - candles[i - 1].close;
        const gain = change > 0 ? change : 0;
        const loss = change < 0 ? -change : 0;
        if (i <= period) {
            avgGain += gain / period;
            avgLoss += loss / period;
            if (i === period) {
                const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
                result.push({ time: candles[i].time, value: 100 - 100 / (1 + rs) });
            }
        } else {
            avgGain = (avgGain * (period - 1) + gain) / period;
            avgLoss = (avgLoss * (period - 1) + loss) / period;
            const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
            result.push({ time: candles[i].time, value: 100 - 100 / (1 + rs) });
        }
    }
    return result;
}

function calcVWAP(candles: Candle[]): { time: number; value: number }[] {
    let cumVol = 0, cumTPV = 0;
    return candles.map(c => {
        const tp = (c.high + c.low + c.close) / 3;
        cumTPV += tp * c.volume;
        cumVol += c.volume;
        return { time: c.time, value: cumVol > 0 ? cumTPV / cumVol : tp };
    });
}

// ─── Main Chart Component ──────────────────
export default function ChartContent({ coin }: { coin: string }) {
    const chartContainerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<any>(null);
    const seriesRef = useRef<{ candle: any; volume: any; indicators: Record<string, any[]>; markerPlugin: any }>({ candle: null, volume: null, indicators: {}, markerPlugin: null });
    const wsRef = useRef<WebSocket | null>(null);
    const candlesRef = useRef<Candle[]>([]);

    const [tf, setTf] = useState("1h");
    const [candles, setCandles] = useState<Candle[]>([]);
    const [signal, setSignal] = useState<Signal | null>(null);
    const [loading, setLoading] = useState(true);
    const [currentPrice, setCurrentPrice] = useState(0);
    const [change24h, setChange24h] = useState(0);
    const [indicators, setIndicators] = useState<Record<string, boolean>>({
        ema20: true, ema50: true, ema200: false, bb: false, vwap: false,
        rsi: false, signals: true, sltp: true,
    });
    const [chartReady, setChartReady] = useState(false);
    const [isLive, setIsLive] = useState(false);

    const symbol = coin.includes("USDT") ? coin : `${coin}USDT`;
    const coinName = COIN_NAMES[symbol] || coin.replace("USDT", "");
    const changeColor = change24h >= 0 ? "#10b981" : "#ef4444";

    // ─── Load Library ────────────────
    useEffect(() => {
        import("lightweight-charts").then(mod => { LWC = mod; setChartReady(true); });
    }, []);

    // ─── Fetch Candles ────────────────
    const fetchCandles = useCallback(async (interval: string) => {
        setLoading(true);
        try {
            const res = await fetch(`/api/candles?symbol=${symbol}&interval=${interval}&limit=500`);
            const data = await res.json();
            if (data.candles?.length > 0) {
                setCandles(data.candles);
                candlesRef.current = data.candles;
                const last = data.candles[data.candles.length - 1];
                const first = data.candles[Math.max(0, data.candles.length - 24)];
                setCurrentPrice(last.close);
                setChange24h(first.close > 0 ? ((last.close - first.close) / first.close) * 100 : 0);
            }
        } catch (e) { console.error("Fetch error:", e); }
        setLoading(false);
    }, [symbol]);

    // ─── Fetch Signal (with localStorage cache for instant load) ────────────────
    const [signalLoading, setSignalLoading] = useState(true);
    const CACHE_KEY = `nexus_chart_signals_v3`;

    // Load cached signal immediately on mount (before API call)
    useEffect(() => {
        try {
            const cached = localStorage.getItem(CACHE_KEY);
            if (cached) {
                const allSignals = JSON.parse(cached);
                const sig = allSignals.find((s: any) => s.symbol === symbol);
                if (sig) {
                    setSignal(sig);
                    setSignalLoading(false);
                }
            }
        } catch { /* ignore parse errors */ }
    }, [symbol]);

    const fetchSignal = useCallback(() => {
        fetch("/api/signals").then(r => r.json()).then(data => {
            if (data.signals && data.signals.length > 0) {
                // Cache ALL signals for instant load on next refresh
                try {
                    localStorage.setItem(CACHE_KEY, JSON.stringify(data.signals));
                } catch { /* storage full, ignore */ }

                const sig = data.signals.find((s: any) => s.symbol === symbol);
                if (sig) setSignal(sig);
            }
            setSignalLoading(false);
        }).catch(() => { setSignalLoading(false); });
    }, [symbol]);

    useEffect(() => { fetchSignal(); }, [fetchSignal]);

    // ─── Initial + TF change ────────
    useEffect(() => { fetchCandles(tf); }, [tf, fetchCandles]);

    // ─── Auto-refresh signals every 60s, candles every 30s ────────
    useEffect(() => {
        const candleInterval = setInterval(() => fetchCandles(tf), 30000);
        const signalInterval = setInterval(fetchSignal, 60000);
        return () => { clearInterval(candleInterval); clearInterval(signalInterval); };
    }, [tf, fetchCandles, fetchSignal]);

    // ─── Refs for WS handler access (avoid re-connecting WS on signal/indicator change) ────────
    const signalRef = useRef<Signal | null>(null);
    const indicatorsStateRef = useRef(indicators);
    useEffect(() => { signalRef.current = signal; }, [signal]);
    useEffect(() => { indicatorsStateRef.current = indicators; }, [indicators]);

    // ─── Binance WebSocket for live candle updates ────────
    useEffect(() => {
        // Close previous WS
        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }

        const wsSymbol = symbol.toLowerCase();
        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${wsSymbol}@kline_${tf}`);
        wsRef.current = ws;

        ws.onopen = () => setIsLive(true);
        ws.onclose = () => setIsLive(false);
        ws.onerror = () => setIsLive(false);

        ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data);
                if (!msg.k) return;
                const k = msg.k;
                const liveCandle: Candle = {
                    time: Math.floor(k.t / 1000),
                    open: parseFloat(k.o),
                    high: parseFloat(k.h),
                    low: parseFloat(k.l),
                    close: parseFloat(k.c),
                    volume: parseFloat(k.v),
                };

                // Update current price
                setCurrentPrice(liveCandle.close);

                // Update candlestick series in real-time (without full re-render)
                const { candle, volume, markerPlugin } = seriesRef.current;
                if (candle) {
                    candle.update(liveCandle);
                }
                if (volume) {
                    volume.update({
                        time: liveCandle.time,
                        value: liveCandle.volume,
                        color: liveCandle.close >= liveCandle.open ? "rgba(16,185,129,0.18)" : "rgba(239,68,68,0.18)",
                    });
                }

                // Update marker to follow latest candle (uses refs, not stale closures)
                const currentSignal = signalRef.current;
                const currentIndicators = indicatorsStateRef.current;
                if (markerPlugin && currentSignal && currentIndicators.signals) {
                    const isBuy = currentSignal.direction.includes("BUY");
                    try {
                        markerPlugin.setMarkers([{
                            time: liveCandle.time,
                            position: isBuy ? "belowBar" : "aboveBar",
                            color: isBuy ? "#10b981" : "#ef4444",
                            shape: isBuy ? "arrowUp" : "arrowDown",
                            text: `${currentSignal.direction} ${currentSignal.confidence}%`,
                            size: 2,
                        }]);
                    } catch { /* ignore */ }
                }

                // Update candlesRef for 24h change calc
                const arr = candlesRef.current;
                if (arr.length > 0) {
                    const lastIdx = arr.length - 1;
                    if (arr[lastIdx].time === liveCandle.time) {
                        arr[lastIdx] = liveCandle;
                    } else {
                        arr.push(liveCandle);
                    }
                    const first24 = arr[Math.max(0, arr.length - 24)];
                    if (first24.close > 0) {
                        setChange24h(((liveCandle.close - first24.close) / first24.close) * 100);
                    }
                }
            } catch { /* ignore parse errors */ }
        };

        return () => {
            ws.close();
            wsRef.current = null;
            setIsLive(false);
        };
    }, [symbol, tf]);

    // ─── Create / Update Chart ──────
    useEffect(() => {
        if (!chartReady || !chartContainerRef.current || candles.length === 0 || !LWC) return;

        // Destroy old chart
        if (chartRef.current) {
            chartRef.current.remove();
            chartRef.current = null;
        }

        const container = chartContainerRef.current;
        const chart = LWC.createChart(container, {
            width: container.clientWidth,
            height: container.clientHeight,
            layout: { background: { type: "solid", color: "#0a0b14" }, textColor: "#9ca3af", fontSize: 11, fontFamily: "Inter, sans-serif" },
            grid: { vertLines: { color: "rgba(255,255,255,0.03)" }, horzLines: { color: "rgba(255,255,255,0.03)" } },
            crosshair: { mode: LWC.CrosshairMode.Normal, vertLine: { color: "#6366f1", width: 1, style: LWC.LineStyle.Dashed, labelBackgroundColor: "#6366f1" }, horzLine: { color: "#6366f1", width: 1, style: LWC.LineStyle.Dashed, labelBackgroundColor: "#6366f1" } },
            rightPriceScale: { borderColor: "rgba(255,255,255,0.06)", scaleMargins: { top: 0.05, bottom: 0.2 } },
            timeScale: { borderColor: "rgba(255,255,255,0.06)", timeVisible: true, secondsVisible: false },
        });
        chartRef.current = chart;

        // Candlestick series (v5 API)
        const candleSeries = chart.addSeries(LWC.CandlestickSeries, {
            upColor: "#10b981", downColor: "#ef4444", borderUpColor: "#10b981", borderDownColor: "#ef4444",
            wickUpColor: "#10b981", wickDownColor: "#ef4444",
        });
        candleSeries.setData(candles);

        // Volume series (v5 API)
        const volumeSeries = chart.addSeries(LWC.HistogramSeries, {
            priceFormat: { type: "volume" }, priceScaleId: "vol",
        });
        chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
        volumeSeries.setData(candles.map(c => ({
            time: c.time, value: c.volume,
            color: c.close >= c.open ? "rgba(16,185,129,0.18)" : "rgba(239,68,68,0.18)",
        })));

        seriesRef.current = { candle: candleSeries, volume: volumeSeries, indicators: {}, markerPlugin: null };

        // ─── Indicators ──────
        const indSeries: Record<string, any[]> = {};

        if (indicators.ema20) {
            const s = chart.addSeries(LWC.LineSeries, { color: "#facc15", lineWidth: 1, title: "EMA 20", priceLineVisible: false, lastValueVisible: false });
            s.setData(calcEMA(candles, 20));
            indSeries.ema20 = [s];
        }
        if (indicators.ema50) {
            const s = chart.addSeries(LWC.LineSeries, { color: "#3b82f6", lineWidth: 1, title: "EMA 50", priceLineVisible: false, lastValueVisible: false });
            s.setData(calcEMA(candles, 50));
            indSeries.ema50 = [s];
        }
        if (indicators.ema200) {
            const s = chart.addSeries(LWC.LineSeries, { color: "#a855f7", lineWidth: 1, title: "EMA 200", priceLineVisible: false, lastValueVisible: false });
            s.setData(calcEMA(candles, 200));
            indSeries.ema200 = [s];
        }
        if (indicators.bb) {
            const bb = calcBollingerBands(candles);
            const su = chart.addSeries(LWC.LineSeries, { color: "rgba(99,102,241,0.5)", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
            const sl = chart.addSeries(LWC.LineSeries, { color: "rgba(99,102,241,0.5)", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
            const sm = chart.addSeries(LWC.LineSeries, { color: "rgba(99,102,241,0.3)", lineWidth: 1, lineStyle: LWC.LineStyle.Dotted, priceLineVisible: false, lastValueVisible: false });
            su.setData(bb.upper); sl.setData(bb.lower); sm.setData(bb.mid);
            indSeries.bb = [su, sl, sm];
        }
        if (indicators.vwap) {
            const s = chart.addSeries(LWC.LineSeries, { color: "#06b6d4", lineWidth: 2, title: "VWAP", priceLineVisible: false, lastValueVisible: false });
            s.setData(calcVWAP(candles));
            indSeries.vwap = [s];
        }
        if (indicators.rsi) {
            const s = chart.addSeries(LWC.LineSeries, { color: "#f59e0b", lineWidth: 1.5, priceScaleId: "rsi", title: "RSI", lastValueVisible: true });
            chart.priceScale("rsi").applyOptions({ scaleMargins: { top: 0.85, bottom: 0.02 }, autoScale: true });
            s.setData(calcRSI(candles));
            // 70/30 lines
            const rsiHigh = chart.addSeries(LWC.LineSeries, { color: "rgba(239,68,68,0.3)", lineWidth: 1, lineStyle: LWC.LineStyle.Dotted, priceScaleId: "rsi", priceLineVisible: false, lastValueVisible: false });
            const rsiLow = chart.addSeries(LWC.LineSeries, { color: "rgba(16,185,129,0.3)", lineWidth: 1, lineStyle: LWC.LineStyle.Dotted, priceScaleId: "rsi", priceLineVisible: false, lastValueVisible: false });
            const rsiData = calcRSI(candles);
            rsiHigh.setData(rsiData.map(d => ({ ...d, value: 70 }))); rsiLow.setData(rsiData.map(d => ({ ...d, value: 30 })));
            indSeries.rsi = [s, rsiHigh, rsiLow];
        }

        // ─── Signal Markers (v5 createSeriesMarkers — persists with live updates) ──────
        if (signal && indicators.signals) {
            const isBuy = signal.direction.includes("BUY");
            try {
                if (LWC.createSeriesMarkers) {
                    const markerPlugin = LWC.createSeriesMarkers(candleSeries, [{
                        time: candles[candles.length - 1].time,
                        position: isBuy ? "belowBar" : "aboveBar",
                        color: isBuy ? "#10b981" : "#ef4444",
                        shape: isBuy ? "arrowUp" : "arrowDown",
                        text: `${signal.direction} ${signal.confidence}%`,
                        size: 2,
                    }]);
                    seriesRef.current.markerPlugin = markerPlugin;
                }
            } catch (e) {
                console.warn("Signal markers error:", e);
            }
        }

        // ─── SL / TP / Entry as Price Lines (ALWAYS visible, scroll-proof) ──────
        if (signal && signal.entryPrice > 0 && indicators.sltp) {
            // Entry price line
            candleSeries.createPriceLine({
                price: signal.entryPrice,
                color: "#ffffff",
                lineWidth: 2,
                lineStyle: LWC.LineStyle.Solid,
                axisLabelVisible: true,
                title: `Entry $${fp(signal.entryPrice)}`,
                axisLabelColor: "#ffffff",
                axisLabelTextColor: "#000000",
            });

            // Stop Loss price line
            candleSeries.createPriceLine({
                price: signal.stopLoss,
                color: "#ef4444",
                lineWidth: 2,
                lineStyle: LWC.LineStyle.Dashed,
                axisLabelVisible: true,
                title: `SL $${fp(signal.stopLoss)}`,
                axisLabelColor: "#ef4444",
                axisLabelTextColor: "#ffffff",
            });

            // TP1, TP2, TP3 price lines
            const tpColors = ["#06b6d4", "#22d3ee", "#67e8f9"];
            const tpTextColors = ["#000000", "#000000", "#000000"];
            [signal.takeProfit1, signal.takeProfit2, signal.takeProfit3].forEach((tp, i) => {
                if (tp > 0) {
                    candleSeries.createPriceLine({
                        price: tp,
                        color: tpColors[i],
                        lineWidth: 1,
                        lineStyle: LWC.LineStyle.Dotted,
                        axisLabelVisible: true,
                        title: `TP${i + 1} $${fp(tp)}`,
                        axisLabelColor: tpColors[i],
                        axisLabelTextColor: tpTextColors[i],
                    });
                }
            });
        }

        seriesRef.current.indicators = indSeries;

        // Resize
        const handleResize = () => chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
        window.addEventListener("resize", handleResize);
        chart.timeScale().fitContent();

        return () => { window.removeEventListener("resize", handleResize); chart.remove(); chartRef.current = null; };
    }, [chartReady, candles, indicators, signal]);

    const toggle = (key: string) => setIndicators(prev => ({ ...prev, [key]: !prev[key] }));

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 0, height: "calc(100vh - 80px)", margin: -24 }}>
            {/* ─── TOP BAR ───── */}
            <div style={{ display: "flex", alignItems: "center", gap: 16, padding: "10px 20px", background: "rgba(10,11,20,0.9)", borderBottom: "1px solid rgba(255,255,255,0.06)", flexShrink: 0 }}>
                {/* Coin Info */}
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <div style={{ width: 32, height: 32, borderRadius: "50%", background: "linear-gradient(135deg,#6366f1,#06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 12, color: "#fff" }}>
                        {coinName.slice(0, 3).toUpperCase()}
                    </div>
                    <div>
                        <div style={{ fontWeight: 700, fontSize: 15, color: "#fff" }}>{coinName} <span style={{ color: "#6b7280", fontWeight: 400, fontSize: 12 }}>{symbol}</span></div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <span style={{ fontWeight: 700, fontSize: 18, color: "#fff", fontFamily: "JetBrains Mono" }}>${fp(currentPrice)}</span>
                            <span style={{ fontSize: 12, fontWeight: 600, color: changeColor }}>{change24h >= 0 ? "+" : ""}{change24h.toFixed(2)}%</span>
                        </div>
                    </div>
                </div>

                {/* Timeframe Selector */}
                <div style={{ display: "flex", gap: 3, marginLeft: 24, background: "rgba(255,255,255,0.03)", borderRadius: 8, padding: 3 }}>
                    {TIMEFRAMES.map(t => (
                        <button key={t.value} onClick={() => setTf(t.value)} style={{
                            padding: "5px 12px", borderRadius: 6, border: "none", cursor: "pointer", fontSize: 12, fontWeight: 600,
                            background: tf === t.value ? "#6366f1" : "transparent",
                            color: tf === t.value ? "#fff" : "#6b7280",
                            transition: "all 0.15s",
                        }}>{t.label}</button>
                    ))}
                </div>

                {/* Signal Badge */}
                {signal && signal.direction !== "HOLD" && (
                    <div style={{
                        marginLeft: "auto", padding: "6px 16px", borderRadius: 20,
                        background: signal.direction.includes("BUY") ? "rgba(16,185,129,0.12)" : "rgba(239,68,68,0.12)",
                        border: `1px solid ${signal.direction.includes("BUY") ? "rgba(16,185,129,0.3)" : "rgba(239,68,68,0.3)"}`,
                        color: signal.direction.includes("BUY") ? "#10b981" : "#ef4444",
                        fontSize: 13, fontWeight: 700,
                    }}>
                        {signal.direction.includes("STRONG") ? "🔥" : "📊"} {signal.direction} Active | Q: {signal.qualityScore}/100
                    </div>
                )}

                {loading && <div style={{ marginLeft: "auto", fontSize: 11, color: "#6b7280" }}>Loading...</div>}
                {!loading && (
                    <div style={{ marginLeft: signal && signal.direction !== "HOLD" ? 0 : "auto", display: "flex", alignItems: "center", gap: 6 }}>
                        <div style={{ width: 8, height: 8, borderRadius: "50%", background: isLive ? "#10b981" : "#ef4444", boxShadow: isLive ? "0 0 8px #10b981" : "none", animation: isLive ? "pulse 2s infinite" : "none" }} />
                        <span style={{ fontSize: 10, fontWeight: 600, color: isLive ? "#10b981" : "#ef4444" }}>{isLive ? "LIVE" : "OFFLINE"}</span>
                    </div>
                )}
            </div>

            {/* ─── MAIN AREA ───── */}
            <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>
                {/* Chart */}
                <div ref={chartContainerRef} style={{ flex: 1, background: "#0a0b14", position: "relative" }}>
                    {candles.length === 0 && !loading && (
                        <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", color: "#6b7280", fontSize: 14 }}>No chart data available</div>
                    )}
                </div>

                {/* ─── RIGHT PANEL ───── */}
                <div style={{ width: 280, background: "rgba(10,11,20,0.9)", borderLeft: "1px solid rgba(255,255,255,0.06)", overflowY: "auto", flexShrink: 0 }}>

                    {/* Signal Loading State */}
                    {!signal && signalLoading && (
                        <div style={{ padding: 16, borderBottom: "1px solid rgba(255,255,255,0.06)", textAlign: "center" }}>
                            <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 8, letterSpacing: 1 }}>Signal Overlay</div>
                            <div style={{ fontSize: 24, marginBottom: 6 }}>⏳</div>
                            <div style={{ fontSize: 12, color: "#f59e0b", fontWeight: 600 }}>Loading signals...</div>
                            <div style={{ fontSize: 10, color: "#6b7280", marginTop: 4 }}>AI server is starting. Overlay will appear automatically.</div>
                        </div>
                    )}
                    {!signal && !signalLoading && (
                        <div style={{ padding: 16, borderBottom: "1px solid rgba(255,255,255,0.06)", textAlign: "center" }}>
                            <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 8, letterSpacing: 1 }}>Signal Overlay</div>
                            <div style={{ fontSize: 24, marginBottom: 6 }}>📊</div>
                            <div style={{ fontSize: 12, color: "#6b7280" }}>No active signal for {coinName}</div>
                            <div style={{ fontSize: 10, color: "#6b7280", marginTop: 4 }}>Signal will appear when AI generates a trade.</div>
                        </div>
                    )}

                    {/* Active Signal Card */}
                    {signal && signal.direction !== "HOLD" && (
                        <div style={{ padding: 16, borderBottom: "1px solid rgba(255,255,255,0.06)" }}>
                            <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 8, letterSpacing: 1 }}>Active Signal</div>
                            <div style={{ textAlign: "center", marginBottom: 12 }}>
                                <div style={{
                                    display: "inline-block", padding: "6px 20px", borderRadius: 8, fontWeight: 800, fontSize: 14,
                                    background: signal.direction.includes("BUY") ? "linear-gradient(135deg,#10b981,#059669)" : "linear-gradient(135deg,#ef4444,#dc2626)",
                                    color: "#fff",
                                }}>{signal.direction}</div>
                                <div style={{ fontSize: 28, fontWeight: 800, marginTop: 6, color: signal.direction.includes("BUY") ? "#10b981" : "#ef4444" }}>{signal.confidence}%</div>
                                <div style={{ fontSize: 10, color: "#6b7280" }}>Confidence</div>
                            </div>

                            {/* Price Levels */}
                            <div style={{ background: "rgba(255,255,255,0.02)", borderRadius: 8, padding: 10, marginBottom: 10 }}>
                                {[
                                    { l: "Entry", v: signal.entryPrice, c: "#fff" },
                                    { l: "Stop Loss", v: signal.stopLoss, c: "#ef4444" },
                                    { l: "TP1 (50%)", v: signal.takeProfit1, c: "#06b6d4" },
                                    { l: "TP2 (30%)", v: signal.takeProfit2, c: "#22d3ee" },
                                    { l: "TP3 (20%)", v: signal.takeProfit3, c: "#67e8f9" },
                                ].map((p, i) => (
                                    <div key={i} style={{ display: "flex", justifyContent: "space-between", padding: "4px 0", fontSize: 11, borderBottom: i < 4 ? "1px solid rgba(255,255,255,0.04)" : "none" }}>
                                        <span style={{ color: "#6b7280" }}>{p.l}</span>
                                        <span style={{ fontWeight: 600, color: p.c, fontFamily: "JetBrains Mono" }}>${fp(p.v)}</span>
                                    </div>
                                ))}
                            </div>

                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "6px 0" }}>
                                <span style={{ color: "#6b7280" }}>R:R Ratio</span>
                                <span style={{ fontWeight: 700, color: signal.riskReward >= 2.5 ? "#10b981" : "#f59e0b" }}>{signal.riskReward}x</span>
                            </div>
                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "6px 0" }}>
                                <span style={{ color: "#6b7280" }}>Quality</span>
                                <span style={{ fontWeight: 700, color: signal.qualityScore >= 80 ? "#10b981" : "#f59e0b" }}>{signal.qualityScore}/100</span>
                            </div>
                            {signal.mlData?.modelVotes && (
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "6px 0" }}>
                                    <span style={{ color: "#6b7280" }}>Models Agree</span>
                                    <span style={{ fontWeight: 700, color: "#818cf8" }}>{signal.mlData.modelVotes}</span>
                                </div>
                            )}
                            {signal.version && (
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "6px 0" }}>
                                    <span style={{ color: "#6b7280" }}>Engine</span>
                                    <span style={{ fontWeight: 700, color: "#60a5fa" }}>NexusAI {signal.version}</span>
                                </div>
                            )}
                            {signal.regimeWarning && (
                                <div style={{ marginTop: 8, padding: "6px 8px", borderRadius: 6, background: "rgba(245,158,11,0.08)", border: "1px solid rgba(245,158,11,0.2)", fontSize: 10, color: "#f59e0b" }}>
                                    ⚠️ {signal.regimeWarning}
                                </div>
                            )}
                        </div>
                    )}

                    {/* Indicator Toggle Panel */}
                    <div style={{ padding: 16, borderBottom: "1px solid rgba(255,255,255,0.06)" }}>
                        <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 10, letterSpacing: 1 }}>📊 Indicators</div>
                        {[
                            { key: "ema20", label: "EMA 20", color: "#facc15" },
                            { key: "ema50", label: "EMA 50", color: "#3b82f6" },
                            { key: "ema200", label: "EMA 200", color: "#a855f7" },
                            { key: "bb", label: "Bollinger Bands", color: "#6366f1" },
                            { key: "vwap", label: "VWAP", color: "#06b6d4" },
                            { key: "rsi", label: "RSI (14)", color: "#f59e0b" },
                        ].map(ind => (
                            <label key={ind.key} style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 0", cursor: "pointer", fontSize: 12, color: indicators[ind.key] ? "#e5e7eb" : "#6b7280" }}>
                                <input type="checkbox" checked={indicators[ind.key]} onChange={() => toggle(ind.key)} style={{ accentColor: ind.color, cursor: "pointer" }} />
                                <span style={{ width: 8, height: 8, borderRadius: "50%", background: ind.color, flexShrink: 0, opacity: indicators[ind.key] ? 1 : 0.3 }} />
                                {ind.label}
                            </label>
                        ))}

                        <div style={{ fontSize: 9, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginTop: 12, marginBottom: 6, letterSpacing: 1 }}>Signal Overlay</div>
                        {[
                            { key: "signals", label: "🔼 Buy/Sell Markers" },
                            { key: "sltp", label: "📍 Entry / SL / TP Lines" },
                        ].map(ind => (
                            <label key={ind.key} style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 0", cursor: "pointer", fontSize: 12, color: indicators[ind.key] ? "#e5e7eb" : "#6b7280" }}>
                                <input type="checkbox" checked={indicators[ind.key]} onChange={() => toggle(ind.key)} style={{ accentColor: "#6366f1", cursor: "pointer" }} />
                                {ind.label}
                            </label>
                        ))}
                    </div>

                    {/* Coin Stats */}
                    <div style={{ padding: 16, borderBottom: "1px solid rgba(255,255,255,0.06)" }}>
                        <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 10, letterSpacing: 1 }}>📈 Market Data</div>
                        {candles.length > 0 && (() => {
                            const last24 = candles.slice(-24);
                            const high24 = Math.max(...last24.map(c => c.high));
                            const low24 = Math.min(...last24.map(c => c.low));
                            const vol24 = last24.reduce((s, c) => s + c.volume, 0);
                            const avgVol = candles.reduce((s, c) => s + c.volume, 0) / candles.length;
                            return [
                                { l: "24h High", v: `$${fp(high24)}`, c: "#10b981" },
                                { l: "24h Low", v: `$${fp(low24)}`, c: "#ef4444" },
                                { l: "24h Range", v: `${((high24 - low24) / low24 * 100).toFixed(2)}%`, c: "#f59e0b" },
                                { l: "24h Volume", v: `${(vol24 / 1e6).toFixed(1)}M`, c: "#6366f1" },
                                { l: "Vol vs Avg", v: `${(vol24 / 24 / avgVol * 100).toFixed(0)}%`, c: vol24 / 24 > avgVol ? "#10b981" : "#ef4444" },
                            ].map((s, i) => (
                                <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: 11, padding: "4px 0", borderBottom: i < 4 ? "1px solid rgba(255,255,255,0.03)" : "none" }}>
                                    <span style={{ color: "#6b7280" }}>{s.l}</span>
                                    <span style={{ fontWeight: 600, color: s.c, fontFamily: "JetBrains Mono" }}>{s.v}</span>
                                </div>
                            ));
                        })()}
                    </div>

                    {/* Quick Nav to other coins */}
                    <div style={{ padding: 16 }}>
                        <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#6b7280", marginBottom: 10, letterSpacing: 1 }}>🔗 Other Coins</div>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                            {Object.keys(COIN_NAMES).filter(s => s !== symbol).slice(0, 12).map(s => (
                                <a key={s} href={`/chart/${s}`} style={{
                                    padding: "4px 8px", borderRadius: 6, fontSize: 10, fontWeight: 600,
                                    background: "rgba(255,255,255,0.03)", color: "#9ca3af", textDecoration: "none",
                                    border: "1px solid rgba(255,255,255,0.04)", transition: "all 0.15s",
                                }}>{s.replace("USDT", "")}</a>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
