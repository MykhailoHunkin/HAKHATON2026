"""Course content: Python tasks with tests and hints, and short lessons."""

TASKS: list[dict] = [{'id': 'variables',
  'step': 1,
  'title': 'Variables and strings',
  'summary': 'Store values in variables and build text with f-strings.',
  'topic': 'Basics',
  'difficulty': 'Easy',
  'xp': 60,
  'goal': 'Learn to store values in variables and combine them into text using f-strings.',
  'description': ['Programs keep data in variables and often need to turn that data into a '
                  'message for the user.',
                  'Write two small functions that build strings from their arguments.'],
  'requirements': ['greet(name) returns the text Hello, <name>! — for example greet("Ana") gives '
                   '"Hello, Ana!".',
                   'full_name(first, last) returns the first and last name separated by one '
                   'space.',
                   'Use return, not print — the tests check the returned value.'],
  'examples': [{'call': 'greet("Ana")', 'result': '"Hello, Ana!"'},
               {'call': 'full_name("Ada", "Lovelace")', 'result': '"Ada Lovelace"'}],
  'starter_code': 'def greet(name):\n    pass\n\n\ndef full_name(first, last):\n    pass\n',
  'function_names': ['greet', 'full_name'],
  'tests': [{'name': 'greet builds the greeting',
             'code': 'assert greet("Ana") == "Hello, Ana!", f"greet(\'Ana\') returned '
                     '{greet(\'Ana\')!r}"'},
            {'name': 'greet works for any name',
             'code': 'assert greet("Bob") == "Hello, Bob!", f"greet(\'Bob\') returned '
                     '{greet(\'Bob\')!r}"'},
            {'name': 'full_name joins with one space',
             'code': 'assert full_name("Ada", "Lovelace") == "Ada Lovelace", f"got '
                     '{full_name(\'Ada\', \'Lovelace\')!r}"'}],
  'hints': ['What should the function give back to whoever called it — something printed on '
            'screen, or a value?',
            'An f-string lets you put a variable straight inside text using curly braces.',
            'Start the line with return and an f-string that has the variable in braces between '
            'the fixed words.'],
  'quick_prompts': ['What is an f-string?',
                    'Show an example with variables',
                    'print vs return?',
                    'Create a practice task'],
  'material_ids': ['basics']},
 {'id': 'loops',
  'step': 2,
  'title': 'Loops: for and while',
  'summary': 'Learn to use for and while loops to repeat actions in a program.',
  'topic': 'Loops',
  'difficulty': 'Easy',
  'xp': 100,
  'goal': 'Learn to use for and while loops to repeat actions. Understand the syntax and '
          'practical examples.',
  'description': ['Loops let a program repeat the same steps without copying code.',
                  'You will write one function with a for loop and one with a while loop.'],
  'requirements': ['sum_to(n) returns 1 + 2 + … + n using a for loop (sum_to(0) is 0).',
                   'count_down(n) returns a list [n, n-1, …, 1] using a while loop.',
                   'Do not use the built-in sum() — practise the loop itself.'],
  'examples': [{'call': 'sum_to(5)', 'result': '15'},
               {'call': 'count_down(3)', 'result': '[3, 2, 1]'}],
  'starter_code': 'def sum_to(n):\n'
                  '    total = 0\n'
                  '    # your loop here\n'
                  '    return total\n'
                  '\n'
                  '\n'
                  'def count_down(n):\n'
                  '    result = []\n'
                  '    # your while loop here\n'
                  '    return result\n',
  'function_names': ['sum_to', 'count_down'],
  'tests': [{'name': 'sum_to(5) is 15',
             'code': 'assert sum_to(5) == 15, f"sum_to(5) returned {sum_to(5)!r}"'},
            {'name': 'sum_to(1) is 1',
             'code': 'assert sum_to(1) == 1, f"sum_to(1) returned {sum_to(1)!r}"'},
            {'name': 'sum_to(0) is 0',
             'code': 'assert sum_to(0) == 0, f"sum_to(0) returned {sum_to(0)!r}"'},
            {'name': 'count_down(3)',
             'code': 'assert count_down(3) == [3, 2, 1], f"count_down(3) returned '
                     '{count_down(3)!r}"'},
            {'name': 'count_down(0) is empty',
             'code': 'assert count_down(0) == [], f"count_down(0) returned {count_down(0)!r}"'}],
  'hints': ['How many times should the body of the loop run for sum_to(n)? Which numbers should '
            'it visit?',
            'range() can produce the numbers for you — think about where it starts and where it '
            'stops.',
            'range(start, stop) stops BEFORE stop. For count_down, change n inside the while loop '
            'so the condition eventually becomes false.'],
  'quick_prompts': ['Explain for vs while',
                    'Show a for loop example',
                    'How do I check my loop?',
                    'Create a practice task'],
  'material_ids': ['loops']},
 {'id': 'lists',
  'step': 3,
  'title': 'Lists and their methods',
  'summary': 'Work with lists and their main methods.',
  'topic': 'Data structures',
  'difficulty': 'Easy',
  'xp': 100,
  'goal': 'Learn to filter and sort lists using loops and list methods.',
  'description': ['Lists hold many values in order. Most real programs filter, sort and slice '
                  'them.'],
  'requirements': ['evens(nums) returns a new list with only the even numbers, in the same order.',
                   'top_three(nums) returns the three largest numbers from largest to smallest '
                   '(fewer if the list is shorter).',
                   'Do not change the list that was passed in.'],
  'examples': [{'call': 'evens([1, 2, 3, 4])', 'result': '[2, 4]'},
               {'call': 'top_three([5, 1, 9, 7])', 'result': '[9, 7, 5]'}],
  'starter_code': 'def evens(nums):\n    pass\n\n\ndef top_three(nums):\n    pass\n',
  'function_names': ['evens', 'top_three'],
  'tests': [{'name': 'evens keeps even numbers',
             'code': 'assert evens([1, 2, 3, 4, 6]) == [2, 4, 6], f"got {evens([1, 2, 3, 4, '
                     '6])!r}"'},
            {'name': 'evens of odd list is empty',
             'code': 'assert evens([1, 3]) == [], f"got {evens([1, 3])!r}"'},
            {'name': 'top_three picks the largest',
             'code': 'assert top_three([5, 1, 9, 7]) == [9, 7, 5], f"got {top_three([5, 1, 9, '
                     '7])!r}"'},
            {'name': 'top_three of a short list',
             'code': 'assert top_three([2]) == [2], f"got {top_three([2])!r}"'},
            {'name': 'input list is not changed',
             'code': 'data = [3, 1, 2]\n'
                     'top_three(data)\n'
                     'assert data == [3, 1, 2], f"your function changed the input to {data!r}"'}],
  'hints': ['How can you tell if a number is even? What does the remainder of dividing by 2 tell '
            'you?',
            'For top_three, think about ordering the numbers first, then taking only the '
            'beginning.',
            'sorted() returns a NEW list (unlike .sort()) and accepts reverse=True; a slice like '
            '[:3] takes the first items.'],
  'quick_prompts': ['sort() vs sorted()?',
                    'Show list slicing',
                    'How does % work?',
                    'Create a practice task'],
  'material_ids': ['lists']},
 {'id': 'functions',
  'step': 4,
  'title': 'Functions',
  'summary': 'Create and use functions in Python.',
  'topic': 'Functions',
  'difficulty': 'Medium',
  'xp': 120,
  'goal': 'Design functions with parameters and return values, and reuse logic.',
  'description': ['Functions package logic under a name so you can reuse it and test it.'],
  'requirements': ['max_of_three(a, b, c) returns the largest of three numbers without using '
                   'max().',
                   'is_palindrome(text) returns True if the text reads the same backwards, '
                   'ignoring case and spaces.'],
  'examples': [{'call': 'max_of_three(3, 9, 4)', 'result': '9'},
               {'call': 'is_palindrome("Never odd or even")', 'result': 'True'}],
  'starter_code': 'def max_of_three(a, b, c):\n    pass\n\n\ndef is_palindrome(text):\n    pass\n',
  'function_names': ['max_of_three', 'is_palindrome'],
  'tests': [{'name': 'max in the middle',
             'code': 'assert max_of_three(3, 9, 4) == 9, f"got {max_of_three(3, 9, 4)!r}"'},
            {'name': 'max at the end',
             'code': 'assert max_of_three(1, 2, 8) == 8, f"got {max_of_three(1, 2, 8)!r}"'},
            {'name': 'equal values',
             'code': 'assert max_of_three(5, 5, 5) == 5, f"got {max_of_three(5, 5, 5)!r}"'},
            {'name': 'simple palindrome',
             'code': 'assert is_palindrome("level") is True, f"got {is_palindrome(\'level\')!r}"'},
            {'name': 'ignores case and spaces',
             'code': 'assert is_palindrome("Never odd or even") is True, f"got '
                     '{is_palindrome(\'Never odd or even\')!r}"'},
            {'name': 'not a palindrome',
             'code': 'assert is_palindrome("python") is False, f"got '
                     '{is_palindrome(\'python\')!r}"'}],
  'hints': ['If you compare the numbers two at a time, what do you need to remember between '
            'comparisons?',
            "For the palindrome, first make the text 'clean' so that case and spaces don't "
            'matter, then compare it with its reverse.',
            'Keep a variable with the biggest value seen so far and update it with if. For text: '
            '.lower(), .replace(), and slicing with a negative step.'],
  'quick_prompts': ['What does return do?',
                    'Show a function example',
                    'How to reverse a string?',
                    'Create a practice task'],
  'material_ids': ['functions']},
 {'id': 'nested-loops',
  'step': 5,
  'title': 'Nested loops',
  'summary': 'Use loops inside other loops.',
  'topic': 'Loops',
  'difficulty': 'Medium',
  'xp': 140,
  'goal': 'Use a loop inside a loop to build tables and grids.',
  'description': ["Grids, tables and boards are naturally two-dimensional — that's where nested "
                  'loops shine.'],
  'requirements': ['multiplication_table(n) returns a list of n rows; row i (from 1) contains '
                   'i*1, i*2, …, i*n.',
                   'multiplication_table(0) returns an empty list.'],
  'examples': [{'call': 'multiplication_table(3)', 'result': '[[1, 2, 3], [2, 4, 6], [3, 6, 9]]'}],
  'starter_code': 'def multiplication_table(n):\n'
                  '    table = []\n'
                  '    # outer loop for rows, inner loop for columns\n'
                  '    return table\n',
  'function_names': ['multiplication_table'],
  'tests': [{'name': 'table of 3',
             'code': 'assert multiplication_table(3) == [[1, 2, 3], [2, 4, 6], [3, 6, 9]], f"got '
                     '{multiplication_table(3)!r}"'},
            {'name': 'table of 1',
             'code': 'assert multiplication_table(1) == [[1]], f"got '
                     '{multiplication_table(1)!r}"'},
            {'name': 'table of 0',
             'code': 'assert multiplication_table(0) == [], f"got {multiplication_table(0)!r}"'},
            {'name': 'row count',
             'code': 'assert len(multiplication_table(5)) == 5, f"got '
                     '{len(multiplication_table(5))} rows"'}],
  'hints': ['Picture the result as rows and columns. Which loop builds a row and which loop '
            'collects the rows?',
            'Create an empty row before the inner loop starts, fill it, and add it to the table '
            'after the inner loop ends.',
            'Both loops should go through range(1, n + 1); the value in a cell is row number '
            'times column number.'],
  'quick_prompts': ['How do nested loops run?',
                    'Show a grid example',
                    'Where do I create the row?',
                    'Create a practice task'],
  'material_ids': ['nested-loops', 'loops']},
 {'id': 'dictionaries',
  'step': 6,
  'title': 'Dictionaries in Python',
  'summary': 'Work with dictionaries and their methods.',
  'topic': 'Data structures',
  'difficulty': 'Medium',
  'xp': 140,
  'goal': 'Count and look up values quickly with dictionaries.',
  'description': ['Dictionaries map keys to values — perfect for counting things.'],
  'requirements': ['word_count(text) returns a dict where each lowercase word maps to how many '
                   'times it appears.',
                   'Words are separated by spaces; ignore case.',
                   'An empty string gives an empty dict.'],
  'examples': [{'call': 'word_count("the cat the dog")',
                'result': "{'the': 2, 'cat': 1, 'dog': 1}"}],
  'starter_code': 'def word_count(text):\n    counts = {}\n    return counts\n',
  'function_names': ['word_count'],
  'tests': [{'name': 'counts repeated words',
             'code': 'assert word_count("the cat the dog") == {"the": 2, "cat": 1, "dog": 1}, '
                     'f"got {word_count(\'the cat the dog\')!r}"'},
            {'name': 'ignores case',
             'code': 'assert word_count("Hi hi HI") == {"hi": 3}, f"got {word_count(\'Hi hi '
                     'HI\')!r}"'},
            {'name': 'empty text',
             'code': 'assert word_count("") == {}, f"got {word_count(\'\')!r}"'}],
  'hints': ['When you meet a word, what are the two situations: you have seen it before, or you '
            "haven't?",
            'Split the text into a list of words first, then loop over that list and update the '
            'dictionary.',
            "dict.get(key, 0) gives 0 for a new key, so you can add 1 to it in one line. Don't "
            'forget .lower().'],
  'quick_prompts': ['What is a dictionary?',
                    'Show dict.get example',
                    'How does split() work?',
                    'Create a practice task'],
  'material_ids': ['dicts']},
 {'id': 'files',
  'step': 7,
  'title': 'Working with files',
  'summary': 'Read and write data to files.',
  'topic': 'Files',
  'difficulty': 'Medium',
  'xp': 160,
  'goal': 'Open, read and write text files safely with with open(...).',
  'description': ["Programs save and load data with files. Python's with statement closes the "
                  'file for you.'],
  'requirements': ['count_lines(path) returns how many non-empty lines the text file has (lines '
                   'with only spaces count as empty).',
                   'save_list(path, items) writes each item on its own line.'],
  'examples': [{'call': 'count_lines("notes.txt")', 'result': '3'},
               {'call': 'save_list("out.txt", ["a", "b"])', 'result': 'file contains "a\\nb\\n"'}],
  'starter_code': 'def count_lines(path):\n    pass\n\n\ndef save_list(path, items):\n    pass\n',
  'function_names': ['count_lines', 'save_list'],
  'tests': [{'name': 'counts non-empty lines',
             'code': 'open("t1.txt", "w").write("one\\n\\ntwo\\n   \\nthree\\n")\n'
                     'assert count_lines("t1.txt") == 3, f"got {count_lines(\'t1.txt\')!r}"'},
            {'name': 'empty file',
             'code': 'open("t2.txt", "w").write("")\n'
                     'assert count_lines("t2.txt") == 0, f"got {count_lines(\'t2.txt\')!r}"'},
            {'name': 'save_list writes lines',
             'code': 'save_list("t3.txt", ["a", "b"])\n'
                     'content = open("t3.txt").read()\n'
                     'assert content.split() == ["a", "b"], f"file contains {content!r}"'}],
  'hints': ["What should happen to the file after you've finished reading — and who makes sure "
            'that happens?',
            "Read the file line by line and decide for each line if it 'counts'. For writing, "
            'open the file in a different mode.',
            "with open(path) as f: loop over f; line.strip() turns a blank line into ''. Use mode "
            '"w" and add "\\n" when writing.'],
  'quick_prompts': ['Why use with open?',
                    'Show reading a file',
                    'What is strip()?',
                    'Create a practice task'],
  'material_ids': ['files']},
 {'id': 'search',
  'step': 8,
  'title': 'Searching algorithms',
  'summary': 'Find items and check order in lists.',
  'topic': 'Algorithms',
  'difficulty': 'Hard',
  'xp': 180,
  'goal': 'Write simple search and check algorithms and think about how many steps they take.',
  'description': ['Algorithms are recipes. Linear search looks at every item until it finds the '
                  'target.'],
  'requirements': ['index_of(items, target) returns the index of the first match or -1, without '
                   'using .index().',
                   'is_sorted(items) returns True if every item is less than or equal to the next '
                   'one.'],
  'examples': [{'call': 'index_of([4, 7, 9], 7)', 'result': '1'},
               {'call': 'is_sorted([1, 2, 2, 5])', 'result': 'True'}],
  'starter_code': 'def index_of(items, target):\n    pass\n\n\ndef is_sorted(items):\n    pass\n',
  'function_names': ['index_of', 'is_sorted'],
  'tests': [{'name': 'finds the index',
             'code': 'assert index_of([4, 7, 9], 7) == 1, f"got {index_of([4, 7, 9], 7)!r}"'},
            {'name': 'missing item gives -1',
             'code': 'assert index_of([4, 7, 9], 3) == -1, f"got {index_of([4, 7, 9], 3)!r}"'},
            {'name': 'first match wins',
             'code': 'assert index_of([2, 5, 2], 2) == 0, f"got {index_of([2, 5, 2], 2)!r}"'},
            {'name': 'sorted list',
             'code': 'assert is_sorted([1, 2, 2, 5]) is True, f"got {is_sorted([1, 2, 2, 5])!r}"'},
            {'name': 'unsorted list',
             'code': 'assert is_sorted([3, 1, 2]) is False, f"got {is_sorted([3, 1, 2])!r}"'},
            {'name': 'empty list is sorted',
             'code': 'assert is_sorted([]) is True, f"got {is_sorted([])!r}"'}],
  'hints': ['If you were searching a row of boxes by hand, when could you stop early?',
            "You need both the position and the value while looping — and a way to say 'not "
            "found' after the loop.",
            'enumerate(items) gives (index, value) pairs. For is_sorted, compare items[i] with '
            'items[i + 1] and stop at len(items) - 1.'],
  'quick_prompts': ['What is enumerate?',
                    'How fast is linear search?',
                    'Why return -1?',
                    'Create a practice task'],
  'material_ids': ['algorithms']}]

MATERIALS: list[dict] = [{'id': 'basics',
  'title': 'Variables and f-strings',
  'topic': 'Basics',
  'minutes': 6,
  'intro': 'A variable is a name that points to a value. f-strings let you drop values straight '
           'into text.',
  'steps': [{'title': 'Give a value a name',
             'text': 'age = 14 stores 14 under the name age. You can use age anywhere later.'},
            {'title': 'Names can change',
             'text': 'age = age + 1 reads the old value, adds one and stores the result again.'},
            {'title': 'Build text',
             'text': 'f"I am {age}" replaces {age} with the current value.'},
            {'title': 'Return vs print',
             'text': 'print shows text on screen; return hands a value back to the code that '
                     'called the function.'}],
  'diagram': 'flowchart LR\n'
             'A["Value 14"] --> B["Name age"]\n'
             'B --> C["f-string with braces"]\n'
             'C --> D["I am 14"]',
  'example': {'title': 'Using a variable in text',
              'code': 'city = "Kosice"\nprint(f"I live in {city}")',
              'output': 'I live in Kosice'},
  'mistakes': ['Forgetting the f before the quotes — the braces are printed literally.',
               'Using print inside a function when the caller needs return.'],
  'docs': [{'title': 'Python tutorial', 'url': 'https://docs.python.org/3/tutorial/'},
           {'title': 'f-strings',
            'url': 'https://docs.python.org/3/tutorial/inputoutput.html#formatted-string-literals'}]},
 {'id': 'loops',
  'title': 'Loops: for and while',
  'topic': 'Loops',
  'minutes': 8,
  'intro': 'Loops repeat code. for walks through a sequence; while repeats as long as a condition '
           'is true.',
  'steps': [{'title': 'Repetition without copying',
             'text': 'Instead of writing the same line 5 times, you describe it once and let the '
                     'loop repeat it.'},
            {'title': 'for walks a sequence',
             'text': 'for x in range(3): runs the body with x = 0, 1, 2. range(a, b) stops before '
                     'b.'},
            {'title': 'while checks a condition',
             'text': 'while n > 0: repeats while the condition is true. Something inside must '
                     'change it.'},
            {'title': 'Accumulate a result',
             'text': 'Create a variable before the loop and update it in every round.'}],
  'diagram': 'flowchart TD\n'
             'A["Check condition"] -->|"true"| B["Run body"]\n'
             'B --> C["Update variable"]\n'
             'C --> A\n'
             'A -->|"false"| D["Continue after loop"]',
  'example': {'title': 'Printing a countdown of squares',
              'code': 'for k in range(1, 4):\n    print(k, k * k)',
              'output': '1 1\n2 4\n3 9'},
  'mistakes': ['Off-by-one: range(5) gives 0..4, not 1..5.',
               'while loop that never changes its variable — an infinite loop.',
               'Creating the accumulator inside the loop so it resets every round.'],
  'docs': [{'title': 'Python tutorial', 'url': 'https://docs.python.org/3/tutorial/'},
           {'title': 'for statements',
            'url': 'https://docs.python.org/3/tutorial/controlflow.html#for-statements'}]},
 {'id': 'lists',
  'title': 'Lists and methods',
  'topic': 'Data structures',
  'minutes': 7,
  'intro': 'A list keeps values in order. You can add, remove, sort and slice them.',
  'steps': [{'title': 'Ordered collection',
             'text': 'colors = ["red", "green"] — items have positions starting at 0.'},
            {'title': 'Change the list',
             'text': '.append(x) adds at the end, .remove(x) deletes the first match.'},
            {'title': 'New list vs same list',
             'text': 'sorted(lst) returns a new list; lst.sort() changes the list itself.'},
            {'title': 'Slices',
             'text': 'lst[:2] takes the first two items, lst[-1] is the last item.'}],
  'diagram': 'flowchart LR\n'
             'A["Original list"] --> B["sorted makes a copy"]\n'
             'A --> C["sort changes original"]\n'
             'B --> D["Slice first items"]',
  'example': {'title': 'Filtering words by length',
              'code': 'words = ["sun", "planet", "sky"]\n'
                      'short = [w for w in words if len(w) <= 3]\n'
                      'print(short)',
              'output': "['sun', 'sky']"},
  'mistakes': ['Calling .sort() and expecting it to return the list (it returns None).',
               'Changing a list while looping over it.'],
  'docs': [{'title': 'Lists', 'url': 'https://docs.python.org/3/tutorial/datastructures.html'}]},
 {'id': 'functions',
  'title': 'Functions',
  'topic': 'Functions',
  'minutes': 8,
  'intro': 'A function is a named, reusable piece of logic with inputs (parameters) and an output '
           '(return).',
  'steps': [{'title': 'Name the logic',
             'text': 'def area(w, h): defines a function called area with two parameters.'},
            {'title': 'Return a value',
             'text': 'return w * h ends the function and hands the result back.'},
            {'title': 'Call it with arguments',
             'text': 'area(3, 4) runs the code with w = 3 and h = 4 and gives 12.'},
            {'title': 'Keep functions small',
             'text': 'One function, one job — easier to test and reuse.'}],
  'diagram': 'flowchart LR\n'
             'A["Arguments 3 and 4"] --> B["def area w h"]\n'
             'B --> C["return w times h"]\n'
             'C --> D["Result 12"]',
  'example': {'title': 'A function that checks a password length',
              'code': 'def long_enough(pw):\n'
                      '    return len(pw) >= 8\n'
                      '\n'
                      'print(long_enough("hello"))',
              'output': 'False'},
  'mistakes': ['Forgetting return, so the function gives None.',
               'Using a variable from inside the function outside of it.'],
  'docs': [{'title': 'Defining functions',
            'url': 'https://docs.python.org/3/tutorial/controlflow.html#defining-functions'}]},
 {'id': 'nested-loops',
  'title': 'Nested loops',
  'topic': 'Loops',
  'minutes': 7,
  'intro': 'A loop inside a loop: for each outer step, the inner loop runs completely.',
  'steps': [{'title': 'Rows and columns',
             'text': 'The outer loop picks a row, the inner loop walks across its columns.'},
            {'title': 'Inner runs fully',
             'text': 'With 3 rows and 4 columns the inner body runs 3 × 4 = 12 times.'},
            {'title': 'Build then collect',
             'text': 'Create a row before the inner loop and add it to the result after.'}],
  'diagram': 'flowchart TD\n'
             'A["Outer loop picks row"] --> B["New empty row"]\n'
             'B --> C["Inner loop fills cells"]\n'
             'C --> D["Add row to grid"]\n'
             'D --> A',
  'example': {'title': 'Drawing a small star grid',
              'code': 'for r in range(2):\n'
                      '    line = ""\n'
                      '    for c in range(3):\n'
                      '        line += "*"\n'
                      '    print(line)',
              'output': '***\n***'},
  'mistakes': ['Creating the row outside the outer loop, so all rows are the same list.',
               'Mixing up which variable is the row and which is the column.'],
  'docs': [{'title': 'Python tutorial', 'url': 'https://docs.python.org/3/tutorial/'}]},
 {'id': 'dicts',
  'title': 'Dictionaries',
  'topic': 'Data structures',
  'minutes': 7,
  'intro': 'A dictionary maps keys to values, like a phone book maps names to numbers.',
  'steps': [{'title': 'Keys and values',
             'text': 'ages = {"Ana": 14} — the key "Ana" points to 14.'},
            {'title': 'Look up and update',
             'text': 'ages["Ana"] reads, ages["Ana"] = 15 updates or adds.'},
            {'title': 'Safe lookup',
             'text': 'ages.get("Bob", 0) returns 0 instead of crashing when the key is missing.'}],
  'diagram': 'flowchart LR\n'
             'A["Key Ana"] --> B["Dictionary"]\n'
             'B --> C["Value 14"]\n'
             'D["Missing key"] --> E["get with default"]',
  'example': {'title': 'Tracking scores',
              'code': 'scores = {}\nscores["red"] = scores.get("red", 0) + 3\nprint(scores)',
              'output': "{'red': 3}"},
  'mistakes': ["Using d[key] for a key that doesn't exist (KeyError).",
               'Forgetting that keys are case-sensitive.'],
  'docs': [{'title': 'Dictionaries',
            'url': 'https://docs.python.org/3/tutorial/datastructures.html#dictionaries'}]},
 {'id': 'files',
  'title': 'Working with files',
  'topic': 'Files',
  'minutes': 6,
  'intro': 'Files keep data after the program ends. with open(...) opens a file and closes it '
           'automatically.',
  'steps': [{'title': 'Open with a mode', 'text': '"r" reads, "w" overwrites, "a" appends.'},
            {'title': 'with closes for you',
             'text': 'with open(path) as f: — the file is closed when the block ends, even after '
                     'an error.'},
            {'title': 'Lines end with \\n',
             'text': 'Each line you read includes the newline; .strip() removes it and spaces.'}],
  'diagram': 'flowchart LR\n'
             'A["open path mode"] --> B["with block"]\n'
             'B --> C["read or write"]\n'
             'C --> D["file closed"]',
  'example': {'title': 'Appending a log line',
              'code': 'with open("log.txt", "a") as f:\n    f.write("started\\n")',
              'output': '(log.txt gets a new line)'},
  'mistakes': ['Opening with "w" when you meant to add — it erases the file.',
               'Forgetting \\n when writing lines.'],
  'docs': [{'title': 'Reading and writing files',
            'url': 'https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files'}]},
 {'id': 'algorithms',
  'title': 'Searching and checking',
  'topic': 'Algorithms',
  'minutes': 8,
  'intro': 'An algorithm is a precise recipe. Linear search checks items one by one.',
  'steps': [{'title': 'Look at each item',
             'text': 'Start at the beginning and compare every item with the target.'},
            {'title': 'Stop early',
             'text': 'As soon as you find it, you can return — no need to look further.'},
            {'title': "Signal 'not found'",
             'text': 'If the loop finishes without a match, return a special value like -1.'},
            {'title': 'Count the steps',
             'text': 'In the worst case linear search looks at all n items — we say it is O(n).'}],
  'diagram': 'flowchart TD\n'
             'A["Next item"] --> B{"Is it the target?"}\n'
             'B -->|"yes"| C["Return position"]\n'
             'B -->|"no"| D{"More items?"}\n'
             'D -->|"yes"| A\n'
             'D -->|"no"| E["Return -1"]',
  'example': {'title': 'Does any number exceed a limit?',
              'code': 'def any_over(nums, limit):\n'
                      '    for x in nums:\n'
                      '        if x > limit:\n'
                      '            return True\n'
                      '    return False\n'
                      '\n'
                      'print(any_over([1, 5, 2], 4))',
              'output': 'True'},
  'mistakes': ['Returning -1 inside the loop on the first mismatch.',
               'Index going out of range when comparing neighbours.'],
  'docs': [{'title': 'enumerate',
            'url': 'https://docs.python.org/3/library/functions.html#enumerate'}]}]
