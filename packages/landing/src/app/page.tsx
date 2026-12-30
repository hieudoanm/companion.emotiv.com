import type { NextPage } from 'next';
import DemoVisual from '@/components/demo-visual';
import SectionHead from '@/components/molecules/SectionHead';
import { COMPARISON, COMPARISON_UPDATED } from '@/lib/platform';
import {
  PiBrain,
  PiBroadcast,
  PiChartLine,
  PiCheckCircle,
  PiCloud,
  PiDatabase,
  PiDesktop,
  PiExport,
  PiFlask,
  PiGraph,
  PiPlugsConnected,
  PiPulse,
  PiShieldCheck,
  PiSlidersHorizontal,
  PiWaveform,
} from 'react-icons/pi';

const GITHUB_URL = 'https://github.com/hieudoanm/companion.emotiv.com';
const DESKTOP_URL =
  'https://github.com/hieudoanm/companion.emotiv.com/tree/master/packages/apps/cross/qt';

const CAPABILITIES = [
  {
    icon: PiWaveform,
    title: 'Record raw EEG',
    body: 'Live Emotiv Cortex acquisition, hardware-free EPOC replay, live/post-session markers, motion capture, and CSV/NPZ/EDF/BIDS-like exports.',
  },
  {
    icon: PiFlask,
    title: 'Design experiments',
    body: 'Versioned JSON protocols with phases, tasks, feedback arms, sham conditions, pseudonymous participants, and ERP analysis of every task event.',
  },
  {
    icon: PiChartLine,
    title: 'Inspect insights',
    body: 'Transparent attention, engagement, stress, relaxation, interest, and excitement heuristics — computed locally with the method exported.',
  },
  {
    icon: PiBrain,
    title: 'Visualize in 3D',
    body: 'Real-time sensor-informed 3D scalp activity, multichannel traces, band power, and time-frequency spectrograms without source-localization claims.',
  },
  {
    icon: PiCloud,
    title: 'Own the cloud',
    body: 'A content-hashed local session archive that can replicate through Syncthing, Dropbox, iCloud, or a lab file server — no account required.',
  },
  {
    icon: PiPlugsConnected,
    title: 'Automate by API',
    body: 'A localhost JSON API exposes status, metrics, events, session control, and external markers for research automation and custom clients.',
  },
  {
    icon: PiBroadcast,
    title: 'Stream over OSC',
    body: 'Pure-Python Open Sound Control output sends performance metrics and mental-command events to creative-coding and music software.',
  },
  {
    icon: PiGraph,
    title: 'Interop with LSL',
    body: 'Lab Streaming Layer input and optional EEG/metric outlets connect Emotiv Companion to EEGLAB, MATLAB, PsychoPy, and lab hardware.',
  },
];

const PIPELINE = [
  {
    icon: PiPulse,
    title: 'Acquire',
    body: 'Cortex, LSL, real-data replay, and synthetic sources share one acquisition contract, so the rest of the platform is hardware-independent.',
  },
  {
    icon: PiSlidersHorizontal,
    title: 'Process',
    body: 'Causal filtering, artifact detection, spectral band power, explainable state indices, feedback control, and acquisition timing instrumentation.',
  },
  {
    icon: PiDesktop,
    title: 'Present',
    body: 'A QtQuick desktop workstation with live monitoring, experiment control, post-session statistics, light/dark themes, and 3D visualization.',
  },
  {
    icon: PiExport,
    title: 'Integrate',
    body: 'Open exports, local API, OSC, LSL, and user-controlled replication keep data portable instead of locking it inside a subscription cloud.',
  },
];

const PRINCIPLES = [
  'Local-first by default: recording, analysis, and storage work without a cloud account',
  'Explainable indices over opaque scores: every heuristic is documented and exported',
  'Open interoperability: standard files, localhost APIs, OSC, and Lab Streaming Layer',
  'Research honesty: replay is labelled non-contingent and sensor visualizations are not source localization',
];

const HomePage: NextPage = () => (
  <main>
    <section className="relative overflow-hidden pt-20 pb-16">
      <div className="hero-glow pointer-events-none absolute inset-0" />
      <div className="hero-grid pointer-events-none absolute inset-0" />
      <div className="relative mx-auto grid w-full max-w-6xl items-center gap-12 px-5 lg:grid-cols-[0.92fr_1.08fr]">
        <div>
          <div className="border-primary/25 bg-primary/10 text-primary mb-6 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold">
            <span className="h-1.5 w-1.5 rounded-full bg-current" />
            MIT-licensed · local-first · Emotiv-compatible
          </div>
          <h1 className="text-base-content m-0 max-w-2xl text-4xl leading-[1.05] font-bold tracking-[-0.04em] text-balance md:text-6xl">
            The open EEG workstation for Emotiv hardware
          </h1>
          <p className="text-base-content/62 mt-6 max-w-xl text-lg leading-relaxed md:text-xl">
            Emotiv Companion is a free and open-source software platform
            inspired by the Emotiv One feature set: record raw EEG, run
            experiments, visualize brain activity, generate inspectable
            insights, and stream data through open interfaces — without
            surrendering control of your data.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a href="#platform" className="btn btn-primary btn-lg">
              Explore the platform
            </a>
            <a
              href={GITHUB_URL}
              target="_blank"
              rel="noreferrer"
              className="btn btn-neutral btn-lg">
              View source
            </a>
          </div>
          <dl className="border-base-content/10 mt-10 grid max-w-xl grid-cols-3 gap-5 border-t pt-6">
            {[
              ['8', 'platform areas'],
              ['0', 'cloud accounts'],
              ['100%', 'local insights'],
            ].map(([value, label]) => (
              <div key={label}>
                <dt className="text-base-content text-xl font-bold tabular-nums">
                  {value}
                </dt>
                <dd className="text-base-content/50 m-0 text-sm">{label}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div id="demo" className="scroll-mt-24">
          <DemoVisual />
        </div>
      </div>
    </section>

    <section id="platform" className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-6xl px-5">
        <SectionHead
          title="One open platform, eight interoperable parts"
          description="The project maps the major Emotiv One capability areas onto open implementations while staying explicit about what is validated and what remains a research prototype."
        />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {CAPABILITIES.map((item) => (
            <article
              key={item.title}
              className="card border-base-content/10 bg-base-100 border p-5">
              <div className="bg-primary/10 text-primary mb-4 flex h-10 w-10 items-center justify-center rounded-lg">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="m-0 mb-2 text-lg font-semibold">{item.title}</h3>
              <p className="text-base-content/60 m-0 text-sm leading-relaxed">
                {item.body}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>

    <section id="method" className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-6xl px-5">
        <SectionHead
          title="From EEG stream to open applications"
          description="Acquisition, signal processing, presentation, and integration stay separate so researchers can replace or validate each layer independently."
        />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {PIPELINE.map((item) => (
            <article
              key={item.title}
              className="card border-base-content/10 bg-base-100 border p-5">
              <div className="bg-primary/10 text-primary mb-4 flex h-10 w-10 items-center justify-center rounded-lg">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="m-0 mb-2 text-lg font-semibold">{item.title}</h3>
              <p className="text-base-content/60 m-0 text-sm leading-relaxed">
                {item.body}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>

    <section className="border-base-content/10 border-t py-20">
      <div className="mx-auto grid w-full max-w-6xl gap-10 px-5 lg:grid-cols-2">
        <div>
          <div className="bg-primary/10 text-primary mb-5 flex h-11 w-11 items-center justify-center rounded-xl">
            <PiDesktop className="h-6 w-6" />
          </div>
          <h2 className="m-0 text-3xl font-bold tracking-tight">
            A working desktop application, not just a landing page
          </h2>
          <p className="text-base-content/65 mt-4 leading-relaxed">
            The repository contains a PySide6/QML workstation with live Emotiv
            Cortex hardware support, real 14-channel EPOC validation recordings,
            closed-loop artifact-gated neurofeedback, sham-controlled experiment
            designs, CPT/n-back/oddball tasks, participant management,
            statistical review, and interoperable exports.
          </p>
          <div className="mt-6 space-y-3">
            {[
              'Live Cortex API client plus real-data replay for hardware-free development',
              'Versioned experiment protocols and pseudonymous participant registry',
              'BIDS-like TSV, EDF, NPZ, CSV, JSON, and review-image exports',
              'End-to-end tests, benchmark recordings, screenshots, and validation data',
            ].map((item) => (
              <div key={item} className="flex gap-3">
                <PiCheckCircle className="text-success mt-0.5 h-5 w-5 shrink-0" />
                <span className="text-base-content/70 text-sm">{item}</span>
              </div>
            ))}
          </div>
          <a
            href={DESKTOP_URL}
            target="_blank"
            rel="noreferrer"
            className="btn btn-neutral mt-7">
            View desktop source
          </a>
        </div>

        <div id="roadmap" className="scroll-mt-24">
          <div className="bg-primary/10 text-primary mb-5 flex h-11 w-11 items-center justify-center rounded-xl">
            <PiShieldCheck className="h-6 w-6" />
          </div>
          <h2 className="m-0 text-3xl font-bold tracking-tight">
            Open does not mean overclaimed
          </h2>
          <p className="text-base-content/65 mt-4 leading-relaxed">
            Emotiv One is a commercial product with validated cloud models,
            support, and managed infrastructure. Emotiv Companion does not copy
            or claim those proprietary capabilities. It provides an inspectable,
            user-controlled foundation for recording, experiments,
            visualization, interoperability, and local analysis.
          </p>
          <div className="mt-6 space-y-3">
            {PRINCIPLES.map((item) => (
              <div key={item} className="flex gap-3">
                <PiCheckCircle className="text-success mt-0.5 h-5 w-5 shrink-0" />
                <span className="text-base-content/70 text-sm">{item}</span>
              </div>
            ))}
          </div>
          <div className="border-base-content/10 bg-base-100 mt-7 rounded-xl border p-5">
            <div className="mb-3 flex items-center gap-2">
              <PiDatabase className="text-primary h-5 w-5" />
              <h3 className="m-0 text-lg font-semibold">Data ownership</h3>
            </div>
            <p className="text-base-content/60 m-0 text-sm leading-relaxed">
              Neural data remains on the user&apos;s machine unless they choose
              a sync backend. The open cloud store is a portable folder with
              content hashes and a JSON index — not a service that can train on
              or lock in recordings.
            </p>
          </div>
        </div>
      </div>
    </section>

    <section id="compare" className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-6xl px-5">
        <SectionHead
          title="Emotiv Companion vs Emotiv One"
          description={`An honest feature comparison against the commercial Emotiv One subscription, accessed ${COMPARISON_UPDATED}. Priced per headset at $49–$89/month billed yearly, with EmotivIQ, model, and API analysis metered in tokens — and experiments plus insights gated behind consent to cloud brain-data processing.`}
        />
        <div className="border-base-content/10 bg-base-100 overflow-x-auto rounded-xl border">
          <table className="table-sm md:table-md table">
            <thead>
              <tr>
                <th className="w-32">Area</th>
                <th>Emotiv One</th>
                <th>Emotiv Companion</th>
              </tr>
            </thead>
            <tbody>
              {COMPARISON.map((row) => (
                <tr key={row.area}>
                  <th className="text-base-content align-top font-semibold whitespace-normal">
                    {row.area}
                  </th>
                  <td className="text-base-content/60 align-top whitespace-normal">
                    {row.emotiv}
                  </td>
                  <td className="text-base-content/80 align-top whitespace-normal">
                    {row.open}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-base-content/50 mt-5 max-w-3xl text-sm leading-relaxed">
          Emotiv One leads in vendor-validated models, trained mental-command
          detections, managed sync, support, and its consumer ecosystem. Open
          Emotiv leads in offline completeness, zero consent gates, unmetered
          analysis, and an inspectable measurement layer — including coherence
          and longitudinal learning analysis with no Emotiv One counterpart. The
          structural difference: Emotiv One gates experiments and insights
          behind consent to cloud brain-data processing, and withdrawal is
          forward-only; here there is nothing to withdraw from, because nothing
          ever leaves.
        </p>
      </div>
    </section>

    <section className="bg-base-200 py-20">
      <div className="mx-auto w-full max-w-4xl px-5 text-center">
        <div className="text-primary mb-4 text-xs font-bold tracking-[0.18em] uppercase">
          Emotiv Companion
        </div>
        <h2 className="m-0 text-3xl font-bold tracking-tight text-balance md:text-4xl">
          Build neurotechnology you can inspect
        </h2>
        <p className="text-base-content/62 mx-auto mt-4 max-w-2xl text-lg">
          Use the workstation as it is, connect it to your lab stack, or fork
          the acquisition and analysis layers into your own open BCI tools.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noreferrer"
            className="btn btn-primary btn-lg">
            Star on GitHub
          </a>
          <a href="#demo" className="btn btn-ghost btn-lg">
            Back to demo
          </a>
        </div>
        <p className="text-base-content/45 mx-auto mt-7 max-w-2xl text-xs leading-relaxed">
          Emotiv Companion is an independent open-source project and is not
          affiliated with, endorsed by, or a replacement warranty for Emotiv.
          Emotiv product names belong to their respective owners.
        </p>
      </div>
    </section>
  </main>
);

export default HomePage;
