'use client';

import { useState } from 'react';
import { apiClient } from '@/lib/api';
import { useToast, ToastContainer } from './Toast';
import { LoadingBar } from './LoadingSpinner';
import { ContentPreview } from './ContentPreview';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  taskId?: string;
}

const AVAILABLE_FORMATS = [
  // Social Media
  { id: 'social_twitter', name: 'Twitter Thread', icon: '🐦', category: 'Social Media' },
  { id: 'social_linkedin', name: 'LinkedIn Post', icon: '💼', category: 'Social Media' },
  { id: 'social_instagram', name: 'Instagram Caption', icon: '📸', category: 'Social Media' },
  { id: 'social_facebook', name: 'Facebook Post', icon: '👥', category: 'Social Media' },
  
  // Long-form Content
  { id: 'blog', name: 'Blog Post', icon: '📝', category: 'Long-form' },
  { id: 'newsletter', name: 'Email Newsletter', icon: '📧', category: 'Long-form' },
  { id: 'landing_page', name: 'Landing Page', icon: '🌐', category: 'Long-form' },
  
  // Video & Audio
  { id: 'video_script', name: 'Video Script', icon: '🎥', category: 'Video & Audio' },
  { id: 'podcast', name: 'Podcast Script', icon: '🎙️', category: 'Video & Audio' },
  
  // Business
  { id: 'presentation', name: 'Presentation', icon: '📊', category: 'Business' },
  { id: 'ad_copy_google', name: 'Google Ads', icon: '🎯', category: 'Advertising' },
  { id: 'ad_copy_facebook', name: 'Facebook Ads', icon: '📱', category: 'Advertising' },
  { id: 'ad_copy_linkedin', name: 'LinkedIn Ads', icon: '💡', category: 'Advertising' },
];

export default function ChatInterface() {
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const [showFormats, setShowFormats] = useState(false);
  const [generatedContent, setGeneratedContent] = useState<any>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [saving, setSaving] = useState(false);
  
  const { toasts, addToast, removeToast, success, error: showError, info } = useToast();

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || loading) return;

    setMessages(prev => [...prev, { role: 'user', content: prompt }]);
    const query = prompt;
    setPrompt('');
    setLoading(true);

    try {
      // Start research - now returns result immediately
      info('Researching...');
      setMessages(prev => [...prev, { role: 'assistant', content: '🔍 Researching...' }]);
      
      const response = await apiClient.startResearch(query, 'quick');
      
      // Check if we got an immediate result
      if (response.status === 'completed' && response.result) {
        // Display the research result
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: `✅ Research complete!\n\n${response.result}\n\nNow choose a format to generate content:` 
        }]);
        setCurrentTaskId(response.task_id);
        setShowFormats(true);
        success('Research complete! Choose a format to generate content.');
      } else {
        // Fallback to polling if needed
        setMessages(prev => [...prev, { role: 'assistant', content: '⏳ Researching... This may take a minute.' }]);
        await pollResearch(response.task_id);
        setCurrentTaskId(response.task_id);
        setShowFormats(true);
        success('Research complete! Choose a format to generate content.');
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: '✅ Research complete! Now choose a format to generate content:',
          taskId: response.task_id 
        }]);
      }
    } catch (err: any) {
      showError(err.message || 'Research failed. Please try again.');
      setMessages(prev => [...prev, { role: 'assistant', content: `❌ Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  const pollResearch = async (taskId: string) => {
    // Poll for up to 5 minutes (150 attempts x 2 seconds = 300 seconds)
    for (let i = 0; i < 150; i++) {
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      try {
        const status = await apiClient.getResearchStatus(taskId);
        
        if (status.status === 'completed') return;
        if (status.status === 'failed') throw new Error(status.error_message || 'Research failed');
        
        // Update progress message every 10 polls
        if (i % 10 === 0 && i > 0) {
          const elapsed = Math.floor((i * 2) / 60);
          setMessages(prev => {
            const newMessages = [...prev];
            newMessages[newMessages.length - 1] = {
              role: 'assistant',
              content: `⏳ Still researching... (${elapsed} min elapsed)`
            };
            return newMessages;
          });
        }
      } catch (err) {
        // If polling fails, continue trying
        console.warn('Poll attempt failed:', err);
      }
    }
    throw new Error('Research timeout - taking longer than expected');
  };

  const generateContent = async (format: string) => {
    if (!currentTaskId) return;
    
    setLoading(true);
    info(`Generating ${format.replace('_', ' ')}...`);
    setMessages(prev => [...prev, { 
      role: 'assistant', 
      content: `🎨 Generating ${format.replace('_', ' ')}...` 
    }]);

    try {
      const result = await apiClient.generateContent(format, '', {
        research_task_id: currentTaskId,
        tone: 'professional'
      });

      setGeneratedContent(result);
      setShowPreview(true);
      success('Content generated! Review before saving.');
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `✅ Content generated! Preview your content.` 
      }]);
      setShowFormats(false);
    } catch (err: any) {
      showError(err.message || 'Content generation failed. Please try again.');
      setMessages(prev => [...prev, { role: 'assistant', content: `❌ Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveContent = async () => {
    if (!generatedContent) return;
    
    setSaving(true);
    try {
      // Content is already saved from generation, just close preview
      success('Content saved successfully!');
      setShowPreview(false);
      setGeneratedContent(null);
      setCurrentTaskId(null);
    } catch (err: any) {
      showError(err.message || 'Failed to save content.');
    } finally {
      setSaving(false);
    }
  };

  const handleEditContent = () => {
    setShowPreview(false);
    setShowFormats(true);
  };

  return (
    <div className="flex flex-col h-full max-w-4xl mx-auto">
      <ToastContainer toasts={toasts} onRemove={removeToast} />
      
      {/* Messages Area - ChatGPT Style */}
      <div className="flex-1 overflow-y-auto mb-4 space-y-6 px-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center py-12">
            <h1 className="text-4xl font-bold text-white mb-4">Multi-Agent Research Platform</h1>
            <p className="text-gray-400 text-lg mb-8">Research any topic and generate content in 13 formats</p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-3xl">
              <div className="bg-gray-800/50 rounded-lg p-4 hover:bg-gray-800 transition-colors cursor-pointer">
                <div className="text-2xl mb-2">🔍</div>
                <div className="text-sm text-gray-300">Research any topic with AI agents</div>
              </div>
              <div className="bg-gray-800/50 rounded-lg p-4 hover:bg-gray-800 transition-colors cursor-pointer">
                <div className="text-2xl mb-2">✍️</div>
                <div className="text-sm text-gray-300">Generate content in multiple formats</div>
              </div>
              <div className="bg-gray-800/50 rounded-lg p-4 hover:bg-gray-800 transition-colors cursor-pointer">
                <div className="text-2xl mb-2">🚀</div>
                <div className="text-sm text-gray-300">Publish to your platforms</div>
              </div>
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => (
              <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`flex gap-3 max-w-3xl ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                  {/* Avatar */}
                  <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold ${
                    msg.role === 'user' 
                      ? 'bg-blue-600 text-white' 
                      : 'bg-green-600 text-white'
                  }`}>
                    {msg.role === 'user' ? 'Y' : 'AI'}
                  </div>
                  
                  {/* Message Content */}
                  <div className={`flex-1 ${msg.role === 'user' ? 'text-right' : 'text-left'}`}>
                    <div className={`inline-block px-4 py-3 rounded-2xl ${
                      msg.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-800 text-gray-100'
                    }`}>
                      <div className="whitespace-pre-wrap">{msg.content}</div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
            
            {/* Loading indicator */}
            {loading && (
              <div className="flex justify-start">
                <div className="flex gap-3 max-w-3xl">
                  <div className="flex-shrink-0 w-8 h-8 rounded-full bg-green-600 text-white flex items-center justify-center text-sm font-semibold">
                    AI
                  </div>
                  <div className="flex-1">
                    <div className="inline-block px-4 py-3 rounded-2xl bg-gray-800">
                      <div className="flex items-center gap-2">
                        <div className="flex gap-1">
                          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                        </div>
                        <span className="text-gray-400 text-sm">Thinking...</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Content Preview Modal */}
      {showPreview && generatedContent && (
        <ContentPreview
          content={generatedContent}
          onSave={handleSaveContent}
          onEdit={handleEditContent}
          onCancel={() => setShowPreview(false)}
          saving={saving}
        />
      )}

      {/* Format Selection */}
      {showFormats && !loading && (
        <div className="mb-6 bg-gray-800 border border-gray-700 rounded-lg p-6">
          <h3 className="text-white font-semibold mb-4">Choose Content Format:</h3>
          
          {/* Group formats by category */}
          {['Social Media', 'Long-form', 'Video & Audio', 'Business', 'Advertising'].map(category => {
            const formats = AVAILABLE_FORMATS.filter(f => f.category === category);
            if (formats.length === 0) return null;
            
            return (
              <div key={category} className="mb-6 last:mb-0">
                <h4 className="text-gray-400 text-sm font-medium mb-3">{category}</h4>
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                  {formats.map(format => (
                    <button
                      key={format.id}
                      onClick={() => generateContent(format.id)}
                      className="p-4 bg-gray-700 hover:bg-gray-600 rounded-lg transition-colors text-left group"
                    >
                      <div className="text-2xl mb-2">{format.icon}</div>
                      <div className="text-white text-sm font-medium group-hover:text-blue-400 transition-colors">
                        {format.name}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Input Form - Fixed at bottom, ChatGPT style */}
      <div className="sticky bottom-0 bg-gray-900 pt-4 pb-6 px-4">
        <form onSubmit={handleResearch} className="max-w-4xl mx-auto">
          <div className="relative bg-gray-800 rounded-2xl border border-gray-700 shadow-xl hover:border-gray-600 transition-colors">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="What topic do you want to research and create content about?"
              className="w-full bg-transparent text-white placeholder-gray-500 outline-none text-base px-6 py-4 pr-24"
              disabled={loading}
            />
            
            <button
              type="submit"
              disabled={loading || !prompt.trim()}
              className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-xl transition-colors"
            >
              {loading ? (
                <div className="w-6 h-6 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
                </svg>
              )}
            </button>
          </div>
          
          {/* Hints */}
          {messages.length === 0 && (
            <div className="mt-3 text-center">
              <p className="text-gray-500 text-sm">
                Try: "artificial intelligence trends" • "climate change solutions" • "healthy eating tips"
              </p>
            </div>
          )}
        </form>
      </div>
    </div>
  );
}
