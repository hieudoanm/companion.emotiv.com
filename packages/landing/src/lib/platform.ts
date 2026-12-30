export const PROJECT_TITLE =
  'Open, local-first EEG recording, experiments, visualization, and interoperability';

export const GRANT_DEADLINE = '15 January 2027';

export const STUDY_PHASES = [
  {
    step: '01',
    title: 'Baseline',
    body: 'Record resting EEG and quantify person-specific spectral distributions before feedback or experimental manipulation.',
  },
  {
    step: '02',
    title: 'Calibration',
    body: 'Estimate individual band-power distributions and adapt feedback thresholds instead of using a universal cutoff.',
  },
  {
    step: '03',
    title: 'Neurofeedback',
    body: 'Present low-latency visual feedback during sustained-attention blocks while recording behavior and signal quality.',
  },
  {
    step: '04',
    title: 'Transfer',
    body: 'Measure no-feedback transfer EEG to test whether regulation generalizes beyond the training loop.',
  },
] as const;

export const MILESTONES = [
  {
    quarter: 'Now',
    title: 'Open workstation foundation',
    body: 'Record, review, export, experiment, visualize, and stream EEG with local-first open-source implementations.',
  },
  {
    quarter: 'Next',
    title: 'Hardware validation',
    body: 'Replicate canonical EEG phenomena on live headsets and document timing, quality, and failure modes.',
  },
  {
    quarter: 'Later',
    title: 'Community validation',
    body: 'Compare transparent local indices with self-report and behavioral measures across public reproducible protocols.',
  },
] as const;

export const SUCCESS_METRICS = [
  'End-to-end EEG-to-feedback latency below 100 ms',
  'Reliable real-time band-power estimates on consumer EEG hardware',
  'Portable open exports that analysis tools can consume without vendor lock-in',
  'A reusable open-source EEG workstation and interoperability layer',
] as const;
