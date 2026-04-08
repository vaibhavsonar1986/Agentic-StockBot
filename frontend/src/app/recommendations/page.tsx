"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { CheckCircle, XCircle, Clock } from "lucide-react";
import Link from "next/link";

export default function RecommendationsPage() {
  const queryClient = useQueryClient();

  const { data: recommendations, isLoading } = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => api.getRecommendations(),
    retry: false,
  });

  const approveMutation = useMutation({
    mutationFn: (id: number) => api.approveRecommendation(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["recommendations"] }),
    onError: (err: any) => alert(err.message),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: number) => api.rejectRecommendation(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["recommendations"] }),
    onError: (err: any) => alert(err.message),
  });

  const statusColor: Record<string, string> = {
    pending: "text-yellow-400",
    executed: "text-green-400",
    placed: "text-blue-400",
    rejected: "text-red-400",
    expired: "text-gray-500",
    cancelled: "text-gray-500",
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Recommendations</h2>

      <div className="space-y-4">
        {recommendations?.map((rec: any) => (
          <div key={rec.id} className="bg-gray-900 rounded-xl border border-gray-800 p-5">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-3 mb-2">
                  <Link href={`/stocks/${rec.symbol}`} className="text-lg font-bold text-blue-400 hover:underline">
                    {rec.symbol}
                  </Link>
                  <span className={`px-2 py-0.5 rounded text-xs font-bold ${
                    rec.action === "BUY" ? "bg-green-900 text-green-300" : "bg-red-900 text-red-300"
                  }`}>
                    {rec.action}
                  </span>
                  <span className={`text-sm ${statusColor[rec.status] || "text-gray-400"}`}>
                    {rec.status}
                  </span>
                  <span className="text-xs text-gray-500">{rec.mode?.toUpperCase()}</span>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-sm">
                  <div><span className="text-gray-400">Qty: </span>{rec.quantity}</div>
                  <div><span className="text-gray-400">Price: </span>Rs.{rec.price?.toFixed(2)}</div>
                  <div><span className="text-gray-400">SL: </span>Rs.{rec.stop_loss?.toFixed(2) || "N/A"}</div>
                  <div><span className="text-gray-400">Target: </span>Rs.{rec.target_price?.toFixed(2) || "N/A"}</div>
                  <div><span className="text-gray-400">Total: </span>Rs.{((rec.quantity || 0) * (rec.price || 0)).toLocaleString("en-IN")}</div>
                </div>
                {rec.reason && <p className="text-sm text-gray-400 mt-2">{rec.reason}</p>}
              </div>

              {rec.status === "pending" && (
                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => approveMutation.mutate(rec.id)}
                    disabled={approveMutation.isPending}
                    className="flex items-center gap-1 bg-green-600 hover:bg-green-700 text-white px-3 py-1.5 rounded-lg text-sm"
                  >
                    <CheckCircle className="w-4 h-4" /> Approve
                  </button>
                  <button
                    onClick={() => rejectMutation.mutate(rec.id)}
                    disabled={rejectMutation.isPending}
                    className="flex items-center gap-1 bg-red-600 hover:bg-red-700 text-white px-3 py-1.5 rounded-lg text-sm"
                  >
                    <XCircle className="w-4 h-4" /> Reject
                  </button>
                </div>
              )}
            </div>
            <p className="text-xs text-gray-600 mt-2">{new Date(rec.created_at).toLocaleString("en-IN")}</p>
          </div>
        ))}

        {!recommendations?.length && (
          <div className="text-center text-gray-500 py-12">
            {isLoading ? "Loading..." : "No recommendations yet. The system will generate them during market hours."}
          </div>
        )}
      </div>
    </div>
  );
}
