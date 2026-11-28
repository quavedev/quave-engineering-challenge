# Quave engineering challenge — Node.js backend

## Your task

A teammate used a coding agent to add a daily payout summary to a fictional payments service. Review the proposed implementation in `summary.mjs` against the product request below. Use your preferred coding agent to investigate, prioritize the issues you can demonstrate, and make focused fixes with regression tests.

## Product request

Finance needs one row per UTC calendar day for settled payouts. Each row contains the day (YYYY-MM-DD), the number of settled payouts, their total in integer USD cents, and the total fee in integer cents. The fee is 2.5% of each individual payout, rounded to the nearest cent (half a cent rounds up). Rows must be ordered by day, earliest first. An empty input returns an empty list.

The input is already scoped to one merchant. Each record is a distinct payout with a status of pending or settled, a settledAt ISO timestamp with an explicit timezone for settled payouts (null is allowed for pending payouts), and a positive integer amount in cents. Inputs are valid, and all amounts, intermediate products and totals fit within JavaScript's safe integer range. No database, server, authentication, or external payment provider is needed.

## Setup and delivery

Use Node.js 22 or newer. No package installation is needed. Run `node --test` from this directory. The supplied test is a starting point. The exercise time starts after the test runs successfully.

Spend about 60 minutes on the review and fixes. Include the updated source, tests, and a short REVIEW.md explaining your prioritized findings, how you verified them, how you used AI, and any unfinished work. Record a walkthrough of up to 10 minutes in English. Place REVIEW.md in this directory and follow the pull request instructions to export submission.patch. Reply privately to your invitation with the patch, PR URL and video link.
