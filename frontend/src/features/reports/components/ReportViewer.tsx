"use client";
import ReactMarkdown from "react-markdown";
import { Report } from "@/types/api";
import SourceCard from "./SourceCard";

interface Props {
  report: Report;
}

export default function ReportViewer({ report }: Props) {
  const allCitations = report.sections.flatMap((s) => s.citations);

  return (
    <article className="w-full max-w-3xl space-y-8">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold text-gray-900">{report.title}</h1>
        <p className="text-gray-600 leading-relaxed">{report.summary}</p>
      </header>

      {report.sections.map((section, i) => (
        <section key={i} className="space-y-3">
          <h2 className="text-lg font-semibold text-gray-800">{section.heading}</h2>
          <div className="prose prose-sm max-w-none text-gray-700">
            <ReactMarkdown>{section.content}</ReactMarkdown>
          </div>
          {section.citations.length > 0 && (
            <div className="space-y-2 pt-2">
              {section.citations.map((c, j) => (
                <SourceCard key={j} citation={c} />
              ))}
            </div>
          )}
        </section>
      ))}

      <footer className="pt-4 border-t border-gray-100 flex gap-3">
        <a
          href={`/api/v1/reports/${report.id}/export?format=pdf`}
          className="px-4 py-2 bg-brand text-white rounded-lg text-sm font-medium hover:bg-brand-dark"
        >
          Export PDF
        </a>
        <a
          href={`/api/v1/reports/${report.id}/export?format=md`}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200"
        >
          Export Markdown
        </a>
      </footer>
    </article>
  );
}
