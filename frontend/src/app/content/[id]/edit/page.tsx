"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import ContentEditor from "@/components/ContentEditor";
import { contentApi } from "@/shared/lib/content-api";
import type { ContentPiece, ContentTone } from "@/types/api";

export default function EditContentPage() {
  const { id } = useParams<{ id: string }>();
  const router  = useRouter();
  const [content, setContent] = useState<ContentPiece | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    contentApi.get(id).then((r) => {
      setContent(r.data);
      setLoading(false);
    });
  }, [id]);

  const handleSave = async (title: string, body: string, tone: ContentTone) => {
    await contentApi.update(id, { title, content: body, tone });
    router.push(`/content/${id}`);
  };

  if (loading) return <div className="p-8 text-center text-gray-400">Loading…</div>;
  if (!content) return <div className="p-8 text-center text-gray-400">Not found</div>;

  return (
    <div className="h-[calc(100vh-57px)] flex flex-col">
      <div className="flex items-center gap-3 px-6 py-3 border-b bg-white">
        <button onClick={() => router.back()} className="text-sm text-gray-500 hover:text-gray-800">
          ← Back
        </button>
        <span className="text-xs bg-gray-100 px-2 py-0.5 rounded">{content.format}</span>
        <span className="text-xs text-gray-400">Editing draft</span>
      </div>
      <div className="flex-1 overflow-hidden">
        <ContentEditor
          contentId={id}
          initialTitle={content.title}
          initialContent={content.content}
          initialTone={(content.tone as ContentTone) ?? "professional"}
          onSave={handleSave}
        />
      </div>
    </div>
  );
}
