'use client';

import { useState } from 'react';

interface ContentPreviewProps {
  content: {
    title: string;
    content: string;
    content_type: string;
    metadata?: any;
  };
  onSave: () => void;
  onEdit: () => void;
  onCancel: () => void;
  saving?: boolean;
}

export function ContentPreview({ content, onSave, onEdit, onCancel, saving }: ContentPreviewProps) {
  const [activeTab, setActiveTab] = useState<'preview' | 'raw'>('preview');

  const formatContent = (text: string) => {
    // Convert markdown-like formatting to HTML with better styling
    let formatted = text;
    
    // Headers
    formatted = formatted.replace(/^### (.+)$/gm, '<h3 class="text-xl font-bold text-gray-900 mt-6 mb-3">$1</h3>');
    formatted = formatted.replace(/^## (.+)$/gm, '<h2 class="text-2xl font-bold text-gray-900 mt-8 mb-4">$1</h2>');
    formatted = formatted.replace(/^# (.+)$/gm, '<h1 class="text-3xl font-bold text-gray-900 mt-8 mb-4">$1</h1>');
    
    // Bold
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-gray-900">$1</strong>');
    
    // Italic
    formatted = formatted.replace(/\*(.+?)\*/g, '<em class="italic">$1</em>');
    
    // Bullet points
    formatted = formatted.replace(/^[•\-\*] (.+)$/gm, '<li class="ml-6 mb-2 text-gray-800">$1</li>');
    
    // Wrap consecutive list items in ul
    formatted = formatted.replace(/(<li[^>]*>.*<\/li>\n?)+/g, '<ul class="list-disc mb-4">$&</ul>');
    
    // Numbered lists
    formatted = formatted.replace(/^\d+\. (.+)$/gm, '<li class="ml-6 mb-2 text-gray-800">$1</li>');
    formatted = formatted.replace(/(<li[^>]*>.*<\/li>\n?)+/g, (match) => {
      if (!match.includes('list-disc')) {
        return '<ol class="list-decimal mb-4">' + match + '</ol>';
      }
      return match;
    });
    
    // Paragraphs
    formatted = formatted
      .split('\n\n')
      .map((para) => {
        if (para.trim() && !para.startsWith('<')) {
          return `<p class="mb-4 text-gray-800 leading-relaxed">${para.replace(/\n/g, '<br>')}</p>`;
        }
        return para;
      })
      .join('\n');
    
    return formatted;
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="border-b px-6 py-4 flex justify-between items-center">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">{content.title}</h2>
            <p className="text-sm text-gray-500 mt-1">
              {content.content_type} • {content.content.length} characters
            </p>
          </div>
          <button onClick={onCancel} className="text-gray-400 hover:text-gray-600">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Tabs */}
        <div className="border-b px-6 flex gap-4">
          <button
            onClick={() => setActiveTab('preview')}
            className={`py-3 px-4 border-b-2 transition ${
              activeTab === 'preview'
                ? 'border-blue-600 text-blue-600 font-medium'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Preview
          </button>
          <button
            onClick={() => setActiveTab('raw')}
            className={`py-3 px-4 border-b-2 transition ${
              activeTab === 'raw'
                ? 'border-blue-600 text-blue-600 font-medium'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Raw Content
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-6 py-6 bg-gray-50">
          {activeTab === 'preview' ? (
            <div className="bg-white rounded-lg shadow-sm p-8 max-w-none">
              <div 
                className="prose prose-lg max-w-none"
                style={{ color: '#1f2937' }}
                dangerouslySetInnerHTML={{ __html: formatContent(content.content) }} 
              />
              
              {content.metadata && Object.keys(content.metadata).length > 0 && (
                <div className="mt-8 p-6 bg-blue-50 border border-blue-200 rounded-lg">
                  <h3 className="text-lg font-semibold mb-4 text-gray-900">Metadata</h3>
                  <dl className="grid grid-cols-2 gap-4 text-sm">
                    {Object.entries(content.metadata).map(([key, value]) => (
                      <div key={key} className="flex flex-col">
                        <dt className="font-medium text-gray-700 mb-1">{key}:</dt>
                        <dd className="text-gray-600">{String(value)}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-lg shadow-sm p-6">
              <pre className="text-sm text-gray-900 whitespace-pre-wrap font-mono leading-relaxed">
                {content.content}
              </pre>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="border-t px-6 py-4 flex justify-end gap-3">
          <button
            onClick={onCancel}
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
            disabled={saving}
          >
            Cancel
          </button>
          <button
            onClick={onEdit}
            className="px-6 py-2 border border-blue-600 text-blue-600 rounded-lg hover:bg-blue-50"
            disabled={saving}
          >
            Edit
          </button>
          <button
            onClick={onSave}
            disabled={saving}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {saving ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Saving...
              </>
            ) : (
              'Save Content'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
