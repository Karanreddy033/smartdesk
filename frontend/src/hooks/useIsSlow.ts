import { useEffect, useState } from 'react';

const SLOW_AFTER_MS = 5000;

/** Becomes true once `isWaiting` has lasted long enough to need an explanation. */
export function useIsSlow(isWaiting: boolean): boolean {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    if (!isWaiting) return;
    const timer = setTimeout(() => setIsSlow(true), SLOW_AFTER_MS);
    return () => {
      clearTimeout(timer);
      setIsSlow(false);
    };
  }, [isWaiting]);

  return isWaiting && isSlow;
}
