import { NextRequest, NextResponse } from "next/server";
import { calculateRSI, calculateMACD, calculateBollingerBands, detectTrend } from "@/lib/technicalAnalysis";

const COIN_MAP: Record<string, string> = {
    "BTC/USDT": "bitcoin", "ETH/USDT": "ethereum", "SOL/USDT": "solana",
    "BNB/USDT": "binancecoin", "XRP/USDT": "ripple", "ADA/USDT": "cardano",
};

// Fetch REAL historical prices from CoinGecko
async function fetchHistoricalPrices(geckoId: string, days: number): Promise<number[]> {
    try {
        const res = await fetch(
            `https://api.coingecko.com/api/v3/coins/${geckoId}/market_chart?vs_currency=usd&days=${days}`,
            { next: { revalidate: 600 } }
        );
        if (!res.ok) return [];
        const data = await res.json();
        return (data.prices as [number, number][]).map(([, price]) => price);
    } catch {
        return [];
    }
}

// Run REAL backtest on historical price data
function runBacktest(prices: number[], strategy: string) {
    if (prices.length < 50) return null;

    const trades: { type: string; entryPrice: number; exitPrice: number; pnlPct: number; entryIdx: number; exitIdx: number }[] = [];
    let position: { type: string; entryPrice: number; entryIdx: number } | null = null;
    const initialCapital = 10000;
    let capital = initialCapital;
    const equity: number[] = [];

    for (let i = 26; i < prices.length; i++) {
        const slicedPrices = prices.slice(0, i + 1);
        const rsi = calculateRSI(slicedPrices);
        const macd = calculateMACD(slicedPrices);
        const bb = calculateBollingerBands(slicedPrices);
        const currentPrice = prices[i];

        let signal: "BUY" | "SELL" | "NONE" = "NONE";

        switch (strategy) {
            case "grid":
                if (rsi < 35 && currentPrice < bb.lower) signal = "BUY";
                else if (rsi > 65 && currentPrice > bb.upper) signal = "SELL";
                break;
            case "dca":
                if (rsi < 40 && macd.histogram < 0) signal = "BUY";
                else if (rsi > 70) signal = "SELL";
                break;
            case "momentum":
                if (macd.histogram > 0 && macd.macd > macd.signal && rsi > 50 && rsi < 75) signal = "BUY";
                else if (macd.histogram < 0 && rsi > 65) signal = "SELL";
                break;
            case "meanreversion":
                if (currentPrice < bb.lower && rsi < 30) signal = "BUY";
                else if (currentPrice > bb.middle && rsi > 50) signal = "SELL";
                break;
            case "breakout":
                if (currentPrice > bb.upper && macd.histogram > 0) signal = "BUY";
                else if (currentPrice < bb.middle) signal = "SELL";
                break;
            default: // ensemble
                let buyVotes = 0, sellVotes = 0;
                if (rsi < 35) buyVotes++; if (rsi > 65) sellVotes++;
                if (macd.histogram > 0) buyVotes++; else sellVotes++;
                if (currentPrice < bb.lower) buyVotes++; if (currentPrice > bb.upper) sellVotes++;
                if (buyVotes >= 2 && !position) signal = "BUY";
                if (sellVotes >= 2 && position) signal = "SELL";
        }

        if (signal === "BUY" && !position) {
            position = { type: "LONG", entryPrice: currentPrice, entryIdx: i };
        } else if (signal === "SELL" && position) {
            const pnlPct = ((currentPrice - position.entryPrice) / position.entryPrice) * 100;
            capital *= (1 + pnlPct / 100);
            trades.push({
                type: position.type,
                entryPrice: position.entryPrice,
                exitPrice: currentPrice,
                pnlPct: parseFloat(pnlPct.toFixed(2)),
                entryIdx: position.entryIdx,
                exitIdx: i,
            });
            position = null;
        }

        equity.push(position
            ? capital * (1 + (currentPrice - position.entryPrice) / position.entryPrice)
            : capital
        );
    }

    // Close any open position
    if (position) {
        const finalPrice = prices[prices.length - 1];
        const pnlPct = ((finalPrice - position.entryPrice) / position.entryPrice) * 100;
        capital *= (1 + pnlPct / 100);
        trades.push({
            type: position.type,
            entryPrice: position.entryPrice,
            exitPrice: finalPrice,
            pnlPct: parseFloat(pnlPct.toFixed(2)),
            entryIdx: position.entryIdx,
            exitIdx: prices.length - 1,
        });
    }

    // Calculate real metrics
    const wins = trades.filter(t => t.pnlPct > 0);
    const losses = trades.filter(t => t.pnlPct <= 0);
    const totalReturn = ((capital - initialCapital) / initialCapital) * 100;
    const winRate = trades.length > 0 ? (wins.length / trades.length) * 100 : 0;

    // Calculate max drawdown from equity curve
    let maxDD = 0;
    let peak = equity[0] || initialCapital;
    for (const val of equity) {
        if (val > peak) peak = val;
        const dd = ((peak - val) / peak) * 100;
        if (dd > maxDD) maxDD = dd;
    }

    // Sharpe ratio (daily returns annualized)
    const returns: number[] = [];
    for (let i = 1; i < equity.length; i++) {
        returns.push((equity[i] - equity[i - 1]) / equity[i - 1]);
    }
    const avgReturn = returns.reduce((a, b) => a + b, 0) / (returns.length || 1);
    const stdReturn = Math.sqrt(returns.reduce((sum, r) => sum + (r - avgReturn) ** 2, 0) / (returns.length || 1));
    const sharpe = stdReturn > 0 ? (avgReturn / stdReturn) * Math.sqrt(365) : 0;

    // Sortino ratio (downside deviation)
    const downsideReturns = returns.filter(r => r < 0);
    const downsideStd = Math.sqrt(downsideReturns.reduce((sum, r) => sum + r ** 2, 0) / (downsideReturns.length || 1));
    const sortino = downsideStd > 0 ? (avgReturn / downsideStd) * Math.sqrt(365) : 0;

    // Profit factor
    const grossProfit = wins.reduce((s, t) => s + t.pnlPct, 0);
    const grossLoss = Math.abs(losses.reduce((s, t) => s + t.pnlPct, 0));
    const profitFactor = grossLoss > 0 ? grossProfit / grossLoss : grossProfit > 0 ? Infinity : 0;

    return {
        totalReturn: parseFloat(totalReturn.toFixed(2)),
        annualReturn: parseFloat((totalReturn * (365 / Math.max(1, prices.length))).toFixed(2)),
        winRate: parseFloat(winRate.toFixed(1)),
        totalTrades: trades.length,
        winningTrades: wins.length,
        losingTrades: losses.length,
        avgWin: wins.length > 0 ? parseFloat((wins.reduce((s, t) => s + t.pnlPct, 0) / wins.length).toFixed(2)) : 0,
        avgLoss: losses.length > 0 ? parseFloat((losses.reduce((s, t) => s + t.pnlPct, 0) / losses.length).toFixed(2)) : 0,
        maxDrawdown: parseFloat(maxDD.toFixed(2)),
        sharpe: parseFloat(sharpe.toFixed(2)),
        sortino: parseFloat(sortino.toFixed(2)),
        profitFactor: profitFactor === Infinity ? 999 : parseFloat(profitFactor.toFixed(2)),
        finalCapital: parseFloat(capital.toFixed(2)),
        equity: equity.map(v => parseFloat(v.toFixed(2))),
        trades: trades.slice(-20), // last 20 trades
        dataSource: "CoinGecko Historical + Real TA Engine",
    };
}

export async function POST(req: NextRequest) {
    const body = await req.json();
    const { pair = "BTC/USDT", strategy = "ensemble", days = 90 } = body;

    const geckoId = COIN_MAP[pair] || "bitcoin";
    const prices = await fetchHistoricalPrices(geckoId, Math.min(days, 365));

    if (prices.length < 50) {
        return NextResponse.json({ error: "Insufficient price data", dataSource: "CoinGecko" }, { status: 400 });
    }

    const results = runBacktest(prices, strategy);
    if (!results) {
        return NextResponse.json({ error: "Backtest failed — not enough data points" }, { status: 400 });
    }

    // Current market context from real data
    const rsi = calculateRSI(prices);
    const macd = calculateMACD(prices);
    const trend = detectTrend(prices);

    return NextResponse.json({
        ...results,
        config: { pair, strategy, days, dataPoints: prices.length },
        currentMarket: {
            rsi: parseFloat(rsi.toFixed(1)),
            macdSignal: macd.histogram > 0 ? "Bullish" : "Bearish",
            trend,
            currentPrice: parseFloat(prices[prices.length - 1].toFixed(2)),
        },
        dataSources: {
            prices: "CoinGecko Historical OHLCV (REAL)",
            indicators: "Real RSI, MACD, Bollinger Bands calculation",
            strategy: `${strategy} strategy applied to real price data`,
        },
    });
}
