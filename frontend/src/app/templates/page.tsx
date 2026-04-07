"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Template {
  id: string;
  name: string;
  format: string;
  structure: Record<string, any>;
  example: string;
}

const FORMAT_LABELS: Record<string, string> = {
  blog: "Blog",
  social_twitter: "Twitter",
  social_linkedin: "LinkedIn",
  social_instagram: "Instagram",
  newsletter: "Email",
  landing_page: "Landing Page",
  video_script: "Video Script",
};

export default function TemplatesPage() {
  const router = useRouter();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newTemplate, setNewTemplate] = useState({ name: "", format: "blog", example: "" });

  useEffect(() => {
    fetchTemplates();
  }, [filter]);

  const fetchTemplates = async () => {
    try {
      const token = localStorage.getItem("token");
      const res = await axios.get(`${API_URL}/api/v1/templates`, {
        headers: { Authorization: `Bearer ${token}` },
        params: filter ? { format: filter } : {},
      });
      setTemplates(res.data.templates || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const grouped = templates.reduce((acc, t) => {
    const key = FORMAT_LABELS[t.format] || t.format;
    if (!acc[key]) acc[key] = [];
    acc[key].push(t);
    return acc;
  }, {} as Record<string, Template[]>);

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Content Templates</h1>
        <button onClick={() => setShowCreate(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          + Custom Template
        </button>
      </div>

      {/* Format filter */}
      <div className="flex gap-2 mb-6 flex-wrap">
        <button onClick={() => setFilter("")}
          className={`px-3 py-1 rounded text-sm border ${!filter ? "bg-blue-600 text-white border-blue-600" : "hover:bg-gray-50"}`}>
          All
        </button>
        {Object.entries(FORMAT_LABELS).map(([val, label]) => (
          <button key={val} onClick={() => setFilter(val)}
            className={`px-3 py-1 rounded text-sm border ${filter === val ? "bg-blue-600 text-white border-blue-600" : "hover:bg-gray-50"}`}>
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-center py-12">Loading templates...</div>
      ) : (
        <div className="space-y-8">
          {Object.entries(grouped).map(([group, items]) => (
            <div key={group}>
              <h2 className="text-lg font-semibold mb-3 text-gray-700">{group}</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {items.map((t) => (
                  <div key={t.id} className="border rounded-lg p-4 hover:shadow-md transition cursor-pointer"
                    onClick={() => router.push(`/content/new?template=${t.id}`)}>
                    <div className="flex justify-between items-start mb-2">
                      <h3 className="font-semibold">{t.name}</h3>
                      <span className="text-xs bg-gray-100 px-2 py-0.5 rounded">{FORMAT_LABELS[t.format] || t.format}</span>
                    </div>
                    {t.example && (
                      <p className="text-sm text-gray-500 italic mb-3">"{t.example}"</p>
                    )}
                    <div className="text-xs text-gray-400">
                      Sections: {Object.values(t.structure)[0]?.length || 0}
                    </div>
                    <button className="mt-3 w-full text-sm text-blue-600 border border-blue-200 rounded py-1 hover:bg-blue-50">
                      Use Template
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Template Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Create Custom Template</h2>
            <div className="space-y-3">
              <input type="text" placeholder="Template name" value={newTemplate.name}
                onChange={(e) => setNewTemplate({ ...newTemplate, name: e.target.value })}
                className="w-full border rounded px-3 py-2" />
              <select value={newTemplate.format}
                onChange={(e) => setNewTemplate({ ...newTemplate, format: e.target.value })}
                className="w-full border rounded px-3 py-2">
                {Object.entries(FORMAT_LABELS).map(([val, label]) => (
                  <option key={val} value={val}>{label}</option>
                ))}
              </select>
              <input type="text" placeholder="Example title (optional)" value={newTemplate.example}
                onChange={(e) => setNewTemplate({ ...newTemplate, example: e.target.value })}
                className="w-full border rounded px-3 py-2" />
            </div>
            <div className="flex gap-2 mt-4">
              <button onClick={async () => {
                const token = localStorage.getItem("token");
                await axios.post(`${API_URL}/api/v1/templates`, {
                  name: newTemplate.name,
                  format: newTemplate.format,
                  structure: { sections: ["Introduction", "Main Content", "Conclusion"] },
                  example: newTemplate.example,
                }, { headers: { Authorization: `Bearer ${token}` } });
                setShowCreate(false);
                fetchTemplates();
              }} className="flex-1 bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
                Create
              </button>
              <button onClick={() => setShowCreate(false)} className="flex-1 border py-2 rounded hover:bg-gray-50">
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
