"use client";

import { useState, useEffect } from "react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface CalendarItem {
  id: string;
  title: string;
  format: string;
  status: string;
  platform: string;
  scheduled_at: string;
}

const PLATFORMS = ["wordpress", "medium", "ghost", "devto", "twitter", "linkedin"];
const STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-700",
  scheduled: "bg-yellow-100 text-yellow-700",
  published: "bg-green-100 text-green-700",
  review: "bg-blue-100 text-blue-700",
};

export default function CalendarPage() {
  const [items, setItems] = useState<CalendarItem[]>([]);
  const [currentDate, setCurrentDate] = useState(new Date());
  const [view, setView] = useState<"month" | "week">("month");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCalendar();
  }, [currentDate]);

  const fetchCalendar = async () => {
    try {
      const token = localStorage.getItem("token");
      const start = new Date(currentDate.getFullYear(), currentDate.getMonth(), 1);
      const end = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 0);

      const res = await axios.get(`${API_URL}/api/v1/calendar`, {
        headers: { Authorization: `Bearer ${token}` },
        params: {
          start_date: start.toISOString(),
          end_date: end.toISOString(),
        },
      });
      setItems(res.data.items || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const getDaysInMonth = () => {
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    return { firstDay, daysInMonth };
  };

  const getItemsForDay = (day: number) => {
    return items.filter((item) => {
      const d = new Date(item.scheduled_at);
      return (
        d.getDate() === day &&
        d.getMonth() === currentDate.getMonth() &&
        d.getFullYear() === currentDate.getFullYear()
      );
    });
  };

  const { firstDay, daysInMonth } = getDaysInMonth();
  const monthName = currentDate.toLocaleString("default", { month: "long", year: "numeric" });

  return (
    <div className="container mx-auto px-6 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Content Calendar</h1>
        <div className="flex gap-2">
          <button onClick={() => setView(view === "month" ? "week" : "month")}
            className="border px-3 py-2 rounded text-sm hover:bg-gray-50">
            {view === "month" ? "Week View" : "Month View"}
          </button>
          <a href="/content/new" className="bg-blue-600 text-white px-4 py-2 rounded text-sm hover:bg-blue-700">
            + Schedule Content
          </a>
        </div>
      </div>

      {/* Month Navigation */}
      <div className="flex items-center gap-4 mb-4">
        <button onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1))}
          className="border rounded px-3 py-1 hover:bg-gray-50">‹</button>
        <h2 className="text-xl font-semibold w-48 text-center">{monthName}</h2>
        <button onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1))}
          className="border rounded px-3 py-1 hover:bg-gray-50">›</button>
        <button onClick={() => setCurrentDate(new Date())}
          className="text-sm text-blue-600 hover:underline">Today</button>
      </div>

      {/* Calendar Grid */}
      <div className="bg-white border rounded-lg overflow-hidden">
        {/* Day headers */}
        <div className="grid grid-cols-7 border-b">
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
            <div key={d} className="py-2 text-center text-xs font-semibold text-gray-500 uppercase">
              {d}
            </div>
          ))}
        </div>

        {/* Calendar cells */}
        <div className="grid grid-cols-7">
          {/* Empty cells for first week */}
          {Array.from({ length: firstDay }).map((_, i) => (
            <div key={`empty-${i}`} className="min-h-24 border-b border-r bg-gray-50" />
          ))}

          {/* Day cells */}
          {Array.from({ length: daysInMonth }).map((_, i) => {
            const day = i + 1;
            const dayItems = getItemsForDay(day);
            const isToday =
              day === new Date().getDate() &&
              currentDate.getMonth() === new Date().getMonth() &&
              currentDate.getFullYear() === new Date().getFullYear();

            return (
              <div key={day} className="min-h-24 border-b border-r p-1">
                <div className={`text-sm font-medium mb-1 w-6 h-6 flex items-center justify-center rounded-full ${isToday ? "bg-blue-600 text-white" : "text-gray-700"}`}>
                  {day}
                </div>
                <div className="space-y-1">
                  {dayItems.slice(0, 3).map((item) => (
                    <a key={item.id} href={`/content/${item.id}`}
                      className={`block text-xs px-1 py-0.5 rounded truncate ${STATUS_COLORS[item.status] || "bg-gray-100"}`}>
                      {item.title}
                    </a>
                  ))}
                  {dayItems.length > 3 && (
                    <div className="text-xs text-gray-400">+{dayItems.length - 3} more</div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Legend */}
      <div className="flex gap-4 mt-4 text-xs">
        {Object.entries(STATUS_COLORS).map(([status, cls]) => (
          <div key={status} className="flex items-center gap-1">
            <span className={`px-2 py-0.5 rounded ${cls}`}>{status}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
