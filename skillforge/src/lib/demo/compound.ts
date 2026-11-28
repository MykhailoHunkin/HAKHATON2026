import type { DemoLesson, Level } from "../types";

const skill = { name: "Compound Interest", category: "Finance", icon: "💰" };

export const compound: Record<Level, DemoLesson> = {
  beginner: {
    topic: "Compound Interest",
    level: "beginner",
    skill,
    hook: "Two friends save the same money, but one ends up with almost twice as much. The secret is not luck — it is interest that earns its own interest.",
    chain: [
      {
        title: "Banks pay you to keep money",
        explanation: "When you save money in a bank, it gives you a small extra amount each year. That extra is called interest.",
        because: "Because the bank uses your money while it holds it, it pays you a little for that.",
        example: "Save $100 at 10% and after a year you get $10 extra.",
      },
      {
        title: "The extra joins the pile",
        explanation: "If you do not take the extra out, it gets added to your savings. Now your pile is bigger.",
        because: "Because you left the interest in, it becomes part of your savings.",
        example: "Now you have $110 instead of $100.",
      },
      {
        title: "A bigger pile earns more",
        explanation: "Next year, interest is calculated on the bigger pile, so you earn more than last time.",
        because: "Because the pile grew, the same percentage gives a bigger extra.",
        example: "10% of $110 is $11, not $10.",
      },
      {
        title: "Time makes it snowball",
        explanation: "Each year the pile grows a bit faster. Over many years it grows a lot — like a snowball rolling downhill.",
        because: "Because each year's growth feeds the next year's growth, it speeds up over time.",
        example: "$100 at 10% becomes about $673 after 20 years.",
      },
    ],
    diagram: `flowchart LR
A["Your savings"] --> B["Earn interest"]
B --> C["Add interest to savings"]
C --> D["Bigger savings"]
D --> B`,
    analogy: "A snowball rolling down a hill: the bigger it gets, the more snow it picks up with each roll.",
    mnemonic: "Keep it in, let it spin.",
    summary: "Compound interest means your interest earns interest, so your money grows faster the longer you leave it.",
    keyTerms: [
      { term: "Interest", definition: "Extra money paid for saving or charged for borrowing." },
      { term: "Compound interest", definition: "Interest calculated on your money plus earlier interest." },
      { term: "Principal", definition: "The money you started with." },
    ],
    quiz: [
      {
        question: "Why does the second year earn more interest than the first?",
        options: ["The bank changes the rate", "The pile is bigger because last year's interest was added", "Banks pay bonuses", "Time costs money"],
        correctIndex: 1,
        hint: "What did we do with last year's extra?",
        explanation: "The interest from year one was added to the savings, so the same percentage applies to a bigger amount.",
      },
      {
        question: "Which helps compound interest the most?",
        options: ["Taking interest out every year", "Starting early and leaving money alone for a long time", "Checking your balance daily", "Using many banks"],
        correctIndex: 1,
        hint: "Remember the snowball: what does it need to grow big?",
        explanation: "Time is the biggest ingredient: each year's growth feeds the next one.",
      },
      {
        question: "$100 at 10% compounded for 2 years becomes about...",
        options: ["$120", "$121", "$110", "$200"],
        correctIndex: 1,
        hint: "Year 1 gives $10. What is 10% of $110?",
        explanation: "$100 → $110 → $121. The extra $1 is interest on interest.",
      },
    ],
    openQuestion: {
      question: "Explain to a younger sibling why starting to save early matters.",
      keyPoints: ["Interest is added to savings", "Interest then earns more interest", "More time means much more growth"],
      hint: "Use the snowball — what changes if it starts higher up the hill?",
    },
  },
  intermediate: {
    topic: "Compound Interest",
    level: "intermediate",
    skill,
    hook: "Compounding drives savings, loans, inflation and investment returns. Understanding A = P(1 + r/n)^(nt) lets you compare offers and avoid expensive debt.",
    chain: [
      {
        title: "Simple vs compound",
        explanation: "Simple interest is paid only on the principal: A = P(1 + rt). Compound interest is paid on principal plus accumulated interest.",
        because: "Because reinvested interest increases the base, growth becomes multiplicative instead of additive.",
        example: "$1,000 at 5% for 10 years: simple $1,500, compound $1,629.",
      },
      {
        title: "The formula",
        explanation: "A = P(1 + r/n)^(nt): P principal, r annual rate, n compounding periods per year, t years.",
        because: "Because each period multiplies the balance by (1 + r/n), t years means nt multiplications.",
        example: "Monthly: n = 12, so $1,000 at 6% for 1 year = 1000 × 1.005¹² ≈ $1,061.68.",
      },
      {
        title: "Frequency and APY",
        explanation: "More frequent compounding raises the effective annual yield (APY = (1 + r/n)^n − 1), with diminishing returns.",
        because: "Because interest is added sooner, it starts earning earlier.",
        example: "6% nominal: yearly 6.00%, monthly 6.17%, daily 6.18%.",
      },
      {
        title: "Rule of 72",
        explanation: "Money doubles in roughly 72 / (rate in %) years.",
        because: "Because growth is exponential, doubling time depends only on the rate.",
        example: "At 8%, money doubles in about 9 years.",
      },
      {
        title: "It works against you too",
        explanation: "Debt compounds the same way. Credit card balances at 20%+ APR grow fast if unpaid.",
        because: "Because the math is symmetric, borrowers pay compounding instead of earning it.",
        example: "$2,000 at 24% unpaid for 3 years ≈ $4,000.",
      },
    ],
    diagram: `flowchart TD
A["Principal P"] --> B["Multiply by 1 plus r over n"]
B --> C["Repeat n times t"]
C --> D["Amount A"]
D --> E["APY compares offers"]
D --> F["Rule of 72 estimates doubling"]`,
    analogy: "A population of rabbits: each period, every rabbit — including the new ones — has babies. Simple interest would be only the original pair having babies.",
    mnemonic: "Pay-Rate-Number-Time: 'Pretty Rabbits Need Time'.",
    summary: "Compounding multiplies the balance by (1 + r/n) every period, so growth is exponential in time — great for savings, dangerous for debt.",
    keyTerms: [
      { term: "Principal", definition: "Initial amount invested or borrowed." },
      { term: "Nominal rate", definition: "Stated annual rate before compounding effects." },
      { term: "APY / EAR", definition: "Effective annual rate including compounding." },
      { term: "Rule of 72", definition: "Doubling time ≈ 72 / rate%." },
    ],
    quiz: [
      {
        question: "Which offer gives more after one year: 6% compounded annually or 5.9% compounded monthly?",
        options: ["6% annually", "5.9% monthly", "They are identical", "Impossible to tell"],
        correctIndex: 1,
        hint: "Compute the APY of 5.9% monthly: (1 + 0.059/12)^12 − 1.",
        explanation: "5.9% compounded monthly gives APY ≈ 6.06%, which beats 6.00% compounded annually. Always compare APY, not the headline rate.",
      },
      {
        question: "Using the Rule of 72, how long to double money at 6%?",
        options: ["6 years", "12 years", "18 years", "72 years"],
        correctIndex: 1,
        hint: "Divide 72 by the rate in percent.",
        explanation: "72 / 6 = 12 years.",
      },
      {
        question: "Why does going from daily to continuous compounding barely change the result?",
        options: ["Banks round it off", "Gains from more frequent compounding diminish and approach a limit (e^r)", "Continuous compounding is illegal", "Daily is already continuous"],
        correctIndex: 1,
        hint: "What happens to (1 + r/n)^n as n grows very large?",
        explanation: "(1 + r/n)^n converges to e^r, so extra frequency adds less and less.",
      },
    ],
    openQuestion: {
      question: "Explain why compound growth is exponential while simple interest is linear.",
      keyPoints: ["Simple interest adds the same amount each period", "Compound interest multiplies the balance each period", "Interest is earned on previous interest"],
      hint: "Is each period adding a fixed amount or multiplying by a fixed factor?",
    },
  },
  expert: {
    topic: "Compound Interest",
    level: "expert",
    skill,
    hook: "Compounding is the discrete form of exponential growth; it underpins time value of money, discounting, yield conventions and continuous-time finance.",
    chain: [
      {
        title: "Discrete compounding as a geometric sequence",
        explanation: "Aₖ = P(1 + i)ᵏ with periodic rate i = r/n. Balance is a geometric sequence; log A is linear in k.",
        because: "Because reinvestment makes each period's return proportional to the current balance, growth is a fixed-ratio recurrence.",
        example: "Plotting balance on a log scale yields a straight line.",
      },
      {
        title: "Continuous limit",
        explanation: "lim_{n→∞}(1 + r/n)^{nt} = e^{rt}. The continuously compounded rate δ relates to effective annual i by δ = ln(1 + i).",
        because: "Because the recurrence holds for any period length, letting periods shrink gives the ODE dA/dt = δA.",
        example: "i = 5% ⇒ δ ≈ 4.879%.",
      },
      {
        title: "Present value and discounting",
        explanation: "PV = FV·(1 + i)^{-t} or FV·e^{-δt}. NPV sums discounted cash flows; annuity PV = C·[1 − (1 + i)^{-N}]/i.",
        because: "Because growth is invertible, compounding backward prices future cash flows today.",
        example: "$1,000 in 10 years at 7% is worth ≈ $508 today.",
      },
      {
        title: "Rate conventions",
        explanation: "APR vs APY/EAR, day-count conventions (ACT/360, 30/360) and compounding frequency must be normalized before comparison.",
        because: "Because the same nominal rate yields different effective growth, comparisons require a common convention.",
        example: "A 12% APR card compounded daily has EAR ≈ 12.75%.",
      },
      {
        title: "Real vs nominal and the Fisher relation",
        explanation: "(1 + nominal) = (1 + real)(1 + inflation). Real compounding determines purchasing power.",
        because: "Because inflation compounds too, nominal growth overstates real wealth.",
        example: "7% nominal with 3% inflation ⇒ ≈ 3.88% real.",
      },
    ],
    diagram: `flowchart LR
A["Geometric recurrence"] --> B["Continuous limit e to rt"]
A --> C["Discounting PV"]
C --> D["NPV and annuities"]
A --> E["Rate conventions APR EAR"]
B --> F["Force of interest"]
A --> G["Fisher real vs nominal"]`,
    analogy: "Compounding is a constant-percentage feedback loop: like bacterial growth with a fixed doubling time, the absolute increment scales with the current state.",
    mnemonic: "G-C-D-C-F: Geometric, Continuous, Discount, Conventions, Fisher.",
    summary: "Compounding is geometric growth whose continuous limit is e^{δt}; inverting it gives discounting, and fair comparison requires normalizing conventions and inflation.",
    keyTerms: [
      { term: "Force of interest (δ)", definition: "Continuously compounded rate; δ = ln(1 + i)." },
      { term: "EAR", definition: "Effective annual rate after compounding." },
      { term: "Present value", definition: "Discounted value today of a future cash flow." },
      { term: "Fisher equation", definition: "(1 + i_nom) = (1 + i_real)(1 + π)." },
    ],
    quiz: [
      {
        question: "Effective annual rate is 10%. What is the force of interest δ?",
        options: ["10%", "≈ 9.53%", "≈ 10.52%", "≈ 9.09%"],
        correctIndex: 1,
        hint: "δ = ln(1 + i).",
        explanation: "ln(1.10) ≈ 0.0953.",
      },
      {
        question: "Why is APR misleading for comparing loans with different compounding frequencies?",
        options: ["It includes fees", "It ignores intra-year compounding, understating the effective cost", "It is always higher than EAR", "It uses continuous compounding"],
        correctIndex: 1,
        hint: "APR = periodic rate × periods. What does that multiplication ignore?",
        explanation: "APR is a nominal rate; compounding within the year makes the effective rate higher, by different amounts for different frequencies.",
      },
      {
        question: "Nominal return 5%, inflation 5%. What is the real return?",
        options: ["0%", "10%", "≈ 0.25%", "−5%"],
        correctIndex: 0,
        hint: "(1 + nominal) / (1 + inflation) − 1.",
        explanation: "1.05 / 1.05 − 1 = 0: purchasing power is unchanged.",
      },
    ],
    openQuestion: {
      question: "Derive why (1 + r/n)^{nt} converges to e^{rt} and explain its financial meaning.",
      keyPoints: ["Limit definition of e: (1 + 1/m)^m → e", "Substitute m = n/r", "Meaning: infinitely frequent compounding", "Gives growth ODE dA/dt = rA"],
      hint: "Rewrite (1 + r/n)^{n} as [(1 + 1/m)^m]^r with m = n/r.",
    },
  },
};
