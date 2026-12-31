import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import type { FC, ReactNode } from 'react';
import Footer from '@/components/molecules/Footer';
import Navbar from '@/components/molecules/Navbar';
import './globals.css';

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('open-emotiv-theme');if(!t){t='open-emotiv-dark';}document.documentElement.setAttribute('data-theme',t);}catch(e){}})();`;

const inter = Inter({ subsets: ['latin'] });
const GITHUB = 'https://github.com/hieudoanm/companion.emotiv.com';
const LOGO =
  process.env.NODE_ENV === 'production'
    ? '/companion.emotiv.com/logo.svg'
    : '/logo.svg';

const NAV_LINKS = [
  { label: 'Demo', href: '/#demo' },
  { label: 'Platform', href: '/#platform' },
  { label: 'Method', href: '/#method' },
  { label: 'Roadmap', href: '/#roadmap' },
  { label: 'Blog', href: '/blog' },
];

const JSON_LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'WebSite',
      name: 'Emotiv Companion',
      url: 'https://hieudoanm.github.io/companion.emotiv.com/',
      description:
        'A free and open-source, local-first EEG recording, experiment, visualization, insight, API, OSC, and LSL platform for Emotiv-compatible research.',
    },
    {
      '@type': 'SoftwareApplication',
      name: 'Emotiv Companion',
      applicationCategory: 'DeveloperApplication',
      operatingSystem: 'Any',
      description:
        'A free and open-source, local-first EEG recording, experiment, visualization, insight, API, OSC, and LSL platform for Emotiv-compatible research.',
      url: 'https://hieudoanm.github.io/companion.emotiv.com/',
      offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
    },
  ],
};

export const metadata: Metadata = {
  metadataBase: new URL('https://hieudoanm.github.io/companion.emotiv.com/'),
  title: 'Emotiv Companion — Open EEG workstation',
  description:
    'A free and open-source, local-first EEG recording, experiment, visualization, insight, API, OSC, and LSL platform for Emotiv-compatible research.',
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
    siteName: 'Emotiv Companion',
    type: 'website',
    title: 'Emotiv Companion — Open EEG workstation',
    description:
      'Open-source EEG recording, experiments, visualization, insights, API, OSC, and LSL interoperability.',
    url: 'https://hieudoanm.github.io/companion.emotiv.com/',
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
    data-theme="open-emotiv-dark"
    suppressHydrationWarning
    className={`scroll-smooth antialiased motion-reduce:scroll-auto ${inter.className}`}>
    <body className="bg-base-100 text-base-content m-0 leading-relaxed">
      <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      <Navbar
        name="Emotiv Companion"
        logoSrc={LOGO}
        links={NAV_LINKS}
        githubUrl={GITHUB}
      />
      {children}
      <Footer
        name="Emotiv Companion"
        tagline="Open EEG workstation · Local-first research software"
        githubUrl={GITHUB}
      />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(JSON_LD) }}
      />
    </body>
  </html>
);

export default RootLayout;
