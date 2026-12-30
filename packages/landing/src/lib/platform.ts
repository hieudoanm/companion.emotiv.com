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

export const COMPARISON_UPDATED = 'December 2026';

export const COMPARISON = [
  {
    area: 'Cost',
    emotiv:
      '$49/month per headset billed yearly ($588/year Individual); Lab from $588/year; Enterprise $1,068/year; non-refundable',
    open: 'Free — MIT license, no account, no tokens, no subscription',
  },
  {
    area: 'License',
    emotiv: 'Proprietary EULA; closed source',
    open: 'MIT open source — inspect, fork, and modify every layer',
  },
  {
    area: 'Recording and export',
    emotiv: 'EmotivPRO raw EEG recording, viewing, and export',
    open: 'Live Cortex recording, replay, markers, annotations, motion capture, quality monitoring, CSV/NPZ/EDF/BIDS-like export — unmetered',
  },
  {
    area: 'Experiments',
    emotiv:
      'Emotiv Studio experiment builder with media stimuli; requires consent to cloud brain-data processing',
    open: 'In-app visual experiment builder, versioned local JSON protocols, time-locked media stimulus presentation, counterbalanced/randomized ordering, CPT/n-back/oddball tasks, sham arms, participant registry — fully offline',
  },
  {
    area: 'Analysis',
    emotiv:
      'Post-session annotation and segmentation; cloud processing pipelines with generated reports',
    open: "Per-stimulus response profiles, A/B variant comparison with Cohen's d effect sizes, epoching/ERP analysis, post-session annotations, local batch pipeline, self-contained HTML reports, Welch PSD explorer with alpha peak, power-weighted coherence, longitudinal learning trends with cohort aggregation — no upload",
  },
  {
    area: 'AI insights',
    emotiv:
      'EmotivIQ proprietary cloud models, metered in tokens; with consent, user data trains Emotiv models',
    open: 'Peer-reviewed literature indices (engagement/workload/fatigue/approach-withdrawal/arousal) with citations and validation benchmarks, plus transparent composites — unmetered, but not vendor-validated',
  },
  {
    area: '3D visualization',
    emotiv: 'BrainViz real-time 3D brain activity',
    open: 'Interactive sensor-informed 3D scalp activity: drag-to-rotate, per-band decomposition — no source-localization claims',
  },
  {
    area: 'Cloud',
    emotiv: 'Hosted Emotiv Cloud storage and sync',
    open: 'Content-hashed local archive; replicate through Syncthing, Dropbox, iCloud, or lab storage you control',
  },
  {
    area: 'API',
    emotiv: 'Cloud API, metered in tokens',
    open: 'Loopback JSON API for status, metrics, events, session control, and markers — unlimited',
  },
  {
    area: 'BCI-OSC',
    emotiv: 'Included',
    open: 'Pure-Python OSC UDP output for metrics and mental-command events',
  },
  {
    area: 'LSL',
    emotiv: 'Included',
    open: 'LSL input plus optional EEG and metric outlets (pylsl extra)',
  },
  {
    area: 'Data privacy',
    emotiv:
      'Studio and EmotivIQ features require cloud processing; contributed data may train proprietary models',
    open: 'Neural data never leaves the machine by default; no telemetry, no training on user data',
  },
  {
    area: 'Mobile',
    emotiv: 'PRO Mobile/Tablet apps, cloud-account pairing',
    open: 'Zero-install web companion served over the LAN: live metrics, indices, band power, marker drops, URL-token pairing — no app store, no account',
  },
  {
    area: 'Validation and support',
    emotiv:
      'Vendor-validated proprietary models, commercial support, admin console',
    open: 'Community software without warranty; research-honest indices labelled as unvalidated heuristics',
  },
  {
    area: 'Hardware',
    emotiv: 'Emotiv headsets',
    open: 'Emotiv headsets through Cortex, any LSL EEG source, plus bundled hardware-free replay',
  },
] as const;
