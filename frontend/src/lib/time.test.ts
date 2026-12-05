import { describe, expect, it } from "vitest";

import { formatIST, formatRelative } from "./time";

const NOW = new Date("2026-12-05T10:00:00Z"); // 15:30 IST

describe("formatIST", () => {
  it("converts UTC to IST (+05:30)", () => {
    expect(formatIST("2026-12-05T09:02:00Z", NOW)).toBe("5 Dec, 14:32 IST");
  });
  it("rolls over the date across IST midnight", () => {
    expect(formatIST("2026-12-04T19:00:00Z", NOW)).toBe("5 Dec, 00:30 IST");
  });
  it("adds the year for other years", () => {
    expect(formatIST("2025-03-01T00:00:00Z", NOW)).toBe("1 Mar 2025, 05:30 IST");
  });
});

describe("formatRelative", () => {
  it.each([
    ["2026-12-05T09:59:30Z", "just now"],
    ["2026-12-05T09:55:00Z", "5 min ago"],
    ["2026-12-05T07:00:00Z", "3 h ago"],
    ["2026-12-03T10:00:00Z", "2 d ago"],
  ])("%s → %s", (iso, expected) => {
    expect(formatRelative(iso, NOW)).toBe(expected);
  });
  it("falls back to an IST date after a week", () => {
    expect(formatRelative("2026-11-20T10:00:00Z", NOW)).toBe("20 Nov, 15:30 IST");
  });
});
