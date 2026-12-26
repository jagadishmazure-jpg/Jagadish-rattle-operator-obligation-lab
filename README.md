# Rattle Operator Obligation Lab

By Aventure Cloud

Fictional, offline lab simulating operator proof obligations: every
arithmetic operation generates a small proof duty — no overflow on
add/sub/mul, divisor not zero (plus the signed MIN / -1 case), shift
amount in range, index in bounds, cast lossless, float result not NaN.
Duties are proved by known facts, failed by counterexample values, or
left open when facts are missing. Choosing a wrapping operator is the
explicit alternative: overflow becomes defined wrap-around and the duty
disappears. Standard library only.

This is a teaching simulation, not Rattle and not AnTT. No real proof
assistant runs here; concrete values stand in for proof terms so the
obligation idea can be seen and tested.

## How to run
    python scripts/demo.py
    python scripts/eval_gate.py
    python -m pytest -q

## Honest limits
Checking one concrete value pair is testing, not proving: a real proof
covers every input the types allow. Obligation statements here are
strings, not machine-checked propositions. Real systems discharge these
duties with tactics, invariants, and known facts from branches.
