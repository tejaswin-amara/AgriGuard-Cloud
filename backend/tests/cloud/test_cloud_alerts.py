from datetime import timedelta

from app.cloud.alerts import evaluate, offline_alert
from cloud_helpers import now, reading
from hypothesis import given
from hypothesis import strategies as st


def seq(values, **fixed):
    t = now()
    return [
        reading(t - timedelta(minutes=len(values) - i), **{**fixed, **v})
        for i, v in enumerate(values)
    ]


def rules(rs):
    return {a.rule for a in evaluate(rs)}


def test_low_soil_needs_two_consecutive():
    assert rules(seq([{"soil": 10}, {"soil": 10}])) == {"LOW_SOIL_MOISTURE"}
    assert rules(seq([{"soil": 10}])) == set()
    assert rules(seq([{"soil": 10}, {"soil": 40}])) == set()


def test_heat_needs_three_consecutive():
    assert rules(seq([{"temp": 40}] * 3)) == {"HEAT_STRESS"}
    assert rules(seq([{"temp": 40}] * 2)) == set()


def test_fungal_needs_humid_and_warm():
    assert rules(seq([{"hum": 80, "temp": 25}] * 3)) == {"FUNGAL_PRESSURE"}
    assert rules(seq([{"hum": 80, "temp": 35}] * 3)) == set()
    assert rules(seq([{"hum": 70, "temp": 25}] * 3)) == set()


def test_alert_id_is_deterministic_per_hour_and_order_independent():
    rs = seq([{"temp": 40}] * 3)
    a, b = evaluate(rs)[0], evaluate(list(reversed(rs)))[0]
    assert a.alert_id == b.alert_id and a.alert_id.count("~") == 2


def test_offline_alert_message():
    assert "never" in offline_alert("d1", "f1", None, now()).message


@given(
    st.lists(
        st.tuples(st.floats(21, 100), st.floats(-10, 38), st.floats(0, 74)),
        min_size=0,
        max_size=12,
    )
)
def test_property_no_alerts_inside_safe_band(rows):
    # soil >= 21, temp <= 38, humidity < 75 can never trigger any rule
    rs = seq([{"soil": s, "temp": t, "hum": h} for s, t, h in rows])
    assert evaluate(rs) == []


@given(st.integers(min_value=3, max_value=12), st.floats(38.01, 60))
def test_property_sustained_heat_always_alerts(n, temp):
    assert "HEAT_STRESS" in rules(seq([{"temp": temp}] * n))


@given(st.permutations([0, 1, 2, 3]))
def test_property_order_independent(order):
    vals = [{"soil": 10}, {"soil": 10}, {"soil": 40}, {"soil": 10}]
    base = seq(vals)
    shuffled = [base[i] for i in order]
    assert {a.alert_id for a in evaluate(base)} == {
        a.alert_id for a in evaluate(shuffled)
    }
