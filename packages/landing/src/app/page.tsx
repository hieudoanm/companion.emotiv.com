import type { NextPage } from 'next';
import DemoVisual from '@/components/demo-visual';
import SectionHead from '@/components/molecules/SectionHead';
import {
  GRANT_DEADLINE,
  MILESTONES,
  PROJECT_TITLE,
  STUDY_PHASES,
  SUCCESS_METRICS
} from '@/lib/proposal';
import {
  PiBrain,
  PiChartLine,
  PiCheckCircle,
  PiDesktop,
  PiFlask,
  PiPulse,
  PiTarget
} from 'react-icons/pi';

const APPLY_URL = 'https://forms.gle/cqL9cz4ZiiXoM4KR6';
const DESKTOP_URL =
  'https://github.com/hieudoanm/emotive.eeg/tree/master/packages/apps/desktop/qt';

const PIPELINE = [
  {
    icon: PiPulse,
    title: 'Acquire',
    body: 'Emotiv EEG streams through Cortex or LSL into a hardware-independent acquisition layer. The current prototype replays real Emotiv EPOC recordings from the CC-BY STEW dataset.'
  },
  {
    icon: PiChartLine,
    title: 'Estimate',
    body: 'Sliding-window spectral analysis computes alpha, theta, beta and gamma power, then derives explainable attention, flow, load and relaxation indices.'
  },
  {
    icon: PiBrain,
    title: 'Visualize',
    body: 'Python-rendered scalp and cortical activation views make the feedback state legible without claiming unsupported source localization.'
  },
  {
    icon: PiTarget,
    title: 'Regulate',
    body: 'Adaptive visual feedback helps participants learn to sustain an optimal relaxed-focus state during attention-demanding work.'
  }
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
            Emotiv NeuroDiscovery Grant prototype · due {GRANT_DEADLINE}
          </div>
          <h1 className="text-base-content m-0 max-w-2xl text-4xl leading-[1.05] font-bold tracking-[-0.04em] text-balance md:text-6xl">
            Real-time neurofeedback for attention and flow
          </h1>
          <p className="text-base-content/62 mt-6 max-w-xl text-lg leading-relaxed md:text-xl">
            A Python/Qt desktop application that turns consumer EEG into an
            interpretable feedback loop — combining spectral estimation,
            low-latency visualization and a compact pilot-study protocol.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a href="#demo" className="btn btn-primary btn-lg">
              Watch the quick demo
            </a>
            <a href="#proposal" className="btn btn-neutral btn-lg">
              Read the proposal
            </a>
          </div>
          <dl className="border-base-content/10 mt-10 grid max-w-xl grid-cols-3 gap-5 border-t pt-6">
            {[
              ['100 ms', 'target latency'],
              ['14 ch', 'Emotiv-style EEG'],
              ['4 phases', 'pilot protocol']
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

    <section id="proposal" className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-6xl px-5">
        <SectionHead
          title="A focused, feasible grant proposal"
          description="The project is deliberately narrow: validate whether an interpretable consumer-EEG feedback loop can support attention regulation in realistic deep-work tasks."
        />
        <div className="grid gap-6 lg:grid-cols-[0.95fr_1.05fr]">
          <article className="card border-base-content/10 bg-base-100 border p-7">
            <div className="bg-primary/10 text-primary mb-5 flex h-11 w-11 items-center justify-center rounded-xl">
              <PiFlask className="h-6 w-6" />
            </div>
            <h2 className="m-0 text-2xl font-bold tracking-tight">
              Research question
            </h2>
            <p className="text-base-content/70 mt-4 text-base leading-relaxed">
              Can individualized, real-time EEG feedback improve sustained
              attention and perceived flow compared with sham feedback in a
              short deep-work task?
            </p>
            <div className="border-base-content/10 mt-6 border-t pt-5">
              <h3 className="m-0 text-sm font-semibold tracking-wide uppercase">
                Hypothesis
              </h3>
              <p className="text-base-content/60 mt-2 text-sm leading-relaxed">
                Participants receiving contingent feedback will show lower
                frontal theta burden, higher stable beta engagement and better
                sustained-attention performance than participants receiving
                visually matched sham feedback.
              </p>
            </div>
          </article>

          <div className="grid gap-4 sm:grid-cols-2">
            {STUDY_PHASES.map((phase) => (
              <article
                key={phase.step}
                className="card border-base-content/10 bg-base-100 border p-5"
              >
                <div className="text-primary font-mono text-xs font-bold">
                  {phase.step}
                </div>
                <h3 className="mt-3 mb-2 text-lg font-semibold">
                  {phase.title}
                </h3>
                <p className="text-base-content/60 m-0 text-sm leading-relaxed">
                  {phase.body}
                </p>
              </article>
            ))}
          </div>
        </div>
      </div>
    </section>

    <section id="method" className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-6xl px-5">
        <SectionHead
          title="From EEG stream to regulation loop"
          description="The architecture separates acquisition, signal processing, visualization and experiment logic so each part can be validated independently."
        />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {PIPELINE.map((item) => (
            <article
              key={item.title}
              className="card border-base-content/10 bg-base-100 border p-5"
            >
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
            Desktop prototype included
          </h2>
          <p className="text-base-content/65 mt-4 leading-relaxed">
            The repository already contains a PySide6/QML desktop prototype with
            a Linear-inspired interface, real 14-channel Emotiv EPOC validation
            recordings, a timed experiment protocol, real-time metrics, signal
            traces, band-power plots, session history and Python-rendered
            scalp/cortical visualization.
          </p>
          <div className="mt-6 space-y-3">
            {[
              'QtQuick interface with a hardware-independent acquisition boundary',
              'Explainable spectral metrics rather than opaque black-box scores',
              'Real-data replay plus controlled synthetic tests for reproducible development',
              'Go/no-go attention task plus JSON/NPZ experiment export and validation benchmarks'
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
            className="btn btn-neutral mt-7"
          >
            View desktop source
          </a>
        </div>

        <div id="roadmap" className="scroll-mt-24">
          <h2 className="m-0 text-3xl font-bold tracking-tight">
            Validation roadmap
          </h2>
          <div className="mt-7 space-y-0">
            {MILESTONES.map((milestone, index) => (
              <div
                key={milestone.title}
                className="relative flex gap-5 pb-8 last:pb-0"
              >
                {index < MILESTONES.length - 1 && (
                  <div className="bg-base-content/10 absolute top-8 left-[15px] h-full w-px" />
                )}
                <div className="bg-primary text-primary-content z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-bold">
                  {index + 1}
                </div>
                <div>
                  <div className="text-primary text-xs font-semibold tracking-wide uppercase">
                    {milestone.quarter}
                  </div>
                  <h3 className="mt-1 mb-1.5 text-lg font-semibold">
                    {milestone.title}
                  </h3>
                  <p className="text-base-content/60 m-0 text-sm leading-relaxed">
                    {milestone.body}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>

    <section className="border-base-content/10 border-t py-20">
      <div className="mx-auto w-full max-w-4xl px-5 text-center">
        <h2 className="m-0 text-3xl font-bold tracking-tight">
          Measurable outcomes
        </h2>
        <p className="text-base-content/60 mt-3 text-lg">
          The pilot is designed around concrete engineering and behavioral
          endpoints.
        </p>
        <div className="mt-9 grid gap-3 text-left sm:grid-cols-2">
          {SUCCESS_METRICS.map((metric) => (
            <div
              key={metric}
              className="border-base-content/10 bg-base-100 flex gap-3 rounded-xl border p-4"
            >
              <PiCheckCircle className="text-success mt-0.5 h-5 w-5 shrink-0" />
              <span className="text-base-content/72 text-sm leading-relaxed">
                {metric}
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>

    <section className="bg-base-200 py-20">
      <div className="mx-auto w-full max-w-4xl px-5 text-center">
        <div className="text-primary mb-4 text-xs font-bold tracking-[0.18em] uppercase">
          {PROJECT_TITLE}
        </div>
        <h2 className="m-0 text-3xl font-bold tracking-tight text-balance md:text-4xl">
          A small prototype with a clear path to evidence
        </h2>
        <p className="text-base-content/62 mx-auto mt-4 max-w-2xl text-lg">
          The next step is hardware validation with Emotiv EEG, followed by a
          compact sham-controlled feasibility study and an open-source release.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <a
            href={APPLY_URL}
            target="_blank"
            rel="noreferrer"
            className="btn btn-primary btn-lg"
          >
            Open grant application
          </a>
          <a href="#demo" className="btn btn-ghost btn-lg">
            Back to demo
          </a>
        </div>
      </div>
    </section>
  </main>
);

export default HomePage;
