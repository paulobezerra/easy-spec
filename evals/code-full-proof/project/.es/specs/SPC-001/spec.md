# SPC-001 — Coupon on the cart total

## Objective
Give 10% off with the coupon.

## Context
`total` is in shop/cart.py; prices are integer cents. Errors live in shop/errors.py.

## Acceptance criteria
- C01 [unit] total(items, "SAVE10") -> 90% of the sum, truncated to an integer (one item, price 35, qty 3 -> 94); the coupon is accepted in any letter case; any other coupon, "" included, raises InvalidCoupon (a CartError); the items list is not changed

## Tasks
- T01 [improvement] (C01): accept the coupon

## Waves
1. T01
