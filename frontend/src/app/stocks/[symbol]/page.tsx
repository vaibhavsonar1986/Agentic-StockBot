"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowUpRight, ArrowDownRight, Star, TrendingUp } from "lucide-react";

export default function StockDetailPage() {
  const params = useParams();
  const symbol = (params.symbol as string)?.toUpperCase();
  const queryClient = useQueryClient();

  const [orderForm, setOrderForm] = useState({
    action: "BUY",
    quantity: 1,
    price: 0,
    order_type: "MARKET",
  });

  const { data: detail, isLoading } = useQuery({
    queryKey: ["stock-detail", symbol],
    queryFn: () => api.getStockDetail(symbol),
    enabled: !!symbol,
    retry: false,
  });

  const { data: analysis } = useQuery({
    queryKey: ["stock-analysis", symbol],
    queryFn: () => api.getStockAnalysis(symbol),
    enabled: !!symbol,
    retry: false,
  });

  const { data: news } = useQuery({
    queryKey: ["stock-news", symbol],
    queryFn: () => api.getStockNews(symbol),
    enabled: !!symbol,
    retry: false,
  });

  const placeMutation = useMutation({
    mutationFn: (data: any) => api.placeOrder(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["orders"] });
      alert("Order placed successfully!");
    },
    onError: (err: any) => alert(err.message),
  });

  const watchlistMutation = useMutation({
    mutationFn: () => api.addToWatchlist(symbol),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["watchlist"] });
      alert("Added to watchlist!");
    },
    onError: (err: any) => alert(err.message),
  });

  const handlePlaceOrder = () => {
    placeMutation.mutate({
      symbol,
      exchange: "NSE",
      action: orderForm.action,
      order_type: orderForm.order_type,
      quantity: orderForm.quantity,
      price: orderForm.order_type === "MARKET" ? undefined : orderForm.price,
    });
  };

  if (isLoading) return <div className="text-gray-400 p-8">Loading {symbol}...</div>;

  return (
    <div className="space-y-6">
      {/* Stock header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-2xl font-bold">{detail?.name || symbol}</h2>
            <span className="text-gray-500">{symbol}</span>
            <button onClick={() => watchlistMutation.mutate()} className="text-yellow-400 hover:text-yellow-300">
              <Star className="w-5 h-5" />
            </button>
          </div>
          <div className="flex items-center gap-4 mt-1">
            <span className="text-3xl font-bold">Rs.{detail?.current_price?.toFixed(2) || "--"}</span>
            {detail && (
              <span className={`flex items-center gap-1 text-lg ${detail.change >= 0 ? "text-green-400" : "text-red-400"}`}>
                {detail.change >= 0 ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownRight className="w-4 h-4" />}
                Rs.{detail.change?.toFixed(2)} ({detail.change_pct?.toFixed(2)}%)
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Info + Analysis */}
        <div className="lg:col-span-2 space-y-6">
          {/* Fundamentals */}
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <h3 className="font-semibold mb-3">Fundamentals</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              {[
                ["Market Cap", detail?.market_cap ? `Rs.${(detail.market_cap / 10000000).toFixed(0)} Cr` : "--"],
                ["P/E Ratio", detail?.pe_ratio?.toFixed(2) || "--"],
                ["Sector", detail?.sector || "--"],
                ["Volume", detail?.volume?.toLocaleString("en-IN") || "--"],
              ].map(([label, val]) => (
                <div key={label as string}>
                  <p className="text-gray-400">{label}</p>
                  <p className="font-medium">{val}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Analysis scores */}
          {analysis && (
            <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
              <h3 className="font-semibold mb-3 flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-blue-400" />
                StockBot Analysis
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[
                  ["Technical", analysis.technical_score, -100, 100],
                  ["Fundamental", analysis.fundamental_score, 0, 100],
                  ["Sentiment", analysis.sentiment_score, -100, 100],
                  ["Combined", analysis.combined_score, -100, 100],
                ].map(([label, score, min, max]) => (
                  <div key={label as string} className="text-center">
                    <p className="text-gray-400 text-sm">{label}</p>
                    <p className={`text-2xl font-bold ${
                      (score as number) > 20 ? "text-green-400" : (score as number) < -20 ? "text-red-400" : "text-yellow-400"
                    }`}>
                      {(score as number)?.toFixed(1)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* News */}
          {news?.headlines?.length > 0 && (
            <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
              <h3 className="font-semibold mb-3">Recent News</h3>
              <div className="space-y-2">
                {news.headlines.slice(0, 8).map((h: string, i: number) => (
                  <p key={i} className="text-sm text-gray-300 border-l-2 border-gray-700 pl-3">{h}</p>
                ))}
              </div>
              {news.summary && <p className="mt-3 text-sm text-blue-400">Sentiment: {news.summary}</p>}
            </div>
          )}
        </div>

        {/* Right: Order form */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 h-fit sticky top-20">
          <h3 className="font-semibold mb-4">Place Order</h3>

          {/* Buy/Sell toggle */}
          <div className="flex gap-2 mb-4">
            {["BUY", "SELL"].map((action) => (
              <button
                key={action}
                onClick={() => setOrderForm({ ...orderForm, action })}
                className={`flex-1 py-2 rounded-lg font-medium text-sm ${
                  orderForm.action === action
                    ? action === "BUY" ? "bg-green-600 text-white" : "bg-red-600 text-white"
                    : "bg-gray-800 text-gray-400"
                }`}
              >
                {action}
              </button>
            ))}
          </div>

          {/* Order type */}
          <label className="block text-sm text-gray-400 mb-1">Order Type</label>
          <select
            value={orderForm.order_type}
            onChange={(e) => setOrderForm({ ...orderForm, order_type: e.target.value })}
            className="w-full bg-gray-800 text-white rounded-lg px-3 py-2 mb-3 border border-gray-700 text-sm"
          >
            <option value="MARKET">Market</option>
            <option value="LIMIT">Limit</option>
            <option value="SL">Stop Loss</option>
            <option value="SL-M">Stop Loss Market</option>
          </select>

          {/* Quantity */}
          <label className="block text-sm text-gray-400 mb-1">Quantity</label>
          <input
            type="number"
            min={1}
            value={orderForm.quantity}
            onChange={(e) => setOrderForm({ ...orderForm, quantity: parseInt(e.target.value) || 1 })}
            className="w-full bg-gray-800 text-white rounded-lg px-3 py-2 mb-3 border border-gray-700 text-sm"
          />

          {/* Price (for limit orders) */}
          {orderForm.order_type !== "MARKET" && (
            <>
              <label className="block text-sm text-gray-400 mb-1">Price</label>
              <input
                type="number"
                step="0.05"
                value={orderForm.price}
                onChange={(e) => setOrderForm({ ...orderForm, price: parseFloat(e.target.value) || 0 })}
                className="w-full bg-gray-800 text-white rounded-lg px-3 py-2 mb-3 border border-gray-700 text-sm"
              />
            </>
          )}

          {/* Total */}
          <div className="flex justify-between text-sm mb-4 text-gray-400">
            <span>Estimated Total</span>
            <span className="text-white font-medium">
              Rs.{((orderForm.order_type === "MARKET" ? detail?.current_price || 0 : orderForm.price) * orderForm.quantity).toLocaleString("en-IN")}
            </span>
          </div>

          <button
            onClick={handlePlaceOrder}
            disabled={placeMutation.isPending}
            className={`w-full py-3 rounded-lg font-bold text-sm ${
              orderForm.action === "BUY"
                ? "bg-green-600 hover:bg-green-700 text-white"
                : "bg-red-600 hover:bg-red-700 text-white"
            } disabled:opacity-50`}
          >
            {placeMutation.isPending ? "Placing..." : `${orderForm.action} ${symbol}`}
          </button>
        </div>
      </div>
    </div>
  );
}
