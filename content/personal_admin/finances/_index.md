---
title: Finances — index
purpose: "Map of the finances folder: company bookkeeping (if you run a company), private bank exports, insurance, and the yearly finances project; read before filing a financial document or answering a money question."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [finances]
---

# Finances

Money records and the project that keeps them in order. Facts and documents only; financial decisions stay yours, and costly or unusual recommendations get an outside check (`/external-review`).

## Layout

Create the folders you need:

| Folder | What it holds |
|---|---|
| *private/* | Your personal bank and payment-service exports: raw downloads under *raw/*, renamed with their date range, and generated ledgers built from them. Don't hand-edit a generated ledger |
| `<company>/` | If you run a company: receipts, invoices and bank statements per quarter for whoever does the bookkeeping, with a `CLAUDE.md` holding the company facts and the open items. Company money never mixes with *private/* |
| *insurances/* | One overview per policy (insurer, number, coverage, deductible, premium, term, how to claim, history) with its original documents in a subfolder |
| `finances_<year>/` | The year's finances project, with the same three files as any project: `overview_finances_<year>.md`, `plan_finances_<year>.md`, `progress_finances_<year>.md`, and its next step as a task (`content/projects/_index.md`) |

## Rules

- Raw exports are kept as downloaded; derived files are regenerable and say which script builds them.
- Passwords for encrypted statements, account numbers and tax identifiers are written down only where you have decided they belong.
- A deadline from a letter (tax filing, payment, notice period) becomes a task the same turn.
