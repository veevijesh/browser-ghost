import re

WORD_NUMBERS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}

# ✅❌ The teacher: marks each answer right or wrong
def check(answer, expected, kind):
    if not answer:
        return False
    if kind == "number":
        text = answer.lower().replace(",", "")
        # turn "Five" into "5" so word answers are understood too
        for word, digit in WORD_NUMBERS.items():
            text = re.sub(rf"\b{word}\b", digit, text)
        numbers = re.findall(r"\d+(?:\.\d+)?", text)
        return bool(numbers) and abs(float(numbers[0]) - expected) < 0.01
    return expected.lower() in answer.lower()