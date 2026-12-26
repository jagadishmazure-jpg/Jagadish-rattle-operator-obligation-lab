"""Operator proof obligations, simulated offline.

By Aventure Cloud. This is a teaching simulation, not Rattle and not AnTT.
It models one idea: in a language where operators carry obligations, every
arithmetic operation generates a small proof duty (no overflow, divisor not
zero, shift in range, index in bounds, cast lossless, result not NaN).
A duty is discharged by known facts, failed by a counterexample value, or
left open. Choosing a wrapping operator is the explicit alternative: the
overflow duty disappears because wrap-around is the defined meaning.
"""
from dataclasses import dataclass, field

RANGES = {"i8": (-128, 127), "i32": (-2**31, 2**31 - 1),
          "i64": (-2**63, 2**63 - 1), "u8": (0, 255),
          "u32": (0, 2**32 - 1), "usize": (0, 2**64 - 1)}
OPS = ("add", "sub", "mul", "div", "rem", "shl", "shr", "index", "cast", "fdiv")


@dataclass(frozen=True)
class Obligation:
    kind: str          # overflow | div-zero | shift-range | index-bounds | cast-loss | nan
    statement: str     # human-readable duty, e.g. "a + b fits in i32"
    op: str
    detail: str = ""


@dataclass
class Verdict:
    obligation: Obligation
    status: str        # proved | failed | open | defined-wrap
    evidence: str = ""


def generate(op, ty="i32", *, wrapping=False, target_ty=None, length=None):
    """Return the obligations one operator use creates."""
    if op not in OPS:
        raise ValueError(f"unknown op {op!r}; expected one of {OPS}")
    if ty not in RANGES and op != "fdiv":
        raise ValueError(f"unknown integer type {ty!r}")
    lo, hi = RANGES.get(ty, (0, 0))
    out = []
    if op in ("add", "sub", "mul"):
        sym = {"add": "+", "sub": "-", "mul": "*"}[op]
        if wrapping:
            out.append(Obligation("overflow",
                f"a {sym} b wraps modulo 2^bits in {ty} (defined, no duty)", op,
                "wrapping alternative chosen"))
        else:
            out.append(Obligation("overflow",
                f"{lo} <= a {sym} b <= {hi}  (result fits in {ty})", op))
    elif op in ("div", "rem"):
        out.append(Obligation("div-zero", "b != 0", op))
        if lo < 0:  # signed MIN / -1 overflows
            out.append(Obligation("overflow",
                f"not (a == {lo} and b == -1)  (MIN / -1 fits in {ty})", op))
    elif op in ("shl", "shr"):
        bits = {"i8": 8, "u8": 8, "i32": 32, "u32": 32, "i64": 64, "usize": 64}[ty]
        out.append(Obligation("shift-range", f"0 <= shift < {bits}", op))
        if op == "shl" and not wrapping:
            out.append(Obligation("overflow",
                f"a << shift fits in {ty} ({lo}..{hi})", op))
    elif op == "index":
        bound = str(length) if length is not None else "len(xs)"
        out.append(Obligation("index-bounds", f"0 <= i < {bound}", op))
    elif op == "cast":
        if target_ty not in RANGES:
            raise ValueError("cast needs a known target_ty")
        tlo, thi = RANGES[target_ty]
        out.append(Obligation("cast-loss",
            f"{tlo} <= a <= {thi}  (cast {ty} -> {target_ty} loses nothing)", op))
    elif op == "fdiv":
        out.append(Obligation("nan", "a / b is not NaN (no 0/0, no inf/inf)", op))
        out.append(Obligation("div-zero", "b != 0.0 or infinity is intended", op))
    return out


def _eval(op, a, b):
    return {"add": a + b, "sub": a - b, "mul": a * b,
            "div": None if b == 0 else abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1),
            "rem": None if b == 0 else a - (abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)) * b,
            "shl": a << b if 0 <= b < 128 else None,
            "shr": a >> b if 0 <= b < 128 else None}.get(op)


def check(obligations, facts):
    """Discharge obligations against concrete facts {a, b, i, shift, length...}.

    A fact set proves a duty when the values satisfy it, fails it when they
    violate it, and leaves it open when the needed values are absent. This
    mirrors a proof assistant in miniature: no facts, no proof.
    """
    verdicts = []
    for ob in obligations:
        if "defined, no duty" in ob.statement:
            verdicts.append(Verdict(ob, "defined-wrap", "wrap semantics chosen"))
            continue
        verdicts.append(_check_one(ob, facts))
    return verdicts


def _check_one(ob, f):
    a, b = f.get("a"), f.get("b")
    if ob.kind == "div-zero":
        if b is None:
            return Verdict(ob, "open", "divisor value unknown")
        return Verdict(ob, "proved" if b != 0 else "failed", f"b = {b}")
    if ob.kind == "shift-range":
        s = f.get("shift", b)
        if s is None:
            return Verdict(ob, "open", "shift amount unknown")
        bits = int(ob.statement.rsplit("<", 1)[1])
        return Verdict(ob, "proved" if 0 <= s < bits else "failed", f"shift = {s}")
    if ob.kind == "index-bounds":
        i, n = f.get("i", a), f.get("length")
        if i is None or n is None:
            return Verdict(ob, "open", "index or length unknown")
        return Verdict(ob, "proved" if 0 <= i < n else "failed", f"i = {i}, len = {n}")
    if ob.kind == "cast-loss":
        if a is None:
            return Verdict(ob, "open", "value unknown")
        parts = ob.statement.split("<=")
        lo = int(parts[0]); hi = int(parts[2].split("(")[0])
        return Verdict(ob, "proved" if lo <= a <= hi else "failed", f"a = {a}")
    if ob.kind == "nan":
        if a is None or b is None:
            return Verdict(ob, "open", "operands unknown")
        bad = (a == 0 and b == 0) or (abs(a) == float("inf") and abs(b) == float("inf"))
        return Verdict(ob, "failed" if bad else "proved", f"a = {a}, b = {b}")
    if ob.kind == "overflow":
        if a is None or (b is None and f.get("shift") is None):
            return Verdict(ob, "open", "operands unknown")
        if "MIN / -1" in ob.statement:
            lo = int(ob.statement.split("a == ")[1].split(" and")[0])
            bad = (a == lo and b == -1)
            return Verdict(ob, "failed" if bad else "proved", f"a = {a}, b = {b}")
        if ".." in ob.statement:
            rng = ob.statement.split("(")[1].rstrip(")")
            lo, hi = (int(x) for x in rng.split(".."))
        else:
            lo = int(ob.statement.split("<=")[0])
            hi = int(ob.statement.rsplit("<=", 1)[1].split("(")[0])
        val = _eval(ob.op, a, f.get("shift", b) if ob.op in ("shl", "shr") else b)
        if val is None:
            return Verdict(ob, "open", "result not computable from facts")
        return Verdict(ob, "proved" if lo <= val <= hi else "failed",
                       f"result = {val}, allowed {lo}..{hi}")
    return Verdict(ob, "open", "unrecognised obligation")


def summarise(verdicts):
    counts = {"proved": 0, "failed": 0, "open": 0, "defined-wrap": 0}
    for v in verdicts:
        counts[v.status] += 1
    if counts["failed"]:
        overall = "REJECTED: an obligation is false"
    elif counts["open"]:
        overall = "INCOMPLETE: open obligations remain (holes)"
    else:
        overall = "ACCEPTED: every obligation discharged or defined"
    return {**counts, "overall": overall}
