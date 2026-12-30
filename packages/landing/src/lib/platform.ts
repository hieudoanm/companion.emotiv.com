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
      '$49–$89/month per headset billed yearly ($588–$1,068/yr by plan and headset); renews automatically; non-refundable; headset hardware $399–$2,899 extra',
    open: 'Free — MIT license, no account, no subscription, no hardware requirement (bundled real-data replay works with no headset at all)',
  },
  {
    area: 'License',
    emotiv: 'Proprietary EULA; closed source',
    open: 'MIT open source — inspect, fork, and modify every layer',
  },
  {
    area: 'Multi-headset',
    emotiv: 'Simultaneous synchronized multi-headset recording in EmotivPRO',
    open: 'Synchronized multi-source acquisition core — sample-aligned merging, NaN-dropout accounting, per-headset decomposition — validated; full per-headset metrics pipeline in progress. Honest partial',
  },
  {
    area: 'Metering',
    emotiv:
      'EmotivIQ analysis, models, and API calls metered in tokens; recording, storage, and viewing unmetered',
    open: 'Nothing is metered — local computation has no marginal cost',
  },
  {
    area: 'Recording and export',
    emotiv: 'EmotivPRO raw EEG recording, viewing, and export',
    open: 'Live Cortex recording, replay, markers, annotations, motion (IMU) capture, quality monitoring, CSV/NPZ/EDF/BIDS-like export — unmetered',
  },
  {
    area: 'Experiments',
    emotiv:
      'Emotiv Studio visual experiment builder with media stimuli — but Studio activates only with EmotivIQ consent to cloud brain-data processing',
    open: 'In-app visual experiment builder, versioned local JSON protocols, time-locked media stimuli, counterbalanced/randomized ordering, CPT/n-back/oddball tasks, sham arms, participant registry — fully offline, no consent gates',
  },
  {
    area: 'Analysis',
    emotiv:
      'Per-stimulus response analysis, creative A/B testing, post-session annotation, processing pipelines — in the cloud',
    open: "Per-stimulus response profiles, A/B variant comparison with Cohen's d, epoching/ERP with artifact rejection, post-session annotations, batch pipeline with self-contained HTML reports, Welch PSD explorer with individual alpha peak, power-weighted coherence, longitudinal cross-session learning trends with cohort aggregation — all local",
  },
  {
    area: 'AI insights',
    emotiv:
      'EmotivIQ proprietary cloud models trained partly on consented user data',
    open: 'Peer-reviewed literature indices (engagement/workload/fatigue/approach-withdrawal/arousal) with citations and real-data validation benchmarks, plus transparent composites — but not vendor-validated',
  },
  {
    area: 'Mental commands',
    emotiv:
      'Trained performance detections — mental commands and facial expressions refined over years of proprietary data',
    open: 'Not implemented — no trained detection models. Honest gap: transparent spectral indices only',
  },
  {
    area: '3D visualization',
    emotiv: 'BrainViz real-time 3D brain activity',
    open: 'Interactive sensor-informed 3D scalp activity: drag-to-rotate mesh, per-band (delta–gamma) decomposition — no source-localization claims',
  },
  {
    area: 'Cloud',
    emotiv: 'Managed Emotiv Cloud storage with multi-device sync',
    open: 'Content-hashed local archive plus a self-hosted team server (Docker, zero dependencies): member tokens with per-member attribution, shared lab archive, admin console, live-session relay for anywhere companion access — Syncthing/Dropbox for file sync, hub for collaboration',
  },
  {
    area: 'API',
    emotiv: 'Cloud API, metered in tokens',
    open: 'Loopback JSON API for status, metrics, events, session control, annotations, and markers — unlimited',
  },
  {
    area: 'BCI-OSC',
    emotiv: 'Included',
    open: 'Pure-Python OSC UDP output for metrics and command events',
  },
  {
    area: 'LSL',
    emotiv: 'Included',
    open: 'LSL input plus optional EEG and metric outlets (`pylsl` extra)',
  },
  {
    area: 'Mobile',
    emotiv: 'PRO Mobile/Tablet apps, cloud-account pairing',
    open: 'Zero-install web companion, installable as a PWA: live metrics/indices/band power/events, marker drops, session start/stop — served by the desktop over the LAN, or reachable from anywhere through the self-hosted hub relay; URL-token pairing, no app store, no account',
  },
  {
    area: 'Consent dependency',
    emotiv:
      'Studio and EmotivIQ features inside EmotivPRO activate only with consent to cloud brain-data processing and model training; withdrawal is forward-only — data already used to train models stays part of them. Private plans drop the consent requirement by dropping Studio and EmotivIQ entirely',
    open: 'Every feature works with zero consent gates — there is nothing to opt out of because nothing leaves the machine',
  },
  {
    area: 'Offline use',
    emotiv:
      'Recording and local storage work offline; experiments, insights, sync, and the API need the cloud',
    open: 'Fully offline — every feature, including analysis and reports, works with no network at all',
  },
  {
    area: 'Data privacy',
    emotiv:
      "With consent, brain data trains Emotiv's proprietary models under a non-identifying reference; 'we license models, never your data'",
    open: 'Neural data never leaves the machine by default; no telemetry, no training on user data',
  },
  {
    area: 'Ecosystem',
    emotiv:
      'Brainwear consumer app, Emotiv Play games, neuromarketing solutions, enterprise/OEM partnerships',
    open: 'None — a research workstation, not a consumer ecosystem. Honest gap',
  },
  {
    area: 'Validation and support',
    emotiv:
      'Vendor-validated proprietary models, early model access on research headsets, commercial support, admin console, lab pooling and volume licensing',
    open: 'Community software without warranty — but every index carries its citation, plaintext method, and a validation benchmark you can execute against real data yourself',
  },
  {
    area: 'Hardware',
    emotiv:
      'Emotiv headsets only: EPOC X/X PRO, Flex 2, Insight, MN8 — $399–$2,899',
    open: 'Emotiv headsets through Cortex, any LSL EEG source, plus bundled hardware-free replay of real Emotiv EPOC recordings',
  },
] as const;
