import { describe, expect, it } from 'vitest';
import { countOf, formatHours } from './format';

describe('formatHours', () => {
  it.each([
    [52, '52'],
    [1.5, '1.5'],
    [1234.25, '1,234.25'],
    [47.9999, '47.9999'],
    [1e300, '1.00e+300'],
  ])('formats %d as %s', (value, expected) => {
    expect(formatHours(value)).toBe(expected);
  });
});

describe('countOf', () => {
  it('uses the right form of the noun', () => {
    expect(countOf(1, 'ticket')).toBe('1 ticket');
    expect(countOf(0, 'ticket')).toBe('0 tickets');
    expect(countOf(1200, 'row was', 'rows were')).toBe('1,200 rows were');
  });
});
