"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useResearch } from "@/features/research/hooks/useResearch";
import { useWebSocket } from "@/features/research/hooks/useWebSocket";
import AgentTimeline from "@/features/research/components/AgentTimeline";
import ProgressStream from "@/features/research/components/ProgressStream";
import ReportViewer from "@/features/reports/components/ReportViewer";
import { useResearchStore } from "@/shared/store/researchStore";

export default function ResearchPage() {
  const { id } = useParams<{ id: string }>();
  const { fetchTask, cancelTask } = useResearch();
  const { currentTask, currentReport } = useResearchStore();
  const [polling, setPolling] = useState(true);

  useWebSocket(id, () => setPolling(false));

  useEffect(() => {
    if (!id || !polling) return;
    const interval = setInterval(async () => {
      const data = await fetchTask(id);
      if (["completed", "failed", "cancelled"].includes(data.task.status)) {
        setPolling(false);
        clearInterval(interval);
      }
    }, 3000);
    fetchTask(id);
    return () => clearInterval(interval);
  }, [id, polling]);

  const isRunning = currentTask?.status === "running" || currentTask?.status === "pending";

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-8">
      {currentTask && (
        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-gray-800">{currentTask.query}</h2>
            <span
              className={`text-xs px-2 py-1 rounded-full font-medium ${
                currentTask.status === "completed"
                  ? "bg-green-100 text-green-700"
                  : currentTask.status === "failed"
                  ? "bg-red-100 text-red-700"
                  : "bg-yellow-100 text-yellow-700"
              }`}
            >
              {currentTask.status}
            </span>
          </div>
          {currentTask.model_used && (
            <p className="text-xs text-gray-400">Model: {currentTask.model_used}</p>
          )}
          {isRunning && (
            <button
              onClick={() => cancelTask(id)}
              className="text-xs text-red-500 hover:underline"
            >
              Cancel
            </button>
          )}
        </div>
      )}

      {isRunning && (
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <span className="animate-spin">⟳</span> Research in progress...
        </div>
      )}

      {currentTask && <ProgressStream status={currentTask.status} />}
      <AgentTimeline />

      {currentReport && <ReportViewer report={currentReport} />}
    </div>
  );
}
