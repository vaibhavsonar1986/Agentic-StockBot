"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Trash2, Plus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

export default function WatchlistPage() {
  const queryClient = useQueryClient();
  const [newSymbol, setNewSymbol] = useState("");

  const { data: watchlist, isLoading } = useQuery({
    queryKey: ["watchlist"],
    queryFn: () => api.getWatchlist(),
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: (symbol: string) => api.addToWatchlist(symbol),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["watchlist"] });
      setNewSymbol("");
    },
    onError: (err: any) => alert(err.message),
  });

  const removeMutation = useMutation({
    mutationFn: (symbol: string) => api.removeFromWatchlist(symbol),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["watchlist"] }),
  });

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (newSymbol.trim()) addMutation.mutate(newSymbol.trim().toUpperCase());
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Watchlist</h2>
        <form onSubmit={handleAdd} className="flex gap-2">
          <input
            type="text"
            value={newSymbol}
            onChange={(e) => setNewSymbol(e.target.value)}
            placeholder="Add symbol (e.g., INFY)"
            className="bg-gray-800 text-white text-sm rounded-lg px-3 py-2 border border-gray-700 w-48"
          />
          <button type="submit" className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 rounded-lg text-sm flex items-center gap-1">
            <Plus className="w-4 h-4" /> Add
          </button>
        </form>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {watchlist?.map((item: any) => (
          <div key={item.id} className="bg-gray-900 rounded-xl border border-gray-800 p-4 flex items-center justify-between">
            <Link href={`/stocks/${item.symbol}`} className="flex-1">
              <p className="font-bold text-blue-400 hover:underline">{item.symbol}</p>
              <p className="text-xs text-gray-500">{item.exchange} &middot; Added {new Date(item.added_at).toLocaleDateString("en-IN")}</p>
            </Link>
            <button
              onClick={() => removeMutation.mutate(item.symbol)}
              className="text-gray-500 hover:text-red-400 ml-2"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
        {!watchlist?.length && (
          <div className="col-span-full text-center text-gray-500 py-12">
            {isLoading ? "Loading..." : "Watchlist empty. Add stocks to track them."}
          </div>
        )}
      </div>
    </div>
  );
}
