import { describe, expect, it } from 'vitest';
import { findFileProblem } from './files';

function fileOfSize(name: string, size: number): File {
  const file = new File(['x'], name);
  Object.defineProperty(file, 'size', { value: size });
  return file;
}

describe('findFileProblem', () => {
  const limit = 5 * 1024 * 1024;

  it('accepts CSV files up to and including the size limit', () => {
    expect(findFileProblem(fileOfSize('tickets.csv', limit))).toBeNull();
    expect(findFileProblem(fileOfSize('TICKETS.CSV', 10))).toBeNull();
  });

  it('refuses larger files', () => {
    expect(findFileProblem(fileOfSize('tickets.csv', limit + 1))).toMatch(/larger than the 5 MB/);
  });

  it('refuses other file types', () => {
    expect(findFileProblem(fileOfSize('tickets.xlsx', 10))).toMatch(/not a CSV file/);
  });
});
