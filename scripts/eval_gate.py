import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from operator_obligation import generate, check, summarise

checks = [
    summarise(check(generate("add", "i32"), {"a": 1, "b": 2}))["overall"].startswith("ACCEPTED"),
    summarise(check(generate("add", "i32"), {"a": 2**31 - 1, "b": 1}))["failed"] == 1,
    summarise(check(generate("add", "i32", wrapping=True), {"a": 2**31 - 1, "b": 1}))["defined-wrap"] == 1,
    summarise(check(generate("div", "i32"), {"a": 1, "b": 0}))["failed"] >= 1,
    summarise(check(generate("mul", "i64"), {}))["open"] == 1,
]
print("checks:", checks)
ok = all(checks)
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
