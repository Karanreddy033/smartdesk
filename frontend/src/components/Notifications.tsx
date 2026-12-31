import { CircleAlert, CircleCheck, X } from 'lucide-react';
import { useEffect } from 'react';
import type { Notification } from '../hooks/useNotifications';

const SUCCESS_DURATION_MS = 6000;

interface NotificationsProps {
  notifications: Notification[];
  onDismiss: (id: number) => void;
}

export function Notifications({ notifications, onDismiss }: NotificationsProps) {
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed inset-x-4 bottom-4 z-10 flex flex-col items-end gap-2 sm:left-auto sm:w-96"
    >
      {notifications.map((notification) => (
        <Toast key={notification.id} notification={notification} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

interface ToastProps {
  notification: Notification;
  onDismiss: (id: number) => void;
}

function Toast({ notification: { id, kind, message }, onDismiss }: ToastProps) {
  const isError = kind === 'error';

  // Errors stay until dismissed so that there is time to read and act on them.
  useEffect(() => {
    if (isError) return;
    const timer = setTimeout(() => onDismiss(id), SUCCESS_DURATION_MS);
    return () => clearTimeout(timer);
  }, [id, isError, onDismiss]);

  return (
    <div
      role={isError ? 'alert' : 'status'}
      className="pointer-events-auto flex w-full items-start gap-3 rounded-xl border border-line bg-white p-4 text-sm shadow-lg"
    >
      {isError ? (
        <CircleAlert aria-hidden className="size-5 shrink-0 text-high" />
      ) : (
        <CircleCheck aria-hidden className="size-5 shrink-0 text-low" />
      )}
      <p className="min-w-0 flex-1 leading-5 wrap-anywhere">{message}</p>
      <button
        type="button"
        aria-label="Dismiss notification"
        onClick={() => onDismiss(id)}
        className="-m-1 rounded p-1 text-ink-muted hover:bg-canvas hover:text-ink"
      >
        <X aria-hidden className="size-4" />
      </button>
    </div>
  );
}
