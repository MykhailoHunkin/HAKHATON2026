import type { DemoLesson, Level } from "../types";

const skill = { name: "Photosynthesis", category: "Biology", icon: "🌿" };

export const photosynthesis: Record<Level, DemoLesson> = {
  beginner: {
    topic: "Photosynthesis",
    level: "beginner",
    skill,
    hook: "Almost every bite of food you eat started as sunlight caught by a leaf. Photosynthesis is how plants turn light into food — and give us the air we breathe.",
    chain: [
      {
        title: "Plants need food too",
        explanation: "Plants cannot walk to a fridge, so they must make their own food right where they stand.",
        because: "Because all living things need energy, plants need a way to get it without moving.",
        example: "A tree in a park stays in one spot for 100 years and still grows.",
      },
      {
        title: "Collect the ingredients",
        explanation: "The plant takes water from the soil through its roots and a gas called carbon dioxide from the air through tiny holes in its leaves.",
        because: "Because you cannot make food from nothing, the plant first gathers raw materials.",
        example: "Roots drink water like a straw; leaves 'breathe in' air.",
      },
      {
        title: "Sunlight is the power",
        explanation: "The green stuff in leaves (chlorophyll) catches sunlight and uses its energy to mix the ingredients.",
        because: "Because mixing ingredients into food takes energy, the plant uses free energy from the sun.",
        example: "Plants in a dark closet turn pale and weak.",
      },
      {
        title: "Out come sugar and oxygen",
        explanation: "The result is sugar (plant food) and oxygen. The plant keeps the sugar and lets the oxygen out into the air.",
        because: "Because the ingredients were rearranged with sunlight's energy, new things are made.",
        example: "Bubbles you see on underwater plants on a sunny day are oxygen.",
      },
    ],
    diagram: `flowchart LR
A["Water from roots"] --> C["Leaf kitchen"]
B["Air carbon dioxide"] --> C
S["Sunlight"] --> C
C --> D["Sugar for the plant"]
C --> E["Oxygen for us"]`,
    analogy: "A leaf is a solar-powered kitchen: water and air are the ingredients, sunlight is the stove, sugar is the meal, and oxygen is the nice smell that drifts out.",
    mnemonic: "Water + Air + Sun = Sugar + Fresh air.",
    summary: "Plants use sunlight to turn water and air into their own food, releasing the oxygen we breathe.",
    keyTerms: [
      { term: "Photosynthesis", definition: "How plants make food from light, water and air." },
      { term: "Chlorophyll", definition: "The green material in leaves that catches sunlight." },
      { term: "Carbon dioxide", definition: "A gas in the air that plants use as an ingredient." },
    ],
    quiz: [
      {
        question: "What is the 'stove' that powers a plant's kitchen?",
        options: ["Soil", "Sunlight", "Wind", "Rain"],
        correctIndex: 1,
        hint: "What do plants in a dark closet lack?",
        explanation: "Sunlight provides the energy that turns water and air into sugar.",
      },
      {
        question: "Where does the oxygen we breathe mostly come from?",
        options: ["Plants making food", "Rocks", "Clouds", "Animals breathing out"],
        correctIndex: 0,
        hint: "Think about what comes out of the leaf kitchen besides sugar.",
        explanation: "Oxygen is released as a by-product when plants make sugar.",
      },
      {
        question: "Why are most leaves green?",
        options: ["They are full of water", "They contain chlorophyll, which catches light", "Green keeps them cool", "To hide from animals"],
        correctIndex: 1,
        hint: "Which ingredient-catcher did we name in the chain?",
        explanation: "Chlorophyll is green and is the part that catches sunlight.",
      },
    ],
    openQuestion: {
      question: "Explain to a friend what a plant needs to make its food and what it produces.",
      keyPoints: ["Needs water, carbon dioxide and sunlight", "Produces sugar as food", "Releases oxygen"],
      hint: "Think of the kitchen: ingredients, stove, and what comes out.",
    },
  },
  intermediate: {
    topic: "Photosynthesis",
    level: "intermediate",
    skill,
    hook: "Photosynthesis converts light energy into chemical energy and is the entry point for nearly all energy in food webs, while also controlling Earth's oxygen and CO₂ levels.",
    chain: [
      {
        title: "Overall equation",
        explanation: "6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂. It happens in chloroplasts.",
        because: "Because energy must enter food webs somewhere, autotrophs capture it as chemical bonds.",
        example: "One glucose molecule stores about 2,870 kJ/mol.",
      },
      {
        title: "Light-dependent reactions",
        explanation: "In the thylakoid membranes, chlorophyll absorbs light, splitting water (photolysis) and producing ATP and NADPH. O₂ is released.",
        because: "Because building glucose needs energy carriers, light is first converted into ATP and NADPH.",
        example: "The O₂ you breathe comes from split water, not from CO₂.",
      },
      {
        title: "Calvin cycle",
        explanation: "In the stroma, the enzyme RuBisCO fixes CO₂ onto RuBP. ATP and NADPH then reduce the products into G3P, a 3-carbon sugar.",
        because: "Because ATP and NADPH now exist, the cell can spend them to fix carbon into sugar.",
        example: "Two G3P molecules combine to form one glucose.",
      },
      {
        title: "Limiting factors",
        explanation: "Rate depends on light intensity, CO₂ concentration and temperature; whichever is scarcest limits the rate.",
        because: "Because both stages need inputs, the shortest supply line sets the pace.",
        example: "Greenhouses pump in CO₂ to boost growth.",
      },
    ],
    diagram: `flowchart LR
A["Light plus water"] --> B["Light-dependent reactions"]
B --> C["ATP and NADPH"]
B --> O["Oxygen released"]
C --> D["Calvin cycle"]
E["Carbon dioxide"] --> D
D --> F["G3P then glucose"]`,
    analogy: "A power plant and a factory: the thylakoid power plant charges batteries (ATP, NADPH) using light; the stroma factory spends those batteries to assemble sugar from CO₂.",
    mnemonic: "Light makes the batteries, Calvin spends them.",
    summary: "Light reactions turn light into ATP and NADPH; the Calvin cycle spends them to fix CO₂ into sugar.",
    keyTerms: [
      { term: "Chloroplast", definition: "Organelle where photosynthesis takes place." },
      { term: "Thylakoid", definition: "Membrane where light-dependent reactions occur." },
      { term: "ATP / NADPH", definition: "Energy and electron carriers made by light reactions." },
      { term: "RuBisCO", definition: "Enzyme that fixes CO₂ in the Calvin cycle." },
    ],
    quiz: [
      {
        question: "Where does the oxygen released in photosynthesis come from?",
        options: ["Carbon dioxide", "Water", "Glucose", "RuBisCO"],
        correctIndex: 1,
        hint: "Which molecule gets split in the light-dependent stage?",
        explanation: "Photolysis splits water, releasing O₂.",
      },
      {
        question: "If light is removed, why does the Calvin cycle stop soon after?",
        options: ["CO₂ disappears", "ATP and NADPH run out", "RuBisCO is destroyed", "Glucose blocks it"],
        correctIndex: 1,
        hint: "The factory runs on batteries. Who charges them?",
        explanation: "The Calvin cycle depends on ATP and NADPH from light reactions; without light the supply ends.",
      },
      {
        question: "A plant in bright light shows no increase in rate when light is doubled. What is likely limiting?",
        options: ["Light", "CO₂ concentration or temperature", "Chlorophyll color", "Night length"],
        correctIndex: 1,
        hint: "If more light does nothing, something else is the shortest supply line.",
        explanation: "Once light is saturating, another factor such as CO₂ or temperature limits the rate.",
      },
    ],
    openQuestion: {
      question: "Explain how the two stages of photosynthesis depend on each other.",
      keyPoints: ["Light reactions produce ATP and NADPH", "Calvin cycle uses ATP and NADPH to fix CO₂", "Calvin cycle returns ADP and NADP+ to the light reactions"],
      hint: "What does each stage give the other?",
    },
  },
  expert: {
    topic: "Photosynthesis",
    level: "expert",
    skill,
    hook: "Oxygenic photosynthesis couples a light-driven electron transport chain to a carbon-fixing cycle; its inefficiencies — notably RuBisCO oxygenation — shape plant evolution and crop engineering.",
    chain: [
      {
        title: "Z-scheme electron transport",
        explanation: "PSII (P680) oxidizes water via the Mn₄CaO₅ cluster; electrons flow via PQ, cytochrome b₆f and PC to PSI (P700), then Fd and FNR reduce NADP⁺.",
        because: "Because fixing CO₂ requires strong reductant, two photosystems in series raise electron potential enough to reduce NADP⁺.",
        example: "8 photons yield ~1 O₂, 2 NADPH.",
      },
      {
        title: "Chemiosmotic ATP synthesis",
        explanation: "Proton pumping by b₆f plus water oxidation builds a lumenal ΔpH; CF₀CF₁ ATP synthase couples H⁺ efflux to ATP synthesis. Cyclic flow around PSI adjusts the ATP:NADPH ratio.",
        because: "Because electron transport moves protons across the thylakoid, that gradient can be harvested as ATP.",
        example: "Calvin cycle needs 3 ATP : 2 NADPH per CO₂; linear flow alone gives ~2.57 : 2.",
      },
      {
        title: "Calvin–Benson–Bassham cycle",
        explanation: "RuBisCO carboxylates RuBP to 2× 3-PGA, reduced to G3P; regeneration of RuBP consumes the rest of the ATP. 1 in 6 G3P is net export.",
        because: "Because the cycle consumes ATP and NADPH in a fixed stoichiometry, light reactions must be tuned to supply it.",
        example: "Fixing 3 CO₂ costs 9 ATP and 6 NADPH for 1 net G3P.",
      },
      {
        title: "Photorespiration",
        explanation: "RuBisCO also oxygenates RuBP, producing 2-phosphoglycolate that must be salvaged via peroxisome and mitochondrion, losing fixed CO₂ and energy. It worsens with heat and low CO₂:O₂.",
        because: "Because RuBisCO cannot fully discriminate CO₂ from O₂, the cycle suffers an inherent leak.",
        example: "Can cut C3 yields by ~20–30% in warm climates.",
      },
      {
        title: "Carbon-concentrating mechanisms",
        explanation: "C4 plants (PEP carboxylase in mesophyll, RuBisCO in bundle sheath) and CAM plants (temporal separation) raise CO₂ at RuBisCO, suppressing photorespiration at an ATP cost.",
        because: "Because photorespiration scales with O₂ competition, concentrating CO₂ near RuBisCO solves it.",
        example: "Maize (C4) vs wheat (C3); pineapple (CAM).",
      },
    ],
    diagram: `flowchart LR
A["PSII water oxidation"] --> B["PQ and cyt b6f"]
B --> C["PSI"]
C --> D["NADPH"]
B --> E["Proton gradient"]
E --> F["ATP synthase"]
D --> G["CBB cycle"]
F --> G
G --> H["Net G3P"]
G --> I["RuBisCO oxygenation"]
I --> J["Photorespiration loss"]
J --> K["C4 and CAM fixes"]`,
    analogy: "A two-stage pumped hydro plant feeding a factory with one sloppy robot: the robot (RuBisCO) sometimes grabs the wrong part (O₂), so some plants build a pre-sorting room (C4) to feed it only the right part.",
    mnemonic: "Z-H-C-P-C: Z-scheme, H⁺ gradient, Calvin, Photorespiration, Concentrators.",
    summary: "Two photosystems generate NADPH and a proton-motive force for ATP, the CBB cycle spends them to fix CO₂, and RuBisCO's oxygenase leak drove the evolution of C4 and CAM.",
    keyTerms: [
      { term: "Z-scheme", definition: "Energy diagram of linear electron flow through PSII and PSI." },
      { term: "Proton-motive force", definition: "Electrochemical H⁺ gradient driving ATP synthase." },
      { term: "Photorespiration", definition: "Salvage pathway after RuBisCO fixes O₂ instead of CO₂." },
      { term: "C4 pathway", definition: "Spatial CO₂ concentration using PEP carboxylase." },
      { term: "CAM", definition: "Temporal CO₂ concentration: fixation at night, Calvin cycle by day." },
    ],
    quiz: [
      {
        question: "Why is cyclic electron flow around PSI physiologically necessary?",
        options: ["It produces extra O₂", "It raises the ATP:NADPH ratio to meet Calvin cycle demand", "It reduces NADP⁺ faster", "It prevents RuBisCO oxygenation"],
        correctIndex: 1,
        hint: "Compare what linear flow supplies with what the CBB cycle consumes.",
        explanation: "Linear flow underproduces ATP relative to NADPH; cyclic flow pumps protons without making NADPH, balancing the ratio.",
      },
      {
        question: "Why does photorespiration increase at high temperature?",
        options: ["Chlorophyll degrades", "CO₂ solubility drops faster than O₂ and RuBisCO specificity for CO₂ decreases", "ATP synthase stops", "Stomata open wider"],
        correctIndex: 1,
        hint: "Think about the CO₂:O₂ ratio at the active site as temperature rises.",
        explanation: "Higher temperature lowers relative CO₂ solubility and RuBisCO's CO₂/O₂ specificity, favoring oxygenation.",
      },
      {
        question: "What is the main trade-off of the C4 pathway?",
        options: ["It cannot fix CO₂ at night", "Extra ATP cost to regenerate PEP in exchange for suppressed photorespiration", "It requires more water", "It lacks PSII"],
        correctIndex: 1,
        hint: "Concentrating anything against a gradient is never free.",
        explanation: "Regenerating PEP via pyruvate phosphate dikinase costs ~2 extra ATP per CO₂, paying off only when photorespiration is high.",
      },
    ],
    openQuestion: {
      question: "Explain why RuBisCO's properties make carbon-concentrating mechanisms advantageous in hot, dry climates.",
      keyPoints: ["RuBisCO also reacts with O₂ causing photorespiration", "Heat and closed stomata lower CO₂:O₂ at RuBisCO", "C4/CAM concentrate CO₂ around RuBisCO", "This costs ATP but saves more carbon"],
      hint: "What happens inside the leaf when stomata close on a hot day?",
    },
  },
};
