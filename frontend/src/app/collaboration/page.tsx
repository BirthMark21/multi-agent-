'use client';

import { useState, useEffect } from 'react';
import { useToast, ToastContainer } from '@/components/Toast';
import { LoadingSpinner } from '@/components/LoadingSpinner';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface Collaboration {
  id: string;
  content_id: string;
  content_title: string;
  user_email: string;
  permission: string;
  created_at: string;
}

interface ContentItem {
  id: string;
  title: string;
  content_type: string;
}

export default function CollaborationPage() {
  const [collaborations, setCollaborations] = useState<Collaboration[]>([]);
  const [content, setContent] = useState<ContentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [selectedContent, setSelectedContent] = useState('');
  const [collaboratorEmail, setCollaboratorEmail] = useState('');
  const [permission, setPermission] = useState('view');
  const [adding, setAdding] = useState(false);

  const { toasts, removeToast, success, error } = useToast();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      
      // Load collaborations
      const collabRes = await fetch(`${API_URL}/api/v1/collaboration`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const collabData = await collabRes.json();
      setCollaborations(collabData.collaborations || []);

      // Load content
      const contentRes = await fetch(`${API_URL}/api/v1/content`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const contentData = await contentRes.json();
      setContent(contentData.content || []);
    } catch (err) {
      error('Failed to load collaboration data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAddCollaborator = async () => {
    if (!selectedContent || !collaboratorEmail) {
      error('Please select content and enter email');
      return;
    }

    setAdding(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_URL}/api/v1/collaboration/${selectedContent}/add`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          user_email: collaboratorEmail,
          permission,
        }),
      });

      if (response.ok) {
        success('Collaborator added successfully!');
        setShowAddModal(false);
        setSelectedContent('');
        setCollaboratorEmail('');
        setPermission('view');
        await loadData();
      } else {
        const data = await response.json();
        error(data.detail || 'Failed to add collaborator');
      }
    } catch (err) {
      error('Failed to add collaborator');
      console.error(err);
    } finally {
      setAdding(false);
    }
  };

  const handleRemoveCollaborator = async (collabId: string) => {
    if (!confirm('Remove this collaborator?')) return;

    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_URL}/api/v1/collaboration/${collabId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.ok) {
        success('Collaborator removed');
        await loadData();
      } else {
        error('Failed to remove collaborator');
      }
    } catch (err) {
      error('Failed to remove collaborator');
      console.error(err);
    }
  };

  const handleUpdatePermission = async (collabId: string, newPermission: string) => {
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_URL}/api/v1/collaboration/${collabId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ permission: newPermission }),
      });

      if (response.ok) {
        success('Permission updated');
        await loadData();
      } else {
        error('Failed to update permission');
      }
    } catch (err) {
      error('Failed to update permission');
      console.error(err);
    }
  };

  // Group collaborations by content
  const groupedCollabs = collaborations.reduce((acc, collab) => {
    if (!acc[collab.content_id]) {
      acc[collab.content_id] = {
        title: collab.content_title,
        collaborators: [],
      };
    }
    acc[collab.content_id].collaborators.push(collab);
    return acc;
  }, {} as Record<string, { title: string; collaborators: Collaboration[] }>);

  return (
    <div className="p-8">
      <ToastContainer toasts={toasts} onRemove={removeToast} />
      
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold">Team Collaboration</h1>
            <p className="text-gray-600 mt-2">Share content with team members and manage permissions</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 flex items-center gap-2"
          >
            <span>+</span>
            Add Collaborator
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-12">
            <LoadingSpinner size="lg" message="Loading collaborations..." />
          </div>
        ) : Object.keys(groupedCollabs).length === 0 ? (
          <div className="text-center py-12 bg-gray-50 rounded-lg">
            <div className="text-6xl mb-4">👥</div>
            <h3 className="text-xl font-semibold mb-2">No collaborations yet</h3>
            <p className="text-gray-600 mb-6">Start sharing your content with team members</p>
            <button
              onClick={() => setShowAddModal(true)}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              Add First Collaborator
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            {Object.entries(groupedCollabs).map(([contentId, data]) => (
              <div key={contentId} className="bg-white border rounded-lg overflow-hidden">
                <div className="bg-gray-50 px-6 py-4 border-b">
                  <h3 className="font-semibold text-lg">{data.title}</h3>
                  <p className="text-sm text-gray-500 mt-1">
                    {data.collaborators.length} collaborator{data.collaborators.length !== 1 ? 's' : ''}
                  </p>
                </div>
                
                <div className="divide-y">
                  {data.collaborators.map((collab) => (
                    <div key={collab.id} className="px-6 py-4 flex items-center justify-between hover:bg-gray-50">
                      <div className="flex items-center gap-4">
                        <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                          <span className="text-blue-600 font-semibold">
                            {collab.user_email.charAt(0).toUpperCase()}
                          </span>
                        </div>
                        <div>
                          <div className="font-medium">{collab.user_email}</div>
                          <div className="text-sm text-gray-500">
                            Added {new Date(collab.created_at).toLocaleDateString()}
                          </div>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-3">
                        <select
                          value={collab.permission}
                          onChange={(e) => handleUpdatePermission(collab.id, e.target.value)}
                          className="px-3 py-1 border rounded text-sm"
                        >
                          <option value="view">View Only</option>
                          <option value="edit">Can Edit</option>
                          <option value="admin">Admin</option>
                        </select>
                        
                        <button
                          onClick={() => handleRemoveCollaborator(collab.id)}
                          className="px-3 py-1 text-sm text-red-600 border border-red-600 rounded hover:bg-red-50"
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Add Collaborator Modal */}
        {showAddModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 max-w-md w-full">
              <h3 className="text-xl font-semibold mb-4">Add Collaborator</h3>
              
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
                        {item.title} ({item.content_type})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Collaborator Email</label>
                  <input
                    type="email"
                    value={collaboratorEmail}
                    onChange={(e) => setCollaboratorEmail(e.target.value)}
                    placeholder="colleague@example.com"
                    className="w-full px-4 py-2 border rounded-lg"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Permission Level</label>
                  <select
                    value={permission}
                    onChange={(e) => setPermission(e.target.value)}
                    className="w-full px-4 py-2 border rounded-lg"
                  >
                    <option value="view">View Only</option>
                    <option value="edit">Can Edit</option>
                    <option value="admin">Admin</option>
                  </select>
                  <p className="text-xs text-gray-500 mt-1">
                    {permission === 'view' && 'Can view content only'}
                    {permission === 'edit' && 'Can view and edit content'}
                    {permission === 'admin' && 'Can view, edit, and manage collaborators'}
                  </p>
                </div>

                <div className="flex gap-2 pt-4">
                  <button
                    onClick={handleAddCollaborator}
                    disabled={adding || !selectedContent || !collaboratorEmail}
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
                  >
                    {adding ? 'Adding...' : 'Add Collaborator'}
                  </button>
                  <button
                    onClick={() => {
                      setShowAddModal(false);
                      setSelectedContent('');
                      setCollaboratorEmail('');
                      setPermission('view');
                    }}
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
