"use client";

import { useState, useEffect } from "react";
import axios from "axios";
import AnalyticsChart from "@/components/AnalyticsChart";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface OverviewData {
  period_days: number;
  total_views: number;
  total_clicks: number;
  total_shares: number;
  total_content: number;
  top_content: Array<{
    id: string;
    title: string;
    format: string;
    views: number;
    clicks: number;
    shares: number;
  }>;
}

export default function AnalyticsPage() {
  const [overview, setOverview] = useState<OverviewData | null>(null);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOverview();
  }, [days]);

  const fetchOverview = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await axios.get(`${API_URL}/api/v1/analytics/overview`, {
        headers: { Authorization: `Bearer ${token}` },
        params: { days },
      });
      setOverview(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const metrics = overview ? [
    { label: "Total Views", value: overview.total_views.toLocaleString(), icon: "👁" },
    { label: "Total Clicks", value: overview.total_clicks.toLocaleString(), icon: "🖱" },
    { label: "Total Shares", value: overview.total_shares.toLocaleString(), icon: "↗" },
    { label: "Content Pieces", value: overview.total_content.toLocaleString(), icon: "📄" },
  ] : [];

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Analytics</h1>
        <select value={days} onChange={(e) => setDays(Number(e.target.value))}
          className="border rounded px-3 py-2 text-sm">
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
        </select>
      </div>

      {loading ? (
        <div className="text-center py-12">Loading analytics...</div>
      ) : !overview ? (
        <div className="text-center py-12 text-gray-500">No analytics data yet.</div>
      ) : (
        <>
          {/* Metric Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {metrics.map((m) => (
              <div key={m.label} className="bg-white border rounded-lg p-4">
                <div className="text-2xl mb-1">{m.icon}</div>
                <div className="text-2xl font-bold">{m.value}</div>
                <div className="text-sm text-gray-500">{m.label}</div>
              </div>
            ))}
          </div>

          {/* Top Content Table */}
          <div className="bg-white border rounded-lg overflow-hidden mb-8">
            <div className="px-6 py-4 border-b">
              <h2 className="font-semibold">Top Performing Content</h2>
            </div>
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-6 py-3 text-gray-500 font-medium">Title</th>
                  <th className="text-left px-6 py-3 text-gray-500 font-medium">Format</th>
                  <th className="text-right px-6 py-3 text-gray-500 font-medium">Views</th>
                  <th className="text-right px-6 py-3 text-gray-500 font-medium">Clicks</th>
                  <th className="text-right px-6 py-3 text-gray-500 font-medium">Shares</th>
                  <th className="text-right px-6 py-3 text-gray-500 font-medium">CTR</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {overview.top_content.map((item) => {
                  const ctr = item.views > 0 ? ((item.clicks / item.views) * 100).toFixed(1) : "0.0";
                  return (
                    <tr key={item.id} className="hover:bg-gray-50">
                      <td className="px-6 py-3">
                        <a href={`/content/${item.id}`} className="text-blue-600 hover:underline line-clamp-1">
                          {item.title}
                        </a>
                      </td>
                      <td className="px-6 py-3 text-gray-500">{item.format}</td>
                      <td className="px-6 py-3 text-right">{item.views.toLocaleString()}</td>
                      <td className="px-6 py-3 text-right">{item.clicks.toLocaleString()}</td>
                      <td className="px-6 py-3 text-right">{item.shares.toLocaleString()}</td>
                      <td className="px-6 py-3 text-right">{ctr}%</td>
                    </tr>
                  );
                })}
                {overview.top_content.length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-6 py-8 text-center text-gray-400">
                      No content data yet. Publish some content to see analytics.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Chart */}
          {overview.top_content.length > 0 && (
            <AnalyticsChart data={overview.top_content} />
          )}
        </>
      )}
    </div>
  );
}
