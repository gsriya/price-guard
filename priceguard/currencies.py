"""Currency rules, following Stripe's 'Supported currencies' docs (checked Dec 2026).

Amounts are always in the currency's minor unit, like the Stripe API:
1000 = 10.00 USD, but 1000 = 1,000 JPY.
"""
ZERO_DECIMAL = {"bif", "clp", "djf", "gnf", "jpy", "kmf", "krw", "mga", "pyg", "rwf",
                "vnd", "vuv", "xaf", "xof", "xpf"}
THREE_DECIMAL = {"bhd", "jod", "kwd", "omr", "tnd"}
# zero-decimal in practice, but sent as two-decimal values that must end in 00
WHOLE_UNITS_ONLY = {"isk", "ugx"}
# minimum charge, in minor units (from the same docs page)
MINIMUM = {"usd": 50, "gbp": 30, "eur": 50, "jpy": 50, "krw": 50, "aud": 50, "cad": 50,
           "chf": 50, "inr": 50, "sgd": 50, "nzd": 50, "hkd": 400, "sek": 300, "nok": 300,
           "dkk": 250, "pln": 200, "mxn": 1000, "huf": 17500}
CARD_MAX_DIGITS = 12


def exponent(cur):
    cur = cur.lower()
    if cur in ZERO_DECIMAL:
        return 0
    if cur in THREE_DECIMAL:
        return 3
    return 2


def to_major(amount, cur):
    return amount / 10 ** exponent(cur)


def show(amount, cur):
    e = exponent(cur)
    return f"{to_major(amount, cur):,.{e}f} {cur.upper()}"
