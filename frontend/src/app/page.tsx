"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { TrendingUp, TrendingDown, Wallet, BarChart3, ArrowUpRight, ArrowDownRight } from "lucide-react";
import Link from "next/link";

function StatCard({ title, value, subtitle, icon: Icon, trend }: {
  title: string; value: string; subtitle?: string; icon: any; trend?: "up" | "down" | "neutral";
}) {
  return (
    <div className="bg-gray-900 rounded-xl p-5 border border-gray-800">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-gray-400">{title}</span>
        <Icon className="w-5 h-5 text-gray-600" />
      </div>
      <p className="text-2xl font-bold">{value}</p>
      {subtitle && (
        <p className={`text-sm mt-1 flex items-center gap-1 ${
          trend === "up" ? "text-green-400" : trend === "down" ? "text-red-400" : "text-gray-400"
        }`}>
          {trend === "up" && <ArrowUpRight className="w-3 h-3" />}
          {trend === "down" && <ArrowDownRight className="w-3 h-3" />}
          {subtitle}
        </p>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ["portfolio-summary"],
    queryFn: () => api.getPortfolioSummary(),
    retry: false,
  });

  const { data: holdings } = useQuery({
    queryKey: ["holdings"],
    queryFn: () => api.getHoldings(),
    retry: false,
  });

  const { data: positions } = useQuery({
    queryKey: ["positions"],
    queryFn: () => api.getPositions(),
    retry: false,
  });

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Portfolio Dashboard</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Portfolio Value"
          value={summary ? `Rs.${summary.total_value?.toLocaleString("en-IN")}` : "--"}
          icon={Wallet}
        />
        <StatCard
          title="Today's P&L"
          value={summary ? `Rs.${summary.total_pnl?.toLocaleString("en-IN")}` : "--"}
          subtitle={summary ? `${summary.total_pnl_pct?.toFixed(2)}%` : undefined}
          trend={summary?.total_pnl >= 0 ? "up" : "down"}
          icon={summary?.total_pnl >= 0 ? TrendingUp : TrendingDown}
        />
        <StatCard title="Holdings" value={summary ? String(summary.holdings_count) : "--"} icon={BarChart3} />
        <StatCard
          title="Available Cash"
          value={summary?.funds ? `Rs.${summary.funds.available_cash?.toLocaleString("en-IN")}` : "--"}
          icon={Wallet}
        />
      </div>

      {/* Holdings */}
      <div className="bg-gray-900 rounded-xl border border-gray-800">
        <div className="p-4 border-b border-gray-800">
          <h3 className="font-semibold">Holdings</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left p-3">Stock</th>
                <th className="text-right p-3">Qty</th>
                <th className="text-right p-3">Avg Price</th>
                <th className="text-right p-3">LTP</th>
                <th className="text-right p-3">P&L</th>
                <th className="text-right p-3">%</th>
                <th className="text-right p-3"></th>
              </tr>
            </thead>
            <tbody>
              {holdings?.map((h: any, i: number) => (
                <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-800/50">
                  <td className="p-3">
                    <Link href={`/stocks/${h.symbol}`} className="text-blue-400 hover:underline font-medium">{h.symbol}</Link>
                    <span className="text-gray-500 text-xs ml-2">{h.exchange}</span>
                  </td>
                  <td className="text-right p-3">{h.quantity}</td>
                  <td className="text-right p-3">Rs.{h.avg_price?.toFixed(2)}</td>
                  <td className="text-right p-3">Rs.{h.last_price?.toFixed(2)}</td>
                  <td className={`text-right p-3 font-medium ${h.pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                    Rs.{h.pnl?.toFixed(2)}
                  </td>
                  <td className={`text-right p-3 ${h.pnl_pct >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {h.pnl_pct?.toFixed(2)}%
                  </td>
                  <td className="text-right p-3">
                    <Link href={`/stocks/${h.symbol}`} className="text-xs bg-blue-600 hover:bg-blue-700 px-2 py-1 rounded">Trade</Link>
                  </td>
                </tr>
              ))}
              {!holdings?.length && (
                <tr><td colSpan={7} className="p-8 text-center text-gray-500">
                  {isLoading ? "Loading..." : "No holdings. Connect your broker or start paper trading."}
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Positions */}
      {positions && positions.length > 0 && (
        <div className="bg-gray-900 rounded-xl border border-gray-800">
          <div className="p-4 border-b border-gray-800">
            <h3 className="font-semibold">Open Positions</h3>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left p-3">Stock</th>
                <th className="text-right p-3">Qty</th>
                <th className="text-right p-3">Avg</th>
                <th className="text-right p-3">LTP</th>
                <th className="text-right p-3">P&L</th>
                <th className="text-right p-3">Product</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((p: any, i: number) => (
                <tr key={i} className="border-b border-gray-800/50">
                  <td className="p-3 font-medium">{p.symbol}</td>
                  <td className="text-right p-3">{p.quantity}</td>
                  <td className="text-right p-3">Rs.{p.avg_price?.toFixed(2)}</td>
                  <td className="text-right p-3">Rs.{p.last_price?.toFixed(2)}</td>
                  <td className={`text-right p-3 ${p.pnl >= 0 ? "text-green-400" : "text-red-400"}`}>Rs.{p.pnl?.toFixed(2)}</td>
                  <td className="text-right p-3 text-gray-400">{p.product}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
