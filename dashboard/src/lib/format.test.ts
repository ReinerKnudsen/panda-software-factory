// format.test.ts
import { describe, expect, it } from 'vitest';
import { formatRelative } from './format';

describe('formatRelative', () => {
  const now = new Date('2026-12-15T12:00:00Z');

  it('formatiert Minuten, Stunden und Tage', () => {
    expect(formatRelative('2026-12-15T11:59:40Z', now)).toBe('gerade eben');
    expect(formatRelative('2026-12-15T11:55:00Z', now)).toBe('vor 5 Min.');
    expect(formatRelative('2026-12-15T09:00:00Z', now)).toBe('vor 3 Std.');
    expect(formatRelative('2026-12-14T11:00:00Z', now)).toBe('vor 1 Tag');
    expect(formatRelative('2026-12-12T12:00:00Z', now)).toBe('vor 3 Tagen');
  });
});
