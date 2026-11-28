export function summarizePayouts(payouts) {
  const days = new Map();

  for (const payout of payouts) {
    if (payout.status !== "settled") continue;

    const day = payout.settledAt.slice(0, 10);
    if (!days.has(day)) {
      days.set(day, { day, count: 0, totalCents: 0, feeCents: 0 });
    }

    const row = days.get(day);
    row.count += 1;
    row.totalCents += payout.amountCents;
    row.feeCents = Math.round(row.totalCents / 40);
  }

  return Array.from(days.values());
}
