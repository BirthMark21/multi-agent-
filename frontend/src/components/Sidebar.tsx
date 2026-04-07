'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

export default function Sidebar() {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const pathname = usePathname();

  const workflows = [
    { icon: '🏠', label: 'Home', href: '/' },
    { icon: '📝', label: 'Content Generation', href: '/' },
    { icon: '📚', label: 'Content Library', href: '/content' },
    { icon: '📄', label: 'Templates', href: '/templates' },
  ];

  const media = [
    { icon: '🖼️', label: 'Image Generation', href: '/images' },
    { icon: '🎥', label: 'Video Scripts', href: '/video' },
    { icon: '🎙️', label: 'Podcast Scripts', href: '/podcast' },
    { icon: '📁', label: 'Media Library', href: '/media' },
  ];

  const publishing = [
    { icon: '🚀', label: 'Publish Content', href: '/publish' },
    { icon: '📅', label: 'Calendar', href: '/calendar' },
    { icon: '📊', label: 'Analytics', href: '/analytics' },
  ];

  const branding = [
    { icon: '🎨', label: 'Brand Themes', href: '/themes' },
    { icon: '🎯', label: 'Brand Voice', href: '/brand-voice' },
    { icon: '🔍', label: 'SEO Tools', href: '/seo' },
  ];

  const collaboration = [
    { icon: '👥', label: 'Team Collaboration', href: '/collaboration' },
    { icon: '📋', label: 'Reports', href: '/reports' },
  ];

  const renderSection = (title: string, items: typeof workflows) => (
    <div className="mb-6">
      {!isCollapsed && (
        <div className="px-3 mb-2 text-xs font-semibold text-gray-500 uppercase tracking-wider">
          {title}
        </div>
      )}
      <div className="space-y-1">
        {items.map((item) => {
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
                isActive
                  ? 'bg-gray-700 text-white'
                  : 'text-gray-400 hover:bg-gray-800 hover:text-white'
              }`}
              title={isCollapsed ? item.label : undefined}
            >
              <span className="text-xl flex-shrink-0">{item.icon}</span>
              {!isCollapsed && (
                <span className="text-sm font-medium truncate">{item.label}</span>
              )}
            </Link>
          );
        })}
      </div>
    </div>
  );

  return (
    <div
      className={`h-screen bg-gray-900 border-r border-gray-800 flex flex-col transition-all duration-300 ${
        isCollapsed ? 'w-16' : 'w-64'
      }`}
    >
      {/* Header */}
      <div className="p-4 border-b border-gray-800 flex items-center justify-between">
        {!isCollapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center text-white font-bold text-sm">
              AI
            </div>
            <span className="text-white font-semibold text-sm">Research Platform</span>
          </div>
        )}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="p-2 hover:bg-gray-800 rounded-lg transition-colors text-gray-400 hover:text-white"
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          <svg
            className={`w-5 h-5 transition-transform ${isCollapsed ? 'rotate-180' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M11 19l-7-7 7-7m8 14l-7-7 7-7"
            />
          </svg>
        </button>
      </div>

      {/* Navigation */}
      <div className="flex-1 overflow-y-auto py-4 px-2">
        {renderSection('Workflows', workflows)}
        {renderSection('Media', media)}
        {renderSection('Publishing', publishing)}
        {renderSection('Branding', branding)}
        {renderSection('Team', collaboration)}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-gray-800">
        <Link
          href="/login"
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          title={isCollapsed ? 'Settings' : undefined}
        >
          <span className="text-xl">⚙️</span>
          {!isCollapsed && <span className="text-sm font-medium">Settings</span>}
        </Link>
      </div>
    </div>
  );
}
