"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { useState } from "react";
import { Shield, Save } from "lucide-react";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const { tradingMode, setTradingMode } = useAppStore();
  const [pin, setPin] = useState("");

  const { data: riskConfig, isLoading } = useQuery({
    queryKey: ["risk-config"],
    queryFn: () => api.getRiskConfig(),
    retry: false,
  });

  const [formData, setFormData] = useState<any>(null);

  // Sync form when data loads
  if (riskConfig && !formData) {
    setFormData(riskConfig);
  }

  const saveMutation = useMutation({
    mutationFn: (data: any) => api.updateRiskConfig(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["risk-config"] });
      alert("Settings saved!");
    },
    onError: (err: any) => alert(err.message),
  });

  const modeMutation = useMutation({
    mutationFn: ({ mode, pin }: { mode: string; pin: string }) => api.updateTradingMode(mode, pin),
    onSuccess: (data: any) => {
      setTradingMode(data.mode);
      setPin("");
      alert(`Switched to ${data.mode.toUpperCase()} mode`);
    },
    onError: (err: any) => alert(err.message),
  });

  const handleSave = () => {
    if (formData) saveMutation.mutate(formData);
  };

  const handleModeToggle = () => {
    const newMode = tradingMode === "paper" ? "live" : "paper";
    if (newMode === "live" && !pin) {
      alert("Enter your PIN to switch to LIVE mode");
      return;
    }
    modeMutation.mutate({ mode: newMode, pin });
  };

  const fields = [
    { key: "max_trade_value_auto", label: "Auto-execute limit (Rs.)", type: "number" },
    { key: "max_trade_value_absolute", label: "Absolute trade cap (Rs.)", type: "number" },
    { key: "max_trades_per_day", label: "Max trades per day", type: "number" },
    { key: "max_sector_exposure_pct", label: "Max sector exposure (%)", type: "number" },
    { key: "max_single_stock_exposure_pct", label: "Max single stock exposure (%)", type: "number" },
    { key: "default_stop_loss_pct", label: "Default stop loss (%)", type: "number" },
    { key: "max_fno_lots", label: "Max F&O lots", type: "number" },
    { key: "approval_expiry_minutes", label: "Approval expiry (minutes)", type: "number" },
    { key: "max_daily_loss", label: "Max daily loss (Rs.)", type: "number" },
    { key: "min_recommendation_confidence", label: "Min confidence (%)", type: "number" },
    { key: "paper_trading_initial_funds", label: "Paper trading funds (Rs.)", type: "number" },
  ];

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className="text-2xl font-bold">Settings</h2>

      {/* Trading mode */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
        <h3 className="font-semibold mb-4 flex items-center gap-2">
          <Shield className="w-4 h-4" /> Trading Mode
        </h3>
        <div className="flex items-center gap-4">
          <span className={`px-4 py-2 rounded-lg font-bold ${
            tradingMode === "paper"
              ? "bg-green-900 text-green-300 border border-green-700"
              : "bg-red-900 text-red-300 border border-red-700"
          }`}>
            {tradingMode === "paper" ? "PAPER TRADING" : "LIVE TRADING"}
          </span>
          <input
            type="password"
            value={pin}
            onChange={(e) => setPin(e.target.value)}
            placeholder="Enter PIN"
            maxLength={10}
            className="bg-gray-800 text-white rounded-lg px-3 py-2 border border-gray-700 text-sm w-32"
          />
          <button
            onClick={handleModeToggle}
            className={`px-4 py-2 rounded-lg font-medium text-sm ${
              tradingMode === "paper"
                ? "bg-red-600 hover:bg-red-700 text-white"
                : "bg-green-600 hover:bg-green-700 text-white"
            }`}
          >
            Switch to {tradingMode === "paper" ? "LIVE" : "PAPER"}
          </button>
        </div>
        {tradingMode === "paper" && (
          <p className="text-xs text-gray-500 mt-2">Switching to LIVE requires your PIN. Real money will be used.</p>
        )}
      </div>

      {/* Risk rules */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold">Risk Management Rules</h3>
          <button
            onClick={handleSave}
            disabled={saveMutation.isPending}
            className="flex items-center gap-1 bg-blue-600 hover:bg-blue-700 text-white px-3 py-1.5 rounded-lg text-sm"
          >
            <Save className="w-4 h-4" /> Save
          </button>
        </div>

        {isLoading ? (
          <p className="text-gray-500">Loading...</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {fields.map((field) => (
              <div key={field.key}>
                <label className="block text-sm text-gray-400 mb-1">{field.label}</label>
                <input
                  type={field.type}
                  value={formData?.[field.key] ?? ""}
                  onChange={(e) => setFormData({ ...formData, [field.key]: parseFloat(e.target.value) || 0 })}
                  className="w-full bg-gray-800 text-white rounded-lg px-3 py-2 border border-gray-700 text-sm"
                />
              </div>
            ))}
            {/* Boolean toggles */}
            {[
              { key: "stop_loss_mandatory", label: "Stop loss mandatory" },
              { key: "trading_hours_only", label: "Trading hours only" },
            ].map((toggle) => (
              <div key={toggle.key} className="flex items-center gap-3">
                <input
                  type="checkbox"
                  checked={formData?.[toggle.key] ?? false}
                  onChange={(e) => setFormData({ ...formData, [toggle.key]: e.target.checked })}
                  className="w-4 h-4 rounded"
                />
                <label className="text-sm text-gray-300">{toggle.label}</label>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
