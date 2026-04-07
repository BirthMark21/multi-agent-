"use client";
import { useState, useEffect } from "react";
import apiClient from "@/shared/lib/api-client";
import { Report } from "@/types/api";

export function useReport(reportId: string | null) {
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!reportId) return;
    setLoading(true);
    apiClient
      .get<Report>(`/reports/${reportId}`)
      .then((r) => setReport(r.data))
      .catch(() => setError("Failed to load report"))
      .finally(() => setLoading(false));
  }, [reportId]);

  return { report, loading, error };
}

export function useReports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchReports = async (skip = 0, limit = 20) => {
    setLoading(true);
    try {
      const { data } = await apiClient.get("/reports", { params: { skip, limit } });
      setReports(data.reports);
    } finally {
      setLoading(false);
    }
  };

  return { reports, loading, fetchReports };
}
