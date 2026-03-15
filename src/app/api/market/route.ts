import { NextRequest, NextResponse } from "next/server";

const COINGECKO = "https://api.coingecko.com/api/v3";
const COIN_MAP: Record<string, string> = {
    BTC: "bitcoin", ETH: "ethereum", SOL: "solana", BNB: "binancecoin",
    XRP: "ripple", ADA: "cardano", DOGE: "dogecoin", AVAX: "avalanche-2",
    bitcoin: "bitcoin", ethereum: "ethereum", solana: "solana",
    binancecoin: "binancecoin", ripple: "ripple", cardano: "cardano",
};

export async function GET(req: NextRequest) {
    const { searchParams } = new URL(req.url);
    const symbol = searchParams.get("symbol") || searchParams.get("coin") || "BTC";
    const days = searchParams.get("days") || "7";
    const geckoId = COIN_MAP[symbol.toUpperCase()] || COIN_MAP[symbol.toLowerCase()] || symbol;

    try {
        // Fetch both price line chart and OHLC candle data in parallel
        const [chartRes, ohlcRes] = await Promise.all([
            fetch(
                `${COINGECKO}/coins/${geckoId}/market_chart?vs_currency=usd&days=${days}`,
                { next: { revalidate: 60 } }
            ),
            fetch(
                `${COINGECKO}/coins/${geckoId}/ohlc?vs_currency=usd&days=${days}`,
                { next: { revalidate: 60 } }
            ),
        ]);

        const chartData = chartRes.ok ? await chartRes.json() : null;
        const ohlcData = ohlcRes.ok ? await ohlcRes.json() : null;

        return NextResponse.json({
            prices: chartData?.prices || [],
            volumes: chartData?.total_volumes || [],
            marketCaps: chartData?.market_caps || [],
            ohlc: ohlcData || [],
            dataSource: chartRes.ok ? "CoinGecko (REAL)" : "unavailable",
        });
    } catch {
        return NextResponse.json({
            prices: [],
            volumes: [],
            marketCaps: [],
            ohlc: [],
            dataSource: "unavailable",
            error: "Failed to fetch from CoinGecko",
        });
    }
}
