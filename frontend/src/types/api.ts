/** Response bodies of the SmartDesk API. These mirror backend/app/schemas. */

export type Priority = 'High' | 'Medium' | 'Low';
export type Severity = 'High' | 'Medium' | 'Low';

export interface ImportSummary {
  total_valid_tickets: number;
  open_tickets: number;
  closed_tickets: number;
  high_priority_tickets: number;
  medium_priority_tickets: number;
  low_priority_tickets: number;
  rejected_rows: number;
}

export interface Ticket {
  ticket_id: string;
  severity: Severity;
  pending_hours: number;
  status: 'Open' | 'Closed';
  priority: Priority;
  row_number: number;
}

export interface RejectedRow {
  row_number: number;
  ticket_id: string | null;
  message: string;
}

/** An import as listed in the history. */
export interface ImportListItem {
  import_id: number;
  filename: string;
  imported_at: string;
  summary: ImportSummary;
}

/** The complete result of one import. */
export interface ImportResult extends ImportListItem {
  /** Open tickets, already in priority order. */
  tickets: Ticket[];
  validation_errors: RejectedRow[];
}
