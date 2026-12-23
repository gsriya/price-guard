import json
from priceguard.checks import check_amount, check_change, check_currencies, check_intervals, review
from priceguard.currencies import show, to_major

RATES = json.load(open("examples/rates.json"))


def P(cur, amt, pid="p", product="pro", interval="month"):
    return {"id": pid, "product": product, "currency": cur, "unit_amount": amt, "interval": interval}


def codes(findings):
    return {c for _, c, _ in findings}


def test_minor_units():
    assert to_major(1000, "usd") == 10 and to_major(1000, "jpy") == 1000 and to_major(1000, "kwd") == 1
    assert show(225000, "jpy") == "225,000 JPY" and show(4600, "kwd") == "4.600 KWD"


def test_amount_rules():
    assert codes(check_amount(P("gbp", 20))) == {"below_minimum"}
    assert codes(check_amount(P("isk", 208050))) == {"whole_units"}
    assert check_amount(P("isk", 208000)) == []
    assert codes(check_amount(P("usd", -5))) == {"negative"}
    assert codes(check_amount(P("usd", 10 ** 12))) == {"too_many_digits"}


def test_hundred_x_change_is_blocked_but_normal_rise_is_not():
    assert codes(check_change(P("gbp", 1200), P("gbp", 120000))) == {"unit_mistake"}
    assert codes(check_change(P("gbp", 120000), P("gbp", 1200))) == {"unit_mistake"}
    assert codes(check_change(P("gbp", 1200), P("gbp", 4000))) == {"big_change"}
    assert check_change(P("gbp", 1200), P("gbp", 1500)) == []


def test_jpy_multiplied_by_100_is_caught_across_currencies():
    ps = [P("usd", 1500), P("eur", 1400), P("gbp", 1200), P("jpy", 225000)]
    f = check_currencies(ps, RATES)
    assert [c for _, c, m in f] == ["currency_unit_mistake"] and "JPY" in f[0][2]
    ok = [P("usd", 1500), P("eur", 1400), P("gbp", 1200), P("jpy", 2250), P("kwd", 4600)]
    assert check_currencies(ok, RATES) == []


def test_intervals():
    assert codes(check_intervals(P("usd", 1500), P("usd", 1440, interval="year"))) == {"yearly_cheaper"}
    assert codes(check_intervals(P("usd", 1500), P("usd", 20000, interval="year"))) == {"yearly_dearer"}
    assert check_intervals(P("usd", 1500), P("usd", 14400, interval="year")) == []


def test_examples_end_to_end():
    bad = review(json.load(open("examples/bad_change.json")), RATES)
    assert bad["decision"] == "block"
    assert codes(bad["findings"]) == {"unit_mistake", "whole_units", "below_minimum", "currency_unit_mistake", "yearly_cheaper"}
    good = review(json.load(open("examples/good_change.json")), RATES)
    assert good == {"decision": "ok", "findings": []}
