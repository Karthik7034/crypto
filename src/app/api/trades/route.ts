import { NextRequest, NextResponse } from "next/server";

export async function GET(req: NextRequest) {
    const { searchParams } = new URL(req.url);
    const symbol = (searchParams.get("symbol") || "BTCUSDT").toUpperCase();
    const limit = parseInt(searchParams.get("limit") || "50");

    try {
        // Real recent trades from Binance
        const res = await fetch(
            `https://api.binance.com/api/v3/trades?symbol=${symbol}&limit=${Math.min(limit, 500)}`,
            { next: { revalidate: 2 } }
        );

        if (!res.ok) {
            return NextResponse.json({ trades: [], dataSource: "unavailable" });
        }

        const data = await res.json();

        const trades = data.map((t: { id: number; price: string; qty: string; quoteQty: string; time: number; isBuyerMaker: boolean }) => ({
            id: t.id,
            price: parseFloat(t.price),
            quantity: parseFloat(t.qty),
            quoteQty: parseFloat(t.quoteQty),
            time: t.time,
            side: t.isBuyerMaker ? "sell" : "buy",
        })).reverse(); // Most recent first

        return NextResponse.json({
            symbol,
            trades,
            dataSource: "Binance Trades (REAL)",
            timestamp: Date.now(),
        });
    } catch {
        return NextResponse.json({
            symbol,
            trades: [],
            dataSource: "unavailable",
        });
    }
}
