import { useEffect, useRef } from "react";

/** How often leaderboards re-fetch while they are on screen. */
export const LEADERBOARD_REFRESH_MS = 30000;

/**
 * Calls `callback` every `intervalMs` while the tab is visible, and once more
 * as soon as a hidden tab becomes visible again. A phone in a pocket does not
 * poll; a phone taken out shows fresh data right away.
 */
export function usePolling(callback: () => void, intervalMs: number, enabled = true) {
  const callbackRef = useRef(callback);

  useEffect(() => {
    callbackRef.current = callback;
  });

  useEffect(() => {
    if (!enabled) return;
    const tick = () => {
      if (document.visibilityState === "visible") callbackRef.current();
    };
    const handle = window.setInterval(tick, intervalMs);
    document.addEventListener("visibilitychange", tick);
    return () => {
      window.clearInterval(handle);
      document.removeEventListener("visibilitychange", tick);
    };
  }, [intervalMs, enabled]);
}
