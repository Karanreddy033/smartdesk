import { useMemo, useState } from 'react';
import type { Priority, Ticket } from '../types/api';

/** Search and priority filters. With no priority selected, every priority is shown. */
export function useTicketFilters(tickets: Ticket[]) {
  const [search, setSearch] = useState('');
  const [priorities, setPriorities] = useState<Priority[]>([]);

  const query = search.trim().toLowerCase();
  const filteredTickets = useMemo(
    () =>
      tickets.filter(
        (ticket) =>
          (priorities.length === 0 || priorities.includes(ticket.priority)) &&
          ticket.ticket_id.toLowerCase().includes(query),
      ),
    [tickets, priorities, query],
  );

  return {
    search,
    setSearch,
    priorities,
    togglePriority: (priority: Priority) =>
      setPriorities((current) =>
        current.includes(priority)
          ? current.filter((item) => item !== priority)
          : [...current, priority],
      ),
    clear: () => {
      setSearch('');
      setPriorities([]);
    },
    hasFilters: query !== '' || priorities.length > 0,
    /** Changes whenever the filters do. */
    filterKey: `${[...priorities].sort().join()}|${query}`,
    filteredTickets,
  };
}
