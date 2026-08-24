"""An unreadable round must never become a finding.

The earlier contract this replaces defaulted an unparseable answer to
CONDITIONAL and MEDIUM, which wrote an assessment nobody had made onto the chain
and attached it to somebody's asset. Everything here is about that not happening.

Runs offline.

    python tests/records_no_verdict.py
"""
import io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, "..", "provenance.py"), encoding="utf-8").read()
ns = {}
exec(compile(SRC[:SRC.index("class Provenance")].replace("from genlayer import *", ""), "p", "exec"), ns)
read_support, read_gaps, digest = ns["_read_support"], ns["_read_gaps"], ns["_digest"]

cases = [
    ('{"support":"SUPPORTED","gaps":[]}', "SUPPORTED"),
    ('{"support":"ASSERTED","gaps":["value"]}', "ASSERTED"),
    ('  {"support": "supported"} ', "SUPPORTED"),
    ("Everything here is ASSERTED.", "ASSERTED"),
    ("The claims are SUPPORTED by the registry entry.", "SUPPORTED"),
    ("Normally SUPPORTED, but here ASSERTED.", "ASSERTED"),
    ("This is NOT SUPPORTED by anything.", "ASSERTED"),
    ("", ""),
    ("complete gibberish", ""),
    ('{"support":"PARTIAL"}', ""),
    ('{"support":""}', ""),
]

fails = 0
for raw, want in cases:
    got = read_support(raw)
    ok = got == want
    fails += not ok
    print(("  ok  " if ok else " FAIL "), repr(raw)[:38].ljust(40), "->", got or "(no finding)")

checks = [
    ("gaps survive a good answer", read_gaps('{"support":"ASSERTED","gaps":["a","b"]}') == ["a", "b"]),
    ("gaps from junk are empty", read_gaps("not json") == []),
    ("the digest pins the exact words", digest("a b") != digest("a  b")),
]
for name, ok in checks:
    fails += not ok
    print(("  ok  " if ok else " FAIL "), name)

print()
print("no unreadable round becomes an assessment" if not fails else "%d failed" % fails)
sys.exit(1 if fails else 0)
