import { AgentProgress } from "@/types/api";

export function createResearchSocket(
  taskId: string,
  onMessage: (progress: AgentProgress) => void,
  onClose?: () => void
): WebSocket {
  const ws = new WebSocket(
    `${process.env.NEXT_PUBLIC_WS_URL}/api/v1/research/${taskId}/stream`
  );

  ws.onmessage = (event) => {
    try {
      const data: AgentProgress = JSON.parse(event.data);
      onMessage(data);
    } catch {
      // ignore malformed messages
    }
  };

  ws.onclose = () => onClose?.();
  return ws;
}
