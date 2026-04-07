import { Citation } from "@/types/api";

interface Props {
  citation: Citation;
}

export default function SourceCard({ citation }: Props) {
  const score = Math.round(citation.credibility_score);
  const scoreColor =
    score >= 70 ? "text-green-600" : score >= 40 ? "text-yellow-600" : "text-red-500";

  return (
    <div className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 border border-gray-100">
      <div className="flex-1 min-w-0">
        <a
          href={citation.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm font-medium text-brand hover:underline truncate block"
        >
          {citation.title || citation.source_url}
        </a>
        {citation.excerpt && (
          <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{citation.excerpt}</p>
        )}
      </div>
      <span className={`text-xs font-semibold shrink-0 ${scoreColor}`}>
        {score}/100
      </span>
    </div>
  );
}
