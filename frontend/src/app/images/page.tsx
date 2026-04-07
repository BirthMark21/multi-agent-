'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function ImageGenerationPage() {
  const [content, setContent] = useState<any[]>([]);
  const [selectedContent, setSelectedContent] = useState('');
  const [prompt, setPrompt] = useState('');
  const [imageType, setImageType] = useState('featured_image');
  const [platform, setPlatform] = useState('twitter');
  const [generating, setGenerating] = useState(false);
  const [generatedImages, setGeneratedImages] = useState<any[]>([]);

  useEffect(() => {
    loadContent();
  }, []);

  const loadContent = async () => {
    try {
      const response = await apiClient.listContent();
      setContent(response.content || []);
    } catch (error) {
      console.error('Failed to load content:', error);
    }
  };

  const loadGeneratedImages = async (contentId: string) => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/media/${contentId}`,
        {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
        }
      );
      const data = await response.json();
      setGeneratedImages(data.assets || []);
    } catch (error) {
      console.error('Failed to load images:', error);
    }
  };

  const handleGenerate = async () => {
    if (!selectedContent || !prompt) return;

    setGenerating(true);
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/media/generate-image`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
          body: JSON.stringify({
            content_id: selectedContent,
            prompt,
            type: imageType,
            platform: imageType === 'social_image' ? platform : undefined,
          }),
        }
      );

      if (response.ok) {
        const result = await response.json();
        alert('Image generated successfully!');
        await loadGeneratedImages(selectedContent);
        setPrompt('');
      } else {
        alert('Image generation failed');
      }
    } catch (error) {
      console.error('Generation failed:', error);
      alert('Image generation failed');
    } finally {
      setGenerating(false);
    }
  };

  useEffect(() => {
    if (selectedContent) {
      loadGeneratedImages(selectedContent);
      const selected = content.find(c => c.id === selectedContent);
      if (selected) {
        setPrompt(`Create a ${imageType.replace('_', ' ')} for: ${selected.title}`);
      }
    }
  }, [selectedContent, imageType]);

  return (
    <div className="p-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-8">Image Generation</h1>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Generate Image</h2>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">Select Content</label>
                <select
                  value={selectedContent}
                  onChange={(e) => setSelectedContent(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg"
                >
                  <option value="">Choose content...</option>
                  {content.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Image Type</label>
                <select
                  value={imageType}
                  onChange={(e) => setImageType(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg"
                  disabled={!selectedContent}
                >
                  <option value="featured_image">Featured Image</option>
                  <option value="thumbnail">Thumbnail</option>
                  <option value="social_image">Social Media Image</option>
                </select>
              </div>

              {imageType === 'social_image' && (
                <div>
                  <label className="block text-sm font-medium mb-2">Platform</label>
                  <select
                    value={platform}
                    onChange={(e) => setPlatform(e.target.value)}
                    className="w-full px-4 py-2 border rounded-lg"
                  >
                    <option value="twitter">Twitter</option>
                    <option value="facebook">Facebook</option>
                    <option value="instagram">Instagram</option>
                    <option value="linkedin">LinkedIn</option>
                  </select>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium mb-2">Image Prompt</label>
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg"
                  rows={4}
                  placeholder="Describe the image you want to generate..."
                  disabled={!selectedContent}
                />
              </div>

              <button
                onClick={handleGenerate}
                disabled={!selectedContent || !prompt || generating}
                className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
              >
                {generating ? 'Generating...' : 'Generate Image'}
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">Generated Images</h2>

            {!selectedContent ? (
              <div className="text-center py-12 text-gray-500">
                Select content to view generated images
              </div>
            ) : generatedImages.length === 0 ? (
              <div className="text-center py-12 text-gray-500">
                No images generated yet
              </div>
            ) : (
              <div className="space-y-4">
                {generatedImages.map((image) => (
                  <div key={image.id} className="border rounded-lg overflow-hidden">
                    <img
                      src={image.url}
                      alt={image.alt_text || 'Generated image'}
                      className="w-full h-48 object-cover"
                    />
                    <div className="p-4">
                      <div className="flex justify-between items-center mb-2">
                        <span className="text-sm text-gray-500">{image.type}</span>
                        <span className="text-xs text-gray-400">
                          {new Date(image.created_at).toLocaleDateString()}
                        </span>
                      </div>
                      <a
                        href={image.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block w-full px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 text-center"
                      >
                        Download
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="font-semibold mb-2">💡 Tips for Better Images</h3>
          <ul className="text-sm text-gray-700 space-y-1">
            <li>• Be specific about style, colors, and composition</li>
            <li>• Include relevant keywords from your content</li>
            <li>• Mention the mood or emotion you want to convey</li>
            <li>• For social images, consider platform-specific dimensions</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
