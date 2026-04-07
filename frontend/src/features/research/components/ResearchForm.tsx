"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useResearch } from "../hooks/useResearch";
import { ResearchDepth } from "@/types/api";

export default function ResearchForm() {
  const [query, setQuery] = useState("");
  const [depth, setDepth] = useState<ResearchDepth>("quick");
  const { startResearch, loading, error } = useResearch();
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    const task = await startResearch(query.trim(), depth);
    if (task) router.push(`/research/${task.id}`);
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-2xl space-y-4">
      <div>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="What do you want to research?"
          rows={3}
          className="w-full rounded-xl border border-gray-200 p-4 text-sm focus:outline-none focus:ring-2 focus:ring-brand resize-none"
          disabled={loading}
        />
      </div>

      <div className="flex items-center gap-4">
        <label className="text-sm font-medium text-gray-600">Depth:</label>
        {(["quick", "deep"] as ResearchDepth[]).map((d) => (
          <button
            key={d}
            type="button"
            onClick={() => setDepth(d)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
              depth === d
                ? "bg-brand text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {d.charAt(0).toUpperCase() + d.slice(1)}
          </button>
        ))}

        <button
          type="submit"
          disabled={loading || !query.trim()}
          className="ml-auto px-6 py-2 bg-brand text-white rounded-xl text-sm font-medium hover:bg-brand-dark disabled:opacity-50 transition-colors"
        >
          {loading ? "Starting..." : "Research"}
        </button>
      </div>

      {error && <p className="text-red-500 text-sm">{error}</p>}
    </form>
  );
}
