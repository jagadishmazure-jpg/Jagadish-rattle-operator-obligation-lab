import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from operator_obligation import generate, check, summarise

cases = [
    ("safe add", generate("add", "i32"), {"a": 40, "b": 2}),
    ("overflowing add", generate("add", "i32"), {"a": 2**31 - 1, "b": 1}),
    ("wrapping add", generate("add", "i32", wrapping=True), {"a": 2**31 - 1, "b": 1}),
    ("divide by zero", generate("div", "i32"), {"a": 10, "b": 0}),
    ("MIN / -1", generate("div", "i32"), {"a": -2**31, "b": -1}),
    ("shift too far", generate("shl", "i32"), {"a": 1, "shift": 32}),
    ("index past end", generate("index", "usize", length=3), {"i": 3, "length": 3}),
    ("narrowing cast", generate("cast", "i32", target_ty="i8"), {"a": 300}),
    ("0.0 / 0.0", generate("fdiv"), {"a": 0.0, "b": 0.0}),
    ("unknown operands", generate("mul", "i64"), {}),
]
for name, obs, facts in cases:
    vs = check(obs, facts)
    print(f"{name}: " + "; ".join(f"[{v.status}] {v.obligation.statement}" for v in vs))
    print("   ", summarise(vs)["overall"])
