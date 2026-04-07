"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import apiClient from "@/shared/lib/api-client";
import { Report } from "@/types/api";

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get("/reports")
      .then((r) => setReports(r.data.reports))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-10 text-gray-400">Loading reports...</div>;

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-4">
      <h1 className="text-2xl font-bold text-gray-900">Research History</h1>
      {reports.length === 0 && (
        <p className="text-gray-500">No reports yet. Start a research task from the home page.</p>
      )}
      {reports.map((report) => (
        <Link
          key={report.id}
          href={`/research/${report.task_id}`}
          className="block p-4 rounded-xl border border-gray-200 bg-white hover:border-brand transition-colors"
        >
          <h3 className="font-medium text-gray-900">{report.title}</h3>
          <p className="text-sm text-gray-500 mt-1 line-clamp-2">{report.summary}</p>
          <p className="text-xs text-gray-400 mt-2">
            {new Date(report.created_at).toLocaleDateString()}
          </p>
        </Link>
      ))}
    </div>
  );
}
