import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import type { FC, ReactNode } from 'react';
import Footer from '@/components/molecules/Footer';
import Navbar from '@/components/molecules/Navbar';
import './globals.css';

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('emotive-eeg-theme');if(!t){t='emotive-eeg-dark';}document.documentElement.setAttribute('data-theme',t);}catch(e){}})();`;

const inter = Inter({ subsets: ['latin'] });
const GITHUB = 'https://github.com/hieudoanm/emotive.eeg';
const LOGO =
  process.env.NODE_ENV === 'production' ? '/emotive.eeg/logo.svg' : '/logo.svg';

const NAV_LINKS = [
  { label: 'Demo', href: '/#demo' },
  { label: 'Proposal', href: '/#proposal' },
  { label: 'Method', href: '/#method' },
  { label: 'Roadmap', href: '/#roadmap' },
  { label: 'Blog', href: '/blog' },
];

export const metadata: Metadata = {
  metadataBase: new URL('https://hieudoanm.github.io/emotive.eeg/'),
  title: 'Emotive EEG — Attention & Flow Neurofeedback',
  description:
    'A real-time EEG neurofeedback and visualization prototype for attention and flow regulation, prepared for the Emotiv NeuroDiscovery Grant.',
  keywords: [
    'EEG',
    'neurofeedback',
    'Emotiv',
    'attention',
    'flow',
    'brain computer interface',
    'Qt',
    'Python',
  ],
  openGraph: {
    siteName: 'Emotive EEG',
    type: 'website',
    title: 'Emotive EEG — Attention & Flow Neurofeedback',
    description:
      'Real-time EEG neurofeedback and visualization for attention and flow regulation.',
    url: 'https://hieudoanm.github.io/emotive.eeg/',
    images: ['/og.png'],
  },
  twitter: { card: 'summary_large_image', images: ['/og.png'] },
};

interface RootLayoutProps {
  children: ReactNode;
}

const RootLayout: FC<RootLayoutProps> = ({ children }) => (
  <html
    lang="en"
    data-theme="emotive-eeg-dark"
    suppressHydrationWarning
    className={`scroll-smooth antialiased motion-reduce:scroll-auto ${inter.className}`}>
    <body className="bg-base-100 text-base-content m-0 leading-relaxed">
      <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      <Navbar
        name="emotive.eeg"
        logoSrc={LOGO}
        links={NAV_LINKS}
        githubUrl={GITHUB}
      />
      {children}
      <Footer
        name="emotive.eeg"
        tagline="Real-time EEG neurofeedback · Research prototype"
        githubUrl={GITHUB}
      />
    </body>
  </html>
);

export default RootLayout;
