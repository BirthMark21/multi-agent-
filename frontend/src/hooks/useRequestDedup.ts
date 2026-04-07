/**
 * Hook for deduplicating identical API requests
 * Prevents multiple identical requests from being sent simultaneously
 */
import { useEffect, useRef, useState } from 'react';

interface RequestCache {
  [key: string]: {
    promise: Promise<any>;
    timestamp: number;
  };
}

const requestCache: RequestCache = {};
const REQUEST_CACHE_TTL = 5 * 60 * 1000; // 5 minutes

/**
 * Generate cache key from URL and options
 */
function generateCacheKey(url: string, options?: any): string {
  const optionsStr = options ? JSON.stringify(options) : '';
  return `${url}:${optionsStr}`;
}

/**
 * Hook to deduplicate API requests
 * @param url - API endpoint URL
 * @param options - Fetch options
 * @param enabled - Whether to enable the hook
 */
export function useRequestDedup<T>(
  url: string,
  options?: RequestInit,
  enabled: boolean = true
): {
  data: T | null;
  loading: boolean;
  error: Error | null;
} {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const cacheKeyRef = useRef(generateCacheKey(url, options));

  useEffect(() => {
    if (!enabled) return;

    const cacheKey = cacheKeyRef.current;
    const now = Date.now();

    // Check if request is already in flight
    if (requestCache[cacheKey]) {
      const cached = requestCache[cacheKey];
      
      // If cache is still fresh, use it
      if (now - cached.timestamp < REQUEST_CACHE_TTL) {
        setLoading(true);
        cached.promise
          .then((result) => {
            setData(result);
            setLoading(false);
          })
          .catch((err) => {
            setError(err);
            setLoading(false);
          });
        return;
      } else {
        // Cache expired, remove it
        delete requestCache[cacheKey];
      }
    }

    // Make new request
    setLoading(true);
    const promise = fetch(url, options)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((result) => {
        setData(result);
        setError(null);
        return result;
      })
      .catch((err) => {
        setError(err);
        throw err;
      })
      .finally(() => {
        setLoading(false);
        // Clean up cache entry after TTL
        setTimeout(() => {
          delete requestCache[cacheKey];
        }, REQUEST_CACHE_TTL);
      });

    // Store in cache
    requestCache[cacheKey] = {
      promise,
      timestamp: now,
    };
  }, [url, options, enabled]);

  return { data, loading, error };
}

/**
 * Clear request cache
 */
export function clearRequestCache(): void {
  Object.keys(requestCache).forEach((key) => {
    delete requestCache[key];
  });
}

/**
 * Clear specific cache entry
 */
export function clearRequestCacheEntry(url: string, options?: any): void {
  const cacheKey = generateCacheKey(url, options);
  delete requestCache[cacheKey];
}
