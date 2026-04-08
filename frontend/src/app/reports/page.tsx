"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { TrendingUp, TrendingDown, Trophy, Target } from "lucide-react";

export default function ReportsPage() {
  const { data: weekly } = useQuery({
    queryKey: ["report-weekly"],
    queryFn: () => api.getWeeklyReport(),
    retry: false,
  });

  const { data: monthly } = useQuery({
    queryKey: ["report-monthly"],
    queryFn: () => api.getMonthlyReport(),
    retry: false,
  });

  const { data: performance } = useQuery({
    queryKey: ["report-performance"],
    queryFn: () => api.getPerformance(),
    retry: false,
  });

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Reports</h2>

      {/* Performance overview */}
      {performance && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <p className="text-sm text-gray-400 mb-1">Total P&L</p>
            <p className={`text-2xl font-bold ${performance.total_pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
              Rs.{performance.total_pnl?.toLocaleString("en-IN")}
            </p>
            <p className="text-xs text-gray-500 mt-1">{performance.total_trades} trades</p>
          </div>
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <p className="text-sm text-gray-400 mb-1">Win Rate</p>
            <p className="text-2xl font-bold text-blue-400">{performance.win_rate?.toFixed(1)}%</p>
            <p className="text-xs text-gray-500 mt-1">{performance.wins}W / {performance.losses}L</p>
          </div>
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <p className="text-sm text-gray-400 mb-1">Best Trade</p>
            <p className="text-2xl font-bold text-green-400">Rs.{performance.best_trade?.toLocaleString("en-IN")}</p>
          </div>
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <p className="text-sm text-gray-400 mb-1">Worst Trade</p>
            <p className="text-2xl font-bold text-red-400">Rs.{performance.worst_trade?.toLocaleString("en-IN")}</p>
          </div>
        </div>
      )}

      {/* Weekly report */}
      {weekly && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
          <h3 className="font-semibold mb-3">Weekly Summary</h3>
          <p className="text-gray-400 text-sm mb-3">{weekly.period}</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <p className="text-gray-400">Trades</p>
              <p className="text-lg font-bold">{weekly.total_trades}</p>
            </div>
            <div>
              <p className="text-gray-400">P&L</p>
              <p className={`text-lg font-bold ${weekly.total_pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                Rs.{weekly.total_pnl?.toLocaleString("en-IN")}
              </p>
            </div>
            <div>
              <p className="text-gray-400">Win Rate</p>
              <p className="text-lg font-bold">{weekly.win_rate?.toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-gray-400">W / L</p>
              <p className="text-lg font-bold">{weekly.wins} / {weekly.losses}</p>
            </div>
          </div>
        </div>
      )}

      {/* Monthly report with stock breakdown */}
      {monthly && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
          <h3 className="font-semibold mb-3">Monthly Summary</h3>
          <p className="text-gray-400 text-sm mb-3">{monthly.period}</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm mb-4">
            <div>
              <p className="text-gray-400">Trades</p>
              <p className="text-lg font-bold">{monthly.total_trades}</p>
            </div>
            <div>
              <p className="text-gray-400">P&L</p>
              <p className={`text-lg font-bold ${monthly.total_pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                Rs.{monthly.total_pnl?.toLocaleString("en-IN")}
              </p>
            </div>
            <div>
              <p className="text-gray-400">Win Rate</p>
              <p className="text-lg font-bold">{monthly.win_rate?.toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-gray-400">W / L</p>
              <p className="text-lg font-bold">{monthly.wins} / {monthly.losses}</p>
            </div>
          </div>

          {monthly.by_stock && Object.keys(monthly.by_stock).length > 0 && (
            <>
              <h4 className="text-sm text-gray-400 mb-2">By Stock</h4>
              <div className="space-y-2">
                {Object.entries(monthly.by_stock)
                  .sort(([, a], [, b]) => (b as number) - (a as number))
                  .map(([stock, pnl]) => (
                    <div key={stock} className="flex items-center justify-between text-sm">
                      <span className="text-blue-400">{stock}</span>
                      <span className={`font-medium ${(pnl as number) >= 0 ? "text-green-400" : "text-red-400"}`}>
                        Rs.{(pnl as number).toLocaleString("en-IN")}
                      </span>
                    </div>
                  ))}
              </div>
            </>
          )}
        </div>
      )}

      {!performance && !weekly && !monthly && (
        <div className="text-center text-gray-500 py-12">No trading data yet. Start trading to see reports.</div>
      )}
    </div>
  );
}
