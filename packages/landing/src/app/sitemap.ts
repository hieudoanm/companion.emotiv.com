import type { MetadataRoute } from 'next';
import { getPosts } from '@/lib/posts';

export const dynamic = 'force-static';

const SITE_URL = 'https://hieudoanm.github.io/companion.emotiv.com/';

const sitemap = (): MetadataRoute.Sitemap => [
  { url: `${SITE_URL}`, changeFrequency: 'weekly', priority: 1 },
  { url: `${SITE_URL}blog/`, changeFrequency: 'weekly', priority: 0.8 },
  ...getPosts().map((post) => ({
    url: `${SITE_URL}blog/${post.slug}/`,
    lastModified: new Date(`${post.date}T00:00:00Z`),
    changeFrequency: 'monthly' as const,
    priority: 0.6,
  })),
];

export default sitemap;
