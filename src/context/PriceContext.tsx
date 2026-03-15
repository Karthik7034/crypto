"use client";
import { createContext, useContext, useState, useEffect, useRef, useCallback, ReactNode } from "react";

interface TickerData {
    price: number;
    change: number;
    changePercent: number;
    volume: number;
    high24h: number;
    low24h: number;
    bid: number;
    ask: number;
    direction: "up" | "down" | "neutral";
}

interface PriceContextType {
    prices: Record<string, TickerData>;
    isConnected: boolean;
    lastUpdate: number;
}

const DEFAULT_CTX: PriceContextType = { prices: {}, isConnected: false, lastUpdate: 0 };
const PriceContext = createContext<PriceContextType>(DEFAULT_CTX);

// Hook: get full context
export function usePriceContext() {
    return useContext(PriceContext);
}

// Hook: backwards-compatible (used by TopBar, etc.)
export function useLivePrices(): Record<string, { price: number; change: number }> {
    const { prices } = useContext(PriceContext);
    const result: Record<string, { price: number; change: number }> = {};
    for (const [symbol, data] of Object.entries(prices)) {
        result[symbol] = { price: data.price, change: data.changePercent };
    }
    return result;
}

const WS_SYMBOLS = [
    "btcusdt", "ethusdt", "solusdt", "bnbusdt", "xrpusdt",
    "adausdt", "dogeusdt", "avaxusdt", "dotusdt", "linkusdt",
    "arbusdt", "opusdt", "maticusdt", "atomusdt",
];

export function PriceProvider({ children }: { children: ReactNode }) {
    const [prices, setPrices] = useState<Record<string, TickerData>>({});
    const [isConnected, setIsConnected] = useState(false);
    const [lastUpdate, setLastUpdate] = useState(0);
    const wsRef = useRef<WebSocket | null>(null);
    const prevPricesRef = useRef<Record<string, number>>({});
    const reconnectTimer = useRef<NodeJS.Timeout | null>(null);
    const reconnectAttempts = useRef(0);

    const connect = useCallback(() => {
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) return;

        // Use full @ticker for rich data (24h stats, volume, bid/ask)
        const streams = WS_SYMBOLS.map(s => `${s}@ticker`).join("/");
        const url = `wss://stream.binance.com:9443/stream?streams=${streams}`;

        try {
            const ws = new WebSocket(url);
            wsRef.current = ws;

            ws.onopen = () => {
                console.log("✅ Binance WebSocket connected — real-time prices streaming");
                setIsConnected(true);
                reconnectAttempts.current = 0;
            };

            ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);
                    if (!msg.data) return;
                    const d = msg.data;
                    const symbol = (d.s || "").replace("USDT", "");
                    const price = parseFloat(d.c);
                    const prev = prevPricesRef.current[symbol] || price;
                    const direction: "up" | "down" | "neutral" =
                        price > prev ? "up" : price < prev ? "down" : "neutral";

                    prevPricesRef.current[symbol] = price;

                    setPrices(p => ({
                        ...p,
                        [symbol]: {
                            price,
                            change: parseFloat(d.p || "0"),        // absolute change
                            changePercent: parseFloat(d.P || "0"), // percent change
                            volume: parseFloat(d.v || "0"),        // 24h volume in base asset
                            high24h: parseFloat(d.h || "0"),
                            low24h: parseFloat(d.l || "0"),
                            bid: parseFloat(d.b || "0"),
                            ask: parseFloat(d.a || "0"),
                            direction,
                        },
                    }));
                    setLastUpdate(Date.now());
                } catch { /* skip */ }
            };

            ws.onerror = () => {
                console.warn("[WS] Error — falling back to REST");
                setIsConnected(false);
            };

            ws.onclose = () => {
                console.warn("[WS] Disconnected");
                setIsConnected(false);
                wsRef.current = null;
                // Exponential backoff reconnect
                const delay = Math.min(3000 * Math.pow(1.5, reconnectAttempts.current), 30000);
                reconnectAttempts.current++;
                reconnectTimer.current = setTimeout(connect, delay);
            };
        } catch {
            console.warn("[WS] Failed to connect — using REST");
            fetchPricesFromAPI();
        }
    }, []);

    const fetchPricesFromAPI = useCallback(async () => {
        try {
            const res = await fetch("/api/prices");
            const data = await res.json();
            const newPrices: Record<string, TickerData> = {};
            for (const [symbol, info] of Object.entries(data)) {
                const d = info as { price: number; change24h: number; volume: number };
                const prev = prevPricesRef.current[symbol] || d.price;
                prevPricesRef.current[symbol] = d.price;
                newPrices[symbol] = {
                    price: d.price,
                    change: 0,
                    changePercent: d.change24h || 0,
                    volume: d.volume || 0,
                    high24h: 0,
                    low24h: 0,
                    bid: d.price,
                    ask: d.price,
                    direction: d.price > prev ? "up" : d.price < prev ? "down" : "neutral",
                };
            }
            setPrices(newPrices);
            setLastUpdate(Date.now());
        } catch { /* silent */ }
    }, []);

    useEffect(() => {
        connect();

        // REST fallback polling (every 10s if WS is down)
        const interval = setInterval(() => {
            if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
                fetchPricesFromAPI();
            }
        }, 10000);

        return () => {
            clearInterval(interval);
            if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
            if (wsRef.current) wsRef.current.close();
        };
    }, [connect, fetchPricesFromAPI]);

    return (
        <PriceContext.Provider value={{ prices, isConnected, lastUpdate }}>
            {children}
        </PriceContext.Provider>
    );
}
