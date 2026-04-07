/**
 * Dynamic imports for code splitting
 * Reduces initial bundle size by lazy-loading components
 */
import dynamic from 'next/dynamic';
import React, { ReactNode } from 'react';

// Skeleton loader component
const Skeleton = (): ReactNode => (
  <div className="animate-pulse space-y-4">
    <div className="h-12 bg-gray-200 rounded"></div>
    <div className="h-64 bg-gray-200 rounded"></div>
  </div>
);

// Content components
export const ContentEditor = dynamic(
  () => import('@/components/ContentEditor'),
  {
    loading: () => <Skeleton />,
    ssr: false,
  }
);

// Analytics components
export const AnalyticsChart = dynamic(
  () => import('@/components/AnalyticsChart'),
  {
    loading: () => <Skeleton />,
    ssr: false,
  }
);

// Brand components
export const BrandVoiceTrainer = dynamic(
  () => import('@/components/BrandVoiceTrainer'),
  {
    loading: () => <Skeleton />,
    ssr: false,
  }
);

// SEO components
export const SEOPanel = dynamic(
  () => import('@/components/SEOPanel'),
  {
    loading: () => <Skeleton />,
    ssr: false,
  }
);
