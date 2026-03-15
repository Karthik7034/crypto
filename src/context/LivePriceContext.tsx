"use client";

import { createContext, useContext, useState, useEffect, useCallback, useRef, ReactNode } from "react";

// Symbols we track
const SYMBOLS = ["btcusdt", "ethusdt", "solusdt", "bnbusdt", "xrpusdt", "dogeusdt", "adausdt", "avaxusdt", "dotusdt", "linkusdt", "uniusdt", "atomusdt", "ltcusdt", "nearusdt", "arbusdt", "opusdt"];

interface TickerData {
    symbol: string;
    price: number;
    change24h: number;
    changePercent24h: number;
    high24h: number;
    low24h: number;
    volume: number;
    bid: number;
    ask: number;
    timestamp: number;
    direction: "up" | "down" | "neutral";
}

interface LiveContextType {
    prices: Record<string, TickerData>;
    isConnected: boolean;
    lastUpdate: number;
}

const LiveContext = createContext<LiveContextType>({
    prices: {},
    isConnected: false,
    lastUpdate: 0,
});

export function useLivePrices() {
    return useContext(LiveContext);
}

export function LivePriceProvider({ children }: { children: ReactNode }) {
    const [prices, setPrices] = useState<Record<string, TickerData>>({});
    const [isConnected, setIsConnected] = useState(false);
    const [lastUpdate, setLastUpdate] = useState(0);
    const wsRef = useRef<WebSocket | null>(null);
    const prevPrices = useRef<Record<string, number>>({});
    const reconnectTimer = useRef<NodeJS.Timeout | null>(null);
    const reconnectAttempts = useRef(0);

    const connect = useCallback(() => {
        // Clean up existing connection
        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }

        const streams = SYMBOLS.map(s => `${s}@ticker`).join("/");
        const url = `wss://stream.binance.com:9443/stream?streams=${streams}`;

        try {
            const ws = new WebSocket(url);
            wsRef.current = ws;

            ws.onopen = () => {
                console.log("✅ [Binance WS] Connected — live prices streaming");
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
                    const prev = prevPrices.current[symbol] || price;
                    const direction: "up" | "down" | "neutral" =
                        price > prev ? "up" : price < prev ? "down" : "neutral";

                    prevPrices.current[symbol] = price;

                    setPrices(p => ({
                        ...p,
                        [symbol]: {
                            symbol,
                            price,
                            change24h: parseFloat(d.p),
                            changePercent24h: parseFloat(d.P),
                            high24h: parseFloat(d.h),
                            low24h: parseFloat(d.l),
                            volume: parseFloat(d.v),
                            bid: parseFloat(d.b),
                            ask: parseFloat(d.a),
                            timestamp: d.E,
                            direction,
                        },
                    }));
                    setLastUpdate(Date.now());
                } catch { /* skip */ }
            };

            ws.onerror = () => {
                console.warn("[Binance WS] Error");
                setIsConnected(false);
            };

            ws.onclose = () => {
                console.warn("[Binance WS] Disconnected");
                setIsConnected(false);
                wsRef.current = null;

                // Exponential backoff reconnect
                const delay = Math.min(3000 * Math.pow(1.5, reconnectAttempts.current), 30000);
                reconnectAttempts.current++;
                console.log(`[Binance WS] Reconnecting in ${delay}ms...`);
                reconnectTimer.current = setTimeout(connect, delay);
            };
        } catch {
            // Fallback to REST polling if WebSocket fails
            console.warn("[Binance WS] Failed to connect, falling back to REST polling");
            startRestPolling();
        }
    }, []);

    const startRestPolling = useCallback(() => {
        const poll = async () => {
            try {
                const res = await fetch("/api/prices");
                if (!res.ok) return;
                const data = await res.json();
                const newPrices: Record<string, TickerData> = {};
                for (const [symbol, info] of Object.entries(data)) {
                    const d = info as { price: number; change24h: number; volume: number; marketCap: number };
                    const prev = prevPrices.current[symbol] || d.price;
                    prevPrices.current[symbol] = d.price;
                    newPrices[symbol] = {
                        symbol,
                        price: d.price,
                        change24h: 0,
                        changePercent24h: d.change24h,
                        high24h: 0,
                        low24h: 0,
                        volume: d.volume,
                        bid: d.price,
                        ask: d.price,
                        timestamp: Date.now(),
                        direction: d.price > prev ? "up" : d.price < prev ? "down" : "neutral",
                    };
                }
                setPrices(newPrices);
                setLastUpdate(Date.now());
            } catch { /* silent */ }
        };
        poll();
        const interval = setInterval(poll, 5000);
        return () => clearInterval(interval);
    }, []);

    useEffect(() => {
        connect();
        return () => {
            if (wsRef.current) wsRef.current.close();
            if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
        };
    }, [connect]);

    return (
        <LiveContext.Provider value={{ prices, isConnected, lastUpdate }}>
            {children}
        </LiveContext.Provider>
    );
}
