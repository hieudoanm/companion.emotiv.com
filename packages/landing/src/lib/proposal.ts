export const PROJECT_TITLE =
  'Open, real-time EEG neurofeedback and visualization for attention and flow regulation';

export const GRANT_DEADLINE = '15 January 2027';

export const STUDY_PHASES = [
  {
    step: '01',
    title: 'Baseline',
    body: 'Record two minutes of eyes-open resting EEG and quantify person-specific spectral distributions before feedback.',
  },
  {
    step: '02',
    title: 'Calibration',
    body: 'Estimate individual alpha, theta and beta ratios, then adapt feedback thresholds instead of using a universal cutoff.',
  },
  {
    step: '03',
    title: 'Neurofeedback',
    body: 'Present low-latency visual feedback during two sustained-attention blocks separated by a short rest period.',
  },
  {
    step: '04',
    title: 'Transfer',
    body: 'Measure 30 seconds of no-feedback transfer EEG to test whether regulation generalizes beyond the training loop.',
  },
] as const;

export const MILESTONES = [
  {
    quarter: 'Month 1',
    title: 'Hardware integration',
    body: 'Replace the synthetic source with Emotiv Cortex/LSL ingestion and validate event timing, channel order and signal quality.',
  },
  {
    quarter: 'Months 2–3',
    title: 'Pilot feasibility study',
    body: 'Run a small within-subject pilot comparing real feedback, sham feedback and no-feedback blocks.',
  },
  {
    quarter: 'Month 4',
    title: 'Open-source release',
    body: 'Publish the desktop application, analysis notebooks, de-identified pilot data and reproducible experiment materials.',
  },
] as const;

export const SUCCESS_METRICS = [
  'End-to-end EEG-to-feedback latency below 100 ms',
  'Reliable real-time band-power estimates on consumer EEG hardware',
  'Improved sustained-attention performance relative to sham feedback',
  'A reusable open-source neurofeedback application and analysis pipeline',
] as const;
