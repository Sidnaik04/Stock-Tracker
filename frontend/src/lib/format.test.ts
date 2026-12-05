import { describe, expect, it } from "vitest";

import { direction, formatMoney, formatPercent, formatSigned } from "./format";

describe("formatMoney", () => {
  it("uses Indian grouping for INR", () => {
    expect(formatMoney("1234567.5", "INR")).toBe("₹12,34,567.50");
    expect(formatMoney("2950", "INR")).toBe("₹2,950.00");
  });
  it("uses US grouping for USD", () => {
    expect(formatMoney("1234567.5", "USD")).toBe("$1,234,567.50");
  });
  it("puts the minus sign before the currency", () => {
    expect(formatMoney("-12.345", "USD")).toBe("-$12.35");
  });
  it("handles missing and unknown values", () => {
    expect(formatMoney(null, "INR")).toBe("—");
    expect(formatMoney("abc", "INR")).toBe("—");
    expect(formatMoney("5", "EUR")).toBe("EUR 5.00");
  });
});

describe("formatSigned / formatPercent / direction", () => {
  it("signs changes", () => {
    expect(formatSigned("12.3", "INR")).toBe("+12.30");
    expect(formatSigned("-1234.5", "INR")).toBe("-1,234.50");
    expect(formatSigned("0")).toBe("0.00");
  });
  it("formats percentages", () => {
    expect(formatPercent("1.8")).toBe("+1.80%");
    expect(formatPercent("-0.304")).toBe("-0.30%");
    expect(formatPercent(null)).toBe("—");
  });
  it("derives direction", () => {
    expect(direction("0.01")).toBe("up");
    expect(direction("-2")).toBe("down");
    expect(direction("0")).toBe("flat");
    expect(direction(null)).toBe("flat");
  });
});
