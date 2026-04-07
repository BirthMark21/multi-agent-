'use client';

import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/authStore';

const PUBLIC_ROUTES = ['/login', '/register'];

export default function Navigation() {
  const pathname = usePathname();
  const router = useRouter();
  const { isAuthenticated, user, logout } = useAuthStore();

  // Don't show navigation on public routes
  if (PUBLIC_ROUTES.includes(pathname)) {
    return null;
  }

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <nav className="border-b border-gray-200 bg-white px-6 py-3 flex items-center justify-between">
      <a href="/" className="font-semibold text-blue-600 text-lg">
        ContentAI
      </a>
      
      {isAuthenticated && (
        <>
          <div className="flex gap-5 text-sm flex-wrap">
            <a href="/" className="text-gray-600 hover:text-blue-600">Home</a>
            <a href="/reports" className="text-gray-600 hover:text-blue-600">Research</a>
            <a href="/content" className="text-gray-600 hover:text-blue-600">Content</a>
            <a href="/video" className="text-gray-600 hover:text-blue-600">Video</a>
            <a href="/podcast" className="text-gray-600 hover:text-blue-600">Podcast</a>
            <a href="/calendar" className="text-gray-600 hover:text-blue-600">Calendar</a>
            <a href="/publish" className="text-gray-600 hover:text-blue-600">Publish</a>
            <a href="/templates" className="text-gray-600 hover:text-blue-600">Templates</a>
            <a href="/analytics" className="text-gray-600 hover:text-blue-600">Analytics</a>
            <a href="/brand-voice" className="text-gray-600 hover:text-blue-600">Brand Voice</a>
          </div>

          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">{user?.email}</span>
            <button
              onClick={handleLogout}
              className="text-sm text-gray-600 hover:text-red-600"
            >
              Logout
            </button>
          </div>
        </>
      )}
    </nav>
  );
}
