"use client";
import { useEffect, useRef } from "react";
import { createResearchSocket } from "@/shared/lib/websocket";
import { useResearchStore } from "@/shared/store/researchStore";
import { AgentProgress } from "@/types/api";

export function useWebSocket(taskId: string | null, onDone?: () => void) {
  const wsRef = useRef<WebSocket | null>(null);
  const { addProgressLog, clearProgress } = useResearchStore();

  useEffect(() => {
    if (!taskId) return;
    clearProgress();

    wsRef.current = createResearchSocket(
      taskId,
      (progress: AgentProgress) => {
        addProgressLog(progress);
      },
      () => onDone?.()
    );

    return () => {
      wsRef.current?.close();
    };
  }, [taskId]);
}
