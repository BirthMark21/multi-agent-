"use client";

import { useState } from "react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Props {
  onClose: () => void;
  onCreated: () => void;
}

const TONE_OPTIONS = [
  { value: "professional", label: "Professional", desc: "Formal, authoritative, data-driven" },
  { value: "casual", label: "Casual", desc: "Conversational, friendly, relatable" },
  { value: "technical", label: "Technical", desc: "Precise, detailed, expert-level" },
  { value: "friendly", label: "Friendly", desc: "Warm, approachable, encouraging" },
  { value: "humorous", label: "Humorous", desc: "Witty, light-hearted, entertaining" },
];

export default function BrandVoiceTrainer({ onClose, onCreated }: Props) {
  const [step, setStep] = useState(1);
  const [name, setName] = useState("");
  const [tone, setTone] = useState("professional");
  const [samples, setSamples] = useState<string[]>(["", "", ""]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const addSample = () => setSamples([...samples, ""]);
  const removeSample = (i: number) => setSamples(samples.filter((_, idx) => idx !== i));
  const updateSample = (i: number, val: string) => {
    const updated = [...samples];
    updated[i] = val;
    setSamples(updated);
  };

  const validSamples = samples.filter((s) => s.trim().length > 50);

  const handleSubmit = async () => {
    if (!name.trim()) { setError("Name is required"); return; }
    if (validSamples.length < 3) { setError("Add at least 3 sample texts (50+ chars each)"); return; }

    setSaving(true);
    setError("");
    try {
      const token = localStorage.getItem("access_token");
      await axios.post(`${API_URL}/api/v1/brand/upload-samples`, {
        name,
        tone,
        sample_texts: validSamples,
      }, { headers: { Authorization: `Bearer ${token}` } });
      onCreated();
    } catch (e: any) {
      setError(e.response?.data?.detail || "Failed to create brand voice");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex justify-between items-center px-6 py-4 border-b sticky top-0 bg-white">
          <div>
            <h2 className="text-xl font-bold">Create Brand Voice</h2>
            <div className="flex gap-1 mt-1">
              {[1, 2, 3].map((s) => (
                <div key={s} className={`h-1 w-12 rounded-full ${step >= s ? "bg-blue-600" : "bg-gray-200"}`} />
              ))}
            </div>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-2xl leading-none">×</button>
        </div>

        <div className="p-6">
          {step === 1 && (
            <div className="space-y-4">
              <h3 className="font-semibold text-lg">Step 1: Name & Tone</h3>
              <div>
                <label className="block text-sm font-medium mb-1">Brand Voice Name</label>
                <input type="text" value={name} onChange={(e) => setName(e.target.value)}
                  className="w-full border rounded px-3 py-2" placeholder="e.g. Company Blog, Technical Docs" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Tone</label>
                <div className="space-y-2">
                  {TONE_OPTIONS.map((opt) => (
                    <label key={opt.value} className={`flex items-start gap-3 border rounded p-3 cursor-pointer ${tone === opt.value ? "border-blue-500 bg-blue-50" : "hover:bg-gray-50"}`}>
                      <input type="radio" name="tone" value={opt.value} checked={tone === opt.value}
                        onChange={() => setTone(opt.value)} className="mt-0.5" />
                      <div>
                        <div className="font-medium">{opt.label}</div>
                        <div className="text-sm text-gray-500">{opt.desc}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div>
                <h3 className="font-semibold text-lg">Step 2: Sample Content</h3>
                <p className="text-sm text-gray-500 mt-1">
                  Paste examples of your writing. The AI will learn your style from these.
                  Minimum 3 samples, 50+ characters each.
                </p>
              </div>
              {samples.map((sample, i) => (
                <div key={i} className="relative">
                  <div className="flex justify-between items-center mb-1">
                    <label className="text-sm font-medium">Sample {i + 1}</label>
                    {samples.length > 3 && (
                      <button onClick={() => removeSample(i)} className="text-xs text-red-500 hover:underline">Remove</button>
                    )}
                  </div>
                  <textarea value={sample} onChange={(e) => updateSample(i, e.target.value)}
                    className="w-full border rounded px-3 py-2 text-sm" rows={4}
                    placeholder="Paste a paragraph or section from your existing content..." />
                  <div className="text-xs text-gray-400 text-right">{sample.length} chars</div>
                </div>
              ))}
              <button onClick={addSample} className="text-sm text-blue-600 hover:underline">
                + Add another sample
              </button>
              <div className="text-sm text-gray-500">
                {validSamples.length}/3 valid samples (need at least 3)
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <h3 className="font-semibold text-lg">Step 3: Review & Create</h3>
              <div className="bg-gray-50 rounded-lg p-4 space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-500">Name</span>
                  <span className="font-medium">{name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Tone</span>
                  <span className="font-medium capitalize">{tone}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Samples</span>
                  <span className="font-medium">{validSamples.length} texts</span>
                </div>
              </div>
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-sm text-blue-700">
                <strong>What happens next:</strong>
                <ul className="mt-1 space-y-1 list-disc list-inside">
                  <li>Samples are indexed in ChromaDB for immediate RAG-based generation</li>
                  <li>You can optionally trigger LoRA fine-tuning for deeper style matching</li>
                  <li>Activate this voice to use it in all content generation</li>
                </ul>
              </div>
            </div>
          )}

          {error && <div className="text-red-500 text-sm mt-2">{error}</div>}
        </div>

        <div className="px-6 py-4 border-t flex gap-2">
          {step > 1 && (
            <button onClick={() => setStep(step - 1)} className="border px-4 py-2 rounded hover:bg-gray-50">
              Back
            </button>
          )}
          {step < 3 ? (
            <button onClick={() => setStep(step + 1)}
              className="flex-1 bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
              Next
            </button>
          ) : (
            <button onClick={handleSubmit} disabled={saving}
              className="flex-1 bg-blue-600 text-white py-2 rounded hover:bg-blue-700 disabled:bg-gray-400">
              {saving ? "Creating..." : "Create Brand Voice"}
            </button>
          )}
          <button onClick={onClose} className="border px-4 py-2 rounded hover:bg-gray-50">
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
