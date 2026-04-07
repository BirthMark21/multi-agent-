"use client";
import { useResearchStore } from "@/shared/store/researchStore";

const AGENT_ICONS: Record<string, string> = {
  planner: "🗺️",
  search: "🔍",
  scraper: "📄",
  analyst: "🧠",
  critic: "⚖️",
  writer: "✍️",
};

export default function AgentTimeline() {
  const { progressLogs } = useResearchStore();

  if (progressLogs.length === 0) return null;

  return (
    <div className="w-full max-w-2xl space-y-2">
      <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
        Agent Progress
      </h3>
      <div className="space-y-1 max-h-64 overflow-y-auto">
        {progressLogs.map((log, i) => (
          <div key={i} className="flex items-start gap-2 text-sm">
            <span className="text-base">{AGENT_ICONS[log.agent] || "🤖"}</span>
            <span className="text-gray-500 font-medium capitalize">{log.agent}:</span>
            <span className="text-gray-700">{log.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
