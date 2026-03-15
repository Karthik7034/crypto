"use client";
import { useState, useEffect, useCallback, useRef } from "react";

interface PriceData {
    price: number;
    change24h: number;
    volume: number;
    marketCap: number;
}

export function usePrices(refreshInterval = 30000) {
    const [prices, setPrices] = useState<Record<string, PriceData>>({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchPrices = useCallback(async () => {
        try {
            const res = await fetch("/api/prices");
            if (!res.ok) throw new Error("Failed to fetch");
            const data = await res.json();
            setPrices(data);
            setError(null);
        } catch (e) {
            setError((e as Error).message);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchPrices();
        const interval = setInterval(fetchPrices, refreshInterval);
        return () => clearInterval(interval);
    }, [fetchPrices, refreshInterval]);

    return { prices, loading, error, refresh: fetchPrices };
}

export function useBinanceWS(symbols: string[] = ["btcusdt", "ethusdt", "solusdt", "bnbusdt", "xrpusdt"]) {
    const [tickers, setTickers] = useState<Record<string, { price: number; change: number }>>({});
    const wsRef = useRef<WebSocket | null>(null);

    useEffect(() => {
        const streams = symbols.map((s) => `${s}@ticker`).join("/");
        const wsUrl = `wss://stream.binance.com:9443/ws/${streams}`;

        try {
            const ws = new WebSocket(wsUrl);
            wsRef.current = ws;

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.s) {
                        const symbol = data.s.replace("USDT", "");
                        setTickers((prev) => ({
                            ...prev,
                            [symbol]: {
                                price: parseFloat(data.c),
                                change: parseFloat(data.P),
                            },
                        }));
                    }
                } catch { /* ignore parse errors */ }
            };

            ws.onerror = () => {
                // Silently fall back to API polling
                console.log("WebSocket unavailable, using API polling");
            };
        } catch {
            // WebSocket not available
        }

        return () => {
            if (wsRef.current) wsRef.current.close();
        };
    }, [symbols]);

    return tickers;
}

export function useMarketChart(symbol = "BTC", days = 7) {
    const [chart, setChart] = useState<{ prices: [number, number][]; volumes: [number, number][] } | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        async function fetchChart() {
            try {
                const res = await fetch(`/api/market?symbol=${symbol}&days=${days}`);
                const data = await res.json();
                setChart(data);
            } catch {
                // Use empty chart
            } finally {
                setLoading(false);
            }
        }
        fetchChart();
    }, [symbol, days]);

    return { chart, loading };
}
