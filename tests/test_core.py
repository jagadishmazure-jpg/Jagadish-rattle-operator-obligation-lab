import pytest
from operator_obligation import generate, check, summarise

def status(op, facts, **kw):
    return [v.status for v in check(generate(op, **kw), facts)]

def test_safe_add_proved():
    assert status("add", {"a": 40, "b": 2}, ty="i32") == ["proved"]

def test_overflowing_add_fails():
    assert status("add", {"a": 2**31 - 1, "b": 1}, ty="i32") == ["failed"]

def test_wrapping_add_is_defined_not_failed():
    assert status("add", {"a": 2**31 - 1, "b": 1}, ty="i32", wrapping=True) == ["defined-wrap"]

def test_sub_underflow_fails():
    assert status("sub", {"a": -2**31, "b": 1}, ty="i32") == ["failed"]

def test_mul_overflow_fails():
    assert status("mul", {"a": 100000, "b": 100000}, ty="i32") == ["failed"]

def test_div_zero_fails():
    assert "failed" in status("div", {"a": 10, "b": 0}, ty="i32")

def test_div_normal_proved():
    assert status("div", {"a": 10, "b": 3}, ty="i32") == ["proved", "proved"]

def test_min_div_minus_one_fails():
    assert status("div", {"a": -2**31, "b": -1}, ty="i32") == ["proved", "failed"]

def test_unsigned_div_has_no_min_case():
    assert len(generate("div", "u32")) == 1

def test_shift_at_width_fails():
    assert "failed" in status("shl", {"a": 1, "shift": 32}, ty="i32")

def test_shift_in_range_proved():
    assert status("shr", {"a": 8, "shift": 2}, ty="i32") == ["proved"]

def test_shl_overflow_fails():
    assert status("shl", {"a": 1, "shift": 31}, ty="i32") == ["proved", "failed"]

def test_index_in_bounds_proved():
    assert status("index", {"i": 2, "length": 3}, ty="usize", length=3) == ["proved"]

def test_index_at_length_fails():
    assert status("index", {"i": 3, "length": 3}, ty="usize", length=3) == ["failed"]

def test_negative_index_fails():
    assert status("index", {"i": -1, "length": 3}, ty="usize", length=3) == ["failed"]

def test_cast_lossless_proved():
    assert status("cast", {"a": 100}, ty="i32", target_ty="i8") == ["proved"]

def test_cast_lossy_fails():
    assert status("cast", {"a": 300}, ty="i32", target_ty="i8") == ["failed"]

def test_nan_case_fails():
    assert "failed" in status("fdiv", {"a": 0.0, "b": 0.0})

def test_unknown_operands_stay_open():
    assert status("mul", {}, ty="i64") == ["open"]

def test_summary_rejected_beats_open():
    vs = check(generate("div", "i32"), {"b": 0})
    assert summarise(vs)["overall"].startswith("REJECTED")

def test_summary_incomplete_with_open():
    vs = check(generate("add", "i32"), {})
    assert summarise(vs)["overall"].startswith("INCOMPLETE")

def test_unknown_op_rejected():
    with pytest.raises(ValueError):
        generate("pow", "i32")

def test_unknown_type_rejected():
    with pytest.raises(ValueError):
        generate("add", "i7")
