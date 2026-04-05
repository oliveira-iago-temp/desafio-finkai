# Interview Challenge — LLM-powered Record Categorizer

## Goal

Build a small system that categorizes “records” (short text lines that look like bank statement entries) into normalized categories (e.g., `grocery`, `food_delivery`, `ride_hailing`, `transfer`, etc.).

You **must** call an **LLM** to classify records. You can add additional logic if you want, but an LLM call is required.

- Language: **your choice** (✅ **Go recommended**)
- Output: **structured JSON**
- Focus: correctness, clarity, reliability, and good documentation

---

## Problem

Given text records like:

- `Supermarket`
- `Banana`
- `Ifood`
- `Uber`
- `Transfer 100 to Alex`

…your system should return a structured classification.

### Categories (suggested)

You can use these categories (or propose your own, but document it):

- `grocery`
- `restaurant`
- `food_delivery`
- `ride_hailing`
- `transfer`
- `shopping`
- `subscription`
- `utilities`
- `health`
- `education`
- `travel`
- `entertainment`
- `salary`
- `fees`
- `other`

---

## Required Output Schema

For each input record, return:

```json
{
  "original": "Transfer 100 to Alex",
  "category": "transfer",
  "merchant_or_counterparty": "Alex",
  "direction": "out",
  "amount": 100.0,
  "currency": "BRL",
  "confidence": 0.87
}

