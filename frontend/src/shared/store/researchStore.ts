import { create } from "zustand";
import { ResearchTask, Report, AgentProgress } from "@/types/api";

interface ResearchStore {
  tasks: ResearchTask[];
  currentTask: ResearchTask | null;
  currentReport: Report | null;
  progressLogs: AgentProgress[];

  setTasks: (tasks: ResearchTask[]) => void;
  setCurrentTask: (task: ResearchTask | null) => void;
  setCurrentReport: (report: Report | null) => void;
  addProgressLog: (log: AgentProgress) => void;
  clearProgress: () => void;
}

export const useResearchStore = create<ResearchStore>((set) => ({
  tasks: [],
  currentTask: null,
  currentReport: null,
  progressLogs: [],

  setTasks: (tasks) => set({ tasks }),
  setCurrentTask: (task) => set({ currentTask: task }),
  setCurrentReport: (report) => set({ currentReport: report }),
  addProgressLog: (log) =>
    set((state) => ({ progressLogs: [...state.progressLogs, log] })),
  clearProgress: () => set({ progressLogs: [] }),
}));
