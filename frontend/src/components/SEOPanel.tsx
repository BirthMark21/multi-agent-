"use client";

interface SEOData {
  keywords: Array<{ keyword: string; score: number }>;
  readability_score: {
    flesch_reading_ease: number;
    flesch_kincaid_grade: number;
    gunning_fog: number;
  };
  word_count: number;
  meta_description: string;
  heading_structure: Record<string, number>;
  keyword_density: Record<string, number>;
}

interface Props {
  data: SEOData;
  onClose: () => void;
}

function ReadabilityBadge({ score }: { score: number }) {
  const label =
    score >= 70 ? "Easy" : score >= 50 ? "Standard" : score >= 30 ? "Difficult" : "Very Difficult";
  const color =
    score >= 70 ? "bg-green-100 text-green-700" : score >= 50 ? "bg-yellow-100 text-yellow-700" : "bg-red-100 text-red-700";
  return <span className={`px-2 py-0.5 rounded text-xs font-medium ${color}`}>{label}</span>;
}

export default function SEOPanel({ data, onClose }: Props) {
  const readability = data.readability_score || {};
  const flesch = readability.flesch_reading_ease || 0;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex justify-between items-center px-6 py-4 border-b sticky top-0 bg-white">
          <h2 className="text-xl font-bold">SEO Analysis</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-2xl leading-none">×</button>
        </div>

        <div className="p-6 space-y-6">
          {/* Readability */}
          <div>
            <h3 className="font-semibold mb-3">Readability</h3>
            <div className="grid grid-cols-2 gap-3">
              <div className="border rounded p-3">
                <div className="flex justify-between items-center mb-1">
                  <span className="text-sm text-gray-500">Flesch Reading Ease</span>
                  <ReadabilityBadge score={flesch} />
                </div>
                <div className="text-2xl font-bold">{flesch.toFixed(0)}<span className="text-sm text-gray-400">/100</span></div>
              </div>
              <div className="border rounded p-3">
                <div className="text-sm text-gray-500 mb-1">Grade Level</div>
                <div className="text-2xl font-bold">
                  {(readability.flesch_kincaid_grade || 0).toFixed(1)}
                  <span className="text-sm text-gray-400 ml-1">grade</span>
                </div>
              </div>
              <div className="border rounded p-3">
                <div className="text-sm text-gray-500 mb-1">Gunning Fog</div>
                <div className="text-2xl font-bold">{(readability.gunning_fog || 0).toFixed(1)}</div>
              </div>
              <div className="border rounded p-3">
                <div className="text-sm text-gray-500 mb-1">Word Count</div>
                <div className="text-2xl font-bold">{(data.word_count || 0).toLocaleString()}</div>
              </div>
            </div>
          </div>

          {/* Meta Description */}
          {data.meta_description && (
            <div>
              <h3 className="font-semibold mb-2">Meta Description</h3>
              <div className="border rounded p-3 text-sm text-gray-700 bg-gray-50">
                {data.meta_description}
              </div>
              <div className="text-xs text-gray-400 mt-1">{data.meta_description.length}/160 characters</div>
            </div>
          )}

          {/* Heading Structure */}
          {data.heading_structure && (
            <div>
              <h3 className="font-semibold mb-2">Heading Structure</h3>
              <div className="flex gap-3">
                {Object.entries(data.heading_structure).map(([tag, count]) => (
                  <div key={tag} className="border rounded px-3 py-2 text-center">
                    <div className="text-xs text-gray-500 uppercase">{tag}</div>
                    <div className="font-bold">{count as number}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Top Keywords */}
          {data.keywords && data.keywords.length > 0 && (
            <div>
              <h3 className="font-semibold mb-2">Top Keywords</h3>
              <div className="flex flex-wrap gap-2">
                {data.keywords.slice(0, 15).map((kw, i) => (
                  <span key={i} className="bg-blue-50 text-blue-700 px-2 py-1 rounded text-sm">
                    {kw.keyword}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Keyword Density */}
          {data.keyword_density && Object.keys(data.keyword_density).length > 0 && (
            <div>
              <h3 className="font-semibold mb-2">Keyword Density</h3>
              <div className="space-y-2">
                {Object.entries(data.keyword_density).slice(0, 8).map(([word, density]) => (
                  <div key={word} className="flex items-center gap-3">
                    <span className="text-sm w-24 truncate">{word}</span>
                    <div className="flex-1 bg-gray-100 rounded-full h-2">
                      <div className="bg-blue-500 h-2 rounded-full" style={{ width: `${Math.min((density as number) * 10, 100)}%` }} />
                    </div>
                    <span className="text-xs text-gray-500 w-12 text-right">{(density as number).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
