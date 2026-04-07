'use client';

import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';

export default function ThemesPage() {
  const [themes, setThemes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    brand_tone: 'modern',
    primary_color: '#4F46E5',
    secondary_color: '#7C3AED',
    accent_color: '#06B6D4',
    background_color: '#FFFFFF',
    text_color: '#111827',
    font_heading: 'Calibri',
    font_body: 'Calibri',
  });
  const [generateData, setGenerateData] = useState({
    brand_name: '',
    brand_tone: 'modern',
    target_formats: ['ppt', 'video', 'podcast'],
  });

  useEffect(() => {
    loadThemes();
  }, []);

  const loadThemes = async () => {
    setLoading(true);
    try {
      const response = await apiClient.getThemes();
      setThemes(response.themes || []);
    } catch (error) {
      console.error('Failed to load themes:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    try {
      await apiClient.createTheme(formData);
      await loadThemes();
      setShowCreateModal(false);
      setFormData({
        name: '',
        brand_tone: 'modern',
        primary_color: '#4F46E5',
        secondary_color: '#7C3AED',
        accent_color: '#06B6D4',
        background_color: '#FFFFFF',
        text_color: '#111827',
        font_heading: 'Calibri',
        font_body: 'Calibri',
      });
    } catch (error) {
      console.error('Failed to create theme:', error);
      alert('Failed to create theme');
    }
  };

  const handleGenerate = async () => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/themes/generate`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
          body: JSON.stringify(generateData),
        }
      );
      if (response.ok) {
        await loadThemes();
        setShowGenerateModal(false);
        setGenerateData({
          brand_name: '',
          brand_tone: 'modern',
          target_formats: ['ppt', 'video', 'podcast'],
        });
      }
    } catch (error) {
      console.error('Failed to generate theme:', error);
      alert('Failed to generate theme');
    }
  };

  const handleActivate = async (themeId: string) => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/themes/${themeId}/activate`,
        {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
        }
      );
      if (response.ok) {
        await loadThemes();
      }
    } catch (error) {
      console.error('Failed to activate theme:', error);
    }
  };

  const handleDelete = async (themeId: string) => {
    if (!confirm('Delete this theme?')) return;
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/themes/${themeId}`,
        {
          method: 'DELETE',
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
          },
        }
      );
      if (response.ok) {
        await loadThemes();
      }
    } catch (error) {
      console.error('Failed to delete theme:', error);
    }
  };

  return (
    <div className="p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Brand Themes</h1>
          <div className="flex gap-2">
            <button
              onClick={() => setShowGenerateModal(true)}
              className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700"
            >
              AI Generate Theme
            </button>
            <button
              onClick={() => setShowCreateModal(true)}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              Create Theme
            </button>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12">Loading themes...</div>
        ) : themes.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            No themes yet. Create your first brand theme!
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {themes.map((theme) => (
              <div
                key={theme.id}
                className={`border rounded-lg p-6 bg-white shadow ${
                  theme.active ? 'ring-2 ring-blue-600' : ''
                }`}
              >
                <div className="flex justify-between items-start mb-4">
                  <h3 className="text-lg font-semibold">{theme.name}</h3>
                  {theme.active && (
                    <span className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded">
                      Active
                    </span>
                  )}
                </div>

                <div className="space-y-3 mb-4">
                  <div>
                    <div className="text-sm text-gray-500 mb-2">Colors</div>
                    <div className="flex gap-2">
                      {[
                        theme.colors.primary,
                        theme.colors.secondary,
                        theme.colors.accent,
                      ].map((color, i) => (
                        <div
                          key={i}
                          className="w-8 h-8 rounded border"
                          style={{ backgroundColor: color }}
                          title={color}
                        />
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="text-sm text-gray-500">Typography</div>
                    <div className="text-sm">{theme.typography.heading}</div>
                  </div>

                  <div>
                    <div className="text-sm text-gray-500">Formats</div>
                    <div className="flex gap-2 text-xs">
                      {theme.ppt && <span className="px-2 py-1 bg-gray-100 rounded">PPT</span>}
                      {theme.video && <span className="px-2 py-1 bg-gray-100 rounded">Video</span>}
                      {theme.audio && <span className="px-2 py-1 bg-gray-100 rounded">Audio</span>}
                    </div>
                  </div>
                </div>

                <div className="flex gap-2">
                  {!theme.active && (
                    <button
                      onClick={() => handleActivate(theme.id)}
                      className="flex-1 px-3 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700"
                    >
                      Activate
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(theme.id)}
                    className="px-3 py-2 text-sm bg-red-600 text-white rounded hover:bg-red-700"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {showCreateModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 max-w-2xl w-full max-h-[90vh] overflow-y-auto">
              <h3 className="text-xl font-semibold mb-4">Create Brand Theme</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Theme Name</label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-4 py-2 border rounded-lg"
                    placeholder="My Brand Theme"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Brand Tone</label>
                  <select
                    value={formData.brand_tone}
                    onChange={(e) => setFormData({ ...formData, brand_tone: e.target.value })}
                    className="w-full px-4 py-2 border rounded-lg"
                  >
                    <option value="modern">Modern</option>
                    <option value="corporate">Corporate</option>
                    <option value="bold">Bold</option>
                    <option value="minimal">Minimal</option>
                    <option value="friendly">Friendly</option>
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">Primary Color</label>
                    <input
                      type="color"
                      value={formData.primary_color}
                      onChange={(e) => setFormData({ ...formData, primary_color: e.target.value })}
                      className="w-full h-10 border rounded-lg"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Secondary Color</label>
                    <input
                      type="color"
                      value={formData.secondary_color}
                      onChange={(e) => setFormData({ ...formData, secondary_color: e.target.value })}
                      className="w-full h-10 border rounded-lg"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Accent Color</label>
                    <input
                      type="color"
                      value={formData.accent_color}
                      onChange={(e) => setFormData({ ...formData, accent_color: e.target.value })}
                      className="w-full h-10 border rounded-lg"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Text Color</label>
                    <input
                      type="color"
                      value={formData.text_color}
                      onChange={(e) => setFormData({ ...formData, text_color: e.target.value })}
                      className="w-full h-10 border rounded-lg"
                    />
                  </div>
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={handleCreate}
                    disabled={!formData.name}
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300"
                  >
                    Create
                  </button>
                  <button
                    onClick={() => setShowCreateModal(false)}
                    className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {showGenerateModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 max-w-md w-full">
              <h3 className="text-xl font-semibold mb-4">AI Generate Theme</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Brand Name</label>
                  <input
                    type="text"
                    value={generateData.brand_name}
                    onChange={(e) => setGenerateData({ ...generateData, brand_name: e.target.value })}
                    className="w-full px-4 py-2 border rounded-lg"
                    placeholder="My Company"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Brand Tone</label>
                  <select
                    value={generateData.brand_tone}
                    onChange={(e) => setGenerateData({ ...generateData, brand_tone: e.target.value })}
                    className="w-full px-4 py-2 border rounded-lg"
                  >
                    <option value="modern">Modern</option>
                    <option value="corporate">Corporate</option>
                    <option value="bold">Bold</option>
                    <option value="minimal">Minimal</option>
                    <option value="friendly">Friendly</option>
                  </select>
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={handleGenerate}
                    disabled={!generateData.brand_name}
                    className="flex-1 px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:bg-gray-300"
                  >
                    Generate
                  </button>
                  <button
                    onClick={() => setShowGenerateModal(false)}
                    className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
