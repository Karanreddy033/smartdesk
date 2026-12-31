import type { ImportResult, Priority, Ticket } from '../types/api';

export function makeTicket(
  ticketId: string,
  priority: Priority,
  pendingHours: number,
  overrides: Partial<Ticket> = {},
): Ticket {
  return {
    ticket_id: ticketId,
    severity: 'Low',
    pending_hours: pendingHours,
    status: 'Open',
    priority,
    row_number: 2,
    ...overrides,
  };
}

/** What the API returns for sample_data/sample_tickets.csv. */
export const sampleResult: ImportResult = {
  import_id: 1,
  filename: 'sample_tickets.csv',
  imported_at: '2026-01-15T09:30:00Z',
  summary: {
    total_valid_tickets: 6,
    open_tickets: 5,
    closed_tickets: 1,
    high_priority_tickets: 2,
    medium_priority_tickets: 1,
    low_priority_tickets: 2,
    rejected_rows: 0,
  },
  tickets: [
    makeTicket('T004', 'High', 52, { row_number: 5 }),
    makeTicket('T002', 'High', 2, { severity: 'High', row_number: 3 }),
    makeTicket('T003', 'Medium', 30, { severity: 'Medium', row_number: 4 }),
    makeTicket('T006', 'Low', 12, { severity: 'Medium', row_number: 7 }),
    makeTicket('T001', 'Low', 5),
  ],
  validation_errors: [],
};

export const resultWithErrors: ImportResult = {
  import_id: 2,
  filename: 'with_errors.csv',
  imported_at: '2026-01-16T14:00:00Z',
  summary: {
    total_valid_tickets: 1,
    open_tickets: 1,
    closed_tickets: 0,
    high_priority_tickets: 0,
    medium_priority_tickets: 0,
    low_priority_tickets: 1,
    rejected_rows: 2,
  },
  tickets: [makeTicket('B1', 'Low', 3)],
  validation_errors: [
    { row_number: 3, ticket_id: 'B2', message: 'Pending hours cannot be negative (-5).' },
    { row_number: 4, ticket_id: null, message: 'Ticket ID is missing.' },
  ],
};
