import { describe, expect, it } from 'vitest';
import { MILESTONES, STUDY_PHASES, SUCCESS_METRICS } from '../platform';

describe('platform content', () => {
  it('defines a complete four-phase pilot protocol', () => {
    expect(STUDY_PHASES).toHaveLength(4);
    expect(STUDY_PHASES.map((phase) => phase.title)).toEqual([
      'Baseline',
      'Calibration',
      'Neurofeedback',
      'Transfer',
    ]);
  });

  it('keeps milestones and measurable outcomes explicit', () => {
    expect(MILESTONES.length).toBeGreaterThanOrEqual(3);
    expect(SUCCESS_METRICS.length).toBeGreaterThanOrEqual(4);
  });
});
