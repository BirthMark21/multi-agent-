'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function VideoPage() {
  const [contents, setContents] = useState<any[]>([]);
  const [selectedContent, setSelectedContent] = useState<string>('');
  const [style, setStyle] = useState('professional');
  const [loading, setLoading] = useState(false);
  const [videoStatus, setVideoStatus] = useState<any>(null);

  useEffect(() => {
    loadContents();
  }, []);

  const loadContents = async () => {
    try {
      const data = await apiClient.listContent({ format: 'video_script' });
      setContents(data.items || []);
    } catch (err) {
      console.error('Failed to load contents:', err);
    }
  };

  const generateVideo = async () => {
    if (!selectedContent) return;
    
    setLoading(true);
    try {
      const result = await apiClient.generateVideo(selectedContent, style);
      setVideoStatus(result);
      
      // Poll for completion
      pollVideoStatus(result.video_id);
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const pollVideoStatus = async (videoId: string) => {
    const interval = setInterval(async () => {
      try {
        const status = await apiClient.getVideoStatus(videoId);
        setVideoStatus(status);
        
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(interval);
        }
      } catch (err) {
        clearInterval(interval);
      }
    }, 3000);
  };

  return (
    <div className="min-h-screen bg-gray-900 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-white mb-8">🎥 AI Video Generation</h1>

        <div className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-white mb-4">Select Content</h2>
          
          <select
            value={selectedContent}
            onChange={(e) => setSelectedContent(e.target.value)}
            className="w-full bg-gray-700 text-white rounded-lg p-3 mb-4"
          >
            <option value="">Choose a video script...</option>
            {contents.map((content) => (
              <option key={content.id} value={content.id}>
                {content.title}
              </option>
            ))}
          </select>

          <div className="mb-4">
            <label className="block text-gray-300 mb-2">Video Style</label>
            <select
              value={style}
              onChange={(e) => setStyle(e.target.value)}
              className="w-full bg-gray-700 text-white rounded-lg p-3"
            >
              <option value="professional">Professional</option>
              <option value="casual">Casual</option>
              <option value="educational">Educational</option>
              <option value="entertaining">Entertaining</option>
            </select>
          </div>

          <button
            onClick={generateVideo}
            disabled={!selectedContent || loading}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white font-semibold py-3 rounded-lg transition-colors"
          >
            {loading ? 'Generating Video...' : 'Generate Video'}
          </button>
        </div>

        {videoStatus && (
          <div className="bg-gray-800 rounded-lg p-6">
            <h2 className="text-xl font-semibold text-white mb-4">Video Status</h2>
            
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-gray-400">Status:</span>
                <span className={`font-semibold ${
                  videoStatus.status === 'completed' ? 'text-green-400' :
                  videoStatus.status === 'failed' ? 'text-red-400' :
                  'text-yellow-400'
                }`}>
                  {videoStatus.status}
                </span>
              </div>

              {videoStatus.progress && (
                <div className="w-full bg-gray-700 rounded-full h-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full transition-all"
                    style={{ width: `${videoStatus.progress}%` }}
                  />
                </div>
              )}

              {videoStatus.video_url && (
                <div className="mt-4">
                  <video
                    src={videoStatus.video_url}
                    controls
                    className="w-full rounded-lg"
                  />
                  <a
                    href={videoStatus.video_url}
                    download
                    className="mt-4 block text-center bg-green-600 hover:bg-green-700 text-white font-semibold py-2 rounded-lg"
                  >
                    Download Video
                  </a>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
