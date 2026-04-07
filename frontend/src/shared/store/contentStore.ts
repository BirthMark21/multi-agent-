import { create } from "zustand";
import type { ContentPiece, ContentTemplate, BrandVoice, CalendarItem, AnalyticsOverview } from "@/types/api";

interface ContentStore {
  // Content
  contentList: ContentPiece[];
  currentContent: ContentPiece | null;
  generating: boolean;

  // Templates
  templates: ContentTemplate[];

  // Calendar
  calendarItems: CalendarItem[];

  // Analytics
  analyticsOverview: AnalyticsOverview | null;

  // Brand Voice
  brandVoices: BrandVoice[];
  activeBrandVoice: BrandVoice | null;

  // Actions
  setContentList: (items: ContentPiece[]) => void;
  setCurrentContent: (item: ContentPiece | null) => void;
  setGenerating: (v: boolean) => void;
  upsertContent: (item: ContentPiece) => void;
  removeContent: (id: string) => void;

  setTemplates: (templates: ContentTemplate[]) => void;
  setCalendarItems: (items: CalendarItem[]) => void;
  setAnalyticsOverview: (data: AnalyticsOverview) => void;

  setBrandVoices: (voices: BrandVoice[]) => void;
  setActiveBrandVoice: (voice: BrandVoice | null) => void;
}

export const useContentStore = create<ContentStore>((set) => ({
  contentList: [],
  currentContent: null,
  generating: false,
  templates: [],
  calendarItems: [],
  analyticsOverview: null,
  brandVoices: [],
  activeBrandVoice: null,

  setContentList: (items) => set({ contentList: items }),
  setCurrentContent: (item) => set({ currentContent: item }),
  setGenerating: (v) => set({ generating: v }),

  upsertContent: (item) =>
    set((state) => {
      const exists = state.contentList.find((c) => c.id === item.id);
      return {
        contentList: exists
          ? state.contentList.map((c) => (c.id === item.id ? item : c))
          : [item, ...state.contentList],
      };
    }),

  removeContent: (id) =>
    set((state) => ({ contentList: state.contentList.filter((c) => c.id !== id) })),

  setTemplates: (templates) => set({ templates }),
  setCalendarItems: (items) => set({ calendarItems: items }),
  setAnalyticsOverview: (data) => set({ analyticsOverview: data }),

  setBrandVoices: (voices) => set({
    brandVoices: voices,
    activeBrandVoice: voices.find((v) => v.active) ?? null,
  }),
  setActiveBrandVoice: (voice) => set({ activeBrandVoice: voice }),
}));
