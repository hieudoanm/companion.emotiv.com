import { describe, expect, it, vi } from 'vitest';

const words = (n: number) => Array.from({ length: n }, () => 'word').join(' ');

vi.mock('node:fs', async () => {
  const files: Record<string, string> = {
    '/mock/blog/full.md': `---\ntitle: 'Full Title'\ndate: 2024-01-01\ndescription: "Quoted desc"\n---\n\n${words(300)}\n`,
    '/mock/blog/heading.md': `# Heading Title\n\n${words(200)}\n`,
    '/mock/blog/plain.md': `${words(120)}\n\nsecond paragraph here\n`,
    '/mock/blog/stub.md': 'too short',
    '/mock/blog/skipped.txt': 'not markdown',
    '/mock/blog/broken.md': `---\nno end marker\n${words(100)}`,
    '/mock/blog/meta-weird.md': `---\nunknown: x\nbad line without colon\n---\n# H\n\n${words(100)}`,
  };
  return {
    default: {
      existsSync: (p: string) => p === '/mock/blog' || p in files,
      readdirSync: () => Object.keys(files).map((f) => f.split('/').pop()),
      readFileSync: (p: string) => {
        if (!(p in files)) throw new Error(`ENOENT ${p}`);
        return files[p];
      },
    },
    existsSync: (p: string) => p === '/mock/blog' || p in files,
    readdirSync: () => Object.keys(files).map((f) => f.split('/').pop()),
    readFileSync: (p: string) => {
      if (!(p in files)) throw new Error(`ENOENT ${p}`);
      return files[p];
    },
  };
});

describe('posts edge branches', () => {
  it('parses frontmatter variants and fallbacks', async () => {
    vi.resetModules();
    vi.spyOn(process, 'cwd').mockReturnValue('/mock');
    const mod = await import('../posts');
    const posts = mod.getPosts();
    const bySlug = Object.fromEntries(posts.map((p) => [p.slug, p]));

    // full frontmatter wins
    expect(bySlug['full'].title).toBe('Full Title');
    expect(bySlug['full'].description).toBe('Quoted desc');
    // heading fallback
    expect(bySlug['heading'].title).toBe('Heading Title');
    // first-paragraph description fallback
    expect(bySlug['plain'].description.length).toBeGreaterThan(0);
    // stub under 50 words excluded
    expect(bySlug['stub']).toBeUndefined();
    // non-md excluded
    expect(bySlug['skipped']).toBeUndefined();
    // sorted desc by date — full (2024-01-01) before undated
    expect(posts[0].slug).toBe('full');
    // reading time at least 1
    expect(bySlug['heading'].readingTime).toBeGreaterThanOrEqual(1);
    // no content key in meta list
    expect('content' in posts[0]).toBe(false);
  });

  it('getPost returns undefined for missing files and null posts', async () => {
    vi.resetModules();
    vi.spyOn(process, 'cwd').mockReturnValue('/mock');
    const mod = await import('../posts');
    expect(mod.getPost('missing')).toBeUndefined();
    expect(mod.getPost('stub')).toBeUndefined();
    const full = mod.getPost('full');
    expect(full?.content.length).toBeGreaterThan(0);
  });

  it('returns empty list when blog dir absent', async () => {
    vi.resetModules();
    vi.spyOn(process, 'cwd').mockReturnValue('/nowhere');
    const mod = await import('../posts');
    expect(mod.getPosts()).toEqual([]);
  });
});
