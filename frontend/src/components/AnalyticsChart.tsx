"use client";

interface ContentMetric {
  id: string;
  title: string;
  format: string;
  views: number;
  clicks: number;
  shares: number;
}

interface Props {
  data: ContentMetric[];
}

export default function AnalyticsChart({ data }: Props) {
  const maxViews = Math.max(...data.map((d) => d.views), 1);

  return (
    <div className="bg-white border rounded-lg p-6">
      <h2 className="font-semibold mb-4">Views by Content</h2>
      <div className="space-y-3">
        {data.slice(0, 10).map((item) => (
          <div key={item.id}>
            <div className="flex justify-between text-sm mb-1">
              <a href={`/content/${item.id}`} className="text-blue-600 hover:underline truncate max-w-xs">
                {item.title}
              </a>
              <span className="text-gray-500 ml-2 shrink-0">{item.views.toLocaleString()} views</span>
            </div>
            <div className="flex gap-1 h-2">
              <div
                className="bg-blue-500 rounded-full transition-all"
                style={{ width: `${(item.views / maxViews) * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>

      {/* Simple bar chart for views/clicks/shares */}
      <div className="mt-6 pt-6 border-t">
        <h3 className="text-sm font-medium text-gray-500 mb-3">Engagement Breakdown (Top 5)</h3>
        <div className="flex items-end gap-2 h-32">
          {data.slice(0, 5).map((item, i) => {
            const maxVal = Math.max(...data.slice(0, 5).flatMap((d) => [d.views, d.clicks, d.shares]), 1);
            return (
              <div key={item.id} className="flex-1 flex flex-col items-center gap-1">
                <div className="w-full flex gap-0.5 items-end h-24">
                  <div className="flex-1 bg-blue-400 rounded-t" style={{ height: `${(item.views / maxVal) * 100}%` }} title={`Views: ${item.views}`} />
                  <div className="flex-1 bg-green-400 rounded-t" style={{ height: `${(item.clicks / maxVal) * 100}%` }} title={`Clicks: ${item.clicks}`} />
                  <div className="flex-1 bg-purple-400 rounded-t" style={{ height: `${(item.shares / maxVal) * 100}%` }} title={`Shares: ${item.shares}`} />
                </div>
                <span className="text-xs text-gray-400 truncate w-full text-center">{i + 1}</span>
              </div>
            );
          })}
        </div>
        <div className="flex gap-4 mt-2 text-xs text-gray-500">
          <span className="flex items-center gap-1"><span className="w-3 h-3 bg-blue-400 rounded inline-block" /> Views</span>
          <span className="flex items-center gap-1"><span className="w-3 h-3 bg-green-400 rounded inline-block" /> Clicks</span>
          <span className="flex items-center gap-1"><span className="w-3 h-3 bg-purple-400 rounded inline-block" /> Shares</span>
        </div>
      </div>
    </div>
  );
}
