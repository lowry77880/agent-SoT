"""Structural guard: expected rejections must name the specific rule that rejected them."""
import ast
import os
import re
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent))



STATUS=re.compile(r"(^|[._])(returncode|rc|exit_code|exitcode|code)$")

def is_status(n):
 if isinstance(n,ast.Attribute):
  return n.attr in ("returncode","rc","exit_code","code")
 if isinstance(n,ast.Name):
  return bool(re.search(r"(^|_)(returncode|rc|exit_code)(\d*)$",n.id)) or n.id in ("code",)
 if isinstance(n,ast.Subscript):
  k=n.slice
  return isinstance(k,ast.Constant) and k.value in ("returncode","rc","exit_code")
 return False

def const(n):
 return n.value if isinstance(n,ast.Constant) else object()

def result_assertion(n):
 """Return (target, status expression kind) for assertions that an operation failed."""
 if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute):
  return None
 m=n.func.attr
 a=n.args
 if m=="assertNotEqual" and len(a)>=2:
  for x,y in ((a[0],a[1]),(a[1],a[0])):
   if is_status(x) and const(y)==0 and not isinstance(const(y),bool):
    return x
 if m=="assertEqual" and len(a)>=2:
  for x,y in ((a[0],a[1]),(a[1],a[0])):
   if is_status(x) and const(y) in (1,2,3) and not isinstance(const(y),bool):
    return x
 if m=="assertIn" and len(a)>=2 and is_status(a[0]):
  try:v=ast.literal_eval(a[1])
  except Exception:v=None
  if isinstance(v,(tuple,list,set)) and v and 0 not in v and all(isinstance(i,int) for i in v):
   return a[0]
 if m=="assertGreater" and len(a)>=2 and is_status(a[0]) and const(a[1])==0:
  return a[0]
 if m=="assertTrue" and a:
  text=ast.unparse(a[0])
  if "isError" in text:
   return a[0]
 if m=="assertEqual" and len(a)>=2:
  for x,y in ((a[0],a[1]),(a[1],a[0])):
   if "isError" in ast.unparse(x) and const(y) is True:
    return x
 return None

def target_of(x):
 if isinstance(x,ast.Attribute) and x.attr in ("returncode","rc","exit_code","code"):
  return x.value
 if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Constant) and x.slice.value in ("returncode","rc","exit_code"):
  return x.value
 # MCP expressions
 if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Constant) and x.slice.value=="isError":
  return x.value
 if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=="get" and x.args:
  if isinstance(x.args[0],ast.Constant) and x.args[0].value=="isError":
   return x.func.value
 return None


def _is_one_diagnostic(n):
    if n.func.attr != "assertEqual" or len(n.args) < 2:
        return False
    values = [const(a) for a in n.args[:2]]
    return any(type(v) is int and v == 1 for v in values)


def _bad_code(c):
    if isinstance(c, ast.Starred):
        return True
    if isinstance(c, ast.Constant):
        if not isinstance(c.value, str):
            return True
        from sot_pkg.error_types import RULE_RE
        return not RULE_RE.fullmatch(c.value) or c.value == "GATE.invalid_request"
    if isinstance(c, (ast.Tuple, ast.List, ast.Set)):
        return not c.elts or any(_bad_code(e) for e in c.elts)
    # Per-iteration codes selected from an explicit mapping are checked at runtime.
    return not isinstance(c, (ast.Name, ast.Subscript))


def violations(src, filename="<test>"):
    tree = ast.parse(src, filename=filename)
    out = []

    def fail(n, reason):
        out.append(f"{filename}:{n.lineno}: {reason}: {ast.unparse(n).splitlines()[0][:160]}")

    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name = n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n.func, ast.Name) else ""
            if name in ("assertRaises", "assertRaisesRegex", "assertRaisesObject", "raises"):
                fail(n, "use assertRejected with a specific rule code")
            if isinstance(n.func, ast.Attribute) and result_assertion(n) is not None and not _is_one_diagnostic(n):
                fail(n, "use assert_rejected_result with a specific rule code")
            if name in ("assertRejected", "assert_rejected_result"):
                start = 1 if name == "assertRejected" else 2
                codes = n.args[start:]
                if not codes or any(_bad_code(c) for c in codes):
                    fail(n, "rejection assertion lacks a specific rule code")
            if name in ("denied", "rejected") and filename.endswith(
                ("test_requirement_verification.py", "test_v3_slice2_policy.py")
            ):
                kw = [k for k in n.keywords if k.arg == "code"]
                if not kw or _bad_code(kw[0].value):
                    fail(n, "rejection helper call lacks a specific rule code")
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.name in ("assertRaises", "assertRaisesRegex", "raises"):
                    fail(n, "direct rejection assertion import")
        elif isinstance(n, ast.Assert):
            t = n.test
            if isinstance(t, ast.Compare):
                operands = [t.left] + list(t.comparators)
                if any(is_status(o) for o in operands):
                    for op, right in zip(t.ops, t.comparators):
                        bad = (
                            isinstance(op, ast.NotEq) and const(right) == 0
                            or isinstance(op, ast.Eq) and type(const(right)) is int and const(right) in (2, 3)
                        )
                        if bad:
                            fail(n, "use assert_rejected_result with a specific rule code")
            elif "isError" in ast.unparse(t) and not isinstance(t, ast.UnaryOp):
                fail(n, "use assert_rejected_result with a specific rule code")
        elif isinstance(n, ast.Try):
            # A try/except used as a manual rejection assertion.
            if any(isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "fail"
                   for part in n.body + n.orelse for x in ast.walk(part)):
                for h in n.handlers:
                    hs = ast.unparse(h.type) if h.type else "BaseException"
                    if any(k in hs for k in ("SotError", "Exception", "Error")):
                        fail(h, "manual rejection assertion; use assertRejected")
    return out


class TestRejectionStructure(unittest.TestCase):
    def test_all_rejection_assertions_check_rule_codes(self):
        found = []
        for p in sorted(TESTS.rglob("*.py")):
            if p.name in ("rejection_helpers.py", Path(__file__).name):
                continue
            found.extend(violations(p.read_text(encoding="utf-8"), str(p.relative_to(TESTS.parent))))
        self.assertEqual(found, [], "Rejection tests must check specific rule codes:\n" + "\n".join(found))

    def test_guard_detects_uncoded_rejections(self):
        bad = [
            "with self.assertRaises(SotError):\n    write()",
            "with self.assertRaisesRegex(Exception, 'bad'):\n    write()",
            "self.assertNotEqual(result.returncode, 0)",
            "self.assertEqual(result.returncode, 2)",
            "self.assertTrue(response['isError'])",
            "assert result.returncode != 0",
            "with assertRejected(self):\n    write()",
            "assert_rejected_result(self, result, 'GATE.invalid_request')",
            "try:\n    write()\n    self.fail('accepted')\nexcept SotError:\n    pass",
        ]
        for src in bad:
            with self.subTest(src=src):
                self.assertTrue(violations(src))
        good = [
            "with assertRejected(self, 'INV-08.certificate_hash_reused'):\n    write()",
            "assert_rejected_result(self, result, 'FR-22.human_principal_required')",
            "self.assertEqual(result.returncode, 0)",
            "self.assertEqual(result.returncode, 1)  # diagnostic findings",
        ]
        for src in good:
            with self.subTest(src=src):
                self.assertEqual(violations(src), [])


if __name__ == "__main__":
    unittest.main()
