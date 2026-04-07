"use client";

import { useState } from "react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Props {
  contentId: string;
  onClose: () => void;
  onPublished: () => void;
}

const PLATFORMS = [
  { id: "wordpress", label: "WordPress", icon: "🌐" },
  { id: "medium", label: "Medium", icon: "Ⓜ" },
  { id: "ghost", label: "Ghost", icon: "👻" },
  { id: "devto", label: "Dev.to", icon: "💻" },
];

export default function PublishModal({ contentId, onClose, onPublished }: Props) {
  const [platform, setPlatform] = useState("wordpress");
  const [status, setStatus] = useState("draft");
  const [tags, setTags] = useState("");
  const [publishing, setPublishing] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [scheduleMode, setScheduleMode] = useState(false);
  const [scheduledAt, setScheduledAt] = useState("");

  const handlePublish = async () => {
    setPublishing(true);
    try {
      const token = localStorage.getItem("access_token");
      const tagList = tags ? tags.split(",").map((t) => t.trim()) : [];

      let res;
      if (scheduleMode && scheduledAt) {
        res = await axios.post(`${API_URL}/api/v1/content/${contentId}/schedule`, {
          scheduled_at: scheduledAt,
          platform,
        }, { headers: { Authorization: `Bearer ${token}` } });
        setResult({ success: true, message: `Scheduled for ${new Date(scheduledAt).toLocaleString()}` });
      } else {
        res = await axios.post(`${API_URL}/api/v1/publish/${contentId}/${platform}`, {
          platform,
          status,
          tags: tagList,
        }, { headers: { Authorization: `Bearer ${token}` } });
        setResult(res.data);
      }

      if (res.data?.success || scheduleMode) {
        onPublished();
      }
    } catch (e: any) {
      setResult({ success: false, error: e.response?.data?.detail || "Publishing failed" });
    } finally {
      setPublishing(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg w-full max-w-md">
        <div className="flex justify-between items-center px-6 py-4 border-b">
          <h2 className="text-xl font-bold text-gray-900">Publish Content</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-2xl leading-none">×</button>
        </div>

        <div className="p-6 space-y-4">
          {result ? (
            <div className={`p-4 rounded-lg ${result.success ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
              {result.success ? (
                <div>
                  <div className="font-semibold mb-1">✓ {result.message || "Published successfully!"}</div>
                  {result.url && <a href={result.url} target="_blank" rel="noopener noreferrer" className="text-sm underline">{result.url}</a>}
                </div>
              ) : (
                <div>✗ {result.error}</div>
              )}
            </div>
          ) : (
            <>
              {/* Mode toggle */}
              <div className="flex gap-2">
                <button onClick={() => setScheduleMode(false)}
                  className={`flex-1 py-2 rounded text-sm border ${!scheduleMode ? "bg-blue-600 text-white border-blue-600" : "border-gray-300 text-gray-700 hover:bg-gray-50"}`}>
                  Publish Now
                </button>
                <button onClick={() => setScheduleMode(true)}
                  className={`flex-1 py-2 rounded text-sm border ${scheduleMode ? "bg-blue-600 text-white border-blue-600" : "border-gray-300 text-gray-700 hover:bg-gray-50"}`}>
                  Schedule
                </button>
              </div>

              {/* Platform selection */}
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-900">Platform</label>
                <div className="grid grid-cols-2 gap-2">
                  {PLATFORMS.map((p) => (
                    <button key={p.id} onClick={() => setPlatform(p.id)}
                      className={`flex items-center gap-2 border rounded p-3 text-sm ${platform === p.id ? "border-blue-500 bg-blue-50 text-gray-900" : "border-gray-300 text-gray-700 hover:bg-gray-50"}`}>
                      <span>{p.icon}</span>
                      <span>{p.label}</span>
                    </button>
                  ))}
                </div>
              </div>

              {scheduleMode ? (
                <div>
                  <label className="block text-sm font-medium mb-2 text-gray-900">Schedule Date & Time</label>
                  <input type="datetime-local" value={scheduledAt}
                    onChange={(e) => setScheduledAt(e.target.value)}
                    className="w-full border border-gray-300 rounded px-3 py-2 text-gray-900" />
                </div>
              ) : (
                <div>
                  <label className="block text-sm font-medium mb-2 text-gray-900">Publish Status</label>
                  <select value={status} onChange={(e) => setStatus(e.target.value)}
                    className="w-full border border-gray-300 rounded px-3 py-2 text-gray-900">
                    <option value="draft">Save as Draft</option>
                    <option value="published">Publish Immediately</option>
                  </select>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium mb-2 text-gray-900">Tags (comma-separated)</label>
                <input type="text" value={tags} onChange={(e) => setTags(e.target.value)}
                  className="w-full border border-gray-300 rounded px-3 py-2 text-gray-900" placeholder="ai, research, technology" />
              </div>
            </>
          )}
        </div>

        <div className="px-6 py-4 border-t flex gap-2">
          {!result ? (
            <>
              <button onClick={handlePublish} disabled={publishing}
                className="flex-1 bg-blue-600 text-white py-2 rounded hover:bg-blue-700 disabled:bg-gray-400">
                {publishing ? "Publishing..." : scheduleMode ? "Schedule" : "Publish"}
              </button>
              <button onClick={onClose} className="flex-1 border border-gray-300 text-gray-700 py-2 rounded hover:bg-gray-50">
                Cancel
              </button>
            </>
          ) : (
            <button onClick={onClose} className="flex-1 border border-gray-300 text-gray-700 py-2 rounded hover:bg-gray-50">
              Close
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
