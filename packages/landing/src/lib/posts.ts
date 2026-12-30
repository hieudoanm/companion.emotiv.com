import fs from 'node:fs';
import path from 'node:path';

export interface PostMeta {
  slug: string;
  title: string;
  date: string;
  description: string;
  readingTime: number;
}

export interface Post extends PostMeta {
  content: string;
}

const BLOG_DIR = path.join(process.cwd(), 'blog');
const WORDS_PER_MINUTE = 200;

interface Frontmatter {
  title?: string;
  date?: string;
  description?: string;
}

function parseFrontmatter(raw: string): { meta: Frontmatter; body: string } {
  const match = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!match) {
    return { meta: {}, body: raw };
  }
  const meta: Frontmatter = {};
  for (const line of match[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z_]+):\s*(.*)$/);
    if (!kv) continue;
    const [, key, value] = kv;
    const unquoted = value.trim().replace(/^['"]|['"]$/g, '');
    if (key === 'title') meta.title = unquoted;
    else if (key === 'date') meta.date = unquoted;
    else if (key === 'description') meta.description = unquoted;
  }
  return { meta, body: match[2] };
}

function firstHeading(body: string): string | undefined {
  return body.match(/^#\s+(.+)$/m)?.[1].trim();
}

function firstParagraph(body: string): string | undefined {
  for (const block of body.split(/\r?\n\r?\n/)) {
    const text = block
      .split(/\r?\n/)
      .filter(
        (l) => !l.startsWith('#') && !l.startsWith('>') && !l.startsWith('- ')
      )
      .join(' ')
      .trim();
    if (text) return text.slice(0, 160);
  }
  return undefined;
}

function wordCount(markdown: string): number {
  return markdown.split(/\s+/).filter(Boolean).length;
}

function toPost(file: string): Post | null {
  const slug = file.replace(/\.md$/, '');
  const raw = fs.readFileSync(path.join(BLOG_DIR, file), 'utf8');
  const { meta, body } = parseFrontmatter(raw);
  const words = wordCount(body);
  if (words < 50) return null; // skip stubs/placeholders
  return {
    slug,
    title: meta.title ?? firstHeading(body) ?? slug,
    date: meta.date ?? '',
    description: meta.description ?? firstParagraph(body) ?? '',
    readingTime: Math.max(1, Math.round(words / WORDS_PER_MINUTE)),
    content: body,
  };
}

export function getPosts(): PostMeta[] {
  if (!fs.existsSync(BLOG_DIR)) return [];
  return fs
    .readdirSync(BLOG_DIR)
    .filter((f) => f.endsWith('.md'))
    .map(toPost)
    .filter((p): p is Post => p !== null)
    .sort((a, b) => b.date.localeCompare(a.date))
    .map((post) => {
      const meta: Partial<Post> = { ...post };
      delete meta.content;
      return meta as PostMeta;
    });
}

export function getPost(slug: string): Post | undefined {
  const file = `${slug}.md`;
  if (!fs.existsSync(path.join(BLOG_DIR, file))) return undefined;
  return toPost(file) ?? undefined;
}
