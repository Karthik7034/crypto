'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
    createChart,
    CandlestickSeries,
    HistogramSeries,
    ColorType,
    CrosshairMode,
    LineStyle,
} from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';
import { getCandles } from '@/lib/binance';
import { formatPrice } from '@/lib/coins';

interface Props {
    symbol: string;
    timeframe: string;
}

export default function Chart({ symbol, timeframe }: Props) {
    const ref = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const seriesRef = useRef<ISeriesApi<any> | null>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const volRef = useRef<ISeriesApi<any> | null>(null);
    const wsRef = useRef<WebSocket | null>(null);
    const [ohlc, setOhlc] = useState<{ open?: number; high?: number; low?: number; close?: number } | null>(null);

    // Create chart — using lightweight-charts v5 API
    useEffect(() => {
        if (!ref.current) return;
        if (chartRef.current) { chartRef.current.remove(); chartRef.current = null; }

        const chart = createChart(ref.current, {
            width: ref.current.clientWidth,
            height: ref.current.clientHeight,
            layout: {
                background: { type: ColorType.Solid, color: '#0b0e11' },
                textColor: '#848e9c',
                fontSize: 11,
            },
            grid: {
                vertLines: { color: '#1b1f27', style: LineStyle.Dotted },
                horzLines: { color: '#1b1f27', style: LineStyle.Dotted },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: { color: '#505866', style: LineStyle.Dashed, labelBackgroundColor: '#363a45' },
                horzLine: { color: '#505866', style: LineStyle.Dashed, labelBackgroundColor: '#363a45' },
            },
            rightPriceScale: {
                borderColor: '#1b1f27',
                scaleMargins: { top: 0.05, bottom: 0.2 },
            },
            timeScale: {
                borderColor: '#1b1f27',
                timeVisible: true,
                secondsVisible: ['1m', '3m', '5m'].includes(timeframe),
                rightOffset: 8,
                barSpacing: 7,
            },
            handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true },
            handleScale: {
                mouseWheel: true,
                pinch: true,
                axisPressedMouseMove: { time: true, price: true },
            },
        });

        // v5 API: chart.addSeries(SeriesType, options)
        const series = chart.addSeries(CandlestickSeries, {
            upColor: '#0ecb81',
            downColor: '#f6465d',
            borderUpColor: '#0ecb81',
            borderDownColor: '#f6465d',
            wickUpColor: '#0ecb81',
            wickDownColor: '#f6465d',
        });

        const vol = chart.addSeries(HistogramSeries, {
            priceFormat: { type: 'volume' },
            priceScaleId: 'vol',
        });
        chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.85, bottom: 0 } });

        chart.subscribeCrosshairMove((p) => {
            if (p.time) {
                const d = p.seriesData.get(series);
                if (d) setOhlc(d as { open?: number; high?: number; low?: number; close?: number });
            }
        });

        chartRef.current = chart;
        seriesRef.current = series;
        volRef.current = vol;

        const ro = new ResizeObserver(() => {
            if (ref.current) chart.applyOptions({ width: ref.current.clientWidth, height: ref.current.clientHeight });
        });
        ro.observe(ref.current);

        return () => { ro.disconnect(); chart.remove(); chartRef.current = null; };
    }, [timeframe]);

    // Load data
    useEffect(() => {
        if (!seriesRef.current) return;
        (async () => {
            const candles = await getCandles(symbol, timeframe, 1000);
            if (!candles.length || !seriesRef.current) return;
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            seriesRef.current.setData(candles.map((c: any) => ({
                time: c.time, open: c.open, high: c.high, low: c.low, close: c.close,
            })));
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            volRef.current?.setData(candles.map((c: any) => ({
                time: c.time,
                value: c.volume,
                color: c.close >= c.open ? 'rgba(14,203,129,0.2)' : 'rgba(246,70,93,0.2)',
            })));
            chartRef.current?.timeScale().fitContent();
        })();
    }, [symbol, timeframe]);

    // WebSocket live updates
    useEffect(() => {
        wsRef.current?.close();
        const ws = new WebSocket(`wss://stream.binance.com:9443/ws/${symbol.toLowerCase()}@kline_${timeframe}`);
        ws.onmessage = (e) => {
            try {
                const k = JSON.parse(e.data).k;
                if (!k || !seriesRef.current) return;
                seriesRef.current.update({
                    time: k.t / 1000,
                    open: +k.o,
                    high: +k.h,
                    low: +k.l,
                    close: +k.c,
                });
                volRef.current?.update({
                    time: k.t / 1000,
                    value: +k.v,
                    color: +k.c >= +k.o ? 'rgba(14,203,129,0.2)' : 'rgba(246,70,93,0.2)',
                });
            } catch { /* noop */ }
        };
        wsRef.current = ws;
        return () => ws.close();
    }, [symbol, timeframe]);

    return (
        <div className="relative w-full h-full">
            {ohlc && ohlc.open !== undefined && (
                <div className="absolute top-2 left-3 z-10 flex gap-3 text-[10px] pointer-events-none">
                    <span className="text-gray-500">O <span className="text-white font-mono">{formatPrice(ohlc.open)}</span></span>
                    <span className="text-gray-500">H <span className="text-green-400 font-mono">{formatPrice(ohlc.high!)}</span></span>
                    <span className="text-gray-500">L <span className="text-red-400 font-mono">{formatPrice(ohlc.low!)}</span></span>
                    <span className="text-gray-500">C <span className="text-white font-mono">{formatPrice(ohlc.close!)}</span></span>
                </div>
            )}
            <div ref={ref} className="w-full h-full" />
        </div>
    );
}
