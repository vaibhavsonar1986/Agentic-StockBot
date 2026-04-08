const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiClient {
  private token: string | null = null;

  setToken(token: string) {
    this.token = token;
    if (typeof window !== "undefined") {
      localStorage.setItem("access_token", token);
    }
  }

  getToken(): string | null {
    if (this.token) return this.token;
    if (typeof window !== "undefined") {
      this.token = localStorage.getItem("access_token");
    }
    return this.token;
  }

  clearToken() {
    this.token = null;
    if (typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    }
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...((options.headers as Record<string, string>) || {}),
    };

    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

    if (res.status === 401) {
      this.clearToken();
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
      throw new Error("Unauthorized");
    }

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || "Request failed");
    }

    return res.json();
  }

  // Auth
  async register(data: { email: string; password: string; name: string; pin: string }) {
    return this.request("/api/auth/register", { method: "POST", body: JSON.stringify(data) });
  }

  async login(email: string, password: string) {
    const res = await this.request<{ access_token: string; refresh_token: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    this.setToken(res.access_token);
    if (typeof window !== "undefined") {
      localStorage.setItem("refresh_token", res.refresh_token);
    }
    return res;
  }

  async getBrokerStatus() {
    return this.request<{ connected: boolean; broker_name: string; login_url: string | null }>("/api/auth/broker-status");
  }

  async updateTradingMode(mode: string, pin: string) {
    return this.request<{ mode: string }>("/api/auth/trading-mode", {
      method: "PUT",
      body: JSON.stringify({ mode, pin }),
    });
  }

  // Portfolio
  async getHoldings() {
    return this.request<any[]>("/api/portfolio/holdings");
  }

  async getPositions() {
    return this.request<any[]>("/api/portfolio/positions");
  }

  async getFunds() {
    return this.request<{ available_cash: number; used_margin: number; total_balance: number }>("/api/portfolio/funds");
  }

  async getPortfolioSummary() {
    return this.request<any>("/api/portfolio/summary");
  }

  // Stocks
  async searchStocks(q: string) {
    return this.request<any[]>(`/api/stocks/search?q=${encodeURIComponent(q)}`);
  }

  async getStockDetail(symbol: string) {
    return this.request<any>(`/api/stocks/${symbol}`);
  }

  async getStockChart(symbol: string, period = "1mo", interval = "1d") {
    return this.request<any[]>(`/api/stocks/${symbol}/chart?period=${period}&interval=${interval}`);
  }

  async getStockAnalysis(symbol: string) {
    return this.request<any>(`/api/stocks/${symbol}/analysis`);
  }

  async getStockNews(symbol: string) {
    return this.request<any>(`/api/stocks/${symbol}/news`);
  }

  // Watchlist
  async getWatchlist() {
    return this.request<any[]>("/api/watchlist");
  }

  async addToWatchlist(symbol: string, exchange = "NSE") {
    return this.request("/api/watchlist", { method: "POST", body: JSON.stringify({ symbol, exchange }) });
  }

  async removeFromWatchlist(symbol: string) {
    return this.request(`/api/watchlist/${symbol}`, { method: "DELETE" });
  }

  // Orders
  async placeOrder(data: any) {
    return this.request("/api/orders", { method: "POST", body: JSON.stringify(data) });
  }

  async getOrders(params?: { status?: string; symbol?: string }) {
    const query = new URLSearchParams(params as any).toString();
    return this.request<any[]>(`/api/orders${query ? `?${query}` : ""}`);
  }

  async cancelOrder(orderId: number) {
    return this.request(`/api/orders/${orderId}`, { method: "DELETE" });
  }

  // Recommendations
  async getRecommendations(status?: string) {
    const query = status ? `?status=${status}` : "";
    return this.request<any[]>(`/api/recommendations${query}`);
  }

  async approveRecommendation(orderId: number) {
    return this.request(`/api/recommendations/${orderId}/approve`, { method: "POST" });
  }

  async rejectRecommendation(orderId: number) {
    return this.request(`/api/recommendations/${orderId}/reject`, { method: "POST" });
  }

  // Settings
  async getRiskConfig() {
    return this.request<any>("/api/settings/risk");
  }

  async updateRiskConfig(data: any) {
    return this.request("/api/settings/risk", { method: "PUT", body: JSON.stringify(data) });
  }

  // Reports
  async getDailyReport(date?: string) {
    const query = date ? `?date=${date}` : "";
    return this.request<any>(`/api/reports/daily${query}`);
  }

  async getWeeklyReport() {
    return this.request<any>("/api/reports/weekly");
  }

  async getMonthlyReport() {
    return this.request<any>("/api/reports/monthly");
  }

  async getPerformance() {
    return this.request<any>("/api/reports/performance");
  }
}

export const api = new ApiClient();
