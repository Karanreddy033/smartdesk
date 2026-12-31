import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { errorResponse, jsonResponse, stubApi, toListItem } from '../test/fakeApi';
import { resultWithErrors, sampleResult } from '../test/fixtures';
import { DashboardPage } from './DashboardPage';

const csvFile = (name = 'sample_tickets.csv') => new File(['Ticket ID'], name, { type: 'text/csv' });

const emptyHistory = { 'GET /api/imports': () => jsonResponse([]) };
const savedImports = {
  'GET /api/imports': () => jsonResponse([toListItem(resultWithErrors), toListItem(sampleResult)]),
  'GET /api/imports/1': () => jsonResponse(sampleResult),
  'GET /api/imports/2': () => jsonResponse(resultWithErrors),
};

/** Record the name of each file the page saves. */
function watchDownloads(): string[] {
  const names: string[] = [];
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    names.push(this.download);
  });
  return names;
}

async function renderEmptyDashboard() {
  render(<DashboardPage />);
  await screen.findByRole('heading', { name: 'No tickets imported yet' });
}

describe('uploading', () => {
  it('sends the file and shows its results', async () => {
    const fetchMock = stubApi({
      ...emptyHistory,
      'POST /api/imports': () => jsonResponse(sampleResult, 201),
    });
    await renderEmptyDashboard();
    const file = csvFile();

    await userEvent.upload(screen.getByLabelText('CSV file'), file);

    const heading = await screen.findByRole('heading', { name: 'sample_tickets.csv' });
    expect(heading).toHaveFocus();
    expect(screen.getByRole('table', { name: 'Open tickets in priority order' })).toBeInTheDocument();
    expect(screen.getByText('Imported 6 valid tickets from sample_tickets.csv.')).toBeInTheDocument();
    const history = screen.getByRole('table', { name: 'Previous imports' });
    expect(within(history).getByText('Shown above')).toBeInTheDocument();
    const body = fetchMock.mock.calls.at(-1)?.[1]?.body as FormData;
    expect(body.get('file')).toEqual(file);
  });

  it('shows progress and blocks a second upload while the first is running', async () => {
    let finish: (response: Response) => void = () => {};
    stubApi({
      ...emptyHistory,
      'POST /api/imports': () => new Promise<Response>((resolve) => (finish = resolve)),
    });
    await renderEmptyDashboard();

    await userEvent.upload(screen.getByLabelText('CSV file'), csvFile());
    expect(screen.getByText('Processing sample_tickets.csv')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Upload CSV' })).toBeDisabled();

    finish(jsonResponse(sampleResult, 201));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Upload CSV' })).toBeEnabled());
  });

  it('shows the reason when the backend refuses the file', async () => {
    stubApi({
      ...emptyHistory,
      'POST /api/imports': () =>
        errorResponse(422, 'missing_columns', 'Missing required column: Severity.'),
    });
    await renderEmptyDashboard();

    await userEvent.upload(screen.getByLabelText('CSV file'), csvFile());

    expect(await screen.findByRole('alert')).toHaveTextContent('Missing required column: Severity.');
    expect(screen.getByRole('heading', { name: 'No tickets imported yet' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Dismiss notification' }));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('refuses other file types without contacting the backend', async () => {
    const fetchMock = stubApi(emptyHistory);
    await renderEmptyDashboard();
    fetchMock.mockClear();

    await userEvent
      .setup({ applyAccept: false })
      .upload(screen.getByLabelText('CSV file'), csvFile('tickets.xlsx'));

    expect(await screen.findByRole('alert')).toHaveTextContent('"tickets.xlsx" is not a CSV file.');
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('accepts a dropped file, one at a time', async () => {
    stubApi({ ...emptyHistory, 'POST /api/imports': () => jsonResponse(sampleResult, 201) });
    await renderEmptyDashboard();
    const dropZone = screen.getByRole('region', { name: 'Upload tickets' });

    fireEvent.drop(dropZone, { dataTransfer: { files: [csvFile('a.csv'), csvFile('b.csv')] } });
    expect(await screen.findByRole('alert')).toHaveTextContent('Upload one CSV file at a time.');

    fireEvent.drop(dropZone, { dataTransfer: { files: [csvFile()] } });
    expect(await screen.findByRole('heading', { name: 'sample_tickets.csv' })).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });
});

describe('import history', () => {
  it('opens the latest import on arrival', async () => {
    stubApi(savedImports);
    render(<DashboardPage />);

    expect(await screen.findByRole('heading', { name: 'with_errors.csv' })).toBeInTheDocument();
    expect(screen.getByText('Ticket ID is missing.')).toBeInTheDocument();
  });

  it('reopens an earlier import and starts with cleared filters', async () => {
    stubApi(savedImports);
    render(<DashboardPage />);
    await userEvent.type(await screen.findByLabelText('Search by Ticket ID'), 'B1');

    await userEvent.click(
      screen.getByRole('button', { name: /^View results of sample_tickets\.csv/ }),
    );

    expect(await screen.findByRole('heading', { name: 'sample_tickets.csv' })).toHaveFocus();
    expect(screen.getByLabelText('Search by Ticket ID')).toHaveValue('');
    expect(screen.getByText('T004')).toBeInTheDocument();
    expect(screen.queryByText('Ticket ID is missing.')).not.toBeInTheDocument();
  });

  it('keeps the current results when an import cannot be opened', async () => {
    stubApi({
      ...savedImports,
      'GET /api/imports/1': () => errorResponse(404, 'import_not_found', 'Import 1 does not exist.'),
    });
    render(<DashboardPage />);

    await userEvent.click(await screen.findByRole('button', { name: /^View results of sample/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Import 1 does not exist.');
    expect(screen.getByRole('heading', { name: 'with_errors.csv' })).toBeInTheDocument();
  });

  it('offers a retry when the backend is unreachable', async () => {
    let isOnline = false;
    stubApi({
      'GET /api/imports': () =>
        isOnline ? jsonResponse([]) : Promise.reject(new TypeError('Failed to fetch')),
    });
    render(<DashboardPage />);

    expect(await screen.findByText('Your imports could not be loaded')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Upload CSV' })).toBeDisabled();

    isOnline = true;
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(
      await screen.findByRole('heading', { name: 'No tickets imported yet' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Upload CSV' })).toBeEnabled();
  });
});

describe('the public website', () => {
  it('asks visitors to use made-up data', async () => {
    vi.stubEnv('PROD', true);
    stubApi(emptyHistory);
    await renderEmptyDashboard();

    expect(screen.getByRole('note')).toHaveTextContent('upload made-up ticket data only');
  });

  it('does not show the notice during local development', async () => {
    stubApi(emptyHistory);
    await renderEmptyDashboard();

    expect(screen.queryByRole('note')).not.toBeInTheDocument();
  });

  it('explains a long wait while the server wakes up', async () => {
    vi.useFakeTimers();
    try {
      stubApi({ 'GET /api/imports': () => new Promise<Response>(() => {}) });
      render(<DashboardPage />);
      expect(screen.queryByText(/The server is waking up/)).not.toBeInTheDocument();

      act(() => vi.advanceTimersByTime(5000));

      expect(screen.getByText(/The server is waking up/)).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });
});

describe('downloads', () => {
  it('saves the sample CSV with confirmation', async () => {
    const downloads = watchDownloads();
    stubApi(emptyHistory);
    await renderEmptyDashboard();

    await userEvent.click(screen.getByRole('button', { name: 'Download sample CSV' }));

    expect(downloads).toEqual(['sample_tickets.csv']);
    const blob = vi.mocked(URL.createObjectURL).mock.calls[0]?.[0] as Blob;
    expect(await blob.text()).toContain('T004,Low,52,Open');
    expect(screen.getByText('Downloaded sample_tickets.csv.')).toBeInTheDocument();
  });

  it('exports the open import under the name chosen by the backend', async () => {
    const downloads = watchDownloads();
    stubApi({
      ...savedImports,
      'GET /api/imports/2/export': () =>
        new Response('csv', {
          headers: {
            'Content-Type': 'text/csv; charset=utf-8',
            'Content-Disposition': 'attachment; filename="smartdesk-import-2-prioritized.csv"',
          },
        }),
    });
    render(<DashboardPage />);

    await userEvent.click(await screen.findByRole('button', { name: 'Export prioritized CSV' }));

    expect(
      await screen.findByText('Downloaded smartdesk-import-2-prioritized.csv.'),
    ).toBeInTheDocument();
    expect(downloads).toEqual(['smartdesk-import-2-prioritized.csv']);
  });

  it('reports a failed export', async () => {
    const downloads = watchDownloads();
    stubApi({
      ...savedImports,
      'GET /api/imports/2/export': () => errorResponse(500, 'internal_error', 'Something went wrong.'),
    });
    render(<DashboardPage />);

    await userEvent.click(await screen.findByRole('button', { name: 'Export prioritized CSV' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong.');
    expect(downloads).toEqual([]);
  });
});
