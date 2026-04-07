"use client";
import { useState } from "react";
import apiClient from "@/shared/lib/api-client";
import { useResearchStore } from "@/shared/store/researchStore";
import { ResearchTask, ResearchDepth } from "@/types/api";

export function useResearch() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { setCurrentTask, setCurrentReport } = useResearchStore();

  const startResearch = async (query: string, depth: ResearchDepth): Promise<ResearchTask | null> => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await apiClient.post<ResearchTask>("/research", { query, depth });
      setCurrentTask(data);
      setCurrentReport(null);
      return data;
    } catch (e: any) {
      setError(e.response?.data?.detail || "Failed to start research");
      return null;
    } finally {
      setLoading(false);
    }
  };

  const fetchTask = async (taskId: string) => {
    const { data } = await apiClient.get(`/research/${taskId}`);
    setCurrentTask(data.task);
    if (data.report) setCurrentReport(data.report);
    return data;
  };

  const cancelTask = async (taskId: string) => {
    await apiClient.delete(`/research/${taskId}`);
  };

  return { startResearch, fetchTask, cancelTask, loading, error };
}
