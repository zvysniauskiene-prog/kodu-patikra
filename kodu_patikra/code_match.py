
import re

def norm(value):
    """Remove spaces, dots, slashes, dashes and all non-digits."""
    return re.sub(r"\D", "", value or "")

def trailing_zero_equivalent(a, b):
    """
    True when the only difference is omitted trailing zeros.
    Examples:
      3818 <-> 381800
      8548 <-> 854800
      84314 <-> 8431400
    But NOT:
      381 <-> 381800  (remaining suffix contains 8)
      2710 <-> 271019 (remaining suffix contains 19)
    """
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) < len(b) and b.startswith(a):
        return set(b[len(a):]) <= {"0"}
    if len(b) < len(a) and a.startswith(b):
        return set(a[len(b):]) <= {"0"}
    return False

def code_matches(input_code, rule_code, mode="prefix"):
    """
    Customs hierarchy + omitted trailing-zero matching.

    prefix:
      rule 25 matches 250220
      rule 381800 matches input 3818 because only trailing zeros are omitted
      rule 854800 matches input 8548
    exact:
      exact digits OR same code with omitted trailing zeros.
    """
    c, r = norm(input_code), norm(rule_code)
    if not c or not r:
        return False

    if mode == "exact":
        return c == r or trailing_zero_equivalent(c, r)

    # Normal customs heading/subheading hierarchy.
    if c.startswith(r):
        return True

    # User/document supplied shorter version where ONLY terminal zeros are absent.
    if len(c) < len(r) and r.startswith(c) and set(r[len(c):]) <= {"0"}:
        return True

    return False
