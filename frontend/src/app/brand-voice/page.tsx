"use client";

import { useState, useEffect } from "react";
import axios from "axios";
import BrandVoiceTrainer from "@/components/BrandVoiceTrainer";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface BrandVoice {
  id: string;
  name: string;
  tone: string;
  sample_count: number;
  active: boolean;
  model_path: string | null;
  created_at: string;
}

export default function BrandVoicePage() {
  const [voices, setVoices] = useState<BrandVoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [showTrainer, setShowTrainer] = useState(false);
  const [fineTuneStatus, setFineTuneStatus] = useState<any>(null);

  useEffect(() => {
    fetchVoices();
    fetchStatus();
  }, []);

  const fetchVoices = async () => {
    try {
      const token = localStorage.getItem("access_token");
      const res = await axios.get(`${API_URL}/api/v1/brand`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setVoices(res.data.brand_voices || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const fetchStatus = async () => {
    try {
      const token = localStorage.getItem("access_token");
      const res = await axios.get(`${API_URL}/api/v1/brand/status`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setFineTuneStatus(res.data);
    } catch (e) {}
  };

  const handleActivate = async (id: string) => {
    const token = localStorage.getItem("access_token");
    await axios.post(`${API_URL}/api/v1/brand/${id}/activate`, {}, {
      headers: { Authorization: `Bearer ${token}` },
    });
    fetchVoices();
  };

  const handleFineTune = async (id: string) => {
    const token = localStorage.getItem("access_token");
    try {
      await axios.post(`${API_URL}/api/v1/brand/${id}/fine-tune`, {}, {
        headers: { Authorization: `Bearer ${token}` },
      });
      alert("Fine-tuning job queued! This may take several hours.");
      fetchStatus();
    } catch (e: any) {
      alert(e.response?.data?.detail || "Fine-tuning failed");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this brand voice?")) return;
    const token = localStorage.getItem("access_token");
    await axios.delete(`${API_URL}/api/v1/brand/${id}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    fetchVoices();
  };

  const TONE_COLORS: Record<string, string> = {
    professional: "bg-blue-100 text-blue-700",
    casual: "bg-green-100 text-green-700",
    technical: "bg-purple-100 text-purple-700",
    friendly: "bg-yellow-100 text-yellow-700",
    humorous: "bg-pink-100 text-pink-700",
  };

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-3xl font-bold">Brand Voice</h1>
          <p className="text-gray-500 mt-1">Train AI to write in your unique style</p>
        </div>
        <button onClick={() => setShowTrainer(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          + New Brand Voice
        </button>
      </div>

      {/* Fine-tune status banner */}
      {fineTuneStatus?.active_jobs > 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6 flex items-center gap-3">
          <div className="animate-spin w-4 h-4 border-2 border-yellow-500 border-t-transparent rounded-full" />
          <span className="text-yellow-700">{fineTuneStatus.active_jobs} fine-tuning job(s) running...</span>
        </div>
      )}

      {loading ? (
        <div className="text-center py-12">Loading...</div>
      ) : voices.length === 0 ? (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-4">🎙</div>
          <p className="text-lg mb-2">No brand voices yet</p>
          <p className="text-sm mb-6">Upload sample content to train AI in your writing style</p>
          <button onClick={() => setShowTrainer(true)}
            className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700">
            Create Your First Brand Voice
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {voices.map((voice) => (
            <div key={voice.id} className={`border rounded-lg p-5 ${voice.active ? "border-blue-400 bg-blue-50" : "bg-white"}`}>
              <div className="flex justify-between items-start mb-3">
                <div>
                  <h3 className="font-semibold text-lg">{voice.name}</h3>
                  {voice.active && <span className="text-xs text-blue-600 font-medium">● Active</span>}
                </div>
                <span className={`text-xs px-2 py-1 rounded capitalize ${TONE_COLORS[voice.tone] || "bg-gray-100"}`}>
                  {voice.tone}
                </span>
              </div>

              <div className="text-sm text-gray-500 mb-4 space-y-1">
                <div>{voice.sample_count} sample texts</div>
                <div>{voice.model_path ? "✓ Fine-tuned model" : "RAG-based (ChromaDB)"}</div>
                <div>Created {new Date(voice.created_at).toLocaleDateString()}</div>
              </div>

              <div className="flex gap-2 flex-wrap">
                {!voice.active && (
                  <button onClick={() => handleActivate(voice.id)}
                    className="text-sm border rounded px-3 py-1 hover:bg-gray-50">
                    Activate
                  </button>
                )}
                <button onClick={() => handleFineTune(voice.id)}
                  className="text-sm border rounded px-3 py-1 hover:bg-gray-50">
                  Fine-tune
                </button>
                <button onClick={() => handleDelete(voice.id)}
                  className="text-sm text-red-500 border border-red-200 rounded px-3 py-1 hover:bg-red-50">
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {showTrainer && (
        <BrandVoiceTrainer
          onClose={() => setShowTrainer(false)}
          onCreated={() => { setShowTrainer(false); fetchVoices(); }}
        />
      )}
    </div>
  );
}
