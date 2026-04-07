"use client";
import { useResearchStore } from "@/shared/store/researchStore";
import { TaskStatus } from "@/types/api";

const STATUS_COLOR: Record<TaskStatus, string> = {
  pending: "bg-yellow-400",
  running: "bg-blue-400 animate-pulse",
  completed: "bg-green-400",
  failed: "bg-red-400",
  cancelled: "bg-gray-400",
};

interface Props {
  status: TaskStatus;
}

export default function ProgressStream({ status }: Props) {
  const { progressLogs } = useResearchStore();

  return (
    <div className="w-full space-y-3">
      {/* Status bar */}
      <div className="flex items-center gap-2">
        <span className={`w-2.5 h-2.5 rounded-full ${STATUS_COLOR[status]}`} />
        <span className="text-sm font-medium text-gray-600 capitalize">{status}</span>
      </div>

      {/* Progress steps */}
      {progressLogs.length > 0 && (
        <div className="border border-gray-100 rounded-xl bg-gray-50 p-4 space-y-1.5 max-h-56 overflow-y-auto">
          {progressLogs.map((log, i) => (
            <div key={i} className="flex items-start gap-2 text-xs text-gray-600">
              <span className="font-semibold capitalize shrink-0 w-16">{log.agent}</span>
              <span>{log.message}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
