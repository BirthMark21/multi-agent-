"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import axios from "axios";
import SEOPanel from "@/components/SEOPanel";
import PublishModal from "@/components/PublishModal";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ContentPiece {
  id: string;
  title: string;
  content: string;
  format: string;
  status: string;
  tone: string;
  seo_score: number;
  readability_score: number;
  created_at: string;
  updated_at: string;
}

export default function ContentDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const [content, setContent] = useState<ContentPiece | null>(null);
  const [loading, setLoading] = useState(true);
  const [showPublish, setShowPublish] = useState(false);
  const [showSEO, setShowSEO] = useState(false);
  const [seoData, setSeoData] = useState<any>(null);

  useEffect(() => {
    fetchContent();
  }, [id]);

  const fetchContent = async () => {
    try {
      const token = localStorage.getItem("access_token");
      const res = await axios.get(`${API_URL}/api/v1/content/${id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setContent(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const runSEOAnalysis = async () => {
    try {
      const token = localStorage.getItem("access_token");
      const res = await axios.post(`${API_URL}/api/v1/seo/analyze/${id}`, {}, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setSeoData(res.data);
      setShowSEO(true);
    } catch (e) {
      console.error(e);
    }
  };

  const handleExport = async (format: string) => {
    const token = localStorage.getItem("access_token");
    const res = await axios.get(`${API_URL}/api/v1/content/${id}/export?format=${format}`, {
      headers: { Authorization: `Bearer ${token}` },
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `content.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  if (loading) return <div className="p-8 text-center text-gray-300">Loading...</div>;
  if (!content) return <div className="p-8 text-center text-gray-300">Content not found</div>;

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-start mb-6">
        <div>
          <div className="flex gap-2 mb-2">
            <span className="text-xs bg-blue-600 text-white px-2 py-1 rounded">{content.format}</span>
            <span className={`text-xs px-2 py-1 rounded ${content.status === "published" ? "bg-green-600 text-white" : "bg-gray-600 text-white"}`}>
              {content.status}
            </span>
          </div>
          <h1 className="text-3xl font-bold text-white">{content.title}</h1>
        </div>
        <div className="flex gap-2 flex-wrap justify-end">
          <button onClick={runSEOAnalysis} className="border border-gray-600 bg-gray-800 text-white px-3 py-2 rounded text-sm hover:bg-gray-700">
            SEO Analysis
          </button>
          <div className="relative group">
            <button className="border border-gray-600 bg-gray-800 text-white px-3 py-2 rounded text-sm hover:bg-gray-700">Export ▾</button>
            <div className="absolute right-0 mt-1 bg-gray-800 border border-gray-600 rounded shadow-lg hidden group-hover:block z-10 w-36">
              {["markdown", "docx", "html", "json"].map((fmt) => (
                <button key={fmt} onClick={() => handleExport(fmt)}
                  className="block w-full text-left px-4 py-2 text-sm text-white hover:bg-gray-700 capitalize">
                  {fmt.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          <button onClick={() => router.push(`/content/${id}/edit`)}
            className="border border-gray-600 bg-gray-800 text-white px-3 py-2 rounded text-sm hover:bg-gray-700">
            Edit
          </button>
          <button onClick={() => setShowPublish(true)}
            className="bg-blue-600 text-white px-3 py-2 rounded text-sm hover:bg-blue-700">
            Publish
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Content */}
        <div className="lg:col-span-2">
          <div className="bg-white border border-gray-700 rounded-lg p-6">
            <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-gray-900">{content.content}</pre>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
            <h3 className="font-semibold mb-3 text-white">Details</h3>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-gray-400">Tone</dt>
                <dd className="capitalize text-white">{content.tone || "—"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-400">SEO Score</dt>
                <dd className="text-white">{content.seo_score ? `${content.seo_score.toFixed(0)}/100` : "—"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-400">Readability</dt>
                <dd className="text-white">{content.readability_score ? `Grade ${content.readability_score.toFixed(1)}` : "—"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-400">Created</dt>
                <dd className="text-white">{new Date(content.created_at).toLocaleDateString()}</dd>
              </div>
            </dl>
          </div>

          <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
            <h3 className="font-semibold mb-3 text-white">Repurpose</h3>
            <div className="space-y-2">
              {["twitter_thread", "linkedin_carousel", "summary", "tldr"].map((fmt) => (
                <button key={fmt} onClick={async () => {
                  const token = localStorage.getItem("access_token");
                  const res = await axios.post(`${API_URL}/api/v1/content/${id}/repurpose?target_format=${fmt}`, {}, {
                    headers: { Authorization: `Bearer ${token}` },
                  });
                  router.push(`/content/${res.data.id}`);
                }} className="w-full text-left text-sm border border-gray-600 bg-gray-700 text-white rounded px-3 py-2 hover:bg-gray-600">
                  → {fmt.replace(/_/g, " ")}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {showSEO && seoData && (
        <SEOPanel data={seoData} onClose={() => setShowSEO(false)} />
      )}

      {showPublish && (
        <PublishModal contentId={content.id} onClose={() => setShowPublish(false)} onPublished={fetchContent} />
      )}
    </div>
  );
}
