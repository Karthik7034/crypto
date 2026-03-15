'use client';

import { create } from 'zustand';

// ============================================================
// GLOBAL STATE — Connects everything together
// ============================================================

interface AppState {
    selectedSymbol: string;
    setSelectedSymbol: (symbol: string) => void;

    timeframe: string;
    setTimeframe: (tf: string) => void;
    chartType: 'candles' | 'line' | 'area' | 'bars';
    setChartType: (type: 'candles' | 'line' | 'area' | 'bars') => void;

    activeTab: string;
    setActiveTab: (tab: string) => void;
    sidebarOpen: boolean;
    setSidebarOpen: (open: boolean) => void;
    rightPanelTab: string;
    setRightPanelTab: (tab: string) => void;
    bottomPanelTab: string;
    setBottomPanelTab: (tab: string) => void;

    activeModal: string | null;
    openModal: (modal: string) => void;
    closeModal: () => void;

    watchlist: string[];
    addToWatchlist: (symbol: string) => void;
    removeFromWatchlist: (symbol: string) => void;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    alerts: any[];
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    addAlert: (alert: any) => void;
    removeAlert: (id: string) => void;

    theme: 'dark' | 'light';
    toggleTheme: () => void;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    notifications: any[];
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    addNotification: (notif: any) => void;
    clearNotifications: () => void;

    searchQuery: string;
    setSearchQuery: (query: string) => void;
    searchOpen: boolean;
    setSearchOpen: (open: boolean) => void;
}

export const useStore = create<AppState>((set) => ({
    selectedSymbol: 'BTCUSDT',
    setSelectedSymbol: (symbol) => set({ selectedSymbol: symbol }),

    timeframe: '1h',
    setTimeframe: (tf) => set({ timeframe: tf }),
    chartType: 'candles',
    setChartType: (type) => set({ chartType: type }),

    activeTab: 'chart',
    setActiveTab: (tab) => set({ activeTab: tab }),
    sidebarOpen: true,
    setSidebarOpen: (open) => set({ sidebarOpen: open }),
    rightPanelTab: 'orderbook',
    setRightPanelTab: (tab) => set({ rightPanelTab: tab }),
    bottomPanelTab: 'positions',
    setBottomPanelTab: (tab) => set({ bottomPanelTab: tab }),

    activeModal: null,
    openModal: (modal) => set({ activeModal: modal }),
    closeModal: () => set({ activeModal: null }),

    watchlist: ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT'],
    addToWatchlist: (symbol) =>
        set((state) => ({
            watchlist: state.watchlist.includes(symbol) ? state.watchlist : [...state.watchlist, symbol],
        })),
    removeFromWatchlist: (symbol) =>
        set((state) => ({ watchlist: state.watchlist.filter((s) => s !== symbol) })),

    alerts: [],
    addAlert: (alert) =>
        set((state) => ({ alerts: [...state.alerts, { ...alert, id: Date.now().toString() }] })),
    removeAlert: (id) =>
        set((state) => ({ alerts: state.alerts.filter((a: { id: string }) => a.id !== id) })),

    theme: 'dark',
    toggleTheme: () => set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),

    notifications: [],
    addNotification: (notif) =>
        set((state) => ({
            notifications: [{ ...notif, id: Date.now().toString(), time: Date.now() }, ...state.notifications].slice(0, 50),
        })),
    clearNotifications: () => set({ notifications: [] }),

    searchQuery: '',
    setSearchQuery: (query) => set({ searchQuery: query }),
    searchOpen: false,
    setSearchOpen: (open) => set({ searchOpen: open }),
}));
