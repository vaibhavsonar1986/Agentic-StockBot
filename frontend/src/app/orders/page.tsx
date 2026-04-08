"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import Link from "next/link";

export default function OrdersPage() {
  const queryClient = useQueryClient();

  const { data: orders, isLoading } = useQuery({
    queryKey: ["orders"],
    queryFn: () => api.getOrders(),
    retry: false,
  });

  const cancelMutation = useMutation({
    mutationFn: (id: number) => api.cancelOrder(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["orders"] }),
    onError: (err: any) => alert(err.message),
  });

  const statusBadge: Record<string, string> = {
    pending: "bg-yellow-900 text-yellow-300",
    placed: "bg-blue-900 text-blue-300",
    executed: "bg-green-900 text-green-300",
    cancelled: "bg-gray-800 text-gray-400",
    rejected: "bg-red-900 text-red-300",
    expired: "bg-gray-800 text-gray-500",
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Orders & Trade History</h2>

      <div className="bg-gray-900 rounded-xl border border-gray-800">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left p-3">Stock</th>
                <th className="text-left p-3">Action</th>
                <th className="text-right p-3">Qty</th>
                <th className="text-right p-3">Price</th>
                <th className="text-right p-3">Executed</th>
                <th className="text-right p-3">P&L</th>
                <th className="text-center p-3">Status</th>
                <th className="text-center p-3">Mode</th>
                <th className="text-left p-3">Date</th>
                <th className="text-right p-3"></th>
              </tr>
            </thead>
            <tbody>
              {orders?.map((o: any) => (
                <tr key={o.id} className="border-b border-gray-800/50 hover:bg-gray-800/50">
                  <td className="p-3">
                    <Link href={`/stocks/${o.symbol}`} className="text-blue-400 hover:underline font-medium">{o.symbol}</Link>
                  </td>
                  <td className="p-3">
                    <span className={o.action === "BUY" ? "text-green-400" : "text-red-400"}>{o.action}</span>
                  </td>
                  <td className="text-right p-3">{o.quantity}</td>
                  <td className="text-right p-3">Rs.{o.price?.toFixed(2) || "--"}</td>
                  <td className="text-right p-3">{o.executed_price ? `Rs.${o.executed_price.toFixed(2)}` : "--"}</td>
                  <td className={`text-right p-3 ${o.pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {o.pnl != null ? `Rs.${o.pnl.toFixed(2)}` : "--"}
                  </td>
                  <td className="text-center p-3">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${statusBadge[o.status] || ""}`}>
                      {o.status}
                    </span>
                  </td>
                  <td className="text-center p-3">
                    <span className={`text-xs ${o.mode === "paper" ? "text-green-500" : "text-red-500"}`}>
                      {o.mode?.toUpperCase()}
                    </span>
                  </td>
                  <td className="p-3 text-gray-500 text-xs">{new Date(o.created_at).toLocaleDateString("en-IN")}</td>
                  <td className="text-right p-3">
                    {(o.status === "pending" || o.status === "placed") && (
                      <button
                        onClick={() => cancelMutation.mutate(o.id)}
                        className="text-xs text-red-400 hover:text-red-300"
                      >
                        Cancel
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {!orders?.length && (
                <tr><td colSpan={10} className="p-8 text-center text-gray-500">
                  {isLoading ? "Loading..." : "No orders yet."}
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
