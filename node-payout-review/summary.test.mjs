import assert from "node:assert/strict";
import test from "node:test";
import { summarizePayouts } from "./summary.mjs";

test("summarizes settled payouts and ignores pending ones", () => {
  const settledAt = "2026-10-01T18:00:00Z";
  const payouts = [
    { status: "settled", settledAt, amountCents: 400 },
    { status: "settled", settledAt, amountCents: 800 },
    { status: "pending", settledAt: null, amountCents: 100 },
  ];
  assert.deepEqual(summarizePayouts(payouts), [
    { day: "2026-10-01", count: 2, totalCents: 1200, feeCents: 30 },
  ]);
});
