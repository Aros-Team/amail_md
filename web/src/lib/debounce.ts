/**
 * Debounced callback for the live playground.
 *
 * Typing schedules a render after a quiet period instead of issuing one request
 * per keystroke. A manual render cancels the pending call so the same source is
 * not sent twice.
 */

/** Handle returned by {@link createDebouncer}. */
export interface Debouncer {
  /** Schedule the callback, replacing any pending call. */
  schedule(): void;
  /** Cancel a pending call, if any. */
  cancel(): void;
}

/**
 * Create a debounced callback.
 *
 * @param callback - Function to run once the quiet period elapses.
 * @param delayMs - Quiet period in milliseconds.
 * @returns A scheduler with `schedule` and `cancel`.
 */
export function createDebouncer(
  callback: () => void,
  delayMs: number,
): Debouncer {
  let timer: ReturnType<typeof setTimeout> | undefined;

  return {
    schedule() {
      if (timer !== undefined) {
        clearTimeout(timer);
      }
      timer = setTimeout(() => {
        timer = undefined;
        callback();
      }, delayMs);
    },
    cancel() {
      if (timer !== undefined) {
        clearTimeout(timer);
        timer = undefined;
      }
    },
  };
}
