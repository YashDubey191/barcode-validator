"""
algorithms.py
All the mathematics of the project lives here.

Check-digit systems:
    EAN-13   - 13 digits, product barcodes worldwide
    UPC-A    - 12 digits, product barcodes in USA / Canada
    Luhn     - any length, bank cards and IMEI phone numbers
    Verhoeff - any length, Aadhaar and other ID numbers

In every system the LAST digit is the check digit,
calculated from all the digits before it.
"""

ALGORITHMS = ["EAN-13", "UPC-A", "Luhn", "Verhoeff"]


def clean_number(text):
    """Remove spaces and hyphens. Return the digits, or None if anything else is present."""
    text = str(text).replace(" ", "").replace("-", "")
    if text == "" or not text.isdigit():
        return None
    return text


# ---------------------------------------------------------------------------
# EAN-13 and UPC-A: the same weighted-sum method with different weights
# Each function returns: (check digit, working shown on the page)
# ---------------------------------------------------------------------------

def weighted_check_digit(payload, weights):
    """Multiply digits by the two weights alternately, add, then (10 - total % 10) % 10."""
    rows = []
    total = 0
    for i, ch in enumerate(payload):
        w = weights[i % 2]
        total += int(ch) * w
        rows.append({"digit": ch, "op": "x" + str(w), "value": int(ch) * w})

    check = (10 - total % 10) % 10
    return check, {
        "labels": ["Digit", "Weight", "Result"],
        "rows": rows,
        "method": f"Multiply the digits by {weights[0]} and {weights[1]} alternately, then add them.",
        "formula": f"Total = {total}  →  check digit = (10 - {total} mod 10) mod 10 = {check}",
    }


def ean13_check_digit(first_12):
    return weighted_check_digit(first_12, [1, 3])


def upca_check_digit(first_11):
    return weighted_check_digit(first_11, [3, 1])


# ---------------------------------------------------------------------------
# Luhn: double every second digit from the right
# ---------------------------------------------------------------------------

def luhn_check_digit(payload):
    rows = []
    total = 0
    for i, ch in enumerate(payload):
        d = int(ch)
        position_from_right = len(payload) - 1 - i
        if position_from_right % 2 == 0:       # the digit next to the check digit is doubled first
            value = d * 2
            op = "x2"
            if value > 9:
                value = value - 9
                op = "x2-9"
        else:
            value = d
            op = "x1"
        total += value
        rows.append({"digit": ch, "op": op, "value": value})

    check = (10 - total % 10) % 10
    return check, {
        "labels": ["Digit", "Rule", "Value"],
        "rows": rows,
        "method": "From the right, double every second digit (subtract 9 if it goes above 9), then add.",
        "formula": f"Total = {total}  →  check digit = (10 - {total} mod 10) mod 10 = {check}",
    }


# ---------------------------------------------------------------------------
# Verhoeff: dihedral group D5 (symmetries of a pentagon) - three fixed tables
# ---------------------------------------------------------------------------

# Multiplication table of the dihedral group D5
VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]

# Permutation table: row (position % 8) scrambles the digit at that position
VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]

# Inverse: VERHOEFF_INV[x] combined with x gives 0
VERHOEFF_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_check_digit(payload):
    rows = []
    c = 0
    # Go from the right. Position 0 is kept for the check digit, so start at 1.
    for i, ch in enumerate(reversed(payload)):
        position = i + 1
        c = VERHOEFF_D[c][VERHOEFF_P[position % 8][int(ch)]]
        rows.append({"digit": ch, "op": "P" + str(position % 8), "value": c})

    check = VERHOEFF_INV[c]
    return check, {
        "labels": ["Digit (from right)", "Table", "Running result"],
        "rows": rows,
        "method": "From the right, scramble each digit with a permutation table, then combine it "
                  "with the running result using the D5 (pentagon symmetry) table.",
        "formula": f"Final result = {c}  →  check digit = inverse of {c} = {check}",
    }


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def calculate_check_digit(payload, algorithm):
    """Calculate the check digit from the digits that come before it."""
    if algorithm == "EAN-13":
        return ean13_check_digit(payload)
    if algorithm == "UPC-A":
        return upca_check_digit(payload)
    if algorithm == "Luhn":
        return luhn_check_digit(payload)
    return verhoeff_check_digit(payload)


def not_applicable_reason(number, algorithm):
    """EAN-13 and UPC-A need a fixed length. Return why a system cannot be used, or None."""
    if algorithm == "EAN-13" and len(number) != 13:
        return "needs 13 digits"
    if algorithm == "UPC-A" and len(number) != 12:
        return "needs 12 digits"
    if len(number) < 2:
        return "needs at least 2 digits"
    return None


def validate(number, algorithm):
    """Compare the last digit of the number with the check digit we calculate."""
    reason = not_applicable_reason(number, algorithm)
    if reason:
        return {"algorithm": algorithm, "applicable": False, "reason": reason}

    given = int(number[-1])
    expected, working = calculate_check_digit(number[:-1], algorithm)
    return {
        "algorithm": algorithm,
        "applicable": True,
        "valid": given == expected,
        "given": given,
        "expected": expected,
        "working": working,
    }


def detect_algorithm(number):
    """
    Choose the most suitable system for a number:
      13 digits         -> EAN-13 (product barcode length)
      12 digits         -> UPC-A  (product barcode length)
      passes Luhn       -> Luhn
      passes Verhoeff   -> Verhoeff
      14 to 19 digits   -> Luhn (bank card length)
      anything else     -> Verhoeff (ID number)
    """
    n = len(number)
    if n == 13:
        return "EAN-13", "13 digits - product barcode"
    if n == 12:
        return "UPC-A", "12 digits - product barcode (USA / Canada)"
    if validate(number, "Luhn")["valid"]:
        return "Luhn", "passes the bank card / IMEI test"
    if validate(number, "Verhoeff")["valid"]:
        return "Verhoeff", "passes the ID number test"
    if 14 <= n <= 19:
        return "Luhn", f"{n} digits - bank card length"
    return "Verhoeff", f"{n} digits - treated as an ID number"


def check_number(number):
    """Part 1: detect the system and validate the number with it."""
    algorithm, reason = detect_algorithm(number)
    result = validate(number, algorithm)
    result["number"] = number
    result["detect_reason"] = reason
    return result


# ---------------------------------------------------------------------------
# Part 2: valid number vs the same number with a typing mistake
# ---------------------------------------------------------------------------

def compare_numbers(original, modified):
    """Find the changed positions (1-based) and name the type of mistake."""
    changes = []
    for i in range(len(original)):
        if original[i] != modified[i]:
            changes.append({"position": i + 1, "from": original[i], "to": modified[i]})

    if len(changes) == 0:
        error_type = "No change"
    elif len(changes) == 1:
        error_type = "One wrong digit"
    elif len(changes) == 2 and changes[0]["from"] == changes[1]["to"] and changes[0]["to"] == changes[1]["from"]:
        if changes[1]["position"] - changes[0]["position"] == 1:
            error_type = "Two neighbouring digits swapped"
        else:
            error_type = "Two far-apart digits swapped"
    else:
        error_type = f"{len(changes)} digits changed"

    return changes, error_type


def missed_reason(algorithm, error_type, changes):
    """Short reason why a mistake slipped through."""
    if error_type == "Two neighbouring digits swapped":
        a, b = int(changes[0]["from"]), int(changes[1]["from"])
        if algorithm in ("EAN-13", "UPC-A") and abs(a - b) == 5:
            return f"{a} and {b} differ by 5, a known blind spot of {algorithm}."
        if algorithm == "Luhn" and {a, b} == {0, 9}:
            return "09 ↔ 90 is the known blind spot of Luhn."
    return "The changes cancel out, so the check digit still fits."


def run_experiment(original, modified):
    """
    For each system where the original is valid, check the changed number.
    If the changed number fails, the mistake was CAUGHT. If it still passes, it was MISSED.
    """
    changes, error_type = compare_numbers(original, modified)
    results = []
    for alg in ALGORITHMS:
        before = validate(original, alg)
        if not before["applicable"]:
            results.append({"algorithm": alg, "used": False, "reason": before["reason"]})
            continue
        if not before["valid"]:
            results.append({"algorithm": alg, "used": False, "reason": "original not valid here"})
            continue

        after = validate(modified, alg)
        if not after["valid"]:
            reason = f"Check digit should now be {after['expected']}, not {after['given']}."
        else:
            reason = missed_reason(alg, error_type, changes)

        results.append({"algorithm": alg, "used": True, "detected": not after["valid"], "reason": reason})
    return {"changes": changes, "error_type": error_type, "results": results}
