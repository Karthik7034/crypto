// Real Technical Analysis Engine — calculates indicators from actual price data

export function calculateRSI(prices: number[], period = 14): number {
    if (prices.length < period + 1) return 50;
    let gains = 0, losses = 0;
    for (let i = prices.length - period; i < prices.length; i++) {
        const diff = prices[i] - prices[i - 1];
        if (diff > 0) gains += diff;
        else losses -= diff;
    }
    const avgGain = gains / period;
    const avgLoss = losses / period;
    if (avgLoss === 0) return 100;
    const rs = avgGain / avgLoss;
    return 100 - 100 / (1 + rs);
}

export function calculateEMA(prices: number[], period: number): number[] {
    const k = 2 / (period + 1);
    const ema: number[] = [prices[0]];
    for (let i = 1; i < prices.length; i++) {
        ema.push(prices[i] * k + ema[i - 1] * (1 - k));
    }
    return ema;
}

export function calculateMACD(prices: number[]): { macd: number; signal: number; histogram: number } {
    if (prices.length < 26) return { macd: 0, signal: 0, histogram: 0 };
    const ema12 = calculateEMA(prices, 12);
    const ema26 = calculateEMA(prices, 26);
    const macdLine: number[] = [];
    for (let i = 0; i < prices.length; i++) {
        macdLine.push(ema12[i] - ema26[i]);
    }
    const signalLine = calculateEMA(macdLine, 9);
    const macd = macdLine[macdLine.length - 1];
    const signal = signalLine[signalLine.length - 1];
    return { macd, signal, histogram: macd - signal };
}

export function calculateBollingerBands(prices: number[], period = 20, stdMultiplier = 2) {
    if (prices.length < period) return { upper: 0, middle: 0, lower: 0 };
    const slice = prices.slice(-period);
    const mean = slice.reduce((a, b) => a + b, 0) / period;
    const std = Math.sqrt(slice.reduce((sum, p) => sum + (p - mean) ** 2, 0) / period);
    return { upper: mean + stdMultiplier * std, middle: mean, lower: mean - stdMultiplier * std };
}

export function calculateATR(highs: number[], lows: number[], closes: number[], period = 14): number {
    if (highs.length < period + 1) return 0;
    const trs: number[] = [];
    for (let i = 1; i < highs.length; i++) {
        const tr = Math.max(highs[i] - lows[i], Math.abs(highs[i] - closes[i - 1]), Math.abs(lows[i] - closes[i - 1]));
        trs.push(tr);
    }
    return trs.slice(-period).reduce((a, b) => a + b, 0) / period;
}

export function detectTrend(prices: number[]): "uptrend" | "downtrend" | "sideways" {
    if (prices.length < 50) return "sideways";
    const ema20 = calculateEMA(prices, 20);
    const ema50 = calculateEMA(prices, 50);
    const current20 = ema20[ema20.length - 1];
    const current50 = ema50[ema50.length - 1];
    const price = prices[prices.length - 1];
    if (price > current20 && current20 > current50) return "uptrend";
    if (price < current20 && current20 < current50) return "downtrend";
    return "sideways";
}

export function generateSignalFromIndicators(prices: number[]): {
    direction: "LONG" | "SHORT" | "HOLD";
    confidence: number;
    indicators: Record<string, string | number>;
    reasoning: string[];
} {
    const rsi = calculateRSI(prices);
    const macd = calculateMACD(prices);
    const bb = calculateBollingerBands(prices);
    const trend = detectTrend(prices);
    const currentPrice = prices[prices.length - 1];

    let bullishScore = 0;
    let bearishScore = 0;
    const reasoning: string[] = [];

    // RSI signals
    if (rsi < 30) { bullishScore += 25; reasoning.push(`RSI oversold at ${rsi.toFixed(1)} — reversal likely`); }
    else if (rsi < 40) { bullishScore += 10; reasoning.push(`RSI approaching oversold at ${rsi.toFixed(1)}`); }
    else if (rsi > 70) { bearishScore += 25; reasoning.push(`RSI overbought at ${rsi.toFixed(1)} — pullback expected`); }
    else if (rsi > 60) { bearishScore += 10; reasoning.push(`RSI elevated at ${rsi.toFixed(1)}`); }
    else { reasoning.push(`RSI neutral at ${rsi.toFixed(1)}`); }

    // MACD signals
    if (macd.histogram > 0 && macd.macd > macd.signal) {
        bullishScore += 20;
        reasoning.push("MACD bullish crossover confirmed with positive histogram");
    } else if (macd.histogram < 0 && macd.macd < macd.signal) {
        bearishScore += 20;
        reasoning.push("MACD bearish crossover with negative histogram");
    }

    // Bollinger Bands
    if (currentPrice < bb.lower) { bullishScore += 15; reasoning.push("Price below lower Bollinger Band — oversold bounce expected"); }
    else if (currentPrice > bb.upper) { bearishScore += 15; reasoning.push("Price above upper Bollinger Band — mean reversion likely"); }

    // Trend
    if (trend === "uptrend") { bullishScore += 20; reasoning.push("EMA crossover confirms uptrend (20 > 50)"); }
    else if (trend === "downtrend") { bearishScore += 20; reasoning.push("EMA crossover confirms downtrend (20 < 50)"); }
    else { reasoning.push("Market in sideways consolidation"); }

    const totalScore = bullishScore + bearishScore;
    const confidence = totalScore > 0 ? Math.min(95, 50 + totalScore) : 50;

    let direction: "LONG" | "SHORT" | "HOLD";
    if (bullishScore > bearishScore + 10) direction = "LONG";
    else if (bearishScore > bullishScore + 10) direction = "SHORT";
    else direction = "HOLD";

    return {
        direction,
        confidence,
        indicators: {
            rsi: parseFloat(rsi.toFixed(1)),
            macd: macd.histogram > 0 ? "Bullish" : "Bearish",
            macdHistogram: parseFloat(macd.histogram.toFixed(4)),
            bbPosition: currentPrice < bb.lower ? "Below Lower" : currentPrice > bb.upper ? "Above Upper" : "Inside Bands",
            trend,
            ema20: parseFloat(calculateEMA(prices, 20).pop()?.toFixed(2) || "0"),
            ema50: parseFloat(calculateEMA(prices, 50).pop()?.toFixed(2) || "0"),
        },
        reasoning,
    };
}
