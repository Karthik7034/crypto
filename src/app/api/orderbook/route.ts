import { NextRequest, NextResponse } from "next/server";

export async function GET(req: NextRequest) {
    const { searchParams } = new URL(req.url);
    const symbol = (searchParams.get("symbol") || "BTCUSDT").toUpperCase();
    const limit = parseInt(searchParams.get("limit") || "20");

    try {
        // Real order book from Binance REST API
        const res = await fetch(
            `https://api.binance.com/api/v3/depth?symbol=${symbol}&limit=${Math.min(limit, 100)}`,
            { next: { revalidate: 2 } } // cache 2 seconds
        );

        if (!res.ok) {
            return NextResponse.json({ bids: [], asks: [], error: "Binance API error", dataSource: "unavailable" });
        }

        const data = await res.json();

        // Also fetch current price for spread calculation
        const tickerRes = await fetch(
            `https://api.binance.com/api/v3/ticker/price?symbol=${symbol}`,
            { next: { revalidate: 2 } }
        );
        const ticker = tickerRes.ok ? await tickerRes.json() : null;

        // Format bids and asks with running totals
        let bidTotal = 0;
        const bids = (data.bids || []).map((b: [string, string]) => {
            bidTotal += parseFloat(b[1]);
            return {
                price: parseFloat(b[0]),
                quantity: parseFloat(b[1]),
                total: bidTotal,
            };
        });

        let askTotal = 0;
        const asks = (data.asks || []).map((a: [string, string]) => {
            askTotal += parseFloat(a[1]);
            return {
                price: parseFloat(a[0]),
                quantity: parseFloat(a[1]),
                total: askTotal,
            };
        });

        // Calculate spread
        const bestBid = bids.length > 0 ? bids[0].price : 0;
        const bestAsk = asks.length > 0 ? asks[0].price : 0;
        const spread = bestAsk - bestBid;
        const spreadPercent = bestAsk > 0 ? (spread / bestAsk) * 100 : 0;

        return NextResponse.json({
            symbol,
            bids,
            asks,
            spread: { value: spread, percent: parseFloat(spreadPercent.toFixed(4)) },
            lastPrice: ticker ? parseFloat(ticker.price) : 0,
            maxTotal: Math.max(bidTotal, askTotal),
            dataSource: "Binance Order Book (REAL)",
            timestamp: Date.now(),
        });
    } catch (error) {
        return NextResponse.json({
            symbol,
            bids: [],
            asks: [],
            spread: { value: 0, percent: 0 },
            dataSource: "unavailable",
            error: "Failed to fetch order book",
        });
    }
}
