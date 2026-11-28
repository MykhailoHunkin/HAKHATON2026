import type { DemoLesson, Level } from "../types";

const skill = { name: "Recursion", category: "Programming", icon: "🌀" };

export const recursion: Record<Level, DemoLesson> = {
  beginner: {
    topic: "Recursion",
    level: "beginner",
    skill,
    hook: "Some big problems are just smaller copies of themselves. Recursion lets you solve the tiny version once and reuse that idea until the whole problem is done.",
    chain: [
      {
        title: "Spot the smaller copy",
        explanation: "Look at the problem and ask: can I make it a little smaller and still have the same kind of problem?",
        because: "Because big problems feel scary, we first look for a smaller version that looks the same.",
        example: "Counting 5 stairs is like taking one step and then counting the 4 stairs left.",
      },
      {
        title: "Know when to stop",
        explanation: "There must be a version so small that the answer is obvious. That is your stop sign.",
        because: "Because we keep shrinking the problem, we need a point where we stop shrinking.",
        example: "0 stairs left? Then you are done. No more counting.",
      },
      {
        title: "Ask yourself for help",
        explanation: "A recursive function solves a big problem by calling itself on the smaller copy.",
        because: "Because the smaller copy is the same kind of problem, the same instructions work on it.",
        example: "To count 5 stairs: take 1 step, then 'count the stairs' on the 4 that remain.",
      },
      {
        title: "Build the answer on the way back",
        explanation: "When the tiny problem is solved, each step adds its own piece and passes the answer back up.",
        because: "Because every call waited for a smaller call, answers come back like a chain of handshakes.",
        example: "0 → 1 → 2 → 3 → 4 → 5 stairs counted.",
      },
    ],
    diagram: `flowchart TD
A["Big problem"] --> B["Make it a bit smaller"]
B --> C{"Small enough to answer?"}
C -->|"no"| B
C -->|"yes"| D["Answer the tiny one"]
D --> E["Pass answers back up"]
E --> F["Big problem solved"]`,
    analogy: "Russian nesting dolls: you open a doll and find a smaller doll inside, again and again, until you reach the tiny solid one that does not open. Then you close them back up one by one.",
    mnemonic: "Shrink, Stop, Self-call, Stack back — the 4 S's.",
    summary: "Recursion means solving a problem by solving a smaller copy of it, until the copy is so small the answer is obvious.",
    keyTerms: [
      { term: "Recursion", definition: "When something is defined using a smaller version of itself." },
      { term: "Base case", definition: "The smallest version, where you stop and answer directly." },
      { term: "Recursive call", definition: "When a function asks itself to solve the smaller copy." },
    ],
    quiz: [
      {
        question: "What happens if a recursive function has no stop sign (base case)?",
        options: ["It finishes faster", "It keeps calling itself forever and crashes", "It returns zero", "It turns into a loop automatically"],
        correctIndex: 1,
        hint: "Think about the nesting dolls. What if every doll had another doll inside?",
        explanation: "Without a base case the problem never gets 'small enough', so the function never stops calling itself and the program runs out of memory.",
      },
      {
        question: "Which problem is the best fit for recursion?",
        options: ["Adding two numbers", "Printing 'hello' once", "Finding every file inside folders that contain folders", "Checking if a number is even"],
        correctIndex: 2,
        hint: "Look for a problem that contains smaller copies of itself.",
        explanation: "A folder can contain folders, which can contain folders... Each sub-folder is a smaller copy of the same problem.",
      },
      {
        question: "Counting 3 stairs recursively, what is the very first answer that gets figured out?",
        options: ["3 stairs", "2 stairs", "1 stair", "0 stairs"],
        correctIndex: 3,
        hint: "Answers are built on the way back up. Where does the chain begin?",
        explanation: "The calls shrink all the way to 0 stairs (the base case). That answer is known first, then the rest are built on top of it.",
      },
    ],
    openQuestion: {
      question: "In your own words, explain why every recursive function needs a base case.",
      keyPoints: ["Without it the function never stops", "The base case is the smallest problem with an obvious answer", "Answers are built back up from the base case"],
      hint: "What would happen to the nesting dolls if there were no smallest doll?",
    },
  },
  intermediate: {
    topic: "Recursion",
    level: "intermediate",
    skill,
    hook: "Trees, file systems, nested comments, JSON — much real data is self-similar. Recursion lets you write a function whose shape matches the data's shape.",
    chain: [
      {
        title: "Define the problem in terms of itself",
        explanation: "Write the answer for input n using the answer for a smaller input. This is the recurrence.",
        because: "Because self-similar data contains smaller instances of itself, the solution can too.",
        example: "factorial(n) = n × factorial(n − 1)",
      },
      {
        title: "Add a base case",
        explanation: "A base case returns directly without recursing. Every chain of calls must eventually hit it.",
        because: "Because the recurrence always points to a smaller input, we need a smallest input that stops it.",
        example: "factorial(0) = 1",
      },
      {
        title: "Trust the call stack",
        explanation: "Each call gets its own frame on the call stack with its own local variables. Calls pause and wait for the inner call to return.",
        because: "Because a call depends on a smaller call's result, the runtime must remember where each one paused.",
        example: "factorial(3) waits for factorial(2), which waits for factorial(1)...",
      },
      {
        title: "Unwind and combine",
        explanation: "When the base case returns, frames pop off the stack one by one, each combining its result.",
        because: "Because frames are stacked last-in-first-out, the deepest result returns first.",
        example: "1 → 1×1 → 2×1 → 3×2 = 6",
      },
      {
        title: "Watch the depth",
        explanation: "Each frame costs memory. Too many nested calls cause a stack overflow.",
        because: "Because every pending call occupies a stack frame, depth is limited by stack size.",
        example: "factorial(100000) in Python hits RecursionError.",
      },
    ],
    diagram: `flowchart TD
A["factorial 3"] --> B["3 x factorial 2"]
B --> C["2 x factorial 1"]
C --> D["1 x factorial 0"]
D --> E["Base case returns 1"]
E --> F["Unwind 1 then 2 then 6"]`,
    analogy: "A line of people passing a question back: each person asks the one behind them, the last person knows the answer, and the answer travels forward with each person adding their part.",
    mnemonic: "RBSU: Recurrence, Base case, Stack, Unwind.",
    summary: "A recursive function reduces input toward a base case, letting the call stack hold paused work until results unwind and combine.",
    keyTerms: [
      { term: "Recurrence", definition: "A rule that defines a value using values for smaller inputs." },
      { term: "Base case", definition: "An input handled directly, ending the recursion." },
      { term: "Call stack", definition: "Runtime structure holding one frame per active function call." },
      { term: "Stack overflow", definition: "Error when recursion depth exceeds available stack memory." },
    ],
    quiz: [
      {
        question: "Why does each recursive call need its own stack frame?",
        options: ["To run calls in parallel", "To keep its own local variables and return point while it waits", "To make the code faster", "Because the compiler cannot reuse functions"],
        correctIndex: 1,
        hint: "factorial(3) pauses. What must it remember when it resumes?",
        explanation: "A paused call must remember its own n and where to continue once the inner call returns — that state lives in its frame.",
      },
      {
        question: "fib(n) = fib(n-1) + fib(n-2) with base cases fib(0)=0, fib(1)=1. What is the main problem with this naive version?",
        options: ["It never terminates", "It recomputes the same subproblems many times", "It cannot handle n = 2", "It uses no stack"],
        correctIndex: 1,
        hint: "Draw the call tree for fib(5). Do any calls repeat?",
        explanation: "fib(3), fib(2) and others are computed repeatedly, giving exponential time. Memoization fixes this.",
      },
      {
        question: "Which change guarantees a recursion will terminate?",
        options: ["Making the function public", "Each call moves the input strictly closer to a base case", "Adding more base cases than recursive cases", "Using global variables"],
        correctIndex: 1,
        hint: "Termination is about progress. Progress toward what?",
        explanation: "If every call strictly reduces the input toward a base case, the chain of calls must eventually end.",
      },
    ],
    openQuestion: {
      question: "Explain what happens on the call stack when you call factorial(3).",
      keyPoints: ["Frames are pushed for 3, 2, 1, 0", "factorial(0) is the base case and returns 1", "Frames pop in reverse order combining results", "Final result is 6"],
      hint: "Which call finishes first, and why?",
    },
  },
  expert: {
    topic: "Recursion",
    level: "expert",
    skill,
    hook: "Recursion is the computational face of mathematical induction: correctness proofs, divide-and-conquer complexity, and functional language design all rest on it.",
    chain: [
      {
        title: "Well-founded reduction",
        explanation: "A recursive definition is sound iff every call chain descends along a well-founded order (no infinite descending chains), e.g. ℕ under <, or structural size.",
        because: "Because the hook ties recursion to induction, termination needs the same foundation induction uses.",
        example: "Ackermann terminates by lexicographic order on (m, n) even though n can grow.",
      },
      {
        title: "Correctness by induction",
        explanation: "Prove the base case, then assume the result for all smaller inputs (strong induction) and show it for n. The code structure mirrors the proof.",
        because: "Because calls descend a well-founded order, induction over that order covers every input.",
        example: "mergesort: if both halves are sorted (IH), merge yields a sorted whole.",
      },
      {
        title: "Cost via recurrence relations",
        explanation: "Running time satisfies T(n) = aT(n/b) + f(n); solve by the Master Theorem, recursion trees or Akra–Bazzi.",
        because: "Because the code mirrors the definition, its cost follows the same recursive shape.",
        example: "Mergesort: T(n) = 2T(n/2) + Θ(n) ⇒ Θ(n log n).",
      },
      {
        title: "Space: stack depth and tail calls",
        explanation: "Auxiliary space is Θ(max depth) frames unless the call is in tail position and the runtime performs TCO, turning it into iteration.",
        because: "Because each non-tail call must preserve a continuation, depth translates directly into memory.",
        example: "Scheme guarantees TCO; CPython and the JVM do not.",
      },
      {
        title: "Overlapping subproblems → DP",
        explanation: "When the call graph is a DAG with shared nodes, memoize (top-down) or tabulate (bottom-up) to collapse exponential trees into polynomial work.",
        because: "Because cost follows the call tree, shared subtrees waste work that caching removes.",
        example: "Naive fib is Θ(φⁿ); memoized fib is Θ(n).",
      },
    ],
    diagram: `flowchart LR
A["Well-founded order"] --> B["Termination"]
A --> C["Inductive correctness proof"]
C --> D["Recurrence T of n"]
D --> E["Master Theorem bound"]
D --> F["Stack depth and TCO"]
D --> G["Shared subproblems"]
G --> H["Memoization or DP"]`,
    analogy: "A recursive algorithm is an induction proof that runs: the base case is the proof's anchor, the recursive call is the inductive hypothesis, and the combine step is the inductive step.",
    mnemonic: "W-I-C-S-D: Well-founded, Induction, Cost, Stack, DP.",
    summary: "Recursion is executable induction over a well-founded order; its time follows a recurrence, its space follows stack depth, and shared subproblems invite DP.",
    keyTerms: [
      { term: "Well-founded relation", definition: "A relation with no infinite strictly descending chains; guarantees termination." },
      { term: "Strong induction", definition: "Proof technique assuming the claim for all smaller inputs." },
      { term: "Master Theorem", definition: "Closed-form bounds for T(n) = aT(n/b) + f(n)." },
      { term: "Tail-call optimization", definition: "Reusing the current frame for a call in tail position." },
      { term: "Memoization", definition: "Caching results of pure calls keyed by arguments." },
    ],
    quiz: [
      {
        question: "T(n) = 3T(n/2) + Θ(n). What is T(n)?",
        options: ["Θ(n log n)", "Θ(n^log₂3)", "Θ(n²)", "Θ(n)"],
        correctIndex: 1,
        hint: "Compare f(n) with n^(log_b a). Which dominates?",
        explanation: "log₂3 ≈ 1.585 > 1, so leaves dominate (Master case 1): Θ(n^log₂3). This is Karatsuba's bound.",
      },
      {
        question: "Why does tail-call optimization not help naive recursive fib?",
        options: ["fib is not pure", "The recursive calls are not in tail position — the addition happens after they return", "TCO only works on loops", "fib has two base cases"],
        correctIndex: 1,
        hint: "What does the caller still need to do after fib(n-1) returns?",
        explanation: "fib(n-1) + fib(n-2) must add results after both calls return, so frames must be kept; only an accumulator rewrite makes it tail-recursive.",
      },
      {
        question: "Ackermann's function grows n in recursive calls. Why does it still terminate?",
        options: ["It has a base case for n = 0", "Arguments descend lexicographically on (m, n), a well-founded order", "The stack limits it", "It is primitive recursive"],
        correctIndex: 1,
        hint: "Termination needs some order that always decreases. Which pair ordering works?",
        explanation: "Each call either decreases m, or keeps m and decreases n. Lexicographic order on ℕ×ℕ is well-founded, so the descent is finite.",
      },
    ],
    openQuestion: {
      question: "Explain the correspondence between a recursive algorithm and a proof by induction, using mergesort.",
      keyPoints: ["Base case corresponds to the induction anchor (size ≤ 1 is sorted)", "Recursive calls correspond to the inductive hypothesis on smaller halves", "Merge step is the inductive step preserving sortedness", "Termination requires a well-founded decreasing measure"],
      hint: "What do you assume about the two halves, and what must merge guarantee?",
    },
  },
};
