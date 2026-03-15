import { NextResponse } from "next/server";

const COINGECKO = "https://api.coingecko.com/api/v3";

const COIN_MAP: Record<string, string> = {
    BTC: "bitcoin", ETH: "ethereum", SOL: "solana", BNB: "binancecoin",
    XRP: "ripple", ADA: "cardano", DOGE: "dogecoin", AVAX: "avalanche-2",
    DOT: "polkadot", MATIC: "matic-network", LINK: "chainlink", UNI: "uniswap",
    ATOM: "cosmos", LTC: "litecoin", ARB: "arbitrum", OP: "optimism",
    APT: "aptos", SUI: "sui", NEAR: "near", FTM: "fantom",
};

let priceCache: { data: Record<string, unknown> | null; timestamp: number } = { data: null, timestamp: 0 };
const CACHE_TTL = 30000; // 30 seconds

export async function GET() {
    try {
        const now = Date.now();
        if (priceCache.data && now - priceCache.timestamp < CACHE_TTL) {
            return NextResponse.json(priceCache.data);
        }

        const ids = Object.values(COIN_MAP).join(",");
        const res = await fetch(
            `${COINGECKO}/simple/price?ids=${ids}&vs_currencies=usd&include_24hr_change=true&include_24hr_vol=true&include_market_cap=true`,
            { next: { revalidate: 30 } }
        );

        if (!res.ok) {
            // Return cached data or mock data if rate limited
            if (priceCache.data) return NextResponse.json(priceCache.data);
            return NextResponse.json(getMockPrices());
        }

        const raw = await res.json();
        const prices: Record<string, { price: number; change24h: number; volume: number; marketCap: number }> = {};

        for (const [symbol, geckoId] of Object.entries(COIN_MAP)) {
            const d = raw[geckoId];
            if (d) {
                prices[symbol] = {
                    price: d.usd || 0,
                    change24h: d.usd_24h_change || 0,
                    volume: d.usd_24h_vol || 0,
                    marketCap: d.usd_market_cap || 0,
                };
            }
        }

        priceCache = { data: prices, timestamp: now };
        return NextResponse.json(prices);
    } catch {
        if (priceCache.data) return NextResponse.json(priceCache.data);
        return NextResponse.json(getMockPrices());
    }
}

function getMockPrices() {
    return {
        BTC: { price: 67842, change24h: 2.34, volume: 28500000000, marketCap: 1330000000000 },
        ETH: { price: 3456, change24h: 1.12, volume: 14200000000, marketCap: 415000000000 },
        SOL: { price: 178.92, change24h: 4.56, volume: 3800000000, marketCap: 79000000000 },
        BNB: { price: 612.38, change24h: -0.45, volume: 1200000000, marketCap: 92000000000 },
        XRP: { price: 0.6234, change24h: 0.89, volume: 1500000000, marketCap: 34000000000 },
        ADA: { price: 0.4521, change24h: -1.23, volume: 450000000, marketCap: 16000000000 },
        DOGE: { price: 0.153, change24h: 3.21, volume: 800000000, marketCap: 22000000000 },
        AVAX: { price: 38.72, change24h: 5.67, volume: 620000000, marketCap: 14000000000 },
        DOT: { price: 7.84, change24h: -0.98, volume: 280000000, marketCap: 10000000000 },
        LINK: { price: 18.45, change24h: 2.1, volume: 520000000, marketCap: 11000000000 },
    };
}
