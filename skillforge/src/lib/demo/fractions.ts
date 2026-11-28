import type { DemoLesson, Level } from "../types";

const skill = { name: "Fractions", category: "Math", icon: "🍕" };

export const fractions: Record<Level, DemoLesson> = {
  beginner: {
    topic: "Fractions",
    level: "beginner",
    skill,
    hook: "When four friends share one pizza, everyone wants a fair slice. Fractions are just a way to say how big a fair piece is.",
    chain: [
      {
        title: "Cut the whole into equal pieces",
        explanation: "A fraction starts with one whole thing cut into pieces that are all the same size.",
        because: "Because sharing must be fair, every piece has to be equal.",
        example: "A pizza cut into 4 equal slices.",
      },
      {
        title: "The bottom number counts the pieces",
        explanation: "The bottom number (denominator) tells how many equal pieces the whole was cut into.",
        because: "Because we cut the whole into equal pieces, we need to say how many there are.",
        example: "In 3/4, the 4 means the pizza has 4 slices.",
      },
      {
        title: "The top number counts what you take",
        explanation: "The top number (numerator) tells how many of those pieces you have.",
        because: "Because we know how many pieces exist, we can now count how many are ours.",
        example: "In 3/4, you took 3 of the 4 slices.",
      },
      {
        title: "More pieces means smaller pieces",
        explanation: "If you cut the same pizza into more slices, each slice gets smaller. So 1/8 is smaller than 1/4.",
        because: "Because the whole stays the same size, more cuts make every piece thinner.",
        example: "1/2 of a pizza is bigger than 1/10 of the same pizza.",
      },
    ],
    diagram: `flowchart LR
A["One whole pizza"] --> B["Cut into equal slices"]
B --> C["Bottom number counts slices"]
C --> D["Top number counts your slices"]
D --> E["More slices means smaller slices"]`,
    analogy: "A chocolate bar with little squares: the bottom number is how many squares the bar has, the top number is how many squares you ate.",
    mnemonic: "Top = Taken, Bottom = Broken into.",
    summary: "A fraction tells how many equal pieces you have (top) out of how many the whole was cut into (bottom).",
    keyTerms: [
      { term: "Fraction", definition: "A part of a whole, like 3/4." },
      { term: "Numerator", definition: "The top number: pieces you have." },
      { term: "Denominator", definition: "The bottom number: pieces the whole is cut into." },
    ],
    traps: [
      "Thinking a bigger bottom number means a bigger piece — it means a smaller piece.",
      "Forgetting that pieces must be equal for it to be a fraction.",
      "Mixing up the top and bottom numbers.",
    ],
    quiz: [
      {
        question: "A cake is cut into 8 equal pieces and you eat 3. Which fraction did you eat?",
        options: ["8/3", "3/8", "3/5", "5/8"],
        correctIndex: 1,
        hint: "Which number counts all the pieces, and which counts the ones you ate?",
        explanation: "The whole has 8 pieces (bottom) and you ate 3 of them (top): 3/8.",
      },
      {
        question: "Which piece of the same pizza is bigger?",
        options: ["1/10", "1/8", "1/3", "They are all equal"],
        correctIndex: 2,
        hint: "If you cut the pizza into fewer slices, what happens to each slice?",
        explanation: "Cutting into 3 slices makes bigger slices than cutting into 8 or 10.",
      },
      {
        question: "What does the 5 in 2/5 tell you?",
        options: ["You have 5 pieces", "The whole is cut into 5 equal pieces", "There are 5 wholes", "You ate 5 pieces"],
        correctIndex: 1,
        hint: "Is 5 the top or the bottom number? What does that position mean?",
        explanation: "The bottom number tells how many equal pieces the whole is cut into.",
      },
    ],
    openQuestion: {
      question: "Explain to a friend why 1/6 of a pizza is smaller than 1/3 of the same pizza.",
      keyPoints: ["The whole is the same size", "Cutting into 6 makes more pieces than 3", "More pieces means each piece is smaller"],
      hint: "Imagine cutting the same pizza two different ways.",
    },
  },
  intermediate: {
    topic: "Fractions",
    level: "intermediate",
    skill,
    hook: "Recipes, discounts, test scores and maps all use parts of a whole. Fractions let you compare, add and scale those parts exactly.",
    chain: [
      {
        title: "Numerator over denominator",
        explanation: "a/b means the whole is split into b equal parts and we take a of them. The denominator names the size of the part.",
        because: "Because real things are often split into equal parts, we need a precise way to write a part.",
        example: "3/4 of an hour = 45 minutes.",
      },
      {
        title: "Equivalent fractions",
        explanation: "Multiplying or dividing the top and bottom by the same number gives the same value. Simplifying means dividing by a common factor.",
        because: "Because a/b is a ratio, scaling both parts equally keeps the ratio the same.",
        example: "2/4 = 1/2 = 4/8; 6/9 simplifies to 2/3.",
      },
      {
        title: "Common denominators",
        explanation: "To compare, add or subtract fractions, rewrite them with the same denominator so the parts are the same size.",
        because: "Because we can only combine parts of equal size, we use equivalent fractions to match denominators.",
        example: "1/2 + 1/3 = 3/6 + 2/6 = 5/6.",
      },
      {
        title: "Multiplying fractions",
        explanation: "Multiply tops together and bottoms together. Multiplying by a fraction means taking a part of a part.",
        because: "Because a fraction is a part, a fraction of a fraction shrinks the part again.",
        example: "1/2 × 3/4 = 3/8 (half of three quarters).",
      },
      {
        title: "Dividing fractions",
        explanation: "To divide by a fraction, multiply by its reciprocal (flip it). It asks: how many of these parts fit?",
        because: "Because division undoes multiplication, multiplying by the flipped fraction reverses the scaling.",
        example: "3 ÷ 1/2 = 3 × 2 = 6 halves.",
      },
    ],
    diagram: `flowchart TD
A["a over b means a parts of b"] --> B["Equivalent fractions"]
B --> C["Common denominator"]
C --> D["Add and compare"]
A --> E["Multiply tops and bottoms"]
E --> F["Divide by flipping"]`,
    analogy: "Fractions are like different coins: you can't add 1 euro and 1 cent as '2' until you convert them to the same unit — that's the common denominator.",
    mnemonic: "Same bottom to add; tops and bottoms to times; flip to divide.",
    summary: "Fractions are ratios: rescale them to a common denominator to add or compare, multiply straight across, and divide by flipping.",
    keyTerms: [
      { term: "Equivalent fractions", definition: "Different-looking fractions with the same value." },
      { term: "Common denominator", definition: "A shared bottom number that lets fractions be added or compared." },
      { term: "Simplify", definition: "Divide top and bottom by a common factor." },
      { term: "Reciprocal", definition: "A fraction flipped upside down: 2/3 → 3/2." },
    ],
    traps: [
      "Adding tops and bottoms: 1/2 + 1/3 ≠ 2/5.",
      "Thinking multiplying always makes numbers bigger — multiplying by a fraction under 1 makes them smaller.",
      "Flipping the wrong fraction when dividing.",
    ],
    quiz: [
      {
        question: "What is 1/4 + 2/3?",
        options: ["3/7", "11/12", "3/12", "2/7"],
        correctIndex: 1,
        hint: "Can you add quarters and thirds directly? What do they need to share first?",
        explanation: "Common denominator 12: 3/12 + 8/12 = 11/12.",
      },
      {
        question: "Which fraction is equivalent to 6/8?",
        options: ["3/4", "2/3", "6/10", "8/6"],
        correctIndex: 0,
        hint: "Is there a number that divides both 6 and 8?",
        explanation: "Divide top and bottom by 2: 6/8 = 3/4.",
      },
      {
        question: "What is 2/3 ÷ 1/6?",
        options: ["1/9", "2/18", "4", "1/4"],
        correctIndex: 2,
        hint: "How many sixths fit into two thirds? Or: what do we do with the second fraction?",
        explanation: "2/3 × 6/1 = 12/3 = 4. Four sixths fit into two thirds.",
      },
    ],
    openQuestion: {
      question: "Explain why we need a common denominator to add 1/2 and 1/3.",
      keyPoints: ["Halves and thirds are different-sized parts", "We can only add parts of the same size", "Rewrite both as sixths: 3/6 + 2/6 = 5/6"],
      hint: "Can you add 1 euro and 1 cent and say '2'?",
    },
  },
  expert: {
    topic: "Fractions",
    level: "expert",
    skill,
    hook: "Fractions are the rational numbers ℚ: the first number system closed under division, and the language of ratios, rates and probability.",
    chain: [
      {
        title: "Rationals as equivalence classes",
        explanation: "a/b (b ≠ 0) represents the class of pairs (a, b) where a/b = c/d ⇔ ad = bc. Every rational has a unique lowest-terms form with gcd(a, b) = 1, b > 0.",
        because: "Because many pairs describe the same quantity, we need a rule for when two fractions are equal.",
        example: "4/6 ~ 2/3 since 4·3 = 6·2.",
      },
      {
        title: "Addition via LCM",
        explanation: "a/b + c/d = (ad + bc)/bd; using lcm(b, d) as the denominator keeps numbers small and often avoids simplifying later.",
        because: "Because equality is defined by cross-multiplication, sums must be computed over a common denominator.",
        example: "5/12 + 7/18 = 15/36 + 14/36 = 29/36.",
      },
      {
        title: "Multiplication and reciprocals",
        explanation: "(a/b)(c/d) = ac/bd. Every nonzero rational has a multiplicative inverse b/a, so division is multiplication by the reciprocal.",
        because: "Because ℚ must undo multiplication, each nonzero fraction needs an inverse.",
        example: "(3/5) ÷ (9/10) = (3/5)(10/9) = 2/3.",
      },
      {
        title: "Ordering and density",
        explanation: "Compare by cross-multiplying (with positive denominators). Between any two rationals there is another, e.g. their mediant or mean.",
        because: "Because fractions can be put over common denominators, they can be ordered and always refined.",
        example: "Between 1/3 and 1/2 lies the mediant 2/5.",
      },
      {
        title: "Decimal expansions",
        explanation: "A rational in lowest terms terminates iff its denominator has no prime factors other than 2 and 5; otherwise it repeats.",
        because: "Because decimals are fractions over powers of 10, only denominators dividing 10ⁿ terminate.",
        example: "3/8 = 0.375, but 1/7 = 0.142857…",
      },
    ],
    diagram: `flowchart LR
A["Pairs a and b"] --> B["Equivalence ad equals bc"]
B --> C["Lowest terms"]
B --> D["Addition via LCM"]
B --> E["Multiplication and inverses"]
E --> F["Division by reciprocal"]
B --> G["Ordering and density"]
C --> H["Terminating or repeating decimals"]`,
    analogy: "Rationals are like map scales: 1:2, 2:4 and 50:100 are the same scale written differently — lowest terms is the 'official' label.",
    mnemonic: "E-A-M-O-D: Equivalence, Addition, Multiplication, Order, Decimals.",
    summary: "Fractions form ℚ: equivalence classes of integer pairs, closed under the four operations, densely ordered, with terminating decimals only for 2·5 denominators.",
    keyTerms: [
      { term: "Equivalence class", definition: "All pairs (a, b) representing the same rational." },
      { term: "LCM", definition: "Least common multiple of denominators." },
      { term: "Multiplicative inverse", definition: "b/a for a/b ≠ 0; product equals 1." },
      { term: "Density", definition: "Between any two rationals there is another rational." },
    ],
    traps: [
      "Cross-multiplying to compare with a negative denominator flips the inequality.",
      "Assuming the mediant equals the average.",
      "Believing 0.999… is less than 1.",
    ],
    quiz: [
      {
        question: "Which fraction has a terminating decimal expansion?",
        options: ["7/12", "9/40", "5/6", "2/15"],
        correctIndex: 1,
        hint: "Factor each denominator in lowest terms. Which primes are allowed?",
        explanation: "40 = 2³·5, so 9/40 = 0.225 terminates; the others contain the prime 3.",
      },
      {
        question: "What is 5/12 + 7/18 in lowest terms?",
        options: ["12/30", "29/36", "2/5", "35/216"],
        correctIndex: 1,
        hint: "Find lcm(12, 18) first.",
        explanation: "lcm = 36: 15/36 + 14/36 = 29/36, already in lowest terms.",
      },
      {
        question: "Which is true about the mediant (a+c)/(b+d) of a/b < c/d (positive denominators)?",
        options: ["It equals the average", "It lies strictly between them", "It is always smaller than both", "It is undefined"],
        correctIndex: 1,
        hint: "Test it with 1/3 and 1/2.",
        explanation: "The mediant always lies strictly between the two fractions, e.g. 2/5 between 1/3 and 1/2.",
      },
    ],
    openQuestion: {
      question: "Explain why 1/3 has a repeating decimal but 1/4 terminates.",
      keyPoints: ["Decimals are fractions over powers of 10", "10ⁿ only has prime factors 2 and 5", "4 = 2² divides 100, 3 divides no power of 10"],
      hint: "Can you write 1/3 as something over 10, 100, 1000…?",
    },
  },
};
