import { NextResponse } from "next/server";

// Real Fear & Greed Index from alternative.me
async function fetchFearGreed() {
    try {
        const res = await fetch("https://api.alternative.me/fng/?limit=7&format=json", {
            next: { revalidate: 300 },
        });
        if (!res.ok) return null;
        return await res.json();
    } catch {
        return null;
    }
}

// Real global market data from CoinGecko
async function fetchGlobalData() {
    try {
        const res = await fetch("https://api.coingecko.com/api/v3/global", {
            next: { revalidate: 120 },
        });
        if (!res.ok) return null;
        const data = await res.json();
        return data.data;
    } catch {
        return null;
    }
}

// Real trending from CoinGecko
async function fetchTrending() {
    try {
        const res = await fetch("https://api.coingecko.com/api/v3/search/trending", {
            next: { revalidate: 300 },
        });
        if (!res.ok) return null;
        return await res.json();
    } catch {
        return null;
    }
}

// Top gainers/losers from CoinGecko
async function fetchTopMovers() {
    try {
        const res = await fetch(
            "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&price_change_percentage=24h",
            { next: { revalidate: 120 } }
        );
        if (!res.ok) return null;
        return await res.json();
    } catch {
        return null;
    }
}

export async function GET() {
    const [fgData, globalData, trendingData, moversData] = await Promise.all([
        fetchFearGreed(),
        fetchGlobalData(),
        fetchTrending(),
        fetchTopMovers(),
    ]);

    // Fear & Greed
    const fearGreed = fgData?.data?.[0]
        ? {
            value: parseInt(fgData.data[0].value),
            label: fgData.data[0].value_classification,
            timestamp: parseInt(fgData.data[0].timestamp) * 1000,
            history: fgData.data.map((d: { value: string; value_classification: string; timestamp: string }) => ({
                value: parseInt(d.value),
                label: d.value_classification,
                date: new Date(parseInt(d.timestamp) * 1000).toISOString().split("T")[0],
            })),
            source: "alternative.me (REAL)",
        }
        : null;

    // Global
    const global = globalData
        ? {
            totalMarketCap: globalData.total_market_cap?.usd || 0,
            totalVolume24h: globalData.total_volume?.usd || 0,
            btcDominance: globalData.market_cap_percentage?.btc?.toFixed(1) || "0",
            ethDominance: globalData.market_cap_percentage?.eth?.toFixed(1) || "0",
            marketCapChange24h: globalData.market_cap_change_percentage_24h_usd?.toFixed(2) || "0",
            activeCryptos: globalData.active_cryptocurrencies || 0,
            source: "CoinGecko (REAL)",
        }
        : null;

    // Trending
    const trending = trendingData?.coins?.slice(0, 7).map((c: { item: { id: string; name: string; symbol: string; market_cap_rank: number; thumb: string; data?: { price_change_percentage_24h?: Record<string, number>; price?: number } } }) => ({
        id: c.item.id,
        name: c.item.name,
        symbol: c.item.symbol.toUpperCase(),
        rank: c.item.market_cap_rank,
        image: c.item.thumb,
        change24h: c.item.data?.price_change_percentage_24h?.usd || 0,
        price: c.item.data?.price || 0,
        source: "CoinGecko Trending (REAL)",
    })) || [];

    // Top Movers
    let topGainers: { symbol: string; name: string; image: string; price: number; change24h: number }[] = [];
    let topLosers: { symbol: string; name: string; image: string; price: number; change24h: number }[] = [];

    if (moversData && Array.isArray(moversData)) {
        const sorted = [...moversData].sort(
            (a: { price_change_percentage_24h: number }, b: { price_change_percentage_24h: number }) =>
                (b.price_change_percentage_24h || 0) - (a.price_change_percentage_24h || 0)
        );
        topGainers = sorted.slice(0, 5).map((c: { symbol: string; name: string; image: string; current_price: number; price_change_percentage_24h: number }) => ({
            symbol: c.symbol.toUpperCase(),
            name: c.name,
            image: c.image,
            price: c.current_price,
            change24h: c.price_change_percentage_24h,
        }));
        topLosers = sorted.slice(-5).reverse().map((c: { symbol: string; name: string; image: string; current_price: number; price_change_percentage_24h: number }) => ({
            symbol: c.symbol.toUpperCase(),
            name: c.name,
            image: c.image,
            price: c.current_price,
            change24h: c.price_change_percentage_24h,
        }));
    }

    return NextResponse.json({
        fearGreed,
        global,
        trending,
        topGainers,
        topLosers,
        dataSources: {
            fearGreed: fgData ? "alternative.me Fear & Greed Index (REAL)" : "Unavailable",
            global: globalData ? "CoinGecko Global (REAL)" : "Unavailable",
            trending: trendingData ? "CoinGecko Trending (REAL)" : "Unavailable",
            movers: moversData ? "CoinGecko Markets (REAL)" : "Unavailable",
        },
    });
}
