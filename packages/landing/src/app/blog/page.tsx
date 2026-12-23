import type { Metadata } from 'next';
import Link from 'next/link';
import type { FC } from 'react';
import { PiArrowRight, PiClock } from 'react-icons/pi';
import { getPosts } from '@/lib/posts';

export const metadata: Metadata = {
  title: 'Blog — Emotive EEG',
  description:
    'Notes on EEG neurofeedback, attention and flow research, and the Emotiv NeuroDiscovery Grant.'
};

const BlogIndexPage: FC = () => {
  const posts = getPosts();
  return (
    <section className="pt-20 pb-16">
      <div className="mx-auto w-full max-w-6xl px-5">
        <h1 className="text-base-content m-0 text-3xl font-bold tracking-tight text-balance md:text-4xl">
          Blog
        </h1>
        <p className="text-base-content/60 mt-3 max-w-xl">
          Research notes on EEG neurofeedback, attention and flow, and the
          Emotiv NeuroDiscovery Grant.
        </p>
        {posts.length === 0 ? (
          <p className="text-base-content/50 mt-10">No posts yet.</p>
        ) : (
          <ul className="mt-10 flex flex-col gap-4">
            {posts.map((post) => (
              <li key={post.slug}>
                <Link
                  href={`/blog/${post.slug}`}
                  className="group border-base-content/10 hover:border-primary/40 bg-base-200/50 block rounded-box border p-6 transition-colors"
                >
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
                    {post.date && (
                      <time
                        dateTime={post.date}
                        className="text-base-content/50"
                      >
                        {post.date}
                      </time>
                    )}
                    <span className="text-base-content/50 inline-flex items-center gap-1">
                      <PiClock className="h-3.5 w-3.5" />
                      {post.readingTime} min read
                    </span>
                  </div>
                  <h2 className="text-base-content group-hover:text-primary mt-2 text-xl font-semibold">
                    {post.title}
                  </h2>
                  {post.description && (
                    <p className="text-base-content/60 mt-2 line-clamp-2">
                      {post.description}
                    </p>
                  )}
                  <span className="text-primary mt-3 inline-flex items-center gap-1 text-sm font-semibold">
                    Read post
                    <PiArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
};

export default BlogIndexPage;
