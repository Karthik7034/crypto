'use client';

import { create } from 'zustand';
import { Signal, generateAllSignals, checkSignalResult } from '@/lib/signals-engine';

interface SignalStore {
    signals: Signal[];
    history: Signal[];
    loading: boolean;
    lastUpdate: number;
    filter: {
        direction: 'all' | 'buy' | 'sell';
        minConfidence: number;
        symbol: string;
    };
    stats: {
        totalSignals: number;
        wins: number;
        losses: number;
        winRate: number;
        avgProfit: number;
        avgLoss: number;
        profitFactor: number;
        bestTrade: number;
        worstTrade: number;
    };

    fetchSignals: () => Promise<void>;
    checkResults: () => Promise<void>;
    setFilter: (filter: Partial<SignalStore['filter']>) => void;
    getFilteredSignals: () => Signal[];
}

export const useSignalStore = create<SignalStore>((set, get) => ({
    signals: [],
    history: [],
    loading: false,
    lastUpdate: 0,
    filter: { direction: 'all', minConfidence: 0, symbol: '' },
    stats: {
        totalSignals: 0, wins: 0, losses: 0, winRate: 0,
        avgProfit: 0, avgLoss: 0, profitFactor: 0, bestTrade: 0, worstTrade: 0,
    },

    fetchSignals: async () => {
        set({ loading: true });
        try {
            const newSignals = await generateAllSignals();

            set(state => {
                // Move expired active signals to history
                const now = Date.now();
                const stillActive = state.signals.filter(s => s.status === 'active' && now < s.expiresAt);
                const expired = state.signals.filter(s => s.status !== 'active' || now >= s.expiresAt);

                // Combine with new signals, avoid duplicates
                const existingIds = new Set(stillActive.map(s => s.symbol + s.timeframe));
                const fresh = newSignals.filter(s => !existingIds.has(s.symbol + s.timeframe));

                const allSignals = [...stillActive, ...fresh];
                const newHistory = [...expired.filter(s => s.result), ...state.history].slice(0, 200);

                // Calculate stats
                const completed = newHistory.filter(s => s.result);
                const wins = completed.filter(s => s.result && s.result.pnlPercent > 0);
                const losses = completed.filter(s => s.result && s.result.pnlPercent <= 0);
                const winPnls = wins.map(s => s.result!.pnlPercent);
                const lossPnls = losses.map(s => Math.abs(s.result!.pnlPercent));

                const stats = {
                    totalSignals: completed.length,
                    wins: wins.length,
                    losses: losses.length,
                    winRate: completed.length > 0 ? (wins.length / completed.length) * 100 : 0,
                    avgProfit: winPnls.length > 0 ? winPnls.reduce((a, b) => a + b, 0) / winPnls.length : 0,
                    avgLoss: lossPnls.length > 0 ? lossPnls.reduce((a, b) => a + b, 0) / lossPnls.length : 0,
                    profitFactor: lossPnls.length > 0
                        ? (winPnls.reduce((a, b) => a + b, 0) || 0) / (lossPnls.reduce((a, b) => a + b, 0) || 1)
                        : 0,
                    bestTrade: winPnls.length > 0 ? Math.max(...winPnls) : 0,
                    worstTrade: lossPnls.length > 0 ? -Math.max(...lossPnls) : 0,
                };

                return {
                    signals: allSignals,
                    history: newHistory,
                    loading: false,
                    lastUpdate: Date.now(),
                    stats,
                };
            });
        } catch (e) {
            console.error('Signal fetch error:', e);
            set({ loading: false });
        }
    },

    checkResults: async () => {
        const { signals } = get();
        const updated: Signal[] = [];

        for (const signal of signals) {
            if (signal.status === 'active') {
                const checked = await checkSignalResult(signal);
                updated.push(checked);
            } else {
                updated.push(signal);
            }
        }

        set(state => {
            const completed = updated.filter(s => s.status !== 'active');
            const active = updated.filter(s => s.status === 'active');
            return {
                signals: active,
                history: [...completed.filter(s => s.result), ...state.history].slice(0, 200),
            };
        });
    },

    setFilter: (filter) => {
        set(state => ({ filter: { ...state.filter, ...filter } }));
    },

    getFilteredSignals: () => {
        const { signals, filter } = get();
        return signals.filter(s => {
            if (filter.direction === 'buy' && !s.direction.includes('BUY')) return false;
            if (filter.direction === 'sell' && !s.direction.includes('SELL')) return false;
            if (s.confidence < filter.minConfidence) return false;
            if (filter.symbol && !s.symbol.toLowerCase().includes(filter.symbol.toLowerCase()) &&
                !s.coinName.toLowerCase().includes(filter.symbol.toLowerCase())) return false;
            return true;
        });
    },
}));
