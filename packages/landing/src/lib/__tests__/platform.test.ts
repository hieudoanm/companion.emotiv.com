import { describe, expect, it } from 'vitest';
import {
  COMPARISON,
  COMPARISON_UPDATED,
  MILESTONES,
  STUDY_PHASES,
  SUCCESS_METRICS,
} from '../platform';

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

  it('compares every Emotiv One platform area honestly', () => {
    expect(COMPARISON.length).toBeGreaterThanOrEqual(12);
    for (const row of COMPARISON) {
      expect(row.area.length).toBeGreaterThan(0);
      expect(row.emotiv.length).toBeGreaterThan(0);
      expect(row.open.length).toBeGreaterThan(0);
    }
    expect(COMPARISON.map((row) => row.area)).toContain('AI insights');
    expect(COMPARISON_UPDATED).toMatch(/^\w+ \d{4}$/);
  });
});
