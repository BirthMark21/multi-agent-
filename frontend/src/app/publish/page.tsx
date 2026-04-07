'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function PublishDashboard() {
  const [content, setContent] = useState<any[]>([]);
  const [selectedContent, setSelectedContent] = useState<string | null>(null);
  const [platform, setPlatform] = useState('wordpress');
  const [status, setStatus] = useState('draft');
  const [tags, setTags] = useState('');
  const [publishing, setPublishing] = useState(false);
  const [logs, setLogs] = useState<any[]>([]);

  useEffect(() => {
    loadContent();
  }, []);

  const loadContent = async () => {
    try {
      const response = await apiClient.listContent({ status: 'draft,scheduled' });
      setContent(response.content || []);
    } catch (error) {
      console.error('Failed to load content:', error);
    }
  };

  const loadLogs = async (contentId: string) => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/publish/${contentId}/logs`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });
      const data = await response.json();
      setLogs(data.logs || []);
    } catch (error) {
      console.error('Failed to load logs:', error);
    }
  };

  const handlePublish = async () => {
    if (!selectedContent) return;

    setPublishing(true);
    try {
      const tagList = tags.split(',').map(t => t.trim()).filter(Boolean);
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/publish/${selectedContent}/${platform}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
          body: JSON.stringify({ platform, status, tags: tagList }),
        }
      );

      const result = await response.json();
      
      if (result.success) {
        alert(`Published successfully to ${platform}!`);
        await loadContent();
        await loadLogs(selectedContent);
      } else {
        alert(`Publishing failed: ${result.error || 'Unknown error'}`);
      }
    } catch (error) {
      console.error('Publishing failed:', error);
      alert('Publishing failed');
    } finally {
      setPublishing(false);
    }
  };

  useEffect(() => {
    if (selectedContent) {
      loadLogs(selectedContent);
    }
  }, [selectedContent]);

  return (
    <div className="p-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-8">Publishing Dashboard</h1>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Select Content</h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {content.map((item) => (
                <div
                  key={item.id}
                  onClick={() => setSelectedContent(item.id)}
                  className={`p-4 border rounded-lg cursor-pointer transition ${
                    selectedContent === item.id
                      ? 'border-blue-600 bg-blue-50'
                      : 'border-gray-200 hover:border-blue-300'
                  }`}
                >
                  <div className="font-medium">{item.title}</div>
                  <div className="text-sm text-gray-500 mt-1">{item.content_type}</div>
                  <div className="text-xs text-gray-400 mt-1">
                    {new Date(item.created_at).toLocaleDateString()}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Publish Settings</h2>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">Platform</label>
                <select
                  value={platform}
                  onChange={(e) => setPlatform(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg"
                  disabled={!selectedContent}
                >
                  <option value="wordpress">WordPress</option>
                  <option value="medium">Medium</option>
                  <option value="ghost">Ghost</option>
                  <option value="devto">Dev.to</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Status</label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg"
                  disabled={!selectedContent}
                >
                  <option value="draft">Draft</option>
                  <option value="published">Published</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Tags (comma-separated)</label>
                <input
                  type="text"
                  value={tags}
                  onChange={(e) => setTags(e.target.value)}
                  placeholder="tech, ai, tutorial"
                  className="w-full px-4 py-2 border rounded-lg"
                  disabled={!selectedContent}
                />
              </div>

              <button
                onClick={handlePublish}
                disabled={!selectedContent || publishing}
                className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
              >
                {publishing ? 'Publishing...' : `Publish to ${platform}`}
              </button>
            </div>
          </div>
        </div>

        {selectedContent && logs.length > 0 && (
          <div className="mt-8 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Publishing History</h2>
            <div className="space-y-3">
              {logs.map((log) => (
                <div key={log.id} className="border rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <div className="font-medium">{log.platform}</div>
                      <div className="text-sm text-gray-500 mt-1">
                        {new Date(log.created_at).toLocaleString()}
                      </div>
                    </div>
                    <span
                      className={`px-3 py-1 rounded-full text-sm ${
                        log.status === 'success'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}
                    >
                      {log.status}
                    </span>
                  </div>
                  {log.error && (
                    <div className="mt-2 text-sm text-red-600">{log.error}</div>
                  )}
                  {log.external_id && (
                    <div className="mt-2 text-sm text-gray-600">ID: {log.external_id}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
