"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ResearchTask {
  id: string;
  query: string;
  status: string;
}

export default function NewContentPage() {
  const router = useRouter();
  const [tasks, setTasks] = useState<ResearchTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    research_task_id: "",
    format: "blog",
    tone: "professional",
    target_length: 2000,
    keywords: "",
  });

  useEffect(() => {
    fetchResearchTasks();
  }, []);

  const fetchResearchTasks = async () => {
    try {
      const token = localStorage.getItem("access_token");
      const response = await axios.get(`${API_URL}/api/v1/research`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      // Filter completed tasks
      const completed = response.data.tasks?.filter(
        (t: ResearchTask) => t.status === "completed"
      );
      setTasks(completed || []);
    } catch (error) {
      console.error("Failed to fetch research tasks:", error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const token = localStorage.getItem("access_token");
      const payload = {
        ...formData,
        keywords: formData.keywords
          ? formData.keywords.split(",").map((k) => k.trim())
          : [],
      };

      const response = await axios.post(
        `${API_URL}/api/v1/content`,
        payload,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      router.push(`/content/${response.data.id}`);
    } catch (error) {
      console.error("Failed to generate content:", error);
      alert("Failed to generate content. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container mx-auto px-6 py-8 max-w-2xl">
      <h1 className="text-3xl font-bold mb-6">Generate Content</h1>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Research Task Selection */}
        <div>
          <label className="block text-sm font-medium mb-2">
            Select Research Report
          </label>
          <select
            value={formData.research_task_id}
            onChange={(e) =>
              setFormData({ ...formData, research_task_id: e.target.value })
            }
            className="w-full border rounded px-3 py-2"
            required
          >
            <option value="">Choose a research report...</option>
            {tasks.map((task) => (
              <option key={task.id} value={task.id}>
                {task.query}
              </option>
            ))}
          </select>
        </div>

        {/* Format Selection */}
        <div>
          <label className="block text-sm font-medium mb-2">
            Content Format
          </label>
          <select
            value={formData.format}
            onChange={(e) =>
              setFormData({ ...formData, format: e.target.value })
            }
            className="w-full border rounded px-3 py-2"
          >
            <option value="blog">Blog Post</option>
            <option value="social_twitter">Twitter Thread</option>
            <option value="social_linkedin">LinkedIn Post</option>
            <option value="social_instagram">Instagram Caption</option>
            <option value="video_script">Video Script</option>
          </select>
        </div>

        {/* Tone Selection */}
        <div>
          <label className="block text-sm font-medium mb-2">Tone</label>
          <select
            value={formData.tone}
            onChange={(e) =>
              setFormData({ ...formData, tone: e.target.value })
            }
            className="w-full border rounded px-3 py-2"
          >
            <option value="professional">Professional</option>
            <option value="casual">Casual</option>
            <option value="technical">Technical</option>
            <option value="friendly">Friendly</option>
            <option value="humorous">Humorous</option>
          </select>
        </div>

        {/* Target Length (for blog/video) */}
        {(formData.format === "blog" || formData.format === "video_script") && (
          <div>
            <label className="block text-sm font-medium mb-2">
              {formData.format === "blog"
                ? "Target Word Count"
                : "Video Length (minutes)"}
            </label>
            <input
              type="number"
              value={formData.target_length}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  target_length: parseInt(e.target.value),
                })
              }
              className="w-full border rounded px-3 py-2"
              min="500"
              max="5000"
            />
          </div>
        )}

        {/* Keywords (for blog) */}
        {formData.format === "blog" && (
          <div>
            <label className="block text-sm font-medium mb-2">
              Target Keywords (comma-separated)
            </label>
            <input
              type="text"
              value={formData.keywords}
              onChange={(e) =>
                setFormData({ ...formData, keywords: e.target.value })
              }
              className="w-full border rounded px-3 py-2"
              placeholder="AI, machine learning, automation"
            />
          </div>
        )}

        {/* Submit Button */}
        <div className="flex gap-4">
          <button
            type="submit"
            disabled={loading}
            className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 disabled:bg-gray-400"
          >
            {loading ? "Generating..." : "Generate Content"}
          </button>
          <button
            type="button"
            onClick={() => router.back()}
            className="border px-6 py-2 rounded hover:bg-gray-50"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
