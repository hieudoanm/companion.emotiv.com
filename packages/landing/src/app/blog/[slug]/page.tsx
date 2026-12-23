import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { marked } from 'marked';
import type { FC } from 'react';
import { PiArrowLeft } from 'react-icons/pi';
import { getPost, getPosts } from '@/lib/posts';

interface PostPageProps {
  params: Promise<{ slug: string }>;
}

export function generateStaticParams() {
  return getPosts().map((post) => ({ slug: post.slug }));
}

export async function generateMetadata({
  params
}: PostPageProps): Promise<Metadata> {
  const { slug } = await params;
  const post = getPost(slug);
  if (!post) return {};
  return {
    title: `${post.title} — Emotive EEG`,
    description: post.description
  };
}

const PostPage: FC<PostPageProps> = async ({ params }) => {
  const { slug } = await params;
  const post = getPost(slug);
  if (!post) notFound();
  const html = await marked.parse(post.content);
  return (
    <article className="pt-20 pb-16">
      <div className="mx-auto w-full max-w-3xl px-5">
        <Link
          href="/blog"
          className="text-base-content/60 hover:text-primary inline-flex items-center gap-1.5 text-sm font-semibold transition-colors"
        >
          <PiArrowLeft className="h-4 w-4" />
          All posts
        </Link>
        <header className="mt-6">
          <h1 className="text-base-content m-0 text-3xl leading-tight font-bold tracking-tight text-balance md:text-4xl">
            {post.title}
          </h1>
          <div className="text-base-content/50 mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
            {post.date && <time dateTime={post.date}>{post.date}</time>}
            <span>{post.readingTime} min read</span>
          </div>
        </header>
        <div
          className="prose prose-neutral mt-8 max-w-none"
          dangerouslySetInnerHTML={{ __html: html }}
        />
      </div>
    </article>
  );
};

export default PostPage;
