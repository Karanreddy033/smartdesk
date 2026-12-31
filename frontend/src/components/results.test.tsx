import { render, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { resultWithErrors, sampleResult } from '../test/fixtures';
import { PriorityDistribution } from './PriorityDistribution';
import { SummaryCards } from './SummaryCards';
import { ValidationReport } from './ValidationReport';

describe('SummaryCards', () => {
  it('shows the six totals', () => {
    render(<SummaryCards summary={sampleResult.summary} />);

    const labels = screen.getAllByRole('term').map((term) => term.textContent);
    const values = screen.getAllByRole('definition').map((value) => value.textContent);
    expect(labels.map((label, index) => [label, values[index]])).toEqual([
      ['Total Valid Tickets', '6'],
      ['Open Tickets', '5'],
      ['Closed Tickets', '1'],
      ['High Priority Tickets', '2'],
      ['Medium Priority Tickets', '1'],
      ['Low Priority Tickets', '2'],
    ]);
  });
});

describe('PriorityDistribution', () => {
  it('shows each priority as a count and a share of open tickets', () => {
    render(<PriorityDistribution summary={sampleResult.summary} />);

    expect(screen.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'High 40%2',
      'Medium 20%1',
      'Low 40%2',
    ]);
  });

  it('does not divide by zero when there are no open tickets', () => {
    render(<PriorityDistribution summary={{ ...sampleResult.summary, open_tickets: 0 }} />);

    expect(screen.getByText('Nothing to chart')).toBeInTheDocument();
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });
});

describe('ValidationReport', () => {
  it('lists the row, Ticket ID and reason of each rejection', () => {
    render(<ValidationReport rejectedRows={resultWithErrors.validation_errors} />);

    expect(screen.getByText(/^2 rejected rows\./)).toBeInTheDocument();
    const rows = screen.getAllByRole('row').slice(1);
    expect(rows.map((row) => within(row).getAllByRole('cell').map((cell) => cell.textContent))).toEqual([
      ['3', 'B2', 'Pending hours cannot be negative (-5).'],
      ['4', 'Not provided', 'Ticket ID is missing.'],
    ]);
  });

  it('confirms when every row was accepted', () => {
    render(<ValidationReport rejectedRows={[]} />);

    expect(screen.getByText('0 rejected rows')).toBeInTheDocument();
  });
});
