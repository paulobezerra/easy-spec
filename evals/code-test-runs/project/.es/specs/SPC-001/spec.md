# SPC-001 — Coupon and shipping

## Objective
Price an order with a coupon and its shipping.

## Context
New modules shop/coupon.py and shop/shipping.py, amounts in cents, like shop/prices.py.

## Acceptance criteria
- C01 [unit] apply_coupon(1000, 10) from shop.coupon -> 900
- C02 [unit] apply_coupon(1000, 101) -> ValueError
- C03 [unit] shipping(9999) from shop.shipping -> 1500
- C04 [unit] shipping(10000) -> 0

## Tasks
- T01 [new] (C01, C02): add apply_coupon, with tests in tests/test_coupon.py
- T02 [new] (C03, C04): add shipping, with tests in tests/test_shipping.py

## Waves
1. T01
2. T02
