"""Reference solutions. Server-side only: never rendered, never returned by the API.

They exist for two reasons: the solution-leak guard compares tutor replies with them,
and the test suite proves that every course task is solvable with its own tests.
"""

REFERENCE_SOLUTIONS: dict[str, str] = {
    "variables": (
        "def greet(name):\n"
        '    return f"Hello, {name}!"\n'
        "\n\n"
        "def full_name(first, last):\n"
        '    return f"{first} {last}"\n'
    ),
    "loops": (
        "def sum_to(n):\n"
        "    total = 0\n"
        "    for i in range(1, n + 1):\n"
        "        total += i\n"
        "    return total\n"
        "\n\n"
        "def count_down(n):\n"
        "    result = []\n"
        "    while n > 0:\n"
        "        result.append(n)\n"
        "        n -= 1\n"
        "    return result\n"
    ),
    "lists": (
        "def evens(nums):\n"
        "    return [x for x in nums if x % 2 == 0]\n"
        "\n\n"
        "def top_three(nums):\n"
        "    return sorted(nums, reverse=True)[:3]\n"
    ),
    "functions": (
        "def max_of_three(a, b, c):\n"
        "    best = a\n"
        "    if b > best:\n"
        "        best = b\n"
        "    if c > best:\n"
        "        best = c\n"
        "    return best\n"
        "\n\n"
        "def is_palindrome(text):\n"
        '    clean = text.lower().replace(" ", "")\n'
        "    return clean == clean[::-1]\n"
    ),
    "nested-loops": (
        "def multiplication_table(n):\n"
        "    table = []\n"
        "    for i in range(1, n + 1):\n"
        "        row = []\n"
        "        for j in range(1, n + 1):\n"
        "            row.append(i * j)\n"
        "        table.append(row)\n"
        "    return table\n"
    ),
    "dictionaries": (
        "def word_count(text):\n"
        "    counts = {}\n"
        "    for word in text.lower().split():\n"
        "        counts[word] = counts.get(word, 0) + 1\n"
        "    return counts\n"
    ),
    "files": (
        "def count_lines(path):\n"
        "    count = 0\n"
        "    with open(path) as f:\n"
        "        for line in f:\n"
        "            if line.strip():\n"
        "                count += 1\n"
        "    return count\n"
        "\n\n"
        "def save_list(path, items):\n"
        '    with open(path, "w") as f:\n'
        "        for item in items:\n"
        '            f.write(item + "\\n")\n'
    ),
    "search": (
        "def index_of(items, target):\n"
        "    for i, value in enumerate(items):\n"
        "        if value == target:\n"
        "            return i\n"
        "    return -1\n"
        "\n\n"
        "def is_sorted(items):\n"
        "    for i in range(len(items) - 1):\n"
        "        if items[i] > items[i + 1]:\n"
        "            return False\n"
        "    return True\n"
    ),
}


def _lab_references() -> dict[str, str]:
    from app.tutoring.lab_data import LAB_ID, LAB_REFERENCE_FILES, bundle

    return {LAB_ID: bundle(LAB_REFERENCE_FILES)}


LAB_REFERENCE_SOLUTIONS: dict[str, str] = _lab_references()


def reference_for(task_id: str) -> str:
    for source in (REFERENCE_SOLUTIONS, LAB_REFERENCE_SOLUTIONS):
        if task_id in source:
            return source[task_id]
    return ""
