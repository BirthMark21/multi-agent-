'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function MediaLibrary() {
  const [media, setMedia] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    loadMedia();
  }, [filter]);

  const loadMedia = async () => {
    setLoading(true);
    try {
      const response = await apiClient.listMedia(filter === 'all' ? undefined : filter);
      setMedia(response.assets || []);
    } catch (error) {
      console.error('Failed to load media:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      await apiClient.uploadMedia(file, 'image');
      await loadMedia();
    } catch (error) {
      console.error('Upload failed:', error);
      alert('Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this media?')) return;
    try {
      await apiClient.deleteMedia(id);
      await loadMedia();
    } catch (error) {
      console.error('Delete failed:', error);
    }
  };

  return (
    <div className="p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Media Library</h1>
          <label className="px-4 py-2 bg-blue-600 text-white rounded-lg cursor-pointer hover:bg-blue-700">
            {uploading ? 'Uploading...' : 'Upload Media'}
            <input
              type="file"
              className="hidden"
              onChange={handleUpload}
              disabled={uploading}
              accept="image/*,video/*,audio/*"
            />
          </label>
        </div>

        <div className="flex gap-2 mb-6">
          {['all', 'image', 'video', 'audio', 'chart', 'infographic'].map((type) => (
            <button
              key={type}
              onClick={() => setFilter(type)}
              className={`px-4 py-2 rounded-lg ${
                filter === type
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              {type.charAt(0).toUpperCase() + type.slice(1)}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="text-center py-12">Loading media...</div>
        ) : media.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            No media files yet. Upload your first file!
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {media.map((item) => (
              <div key={item.id} className="border rounded-lg overflow-hidden bg-white shadow">
                <div className="aspect-video bg-gray-100 flex items-center justify-center">
                  {item.type === 'image' || item.type === 'featured_image' || item.type === 'thumbnail' ? (
                    <img src={item.url} alt={item.alt_text || 'Media'} className="w-full h-full object-cover" />
                  ) : item.type === 'video' ? (
                    <video src={item.url} className="w-full h-full" controls />
                  ) : item.type === 'audio' ? (
                    <audio src={item.url} controls className="w-full" />
                  ) : (
                    <div className="text-gray-400 text-4xl">📄</div>
                  )}
                </div>
                <div className="p-4">
                  <div className="text-sm text-gray-500 mb-2">{item.type}</div>
                  <div className="text-xs text-gray-400 mb-3">
                    {new Date(item.created_at).toLocaleDateString()}
                  </div>
                  <div className="flex gap-2">
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex-1 px-3 py-1 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 text-center"
                    >
                      View
                    </a>
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
