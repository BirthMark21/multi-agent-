"use client";

import { useState, useRef, useCallback } from "react";
import apiClient from "@/shared/lib/api-client";
import type { ContentTone } from "@/types/api";

interface Props {
  contentId: string;
  initialTitle: string;
  initialContent: string;
  initialTone: ContentTone;
  onSave: (title: string, content: string, tone: ContentTone) => Promise<void>;
}

type AIAction =
  | "improve"
  | "shorten"
  | "expand"
  | "fix_grammar"
  | "change_tone"
  | "add_examples"
  | "add_cta";

const AI_ACTIONS: { id: AIAction; label: string; icon: string }[] = [
  { id: "improve",     label: "Improve",      icon: "✨" },
  { id: "shorten",     label: "Shorten",      icon: "✂️" },
  { id: "expand",      label: "Expand",       icon: "📝" },
  { id: "fix_grammar", label: "Fix Grammar",  icon: "🔤" },
  { id: "add_examples",label: "Add Examples", icon: "💡" },
  { id: "add_cta",     label: "Add CTA",      icon: "🎯" },
  { id: "change_tone", label: "Change Tone",  icon: "🎭" },
];

export default function ContentEditor({
  contentId,
  initialTitle,
  initialContent,
  initialTone,
  onSave,
}: Props) {
  const [title, setTitle]     = useState(initialTitle);
  const [content, setContent] = useState(initialContent);
  const [tone, setTone]       = useState<ContentTone>(initialTone);
  const [saving, setSaving]   = useState(false);
  const [aiLoading, setAiLoading] = useState<AIAction | null>(null);
  const [history, setHistory] = useState<string[]>([initialContent]);
  const [historyIdx, setHistoryIdx] = useState(0);
  const [selectedText, setSelectedText] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const wordCount = content.split(/\s+/).filter(Boolean).length;
  const charCount = content.length;

  // Track selection for targeted AI edits
  const handleSelect = () => {
    const sel = window.getSelection()?.toString() || "";
    if (sel.length > 10) setSelectedText(sel);
  };

  const pushHistory = useCallback((newContent: string) => {
    setHistory((h) => [...h.slice(0, historyIdx + 1), newContent]);
    setHistoryIdx((i) => i + 1);
    setContent(newContent);
  }, [historyIdx]);

  const undo = () => {
    if (historyIdx > 0) {
      setHistoryIdx((i) => i - 1);
      setContent(history[historyIdx - 1]);
    }
  };

  const redo = () => {
    if (historyIdx < history.length - 1) {
      setHistoryIdx((i) => i + 1);
      setContent(history[historyIdx + 1]);
    }
  };

  const applyAI = async (action: AIAction) => {
    setAiLoading(action);
    const target = selectedText || content;
    const isPartial = !!selectedText;

    const prompts: Record<AIAction, string> = {
      improve:      `Improve the quality, clarity and flow of this content. Keep the same length and structure:\n\n${target}`,
      shorten:      `Shorten this content by 30% while keeping all key information:\n\n${target}`,
      expand:       `Expand this content with more detail, examples and depth (add ~30%):\n\n${target}`,
      fix_grammar:  `Fix all grammar, spelling and punctuation errors. Return only the corrected text:\n\n${target}`,
      add_examples: `Add 2-3 concrete, real-world examples to illustrate the key points:\n\n${target}`,
      add_cta:      `Add a compelling call-to-action at the end of this content:\n\n${target}`,
      change_tone:  `Rewrite this content in a ${tone} tone while preserving all information:\n\n${target}`,
    };

    try {
      // Use the repurpose endpoint with a custom instruction via the LLM
      const res = await apiClient.post<{ content: string }>(`/content/${contentId}/repurpose`, null, {
        params: { target_format: "improved", instruction: prompts[action] },
      });

      const improved = res.data?.content || target;

      if (isPartial && selectedText) {
        pushHistory(content.replace(selectedText, improved));
      } else {
        pushHistory(improved);
      }
      setSelectedText("");
    } catch {
      // Fallback: just show a toast-style message
      console.error("AI action failed");
    } finally {
      setAiLoading(null);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave(title, content, tone);
    } finally {
      setSaving(false);
    }
  };

  // Insert markdown formatting at cursor
  const insertFormat = (before: string, after = "") => {
    const ta = textareaRef.current;
    if (!ta) return;
    const start = ta.selectionStart;
    const end   = ta.selectionEnd;
    const sel   = content.slice(start, end);
    const newContent =
      content.slice(0, start) + before + sel + after + content.slice(end);
    pushHistory(newContent);
    setTimeout(() => {
      ta.selectionStart = start + before.length;
      ta.selectionEnd   = start + before.length + sel.length;
      ta.focus();
    }, 0);
  };

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-1 px-4 py-2 border-b bg-gray-50 flex-wrap">
        {/* Undo/Redo */}
        <button onClick={undo} disabled={historyIdx === 0}
          className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-30 text-sm" title="Undo">↩</button>
        <button onClick={redo} disabled={historyIdx >= history.length - 1}
          className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-30 text-sm" title="Redo">↪</button>

        <div className="w-px h-5 bg-gray-300 mx-1" />

        {/* Markdown formatting */}
        <button onClick={() => insertFormat("**", "**")} className="p-1.5 rounded hover:bg-gray-200 font-bold text-sm">B</button>
        <button onClick={() => insertFormat("*", "*")}   className="p-1.5 rounded hover:bg-gray-200 italic text-sm">I</button>
        <button onClick={() => insertFormat("## ")}      className="p-1.5 rounded hover:bg-gray-200 text-sm">H2</button>
        <button onClick={() => insertFormat("### ")}     className="p-1.5 rounded hover:bg-gray-200 text-sm">H3</button>
        <button onClick={() => insertFormat("- ")}       className="p-1.5 rounded hover:bg-gray-200 text-sm">• List</button>
        <button onClick={() => insertFormat("> ")}       className="p-1.5 rounded hover:bg-gray-200 text-sm">❝</button>
        <button onClick={() => insertFormat("[", "](url)")} className="p-1.5 rounded hover:bg-gray-200 text-sm">🔗</button>

        <div className="w-px h-5 bg-gray-300 mx-1" />

        {/* Tone selector */}
        <select value={tone} onChange={(e) => setTone(e.target.value as ContentTone)}
          className="text-xs border rounded px-2 py-1 bg-white">
          {(["professional","casual","technical","friendly","humorous"] as ContentTone[]).map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>

        <div className="flex-1" />

        {/* Stats */}
        <span className="text-xs text-gray-400">{wordCount} words · {charCount} chars</span>

        {/* Save */}
        <button onClick={handleSave} disabled={saving}
          className="ml-2 bg-blue-600 text-white px-3 py-1.5 rounded text-sm hover:bg-blue-700 disabled:bg-gray-400">
          {saving ? "Saving…" : "Save"}
        </button>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Editor */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="px-6 py-4 text-2xl font-bold border-b outline-none placeholder-gray-300"
            placeholder="Title…"
          />
          <textarea
            ref={textareaRef}
            value={content}
            onChange={(e) => { setContent(e.target.value); }}
            onMouseUp={handleSelect}
            onKeyUp={handleSelect}
            className="flex-1 px-6 py-4 font-mono text-sm leading-relaxed resize-none outline-none"
            placeholder="Start writing… (Markdown supported)"
          />
        </div>

        {/* AI Sidebar */}
        <div className="w-52 border-l bg-gray-50 p-3 flex flex-col gap-2 overflow-y-auto">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">AI Actions</p>
          {selectedText && (
            <div className="text-xs bg-blue-50 border border-blue-200 rounded p-2 text-blue-700 mb-1">
              Selection: "{selectedText.slice(0, 40)}…"
            </div>
          )}
          {AI_ACTIONS.map((a) => (
            <button
              key={a.id}
              onClick={() => applyAI(a.id)}
              disabled={!!aiLoading}
              className="flex items-center gap-2 text-sm border rounded px-3 py-2 bg-white hover:bg-blue-50 hover:border-blue-300 disabled:opacity-50 transition text-left"
            >
              <span>{a.icon}</span>
              <span>{aiLoading === a.id ? "Working…" : a.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
