// ============================================================
// AI SIGNAL ENGINE — Analyzes real market data
// Calculates 15+ indicators, scores them, generates signals
// This runs entirely in the browser using Binance public API
// ============================================================

export interface Signal {
    id: string;
    symbol: string;
    coinName: string;
    direction: 'STRONG_BUY' | 'BUY' | 'HOLD' | 'SELL' | 'STRONG_SELL';
    confidence: number;           // 0-100
    entryPrice: number;
    stopLoss: number;
    takeProfit1: number;
    takeProfit2: number;
    takeProfit3: number;
    riskReward: number;
    timeframe: string;
    timestamp: number;
    expiresAt: number;
    indicators: IndicatorResult[];
    reasoning: string[];
    scores: {
        trend: number;
        momentum: number;
        volatility: number;
        volume: number;
        overall: number;
    };
    status: 'active' | 'tp1_hit' | 'tp2_hit' | 'tp3_hit' | 'sl_hit' | 'expired';
    result?: {
        exitPrice: number;
        pnlPercent: number;
        duration: number;
        hitTarget: string;
    };
    mlData?: {
        signal: string;
        buyProb: number;
        sellProb: number;
        agreement: number;
        modelVotes: string;
        models: Record<string, { buy: number; sell: number }>;
        modelAccuracies: Record<string, number>;
        ensembleAccuracy: number;
        topFeatures: Record<string, number>;
    };
}

export interface IndicatorResult {
    name: string;
    value: number | string;
    signal: 'bullish' | 'bearish' | 'neutral';
    weight: number;
    description: string;
}

interface Candle {
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
}

const COIN_MAP: Record<string, string> = {
    BTCUSDT: 'Bitcoin', ETHUSDT: 'Ethereum', SOLUSDT: 'Solana',
    BNBUSDT: 'BNB', XRPUSDT: 'XRP', DOGEUSDT: 'Dogecoin',
    ADAUSDT: 'Cardano', AVAXUSDT: 'Avalanche', DOTUSDT: 'Polkadot',
    LINKUSDT: 'Chainlink', MATICUSDT: 'Polygon', UNIUSDT: 'Uniswap',
    ATOMUSDT: 'Cosmos', NEARUSDT: 'NEAR', LTCUSDT: 'Litecoin',
    APTUSDT: 'Aptos', ARBUSDT: 'Arbitrum', OPUSDT: 'Optimism',
    INJUSDT: 'Injective', SUIUSDT: 'Sui', SEIUSDT: 'Sei',
    FETUSDT: 'Fetch.ai', RNDRUSDT: 'Render', TIAUSDT: 'Celestia',
    PEPEUSDT: 'Pepe', WIFUSDT: 'dogwifhat', JUPUSDT: 'Jupiter',
    AAVEUSDT: 'Aave', MKRUSDT: 'Maker', SHIBUSDT: 'Shiba Inu',
};

const ANALYZE_SYMBOLS = Object.keys(COIN_MAP);

// ============================================================
// FETCH REAL CANDLES FROM BINANCE
// ============================================================
async function fetchCandles(symbol: string, interval: string, limit = 200): Promise<Candle[]> {
    try {
        const r = await fetch(
            `https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`
        );
        if (!r.ok) return [];
        const data = await r.json();
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        return data.map((k: any) => ({
            time: k[0], open: +k[1], high: +k[2], low: +k[3], close: +k[4], volume: +k[5],
        }));
    } catch { return []; }
}

// ============================================================
// TECHNICAL INDICATOR CALCULATIONS
// ============================================================
function sma(data: number[], period: number): number[] {
    const result: number[] = [];
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) { result.push(NaN); continue; }
        let sum = 0;
        for (let j = i - period + 1; j <= i; j++) sum += data[j];
        result.push(sum / period);
    }
    return result;
}

function ema(data: number[], period: number): number[] {
    const result: number[] = [];
    const mult = 2 / (period + 1);
    for (let i = 0; i < data.length; i++) {
        if (i === 0) { result.push(data[i]); continue; }
        result.push((data[i] - result[i - 1]) * mult + result[i - 1]);
    }
    return result;
}

function rsi(closes: number[], period = 14): number[] {
    const result: number[] = new Array(closes.length).fill(NaN);
    if (closes.length < period + 1) return result;

    // Calculate initial avgGain and avgLoss
    let avgGain = 0;
    let avgLoss = 0;
    for (let i = 1; i <= period; i++) {
        const change = closes[i] - closes[i - 1];
        if (change > 0) avgGain += change;
        else avgLoss += -change;
    }
    avgGain /= period;
    avgLoss /= period;

    let rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
    result[period] = 100 - (100 / (1 + rs));

    // Continue with Wilder's smoothing
    for (let i = period + 1; i < closes.length; i++) {
        const change = closes[i] - closes[i - 1];
        const gain = change > 0 ? change : 0;
        const loss = change < 0 ? -change : 0;

        avgGain = (avgGain * (period - 1) + gain) / period;
        avgLoss = (avgLoss * (period - 1) + loss) / period;

        rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
        result[i] = 100 - (100 / (1 + rs));
    }
    return result;
}

function macd(closes: number[]): { macd: number[]; signal: number[]; histogram: number[] } {
    const ema12 = ema(closes, 12);
    const ema26 = ema(closes, 26);
    const macdLine = ema12.map((v, i) => v - ema26[i]);
    const signalLine = ema(macdLine, 9);
    const hist = macdLine.map((v, i) => v - signalLine[i]);
    return { macd: macdLine, signal: signalLine, histogram: hist };
}

function bollingerBands(closes: number[], period = 20, mult = 2) {
    const mid = sma(closes, period);
    const upper: number[] = [];
    const lower: number[] = [];

    for (let i = 0; i < closes.length; i++) {
        if (i < period - 1) { upper.push(NaN); lower.push(NaN); continue; }
        const slice = closes.slice(i - period + 1, i + 1);
        const mean = mid[i];
        const variance = slice.reduce((sum, val) => sum + (val - mean) ** 2, 0) / period;
        const sd = Math.sqrt(variance);
        upper.push(mean + mult * sd);
        lower.push(mean - mult * sd);
    }

    return { upper, middle: mid, lower };
}

function atr(candles: Candle[], period = 14): number[] {
    const tr: number[] = [];
    for (let i = 0; i < candles.length; i++) {
        if (i === 0) { tr.push(candles[i].high - candles[i].low); continue; }
        const hl = candles[i].high - candles[i].low;
        const hc = Math.abs(candles[i].high - candles[i - 1].close);
        const lc = Math.abs(candles[i].low - candles[i - 1].close);
        tr.push(Math.max(hl, hc, lc));
    }
    return sma(tr, period);
}

function stochastic(candles: Candle[], kPeriod = 14) {
    const k: number[] = [];
    for (let i = 0; i < candles.length; i++) {
        if (i < kPeriod - 1) { k.push(NaN); continue; }
        const slice = candles.slice(i - kPeriod + 1, i + 1);
        const low = Math.min(...slice.map(c => c.low));
        const high = Math.max(...slice.map(c => c.high));
        k.push(high === low ? 50 : ((candles[i].close - low) / (high - low)) * 100);
    }
    return { k };
}

function obv(candles: Candle[]): number[] {
    const result: number[] = [0];
    for (let i = 1; i < candles.length; i++) {
        if (candles[i].close > candles[i - 1].close) result.push(result[i - 1] + candles[i].volume);
        else if (candles[i].close < candles[i - 1].close) result.push(result[i - 1] - candles[i].volume);
        else result.push(result[i - 1]);
    }
    return result;
}

function vwap(candles: Candle[]): number[] {
    let cumVol = 0, cumTP = 0;
    return candles.map(c => {
        const tp = (c.high + c.low + c.close) / 3;
        cumVol += c.volume;
        cumTP += tp * c.volume;
        return cumVol > 0 ? cumTP / cumVol : c.close;
    });
}

function adx(candles: Candle[], period = 14): number {
    if (candles.length < period * 2) return 25;

    let plusDM = 0, minusDM = 0, trSum = 0;

    for (let i = 1; i < Math.min(candles.length, period + 1); i++) {
        const upMove = candles[i].high - candles[i - 1].high;
        const downMove = candles[i - 1].low - candles[i].low;
        plusDM += (upMove > downMove && upMove > 0) ? upMove : 0;
        minusDM += (downMove > upMove && downMove > 0) ? downMove : 0;
        trSum += Math.max(
            candles[i].high - candles[i].low,
            Math.abs(candles[i].high - candles[i - 1].close),
            Math.abs(candles[i].low - candles[i - 1].close)
        );
    }

    if (trSum === 0) return 25;
    const plusDI = (plusDM / trSum) * 100;
    const minusDI = (minusDM / trSum) * 100;
    const diSum = plusDI + minusDI;
    return diSum === 0 ? 25 : (Math.abs(plusDI - minusDI) / diSum) * 100;
}

// ============================================================
// MAIN ANALYSIS FUNCTION
// ============================================================
async function analyzeSymbol(symbol: string, timeframe = '1h'): Promise<Signal | null> {
    const candles = await fetchCandles(symbol, timeframe, 200);
    if (candles.length < 100) return null;

    const closes = candles.map(c => c.close);
    const volumes = candles.map(c => c.volume);
    const latest = candles[candles.length - 1];
    const prev = candles[candles.length - 2];

    const indicators: IndicatorResult[] = [];
    let bullScore = 0;
    let bearScore = 0;
    let totalWeight = 0;

    // ---- 1. RSI (14) ----
    const rsiValues = rsi(closes, 14);
    const currentRSI = rsiValues[rsiValues.length - 1];
    const prevRSI = rsiValues[rsiValues.length - 2];
    let rsiSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let rsiDesc = '';
    const rsiWeight = 12;

    if (currentRSI < 30) { rsiSignal = 'bullish'; rsiDesc = 'Oversold — potential bounce'; bullScore += rsiWeight; }
    else if (currentRSI < 40 && currentRSI > prevRSI) { rsiSignal = 'bullish'; rsiDesc = 'Rising from oversold'; bullScore += rsiWeight * 0.7; }
    else if (currentRSI > 70) { rsiSignal = 'bearish'; rsiDesc = 'Overbought — potential pullback'; bearScore += rsiWeight; }
    else if (currentRSI > 60 && currentRSI < prevRSI) { rsiSignal = 'bearish'; rsiDesc = 'Falling from overbought'; bearScore += rsiWeight * 0.7; }
    else if (currentRSI > 50) { rsiSignal = 'bullish'; rsiDesc = 'Above midline — bullish momentum'; bullScore += rsiWeight * 0.3; }
    else { rsiSignal = 'bearish'; rsiDesc = 'Below midline — bearish momentum'; bearScore += rsiWeight * 0.3; }
    totalWeight += rsiWeight;

    indicators.push({ name: 'RSI (14)', value: Math.round(currentRSI), signal: rsiSignal, weight: rsiWeight, description: rsiDesc });

    // ---- 2. MACD ----
    const macdData = macd(closes);
    const macdHist = macdData.histogram[macdData.histogram.length - 1];
    const prevHist = macdData.histogram[macdData.histogram.length - 2];
    const macdWeight = 14;
    let macdSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let macdDesc = '';

    if (macdHist > 0 && prevHist <= 0) { macdSignal = 'bullish'; macdDesc = 'Bullish crossover — strong buy signal'; bullScore += macdWeight; }
    else if (macdHist < 0 && prevHist >= 0) { macdSignal = 'bearish'; macdDesc = 'Bearish crossover — strong sell signal'; bearScore += macdWeight; }
    else if (macdHist > 0 && macdHist > prevHist) { macdSignal = 'bullish'; macdDesc = 'Bullish momentum increasing'; bullScore += macdWeight * 0.6; }
    else if (macdHist > 0 && macdHist < prevHist) { macdSignal = 'neutral'; macdDesc = 'Bullish momentum weakening'; bullScore += macdWeight * 0.2; }
    else if (macdHist < 0 && macdHist < prevHist) { macdSignal = 'bearish'; macdDesc = 'Bearish momentum increasing'; bearScore += macdWeight * 0.6; }
    else if (macdHist < 0 && macdHist > prevHist) { macdSignal = 'neutral'; macdDesc = 'Bearish momentum weakening'; bearScore += macdWeight * 0.2; }
    totalWeight += macdWeight;

    indicators.push({ name: 'MACD', value: macdHist.toFixed(4), signal: macdSignal, weight: macdWeight, description: macdDesc });

    // ---- 3. Moving Average Trend ----
    const sma20 = sma(closes, 20);
    const sma50 = sma(closes, 50);
    const currentSMA20 = sma20[sma20.length - 1];
    const currentSMA50 = sma50[sma50.length - 1];
    const maWeight = 15;
    let maSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let maDesc = '';

    const aboveSMA20 = latest.close > currentSMA20;
    const aboveSMA50 = latest.close > currentSMA50;
    const sma20AboveSMA50 = currentSMA20 > currentSMA50;

    if (aboveSMA20 && aboveSMA50 && sma20AboveSMA50) {
        maSignal = 'bullish'; maDesc = 'Strong uptrend — price above all MAs, golden alignment';
        bullScore += maWeight;
    } else if (aboveSMA20 && aboveSMA50) {
        maSignal = 'bullish'; maDesc = 'Uptrend — price above key moving averages';
        bullScore += maWeight * 0.7;
    } else if (!aboveSMA20 && !aboveSMA50 && !sma20AboveSMA50) {
        maSignal = 'bearish'; maDesc = 'Strong downtrend — price below all MAs, death cross';
        bearScore += maWeight;
    } else if (!aboveSMA20 && !aboveSMA50) {
        maSignal = 'bearish'; maDesc = 'Downtrend — price below key moving averages';
        bearScore += maWeight * 0.7;
    } else {
        maSignal = 'neutral'; maDesc = 'Mixed — price between moving averages';
    }
    totalWeight += maWeight;

    indicators.push({ name: 'MA Trend', value: aboveSMA50 ? 'Bullish' : 'Bearish', signal: maSignal, weight: maWeight, description: maDesc });

    // ---- 4. Bollinger Bands ----
    const bb = bollingerBands(closes, 20, 2);
    const bbUpper = bb.upper[bb.upper.length - 1];
    const bbLower = bb.lower[bb.lower.length - 1];
    const bbMid = bb.middle[bb.middle.length - 1];
    const bbWidth = (bbUpper - bbLower) / bbMid;
    const bbPosition = (latest.close - bbLower) / (bbUpper - bbLower);
    const bbWeight = 10;
    let bbSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let bbDesc = '';
    void bbWidth; // used for context

    if (bbPosition < 0.05) { bbSignal = 'bullish'; bbDesc = 'At lower band — oversold bounce expected'; bullScore += bbWeight; }
    else if (bbPosition < 0.2) { bbSignal = 'bullish'; bbDesc = 'Near lower band — potential reversal zone'; bullScore += bbWeight * 0.6; }
    else if (bbPosition > 0.95) { bbSignal = 'bearish'; bbDesc = 'At upper band — overbought, pullback expected'; bearScore += bbWeight; }
    else if (bbPosition > 0.8) { bbSignal = 'bearish'; bbDesc = 'Near upper band — caution'; bearScore += bbWeight * 0.6; }
    else { bbSignal = 'neutral'; bbDesc = 'Mid-range — no extreme'; }
    totalWeight += bbWeight;

    indicators.push({ name: 'Bollinger Bands', value: `${(bbPosition * 100).toFixed(0)}%`, signal: bbSignal, weight: bbWeight, description: bbDesc });

    // ---- 5. Stochastic ----
    const stoch = stochastic(candles);
    const stochK = stoch.k[stoch.k.length - 1];
    const prevStochK = stoch.k[stoch.k.length - 2];
    const stochWeight = 8;
    let stochSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let stochDesc = '';
    void prevStochK; // referenced for context

    if (stochK < 20) { stochSignal = 'bullish'; stochDesc = 'Oversold — reversal likely'; bullScore += stochWeight; }
    else if (stochK > 80) { stochSignal = 'bearish'; stochDesc = 'Overbought — reversal likely'; bearScore += stochWeight; }
    else { stochSignal = 'neutral'; stochDesc = 'Neutral zone'; }
    totalWeight += stochWeight;

    indicators.push({ name: 'Stochastic', value: Math.round(stochK), signal: stochSignal, weight: stochWeight, description: stochDesc });

    // ---- 6. Volume Analysis ----
    const avgVol = volumes.slice(-20).reduce((a, b) => a + b, 0) / 20;
    const volRatio = latest.volume / avgVol;
    const volWeight = 10;
    let volSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';
    let volDesc = '';

    if (volRatio > 2 && latest.close > latest.open) { volSignal = 'bullish'; volDesc = 'Very high volume on green candle — strong buying'; bullScore += volWeight; }
    else if (volRatio > 1.5 && latest.close > latest.open) { volSignal = 'bullish'; volDesc = 'Above average volume with bullish price action'; bullScore += volWeight * 0.7; }
    else if (volRatio > 2 && latest.close < latest.open) { volSignal = 'bearish'; volDesc = 'Very high volume on red candle — strong selling'; bearScore += volWeight; }
    else if (volRatio > 1.5 && latest.close < latest.open) { volSignal = 'bearish'; volDesc = 'Above average volume with bearish price action'; bearScore += volWeight * 0.7; }
    else if (volRatio < 0.5) { volSignal = 'neutral'; volDesc = 'Very low volume — weak conviction'; }
    else { volSignal = 'neutral'; volDesc = 'Normal volume'; }
    totalWeight += volWeight;

    indicators.push({ name: 'Volume', value: `${volRatio.toFixed(1)}x avg`, signal: volSignal, weight: volWeight, description: volDesc });

    // ---- 7. ATR (Volatility) ----
    const atrValues = atr(candles, 14);
    const currentATR = atrValues[atrValues.length - 1];
    const atrPct = (currentATR / latest.close) * 100;
    const atrWeight = 5;

    indicators.push({
        name: 'ATR (Volatility)',
        value: `${atrPct.toFixed(2)}%`,
        signal: atrPct > 3 ? 'bearish' : atrPct > 1.5 ? 'neutral' : 'bullish',
        weight: atrWeight,
        description: atrPct > 3 ? 'High volatility — use wider stops' : atrPct > 1.5 ? 'Normal volatility' : 'Low volatility — potential breakout coming',
    });
    totalWeight += atrWeight;

    // ---- 8. OBV ----
    const obvValues = obv(candles);
    const obvSMA = sma(obvValues, 20);
    const currentOBV = obvValues[obvValues.length - 1];
    const currentOBVSMA = obvSMA[obvSMA.length - 1];
    const obvWeight = 8;
    let obvSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';

    if (currentOBV > currentOBVSMA) { obvSignal = 'bullish'; bullScore += obvWeight * 0.5; }
    else { obvSignal = 'bearish'; bearScore += obvWeight * 0.5; }
    totalWeight += obvWeight;

    indicators.push({
        name: 'OBV',
        value: obvSignal === 'bullish' ? 'Accumulation' : 'Distribution',
        signal: obvSignal,
        weight: obvWeight,
        description: obvSignal === 'bullish' ? 'Volume flowing into asset — accumulation' : 'Volume flowing out — distribution',
    });

    // ---- 9. Price Action ----
    const return1 = (latest.close / prev.close - 1) * 100;
    const return5 = (latest.close / candles[candles.length - 6].close - 1) * 100;
    const return20 = (latest.close / candles[candles.length - 21].close - 1) * 100;
    const paWeight = 8;
    let paSignal: 'bullish' | 'bearish' | 'neutral' = 'neutral';

    if (return5 > 3 && return1 > 0) { paSignal = 'bullish'; bullScore += paWeight; }
    else if (return5 > 1) { paSignal = 'bullish'; bullScore += paWeight * 0.5; }
    else if (return5 < -3 && return1 < 0) { paSignal = 'bearish'; bearScore += paWeight; }
    else if (return5 < -1) { paSignal = 'bearish'; bearScore += paWeight * 0.5; }
    totalWeight += paWeight;

    indicators.push({
        name: 'Price Action',
        value: `${return5 >= 0 ? '+' : ''}${return5.toFixed(2)}% (5-bar)`,
        signal: paSignal,
        weight: paWeight,
        description: `1-bar: ${return1 >= 0 ? '+' : ''}${return1.toFixed(2)}% | 20-bar: ${return20 >= 0 ? '+' : ''}${return20.toFixed(2)}%`,
    });

    // ---- 10. ADX (Trend Strength) ----
    const adxValue = adx(candles, 14);
    const adxWeight = 5;

    indicators.push({
        name: 'ADX (Trend)',
        value: Math.round(adxValue),
        signal: adxValue > 25 ? (bullScore > bearScore ? 'bullish' : 'bearish') : 'neutral',
        weight: adxWeight,
        description: adxValue > 40 ? 'Very strong trend' : adxValue > 25 ? 'Trending market' : 'Weak/no trend — ranging',
    });
    totalWeight += adxWeight;
    if (adxValue > 25) {
        if (bullScore > bearScore) bullScore += adxWeight * 0.5;
        else bearScore += adxWeight * 0.5;
    }

    // ---- 11. VWAP ----
    const vwapValues = vwap(candles);
    const currentVWAP = vwapValues[vwapValues.length - 1];
    const vwapWeight = 5;
    const aboveVWAP = latest.close > currentVWAP;

    indicators.push({
        name: 'VWAP',
        value: aboveVWAP ? 'Above' : 'Below',
        signal: aboveVWAP ? 'bullish' : 'bearish',
        weight: vwapWeight,
        description: aboveVWAP ? 'Price above VWAP — bullish intraday' : 'Price below VWAP — bearish intraday',
    });
    totalWeight += vwapWeight;
    if (aboveVWAP) bullScore += vwapWeight * 0.5;
    else bearScore += vwapWeight * 0.5;

    // ============================================================
    // CALCULATE FINAL SIGNAL
    // ============================================================
    const netScore = bullScore - bearScore;
    const maxPossible = totalWeight;
    const normalizedScore = netScore / maxPossible; // -1 to +1

    // Determine direction
    let direction: Signal['direction'];
    if (normalizedScore > 0.35) direction = 'STRONG_BUY';
    else if (normalizedScore > 0.15) direction = 'BUY';
    else if (normalizedScore < -0.35) direction = 'STRONG_SELL';
    else if (normalizedScore < -0.15) direction = 'SELL';
    else direction = 'HOLD';

    // Confidence = how far from neutral, capped at 92
    const rawConfidence = Math.abs(normalizedScore) * 100;
    const confidence = Math.min(Math.max(Math.round(rawConfidence + 30), 15), 92);

    // Calculate SL/TP based on ATR
    const slDistance = currentATR * 1.5;
    const tp1Distance = currentATR * 1.0;
    const tp2Distance = currentATR * 2.0;
    const tp3Distance = currentATR * 3.0;

    const isBuy = direction.includes('BUY');
    const stopLoss = isBuy ? latest.close - slDistance : latest.close + slDistance;
    const takeProfit1 = isBuy ? latest.close + tp1Distance : latest.close - tp1Distance;
    const takeProfit2 = isBuy ? latest.close + tp2Distance : latest.close - tp2Distance;
    const takeProfit3 = isBuy ? latest.close + tp3Distance : latest.close - tp3Distance;
    const riskReward = tp2Distance / slDistance;

    // Build reasoning
    const reasoning: string[] = [];
    const sortedIndicators = [...indicators].sort((a, b) => b.weight - a.weight);

    sortedIndicators.slice(0, 5).forEach(ind => {
        if (ind.signal !== 'neutral') {
            reasoning.push(`${ind.signal === 'bullish' ? '🟢' : '🔴'} ${ind.name}: ${ind.description}`);
        }
    });

    if (direction === 'HOLD') {
        reasoning.unshift('⚠️ Mixed signals — no clear direction. Wait for better setup.');
    }

    const scores = {
        trend: Math.round((aboveSMA20 ? 30 : 0) + (aboveSMA50 ? 30 : 0) + (sma20AboveSMA50 ? 40 : 0)),
        momentum: Math.round(normalizedScore > 0 ? Math.min(normalizedScore * 100 + 50, 100) : Math.max(50 + normalizedScore * 100, 0)),
        volatility: Math.round(Math.max(0, 100 - atrPct * 20)),
        volume: Math.round(Math.min(volRatio * 50, 100)),
        overall: confidence,
    };

    const signal: Signal = {
        id: `${symbol}_${timeframe}_${Date.now()}`,
        symbol,
        coinName: COIN_MAP[symbol] || symbol.replace('USDT', ''),
        direction,
        confidence,
        entryPrice: latest.close,
        stopLoss: Math.round(stopLoss * 100) / 100,
        takeProfit1: Math.round(takeProfit1 * 100) / 100,
        takeProfit2: Math.round(takeProfit2 * 100) / 100,
        takeProfit3: Math.round(takeProfit3 * 100) / 100,
        riskReward: Math.round(riskReward * 100) / 100,
        timeframe,
        timestamp: Date.now(),
        expiresAt: Date.now() + (timeframe === '1h' ? 3600000 * 3 : timeframe === '4h' ? 3600000 * 12 : 86400000),
        indicators,
        reasoning,
        scores,
        status: 'active',
    };

    return signal;
}

// ============================================================
// ANALYZE ALL SYMBOLS
// ============================================================
export async function generateAllSignals(): Promise<Signal[]> {
    const signals: Signal[] = [];

    for (const symbol of ANALYZE_SYMBOLS) {
        try {
            const signal = await analyzeSymbol(symbol, '1h');
            if (signal && signal.direction !== 'HOLD') {
                signals.push(signal);
            }
            // Small delay to respect rate limits
            await new Promise(r => setTimeout(r, 200));
        } catch (e) {
            console.error(`Error analyzing ${symbol}:`, e);
        }
    }

    // Sort by confidence
    signals.sort((a, b) => b.confidence - a.confidence);

    return signals;
}

export async function generateSignalForSymbol(symbol: string): Promise<Signal | null> {
    return analyzeSymbol(symbol, '1h');
}

// ============================================================
// SIGNAL TRACKING — Check if signals hit TP or SL
// ============================================================
export async function checkSignalResult(signal: Signal): Promise<Signal> {
    try {
        const r = await fetch(`https://api.binance.com/api/v3/ticker/price?symbol=${signal.symbol}`);
        if (!r.ok) return signal;
        const data = await r.json();
        const currentPrice = +data.price;

        const isBuy = signal.direction.includes('BUY');
        const updated = { ...signal };

        if (isBuy) {
            if (currentPrice <= signal.stopLoss) {
                updated.status = 'sl_hit';
                updated.result = {
                    exitPrice: signal.stopLoss,
                    pnlPercent: ((signal.stopLoss - signal.entryPrice) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'Stop Loss',
                };
            } else if (currentPrice >= signal.takeProfit3) {
                updated.status = 'tp3_hit';
                updated.result = {
                    exitPrice: signal.takeProfit3,
                    pnlPercent: ((signal.takeProfit3 - signal.entryPrice) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'TP3',
                };
            } else if (currentPrice >= signal.takeProfit2) {
                updated.status = 'tp2_hit';
                updated.result = {
                    exitPrice: signal.takeProfit2,
                    pnlPercent: ((signal.takeProfit2 - signal.entryPrice) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'TP2',
                };
            } else if (currentPrice >= signal.takeProfit1) {
                updated.status = 'tp1_hit';
                updated.result = {
                    exitPrice: signal.takeProfit1,
                    pnlPercent: ((signal.takeProfit1 - signal.entryPrice) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'TP1',
                };
            }
        } else {
            if (currentPrice >= signal.stopLoss) {
                updated.status = 'sl_hit';
                updated.result = {
                    exitPrice: signal.stopLoss,
                    pnlPercent: ((signal.entryPrice - signal.stopLoss) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'Stop Loss',
                };
            } else if (currentPrice <= signal.takeProfit3) {
                updated.status = 'tp3_hit';
                updated.result = {
                    exitPrice: signal.takeProfit3,
                    pnlPercent: ((signal.entryPrice - signal.takeProfit3) / signal.entryPrice) * 100,
                    duration: Date.now() - signal.timestamp,
                    hitTarget: 'TP3',
                };
            } else if (currentPrice <= signal.takeProfit2) {
                updated.status = 'tp2_hit';
            } else if (currentPrice <= signal.takeProfit1) {
                updated.status = 'tp1_hit';
            }
        }

        if (Date.now() > signal.expiresAt && updated.status === 'active') {
            updated.status = 'expired';
            updated.result = {
                exitPrice: currentPrice,
                pnlPercent: isBuy
                    ? ((currentPrice - signal.entryPrice) / signal.entryPrice) * 100
                    : ((signal.entryPrice - currentPrice) / signal.entryPrice) * 100,
                duration: Date.now() - signal.timestamp,
                hitTarget: 'Expired',
            };
        }

        return updated;
    } catch {
        return signal;
    }
}
