import { useCallback, useRef, useState } from 'react';

export interface Notification {
  id: number;
  kind: 'success' | 'error';
  message: string;
}

export type Notify = (kind: Notification['kind'], message: string) => void;

/** The messages on screen. A new message replaces earlier ones of the same kind. */
export function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => {
    setNotifications((current) => current.filter((item) => item.id !== id));
  }, []);

  const notify = useCallback<Notify>((kind, message) => {
    const notification = { id: nextId.current++, kind, message };
    setNotifications((current) => [
      // Success also clears old errors, because the problem has been resolved.
      ...current.filter((item) => kind !== 'success' && item.kind !== kind),
      notification,
    ]);
  }, []);

  return { notifications, notify, dismiss };
}
