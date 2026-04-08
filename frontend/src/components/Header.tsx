"use client";

import { useAppStore } from "@/lib/store";
import { Search, Bell, Wifi, WifiOff } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function Header() {
  const { tradingMode, brokerConnected } = useAppStore();
  const [searchQuery, setSearchQuery] = useState("");
  const router = useRouter();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/stocks/${searchQuery.trim().toUpperCase()}`);
      setSearchQuery("");
    }
  };

  return (
    <header className="h-14 bg-gray-900 border-b border-gray-800 flex items-center justify-between px-6 sticky top-0 z-10">
      {/* Search */}
      <form onSubmit={handleSearch} className="flex items-center gap-2">
        <Search className="w-4 h-4 text-gray-500" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search stocks (e.g., INFY, TCS)..."
          className="bg-gray-800 text-white text-sm rounded-lg px-3 py-1.5 w-72 border border-gray-700 focus:border-blue-500 focus:outline-none"
        />
      </form>

      {/* Status badges */}
      <div className="flex items-center gap-4">
        {/* Broker status */}
        <div className="flex items-center gap-1.5 text-xs">
          {brokerConnected ? (
            <>
              <Wifi className="w-3.5 h-3.5 text-green-400" />
              <span className="text-green-400">Connected</span>
            </>
          ) : (
            <>
              <WifiOff className="w-3.5 h-3.5 text-red-400" />
              <span className="text-red-400">Disconnected</span>
            </>
          )}
        </div>

        {/* Trading mode badge */}
        <span
          className={`px-3 py-1 rounded-full text-xs font-bold ${
            tradingMode === "paper"
              ? "bg-green-900 text-green-300 border border-green-700"
              : "bg-red-900 text-red-300 border border-red-700"
          }`}
        >
          {tradingMode === "paper" ? "PAPER" : "LIVE"}
        </span>
      </div>
    </header>
  );
}
