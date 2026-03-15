'use client';

import React, { useEffect, useRef, useState, useCallback } from 'react';
import {
    createChart,
    CandlestickSeries,
    LineSeries,
    AreaSeries,
    BarSeries,
    HistogramSeries,
    ColorType,
    CrosshairMode,
    LineStyle,
    Time,
} from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';
import {
    fetchCandles,
    fetchTicker,
    TIMEFRAMES,
    calculateSMA,
    calculateEMA,
    calculateBollingerBands,
    formatPrice,
    formatVolume,
    CandleData,
} from '@/lib/api';

interface ProChartProps {
    symbol: string;
}

type ChartType = 'candles' | 'line' | 'area' | 'bars';

interface Indicator {
    id: string;
    label: string;
    enabled: boolean;
    color: string;
}

export default function ProChart({ symbol }: ProChartProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    /* eslint-disable @typescript-eslint/no-explicit-any */
    const mainSeriesRef = useRef<ISeriesApi<any> | null>(null);
    const volumeSeriesRef = useRef<ISeriesApi<any> | null>(null);
    const indicatorSeriesRef = useRef<Map<string, ISeriesApi<any>>>(new Map());
    /* eslint-enable @typescript-eslint/no-explicit-any */

    const [timeframe, setTimeframe] = useState('1h');
    const [chartType, setChartType] = useState<ChartType>('candles');
    const [isLoading, setIsLoading] = useState(true);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [ohlc, setOhlc] = useState<{ open?: number; high?: number; low?: number; close?: number } | null>(null);
    const [currentPrice, setCurrentPrice] = useState<{
        price?: number; changePercent?: number; high?: number; low?: number; volume?: number; direction?: string;
    } | null>(null);
    const [candleData, setCandleData] = useState<CandleData[]>([]);

    const [indicators, setIndicators] = useState<Indicator[]>([
        { id: 'sma20', label: 'SMA 20', enabled: false, color: '#f59e0b' },
        { id: 'sma50', label: 'SMA 50', enabled: false, color: '#3b82f6' },
        { id: 'sma200', label: 'SMA 200', enabled: false, color: '#ef4444' },
        { id: 'ema12', label: 'EMA 12', enabled: false, color: '#10b981' },
        { id: 'ema26', label: 'EMA 26', enabled: false, color: '#8b5cf6' },
        { id: 'bb', label: 'Bollinger Bands', enabled: false, color: '#6366f1' },
    ]);

    const [showIndicatorMenu, setShowIndicatorMenu] = useState(false);
    const [showChartTypeMenu, setShowChartTypeMenu] = useState(false);
    const wsRef = useRef<WebSocket | null>(null);
    const priceIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

    // ======== CREATE CHART (lightweight-charts v5 API) ========
    const createChartInstance = useCallback(() => {
        if (!containerRef.current) return;
        if (chartRef.current) {
            chartRef.current.remove();
            chartRef.current = null;
            mainSeriesRef.current = null;
            volumeSeriesRef.current = null;
            indicatorSeriesRef.current.clear();
        }

        const chart = createChart(containerRef.current, {
            width: containerRef.current.clientWidth,
            height: isFullscreen ? window.innerHeight - 60 : 500,
            layout: {
                background: { type: ColorType.Solid, color: '#0a0b0f' },
                textColor: '#848e9c',
                fontSize: 12,
                fontFamily: "'Inter', -apple-system, sans-serif",
            },
            grid: {
                vertLines: { color: '#1a1c24', style: LineStyle.Dotted },
                horzLines: { color: '#1a1c24', style: LineStyle.Dotted },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: { width: 1, color: '#505866', style: LineStyle.Dashed, labelBackgroundColor: '#363a45' },
                horzLine: { width: 1, color: '#505866', style: LineStyle.Dashed, labelBackgroundColor: '#363a45' },
            },
            rightPriceScale: { borderColor: '#1a1c24', scaleMargins: { top: 0.05, bottom: 0.2 }, autoScale: true },
            timeScale: {
                borderColor: '#1a1c24', timeVisible: true,
                secondsVisible: timeframe === '1m' || timeframe === '3m',
                rightOffset: 10, barSpacing: 8, minBarSpacing: 2,
            },
            handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
            handleScale: { axisPressedMouseMove: { time: true, price: true }, mouseWheel: true, pinch: true },
        });

        // v5 API: chart.addSeries(SeriesDefinition, options)
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        let mainSeries: ISeriesApi<any>;
        switch (chartType) {
            case 'line':
                mainSeries = chart.addSeries(LineSeries, { color: '#2962ff', lineWidth: 2, crosshairMarkerVisible: true, crosshairMarkerRadius: 4, priceLineVisible: true, lastValueVisible: true });
                break;
            case 'area':
                mainSeries = chart.addSeries(AreaSeries, { topColor: 'rgba(41, 98, 255, 0.3)', bottomColor: 'rgba(41, 98, 255, 0.0)', lineColor: '#2962ff', lineWidth: 2, crosshairMarkerVisible: true, priceLineVisible: true, lastValueVisible: true });
                break;
            case 'bars':
                mainSeries = chart.addSeries(BarSeries, { upColor: '#0ecb81', downColor: '#f6465d', thinBars: false });
                break;
            default:
                mainSeries = chart.addSeries(CandlestickSeries, { upColor: '#0ecb81', downColor: '#f6465d', borderDownColor: '#f6465d', borderUpColor: '#0ecb81', wickDownColor: '#f6465d', wickUpColor: '#0ecb81' });
                break;
        }
        mainSeriesRef.current = mainSeries;

        // Volume histogram
        const volumeSeries = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: 'vol' });
        chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.85, bottom: 0 } });
        volumeSeriesRef.current = volumeSeries;

        // Crosshair OHLC overlay
        chart.subscribeCrosshairMove((param) => {
            if (param.time && param.seriesData.size > 0) {
                const d = param.seriesData.get(mainSeries);
                if (d) setOhlc(d as { open?: number; high?: number; low?: number; close?: number });
            }
        });

        chartRef.current = chart;

        const ro = new ResizeObserver(() => {
            if (containerRef.current && chartRef.current) {
                chartRef.current.applyOptions({ width: containerRef.current.clientWidth });
            }
        });
        ro.observe(containerRef.current);
        return () => ro.disconnect();
    }, [chartType, isFullscreen, timeframe]);

    // ======== INDICATORS ========
    const updateIndicators = useCallback((candles: CandleData[]) => {
        if (!chartRef.current) return;
        const closes = candles.map(c => c.close);
        indicatorSeriesRef.current.forEach((series) => {
            try { chartRef.current?.removeSeries(series); } catch { /* noop */ }
        });
        indicatorSeriesRef.current.clear();

        const makeLineData = (vals: (number | null)[]) =>
            candles.map((c, i) => ({ time: c.time as Time, value: vals[i] }))
                .filter(d => d.value !== null && d.value !== undefined) as { time: Time; value: number }[];

        indicators.forEach((ind) => {
            if (!ind.enabled || !chartRef.current) return;
            let values: (number | null)[] = [];

            switch (ind.id) {
                case 'sma20': values = calculateSMA(closes, 20); break;
                case 'sma50': values = calculateSMA(closes, 50); break;
                case 'sma200': values = calculateSMA(closes, 200); break;
                case 'ema12': values = calculateEMA(closes, 12); break;
                case 'ema26': values = calculateEMA(closes, 26); break;
                case 'bb': {
                    const bb = calculateBollingerBands(closes, 20, 2);
                    const upper = chartRef.current.addSeries(LineSeries, { color: 'rgba(99,102,241,0.5)', lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false });
                    upper.setData(makeLineData(bb.upper));
                    indicatorSeriesRef.current.set('bb_upper', upper);

                    const middle = chartRef.current.addSeries(LineSeries, { color: 'rgba(99,102,241,0.7)', lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
                    middle.setData(makeLineData(bb.middle));
                    indicatorSeriesRef.current.set('bb_middle', middle);

                    const lower = chartRef.current.addSeries(LineSeries, { color: 'rgba(99,102,241,0.5)', lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false });
                    lower.setData(makeLineData(bb.lower));
                    indicatorSeriesRef.current.set('bb_lower', lower);
                    return;
                }
            }

            if (values.length > 0) {
                const lineSeries = chartRef.current!.addSeries(LineSeries, { color: ind.color, lineWidth: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
                lineSeries.setData(makeLineData(values));
                indicatorSeriesRef.current.set(ind.id, lineSeries);
            }
        });
    }, [indicators]);

    // ======== LOAD DATA ========
    const loadData = useCallback(async () => {
        setIsLoading(true);
        const candles = await fetchCandles(symbol, timeframe, 1000);
        if (candles.length === 0) { setIsLoading(false); return; }
        setCandleData(candles);
        if (!mainSeriesRef.current || !volumeSeriesRef.current) { setIsLoading(false); return; }

        if (chartType === 'line' || chartType === 'area') {
            mainSeriesRef.current.setData(candles.map(c => ({ time: c.time as Time, value: c.close })));
        } else {
            mainSeriesRef.current.setData(candles.map(c => ({ time: c.time as Time, open: c.open, high: c.high, low: c.low, close: c.close })));
        }

        volumeSeriesRef.current.setData(candles.map(c => ({
            time: c.time as Time, value: c.volume,
            color: c.close >= c.open ? 'rgba(14,203,129,0.25)' : 'rgba(246,70,93,0.25)',
        })));

        updateIndicators(candles);
        chartRef.current?.timeScale().fitContent();
        setIsLoading(false);
    }, [symbol, timeframe, chartType, updateIndicators]);

    // ======== LIVE WEBSOCKET ========
    const connectWebSocket = useCallback(() => {
        if (wsRef.current) wsRef.current.close();
        const stream = `${symbol.toLowerCase()}@kline_${timeframe}`;
        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${stream}`);

        ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data);
                if (msg.k) {
                    const k = msg.k;
                    const candle = {
                        time: (k.t / 1000) as Time,
                        open: parseFloat(k.o), high: parseFloat(k.h),
                        low: parseFloat(k.l), close: parseFloat(k.c),
                        volume: parseFloat(k.v),
                    };
                    if (mainSeriesRef.current) {
                        if (chartType === 'line' || chartType === 'area') {
                            mainSeriesRef.current.update({ time: candle.time, value: candle.close });
                        } else {
                            mainSeriesRef.current.update(candle);
                        }
                    }
                    if (volumeSeriesRef.current) {
                        volumeSeriesRef.current.update({
                            time: candle.time, value: candle.volume,
                            color: candle.close >= candle.open ? 'rgba(14,203,129,0.25)' : 'rgba(246,70,93,0.25)',
                        });
                    }
                    setCurrentPrice(prev => ({ ...prev, price: candle.close, direction: candle.close >= candle.open ? 'up' : 'down' }));
                }
            } catch { /* noop */ }
        };
        ws.onclose = () => { setTimeout(() => { if (wsRef.current === ws) connectWebSocket(); }, 3000); };
        wsRef.current = ws;
    }, [symbol, timeframe, chartType]);

    // Poll ticker for header data
    useEffect(() => {
        const poll = async () => {
            const ticker = await fetchTicker(symbol);
            if (ticker) setCurrentPrice(prev => ({ ...prev, ...ticker }));
        };
        poll();
        priceIntervalRef.current = setInterval(poll, 3000);
        return () => { if (priceIntervalRef.current) clearInterval(priceIntervalRef.current); };
    }, [symbol]);

    // ======== LIFECYCLE ========
    useEffect(() => { createChartInstance(); }, [createChartInstance]);
    useEffect(() => { if (chartRef.current && mainSeriesRef.current) loadData(); }, [loadData]);
    useEffect(() => { connectWebSocket(); return () => { if (wsRef.current) { wsRef.current.close(); wsRef.current = null; } }; }, [connectWebSocket]);
    useEffect(() => { if (candleData.length > 0) updateIndicators(candleData); }, [indicators, updateIndicators, candleData]);

    useEffect(() => {
        const h = () => { if (containerRef.current && chartRef.current) chartRef.current.applyOptions({ width: containerRef.current.clientWidth, height: isFullscreen ? window.innerHeight - 60 : 500 }); };
        window.addEventListener('resize', h);
        return () => window.removeEventListener('resize', h);
    }, [isFullscreen]);

    const toggleFullscreen = useCallback(() => setIsFullscreen(p => !p), []);

    useEffect(() => {
        const handleKey = (e: KeyboardEvent) => {
            if (e.key === 'Escape' && isFullscreen) setIsFullscreen(false);
            if (e.key === 'f' && !e.ctrlKey && !e.metaKey && document.activeElement?.tagName !== 'INPUT') toggleFullscreen();
        };
        window.addEventListener('keydown', handleKey);
        return () => window.removeEventListener('keydown', handleKey);
    }, [isFullscreen, toggleFullscreen]);

    const displaySymbol = symbol.replace('USDT', '/USDT');
    const isUp = (currentPrice?.changePercent ?? 0) >= 0 || currentPrice?.direction === 'up';

    return (
        <div className={isFullscreen ? 'fixed inset-0 z-50' : 'relative'} style={{ background: '#0a0b0f' }}>
            {/* TOP TOOLBAR */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 12px', background: '#0a0b0f', borderBottom: '1px solid #1a1c24' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                    <span style={{ color: 'white', fontWeight: 700, fontSize: 16 }}>{displaySymbol}</span>
                    {currentPrice?.price && (
                        <>
                            <span style={{ fontSize: 16, fontWeight: 700, fontFamily: 'var(--font-mono)', color: isUp ? '#0ecb81' : '#f6465d' }}>
                                ${formatPrice(currentPrice.price)}
                            </span>
                            {currentPrice.changePercent !== undefined && (
                                <span style={{ fontSize: 12, padding: '2px 8px', borderRadius: 4, color: isUp ? '#0ecb81' : '#f6465d', background: isUp ? 'rgba(14,203,129,0.1)' : 'rgba(246,70,93,0.1)' }}>
                                    {isUp ? '+' : ''}{currentPrice.changePercent?.toFixed(2)}%
                                </span>
                            )}
                        </>
                    )}
                    {currentPrice?.high && (
                        <div style={{ display: 'flex', gap: 12, fontSize: 11, color: '#64748b' }} className="hide-mobile">
                            <span>H: <span style={{ color: '#0ecb81' }}>${formatPrice(currentPrice.high)}</span></span>
                            <span>L: <span style={{ color: '#f6465d' }}>${formatPrice(currentPrice.low!)}</span></span>
                            {currentPrice.volume && <span>Vol: <span style={{ color: '#f1f5f9' }}>{formatVolume(currentPrice.volume)}</span></span>}
                        </div>
                    )}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginRight: 8 }}>
                        <div className="live-dot" style={{ width: 6, height: 6 }} />
                        <span style={{ fontSize: 10, color: '#10b981', fontWeight: 600 }}>LIVE</span>
                    </div>
                    <button onClick={toggleFullscreen} style={{ padding: 4, fontSize: 16, cursor: 'pointer', border: 'none', background: 'none', color: '#94a3b8' }} title="Fullscreen (F)">
                        {isFullscreen ? '✕' : '⛶'}
                    </button>
                </div>
            </div>

            {/* SECOND TOOLBAR — Timeframes + Chart Type + Indicators */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '4px 12px', background: '#0a0b0f', borderBottom: '1px solid #1a1c24' }}>
                <div style={{ display: 'flex', gap: 2 }}>
                    {TIMEFRAMES.map(tf => (
                        <button key={tf.value} onClick={() => setTimeframe(tf.value)}
                            style={{
                                padding: '4px 8px', fontSize: 11, borderRadius: 4, fontWeight: 500, border: 'none', cursor: 'pointer',
                                background: timeframe === tf.value ? '#4f46e5' : 'transparent',
                                color: timeframe === tf.value ? 'white' : '#64748b', transition: 'all 0.15s',
                            }}>{tf.label}</button>
                    ))}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, position: 'relative' }}>
                    {/* Chart Type Dropdown */}
                    <div style={{ position: 'relative' }}>
                        <button onClick={() => { setShowChartTypeMenu(!showChartTypeMenu); setShowIndicatorMenu(false); }}
                            style={{ padding: '4px 10px', fontSize: 11, color: '#94a3b8', background: 'none', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4 }}>
                            {chartType === 'candles' ? '🕯️ Candles' : chartType === 'line' ? '📈 Line' : chartType === 'area' ? '📊 Area' : '📉 Bars'} ▾
                        </button>
                        {showChartTypeMenu && (
                            <div style={{ position: 'absolute', right: 0, top: '100%', marginTop: 4, background: '#1e2030', border: '1px solid #2a2d3a', borderRadius: 8, boxShadow: '0 8px 32px rgba(0,0,0,0.5)', zIndex: 50, padding: 4, minWidth: 140 }}>
                                {(['candles', 'line', 'area', 'bars'] as ChartType[]).map(type => (
                                    <button key={type} onClick={() => { setChartType(type); setShowChartTypeMenu(false); }}
                                        style={{
                                            display: 'block', width: '100%', textAlign: 'left', padding: '6px 12px', fontSize: 11, border: 'none', cursor: 'pointer', borderRadius: 4,
                                            background: chartType === type ? 'rgba(79,70,229,0.2)' : 'transparent',
                                            color: chartType === type ? '#818cf8' : '#94a3b8',
                                        }}>
                                        {type === 'candles' ? '🕯️ Candlestick' : type === 'line' ? '📈 Line' : type === 'area' ? '📊 Area' : '📉 OHLC Bars'}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Indicators Dropdown */}
                    <div style={{ position: 'relative' }}>
                        <button onClick={() => { setShowIndicatorMenu(!showIndicatorMenu); setShowChartTypeMenu(false); }}
                            style={{ padding: '4px 10px', fontSize: 11, color: '#94a3b8', background: 'none', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4 }}>
                            📐 Indicators ({indicators.filter(i => i.enabled).length}) ▾
                        </button>
                        {showIndicatorMenu && (
                            <div style={{ position: 'absolute', right: 0, top: '100%', marginTop: 4, background: '#1e2030', border: '1px solid #2a2d3a', borderRadius: 8, boxShadow: '0 8px 32px rgba(0,0,0,0.5)', zIndex: 50, padding: 8, minWidth: 200 }}>
                                <div style={{ fontSize: 10, color: '#64748b', fontWeight: 600, padding: '0 8px 4px' }}>Overlays</div>
                                {indicators.map(ind => (
                                    <button key={ind.id} onClick={() => setIndicators(prev => prev.map(i => i.id === ind.id ? { ...i, enabled: !i.enabled } : i))}
                                        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%', padding: '6px 8px', fontSize: 11, border: 'none', cursor: 'pointer', borderRadius: 4, background: 'transparent', color: '#d1d5db' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                            <div style={{ width: 12, height: 2, borderRadius: 1, background: ind.color }} />
                                            <span>{ind.label}</span>
                                        </div>
                                        <div style={{
                                            width: 16, height: 16, borderRadius: 3, display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            border: ind.enabled ? '1px solid #4f46e5' : '1px solid #4a5568',
                                            background: ind.enabled ? '#4f46e5' : 'transparent',
                                        }}>
                                            {ind.enabled && <span style={{ fontSize: 10, color: 'white' }}>✓</span>}
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    <button onClick={() => chartRef.current?.timeScale().fitContent()}
                        style={{ padding: '4px 8px', fontSize: 11, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer' }}>
                        ⟲ Reset
                    </button>
                </div>
            </div>

            {/* OHLC DATA OVERLAY */}
            {ohlc && ohlc.open !== undefined && (
                <div style={{ position: 'absolute', top: 90, left: 16, zIndex: 10, display: 'flex', gap: 12, fontSize: 11, pointerEvents: 'none' }}>
                    <span style={{ color: '#64748b' }}>O <span style={{ color: 'white', fontFamily: 'var(--font-mono)' }}>{formatPrice(ohlc.open)}</span></span>
                    <span style={{ color: '#64748b' }}>H <span style={{ color: '#0ecb81', fontFamily: 'var(--font-mono)' }}>{formatPrice(ohlc.high!)}</span></span>
                    <span style={{ color: '#64748b' }}>L <span style={{ color: '#f6465d', fontFamily: 'var(--font-mono)' }}>{formatPrice(ohlc.low!)}</span></span>
                    <span style={{ color: '#64748b' }}>C <span style={{ color: 'white', fontFamily: 'var(--font-mono)' }}>{formatPrice(ohlc.close!)}</span></span>
                </div>
            )}

            {/* Active indicator labels */}
            <div style={{ position: 'absolute', top: 90, right: 16, zIndex: 10, display: 'flex', flexDirection: 'column', gap: 2, pointerEvents: 'none' }}>
                {indicators.filter(i => i.enabled).map(ind => (
                    <span key={ind.id} style={{ fontSize: 10, color: ind.color }}>{ind.label}</span>
                ))}
            </div>

            {/* CHART CANVAS */}
            <div style={{ position: 'relative' }}>
                {isLoading && (
                    <div style={{ position: 'absolute', inset: 0, zIndex: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(10,11,15,0.8)' }}>
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
                            <div style={{ width: 32, height: 32, border: '2px solid #4f46e5', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin-slow 1s linear infinite' }} />
                            <span style={{ fontSize: 13, color: '#64748b' }}>Loading chart...</span>
                        </div>
                    </div>
                )}
                <div ref={containerRef} style={{ width: '100%' }} />
            </div>

            {/* Close menus overlay */}
            {(showIndicatorMenu || showChartTypeMenu) && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 40 }} onClick={() => { setShowIndicatorMenu(false); setShowChartTypeMenu(false); }} />
            )}
        </div>
    );
}
