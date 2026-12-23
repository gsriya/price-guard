"""Each check returns findings: (severity, code, message). 'block' stops the change, 'warn' asks a human."""
from statistics import median
from .currencies import CARD_MAX_DIGITS, MINIMUM, WHOLE_UNITS_ONLY, exponent, show, to_major


def check_amount(p):
    out, cur, amt = [], p["currency"].lower(), p["unit_amount"]
    if amt < 0:
        out.append(("block", "negative", f"{show(amt, cur)} is negative"))
    if cur in WHOLE_UNITS_ONLY and amt % 100:
        out.append(("block", "whole_units", f"{cur.upper()} amounts must end in 00 (whole units only); got {amt}"))
    if 0 < amt < MINIMUM.get(cur, 0):
        out.append(("block", "below_minimum", f"{show(amt, cur)} is below the minimum charge of {show(MINIMUM[cur], cur)}"))
    if len(str(amt)) > CARD_MAX_DIGITS:
        out.append(("block", "too_many_digits", f"{amt} has more than {CARD_MAX_DIGITS} digits"))
    return out


def check_change(old, new):
    """A jump of ~100x or ~1000x between old and new price is almost always a unit mistake."""
    out = []
    if not old or old["currency"] != new["currency"] or not old["unit_amount"] or not new["unit_amount"]:
        return out
    r = new["unit_amount"] / old["unit_amount"]
    cur = new["currency"]
    for f in (100, 1000):
        for ratio, word in ((f, "up"), (1 / f, "down")):
            if abs(r / ratio - 1) < 0.15:
                out.append(("block", "unit_mistake",
                            f"price goes {word} {f}x ({show(old['unit_amount'], cur)} -> {show(new['unit_amount'], cur)}): "
                            f"looks like a minor-unit mistake ({cur.upper()} has {exponent(cur)} decimals)"))
                return out
    if r > 3 or r < 1 / 3:
        out.append(("warn", "big_change", f"price changes {r:.1f}x ({show(old['unit_amount'], cur)} -> {show(new['unit_amount'], cur)})"))
    return out


def check_currencies(prices, rates):
    """Prices for one product in several currencies should be similar after conversion.
    rates: units of base currency per 1 major unit of each currency."""
    out = []
    base = {p["currency"]: to_major(p["unit_amount"], p["currency"]) * rates[p["currency"]]
            for p in prices if p["currency"] in rates}
    if len(base) < 3:
        return out
    mid = median(base.values())
    for cur, v in base.items():
        r = v / mid
        if r > 50 or r < 1 / 50:
            out.append(("block", "currency_unit_mistake",
                        f"{cur.upper()} price is {r:.0f}x the other currencies: amount probably multiplied by 100 "
                        f"({cur.upper()} has {exponent(cur)} decimals)" if r > 1 else
                        f"{cur.upper()} price is 1/{1 / r:.0f} of the other currencies: amount probably divided by 100"))
        elif r > 1.3 or r < 0.7:
            out.append(("warn", "currency_mismatch", f"{cur.upper()} price is {r:.2f}x the median of the other currencies"))
    return out


def check_intervals(monthly, yearly):
    """A yearly plan should cost more than one month and not more than 12 months."""
    out = []
    if not monthly or not yearly or monthly["currency"] != yearly["currency"]:
        return out
    m, y = monthly["unit_amount"], yearly["unit_amount"]
    cur = monthly["currency"]
    if y <= m:
        out.append(("block", "yearly_cheaper", f"yearly {show(y, cur)} is not more than monthly {show(m, cur)}: intervals swapped?"))
    elif y > 12 * m:
        out.append(("warn", "yearly_dearer", f"yearly {show(y, cur)} costs more than 12 x monthly {show(m, cur)}"))
    return out


def review(change, rates=None):
    """change = {"new": [prices], "old": {price_id: price}}; returns findings and an overall decision."""
    findings = []
    new = change["new"]
    old = change.get("old", {})
    for p in new:
        findings += [(s, c, f"{p['id']}: {m}") for s, c, m in check_amount(p)]
        findings += [(s, c, f"{p['id']}: {m}") for s, c, m in check_change(old.get(p["id"]), p)]
    by_product = {}
    for p in new:
        by_product.setdefault((p["product"], p.get("interval", "one_time")), []).append(p)
    if rates:
        for (prod, iv), ps in by_product.items():
            findings += [(s, c, f"{prod} ({iv}): {m}") for s, c, m in check_currencies(ps, rates)]
    for p in new:
        if p.get("interval") == "month":
            y = next((q for q in new if q["product"] == p["product"] and q.get("interval") == "year"
                      and q["currency"] == p["currency"]), None)
            findings += [(s, c, f"{p['product']}: {m}") for s, c, m in check_intervals(p, y)]
    decision = "block" if any(s == "block" for s, _, _ in findings) else "review" if findings else "ok"
    return {"decision": decision, "findings": findings}
