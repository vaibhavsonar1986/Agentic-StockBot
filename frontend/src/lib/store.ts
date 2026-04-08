import { create } from "zustand";

interface AppState {
  tradingMode: "paper" | "live";
  setTradingMode: (mode: "paper" | "live") => void;
  brokerConnected: boolean;
  setBrokerConnected: (connected: boolean) => void;
}

export const useAppStore = create<AppState>((set) => ({
  tradingMode: "paper",
  setTradingMode: (mode) => set({ tradingMode: mode }),
  brokerConnected: false,
  setBrokerConnected: (connected) => set({ brokerConnected: connected }),
}));
