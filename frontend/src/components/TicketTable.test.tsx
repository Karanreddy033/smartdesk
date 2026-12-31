import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { makeTicket, sampleResult } from '../test/fixtures';
import { TicketTable } from './TicketTable';

/** The text of every table row below the header. */
function rows(): string[][] {
  return screen
    .getAllByRole('row')
    .slice(1)
    .map((row) => within(row).getAllByRole('cell').map((cell) => cell.textContent ?? ''));
}

const shownIds = () => rows().map((row) => row[0]);

describe('TicketTable', () => {
  it('shows every column in the order the API returned', () => {
    render(<TicketTable tickets={sampleResult.tickets} />);

    expect(screen.getAllByRole('columnheader').map((header) => header.textContent)).toEqual([
      'Ticket ID',
      'Severity',
      'Pending Hours',
      'Status',
      'Assigned Priority',
    ]);
    expect(rows()).toEqual([
      ['T004', 'Low', '52', 'Open', 'High'],
      ['T002', 'High', '2', 'Open', 'High'],
      ['T003', 'Medium', '30', 'Open', 'Medium'],
      ['T006', 'Medium', '12', 'Open', 'Low'],
      ['T001', 'Low', '5', 'Open', 'Low'],
    ]);
  });

  it('searches by Ticket ID, ignoring case and surrounding spaces', async () => {
    render(<TicketTable tickets={sampleResult.tickets} />);

    await userEvent.type(screen.getByLabelText('Search by Ticket ID'), ' t003 ');

    expect(shownIds()).toEqual(['T003']);
    expect(screen.getByRole('status')).toHaveTextContent('1 of 5 tickets');
  });

  it('filters by one or more priorities', async () => {
    render(<TicketTable tickets={sampleResult.tickets} />);
    const high = screen.getByRole('button', { name: 'High' });

    await userEvent.click(high);
    expect(high).toHaveAttribute('aria-pressed', 'true');
    expect(shownIds()).toEqual(['T004', 'T002']);

    await userEvent.click(screen.getByRole('button', { name: 'Low' }));
    expect(shownIds()).toEqual(['T004', 'T002', 'T006', 'T001']);

    await userEvent.click(high);
    expect(shownIds()).toEqual(['T006', 'T001']);
  });

  it('explains when nothing matches, and clears every filter at once', async () => {
    render(<TicketTable tickets={sampleResult.tickets} />);
    expect(screen.queryByRole('button', { name: 'Clear filters' })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Medium' }));
    await userEvent.type(screen.getByLabelText('Search by Ticket ID'), 'T001');
    expect(screen.getByText('No tickets match your filters')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
    expect(shownIds()).toHaveLength(5);
    expect(screen.getByLabelText('Search by Ticket ID')).toHaveValue('');
  });

  it('pages through long lists and returns to page one when filtering', async () => {
    const tickets = Array.from({ length: 60 }, (_, index) =>
      makeTicket(`T${index + 1}`, index < 40 ? 'Medium' : 'Low', 47 - index / 2),
    );
    render(<TicketTable tickets={tickets} />);
    expect(shownIds()).toHaveLength(25);

    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(shownIds()).toHaveLength(10);
    expect(screen.getByText('51–60 of 60 tickets')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();

    await userEvent.click(screen.getByRole('button', { name: 'Medium' }));
    expect(shownIds()[0]).toBe('T1');
    expect(screen.getByText('1–25 of 40 tickets')).toBeInTheDocument();
  });

  it('has an empty state for imports without open tickets', () => {
    render(<TicketTable tickets={[]} />);

    expect(screen.getByText('No open tickets')).toBeInTheDocument();
    expect(screen.queryByLabelText('Search by Ticket ID')).not.toBeInTheDocument();
  });
});
