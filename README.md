# price-guard

A pre-flight check for price changes: **it stops a costly pricing mistake before
customers are charged.** Run it in CI or before a pricing script pushes new prices,
and it blocks the change, or asks a human, with a message that says what probably
went wrong.

Stripe's intern projects include "user-facing solutions that prevent costly pricing
mistakes". This is my small take on that problem.

## The mistakes it catches

Amounts are in the currency's minor unit, as in the Stripe API (`1500` = 15.00 USD, but
`1500` = 1,500 JPY). That one rule causes most of the expensive bugs:

| Check | Example it blocks |
|---|---|
| Minor-unit slip on a change | GBP 12.00 becomes GBP 1,200.00 (someone multiplied by 100 twice) |
| Zero-decimal currency multiplied by 100 | JPY price set to 225000 (¥225,000) when ¥2,250 was meant |
| Cross-currency outlier | one currency's price is 50x+ the others after conversion (warn at 30% off) |
| Whole-units-only currencies | ISK and UGX amounts must end in 00 |
| Minimum charge | GBP 0.20 is below the 0.30 GBP minimum |
| Plan intervals | a yearly price that is not more than the monthly price (intervals swapped?) |
| Size limit | more than 12 digits, the card-payment limit |

Currency rules (zero-decimal, three-decimal, ISK/UGX, minimums) follow Stripe's
"Supported currencies" docs as of December 2026 and live in one file,
`priceguard/currencies.py`, so they are easy to update.

## Try it

```bash
pip install -r requirements.txt     # only pytest
pytest -q                           # 6 tests
python -m priceguard examples/bad_change.json examples/rates.json
```

```
decision: BLOCK
  [block] unit_mistake: pro_gbp_m: price goes up 100x (12.00 GBP -> 1,200.00 GBP): looks like a minor-unit mistake (GBP has 2 decimals)
  [block] whole_units: pro_isk_m: ISK amounts must end in 00 (whole units only); got 208050
  [block] below_minimum: tip_gbp: 0.20 GBP is below the minimum charge of 0.30 GBP
  [block] currency_unit_mistake: pro (month): GBP price is 101x the other currencies: amount probably multiplied by 100 (GBP has 2 decimals)
  [block] currency_unit_mistake: pro (month): JPY price is 100x the other currencies: amount probably multiplied by 100 (JPY has 0 decimals)
  [block] yearly_cheaper: pro: yearly 14.40 USD is not more than monthly 15.00 USD: intervals swapped?
```

The same prices entered correctly (`examples/good_change.json`) give `decision: OK`
with no findings. The command exits 1 on a block, so a CI job or deploy script stops.

## Design choices

- **Block vs review.** Near-certain mistakes (100x jumps, invalid amounts) block.
  Things that can be intentional (a 3x price rise, a currency 40% above the others)
  only ask a human, so the tool does not get switched off for crying wolf.
- **Messages explain the likely cause**, not just "invalid", so the fix is quick.
- **No network calls.** Exchange rates are passed in, so results are repeatable in tests.

## What I would add next

- Read proposed prices straight from a Stripe Price list export or a pull request diff.
- Check coupons and tiered prices the same way.
- Compare against what similar merchants charge to catch subtler outliers.

Built by [Sriya Gurrawar](https://github.com/gsriya), MSc Cloud Computing, University of East London.
