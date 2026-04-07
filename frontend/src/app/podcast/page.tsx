'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function PodcastPage() {
  const [contents, setContents] = useState<any[]>([]);
  const [selectedContent, setSelectedContent] = useState('');
  const [voice, setVoice] = useState('default');
  const [duration, setDuration] = useState(30);
  const [loading, setLoading] = useState(false);
  const [podcastStatus, setPodcastStatus] = useState<any>(null);

  useEffect(() => {
    loadContents();
  }, []);

  const loadContents = async () => {
    try {
      const data = await apiClient.listContent({ format: 'podcast_script' });
      setContents(data.items || []);
    } catch (err) {
      console.error('Failed to load contents:', err);
    }
  };

  const generatePodcast = async () => {
    if (!selectedContent) return;
    
    setLoading(true);
    try {
      const result = await apiClient.generatePodcast(selectedContent, voice, duration);
      setPodcastStatus(result);
      
      pollPodcastStatus(result.podcast_id);
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const pollPodcastStatus = async (podcastId: string) => {
    const interval = setInterval(async () => {
      try {
        const status = await apiClient.getPodcastStatus(podcastId);
        setPodcastStatus(status);
        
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
        <h1 className="text-3xl font-bold text-white mb-8">🎙️ AI Podcast Generation</h1>

        <div className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-white mb-4">Create Podcast</h2>
          
          <select
            value={selectedContent}
            onChange={(e) => setSelectedContent(e.target.value)}
            className="w-full bg-gray-700 text-white rounded-lg p-3 mb-4"
          >
            <option value="">Choose a podcast script...</option>
            {contents.map((content) => (
              <option key={content.id} value={content.id}>
                {content.title}
              </option>
            ))}
          </select>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-gray-300 mb-2">Voice</label>
              <select
                value={voice}
                onChange={(e) => setVoice(e.target.value)}
                className="w-full bg-gray-700 text-white rounded-lg p-3"
              >
                <option value="default">Default</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="neutral">Neutral</option>
              </select>
            </div>

            <div>
              <label className="block text-gray-300 mb-2">Duration (minutes)</label>
              <input
                type="number"
                value={duration}
                onChange={(e) => setDuration(parseInt(e.target.value))}
                min="5"
                max="120"
                className="w-full bg-gray-700 text-white rounded-lg p-3"
              />
            </div>
          </div>

          <button
            onClick={generatePodcast}
            disabled={!selectedContent || loading}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white font-semibold py-3 rounded-lg"
          >
            {loading ? 'Generating Podcast...' : 'Generate Podcast'}
          </button>
        </div>

        {podcastStatus && (
          <div className="bg-gray-800 rounded-lg p-6">
            <h2 className="text-xl font-semibold text-white mb-4">Podcast Status</h2>
            
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-gray-400">Status:</span>
                <span className={`font-semibold ${
                  podcastStatus.status === 'completed' ? 'text-green-400' :
                  podcastStatus.status === 'failed' ? 'text-red-400' :
                  'text-yellow-400'
                }`}>
                  {podcastStatus.status}
                </span>
              </div>

              {podcastStatus.audio_url && (
                <div className="mt-4">
                  <audio
                    src={podcastStatus.audio_url}
                    controls
                    className="w-full"
                  />
                  <a
                    href={podcastStatus.audio_url}
                    download
                    className="mt-4 block text-center bg-green-600 hover:bg-green-700 text-white font-semibold py-2 rounded-lg"
                  >
                    Download Audio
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
