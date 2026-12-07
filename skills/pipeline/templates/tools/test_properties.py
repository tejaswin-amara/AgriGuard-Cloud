from hypothesis import given, strategies as st


def encode(value: int) -> str:
    return str(value)


def decode(text: str) -> int:
    return int(text)


@given(st.integers())
def test_round_trip(value):
    assert decode(encode(value)) == value
