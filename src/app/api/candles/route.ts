import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
    const { searchParams } = new URL(request.url);
    const symbol = searchParams.get("symbol") || "BTCUSDT";
    const interval = searchParams.get("interval") || "1h";
    const limit = Math.min(parseInt(searchParams.get("limit") || "500"), 1000);

    try {
        const url = `https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`;
        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) throw new Error("Binance API error");

        const data = await res.json();
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const candles = data.map((k: any) => ({
            time: Math.floor(k[0] / 1000),
            open: parseFloat(k[1]),
            high: parseFloat(k[2]),
            low: parseFloat(k[3]),
            close: parseFloat(k[4]),
            volume: parseFloat(k[5]),
        }));

        return NextResponse.json({ candles, symbol, interval });
    } catch (err) {
        console.error("Candle fetch error:", err);
        return NextResponse.json({ candles: [], symbol, interval, error: "Failed to fetch" }, { status: 500 });
    }
}
