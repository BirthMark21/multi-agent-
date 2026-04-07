"use client";

import { useState, useEffect } from "react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ContentPiece {
  id: string;
  title: string;
  format: string;
  status: string;
  created_at: string;
  scheduled_at?: string;
}

export default function ContentPage() {
  const [content, setContent] = useState<ContentPiece[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ format: "", status: "" });

  useEffect(() => {
    fetchContent();
  }, [filter]);

  const fetchContent = async () => {
    try {
      const token = localStorage.getItem("token");
      const params = new URLSearchParams();
      if (filter.format) params.append("format", filter.format);
      if (filter.status) params.append("status", filter.status);

      const response = await axios.get(`${API_URL}/api/v1/content?${params}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setContent(response.data.content);
    } catch (error) {
      console.error("Failed to fetch content:", error);
    } finally {
      setLoading(false);
    }
  };

  const formatOptions = [
    { value: "", label: "All Formats" },
    { value: "blog", label: "Blog Post" },
    { value: "social_twitter", label: "Twitter" },
    { value: "social_linkedin", label: "LinkedIn" },
    { value: "social_instagram", label: "Instagram" },
    { value: "video_script", label: "Video Script" },
  ];

  const statusOptions = [
    { value: "", label: "All Status" },
    { value: "draft", label: "Draft" },
    { value: "review", label: "Review" },
    { value: "scheduled", label: "Scheduled" },
    { value: "published", label: "Published" },
  ];

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-white">Content Library</h1>
        <a
          href="/content/new"
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
        >
          Create Content
        </a>
      </div>

      {/* Filters */}
      <div className="flex gap-4 mb-6">
        <select
          value={filter.format}
          onChange={(e) => setFilter({ ...filter, format: e.target.value })}
          className="border border-gray-600 bg-gray-800 text-white rounded px-3 py-2"
        >
          {formatOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>

        <select
          value={filter.status}
          onChange={(e) => setFilter({ ...filter, status: e.target.value })}
          className="border border-gray-600 bg-gray-800 text-white rounded px-3 py-2"
        >
          {statusOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Content Grid */}
      {loading ? (
        <div className="text-center py-12 text-gray-300">Loading...</div>
      ) : content.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          No content found. Create your first piece!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {content.map((item) => (
            <div
              key={item.id}
              className="border border-gray-700 bg-gray-800 rounded-lg p-6 hover:shadow-lg hover:border-gray-600 transition"
            >
              <div className="flex justify-between items-start mb-3">
                <span className="text-xs bg-blue-600 text-white px-2 py-1 rounded">
                  {item.format}
                </span>
                <span
                  className={`text-xs px-2 py-1 rounded ${
                    item.status === "published"
                      ? "bg-green-600 text-white"
                      : item.status === "scheduled"
                      ? "bg-yellow-600 text-white"
                      : "bg-gray-600 text-white"
                  }`}
                >
                  {item.status}
                </span>
              </div>

              <h3 className="font-semibold text-lg mb-2 line-clamp-2 text-white">
                {item.title}
              </h3>

              <p className="text-sm text-gray-400 mb-4">
                Created: {new Date(item.created_at).toLocaleDateString()}
              </p>

              <div className="flex gap-2">
                <a
                  href={`/content/${item.id}`}
                  className="text-sm text-blue-400 hover:text-blue-300 hover:underline"
                >
                  View
                </a>
                <a
                  href={`/content/${item.id}/edit`}
                  className="text-sm text-blue-400 hover:text-blue-300 hover:underline"
                >
                  Edit
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
