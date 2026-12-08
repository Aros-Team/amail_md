import { afterEach, describe, expect, it, vi } from "vitest";

import { createDebouncer } from "../src/lib/debounce";

afterEach(() => {
  vi.useRealTimers();
});

describe("createDebouncer", () => {
  it("runs the callback once after the quiet period", () => {
    vi.useFakeTimers();
    const calls: string[] = [];
    const debouncer = createDebouncer(() => calls.push("render"), 300);

    debouncer.schedule();
    debouncer.schedule();
    debouncer.schedule();

    expect(calls).toHaveLength(0);
    vi.advanceTimersByTime(299);
    expect(calls).toHaveLength(0);
    vi.advanceTimersByTime(1);
    expect(calls).toEqual(["render"]);
  });

  it("restarts the quiet period on every schedule", () => {
    vi.useFakeTimers();
    const calls: string[] = [];
    const debouncer = createDebouncer(() => calls.push("render"), 300);

    debouncer.schedule();
    vi.advanceTimersByTime(200);
    debouncer.schedule();
    vi.advanceTimersByTime(200);

    expect(calls).toHaveLength(0);
    vi.advanceTimersByTime(100);
    expect(calls).toEqual(["render"]);
  });

  it("cancels a pending callback", () => {
    vi.useFakeTimers();
    const calls: string[] = [];
    const debouncer = createDebouncer(() => calls.push("render"), 300);

    debouncer.schedule();
    debouncer.cancel();
    vi.advanceTimersByTime(1000);

    expect(calls).toHaveLength(0);
  });

  it("runs again after a completed call", () => {
    vi.useFakeTimers();
    const calls: string[] = [];
    const debouncer = createDebouncer(() => calls.push("render"), 300);

    debouncer.schedule();
    vi.advanceTimersByTime(300);
    debouncer.schedule();
    vi.advanceTimersByTime(300);

    expect(calls).toEqual(["render", "render"]);
  });
});
