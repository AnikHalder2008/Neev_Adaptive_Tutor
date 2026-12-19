"""Syllabus-aligned curriculum, board mark rules, PYQs (Class 10 & 12), and diagnostic patterns."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


BOARDS = ["CBSE", "ICSE", "State Board"]
CLASSES = ["9", "10", "11", "12"]
SUBJECTS = ["Mathematics", "Physics", "Chemistry", "English"]

MISTAKE_CATEGORIES = {
    "conceptual_gap": "Conceptual Gap",
    "sign_calculation_error": "Sign / Calculation Error",
    "formula_mixup": "Formula Mix-up",
    "misreading_question": "Misreading Question",
    "syllabus_rule_gap": "Syllabus / Grammar Rule Gap",
}


def get_allowed_marks(board: str, subject: str) -> List[int]:
    """Return allowed mark tiers strictly adapted to Board and Subject."""
    b = (board or "CBSE").strip().upper()
    s = (subject or "Mathematics").strip().lower()
    if b == "ICSE":
        # ICSE / ISC structured paper tiers do not use 5-mark questions
        if s == "english":
            return [1, 2, 3, 4]
        return [1, 2, 3, 4]
    if b == "STATE BOARD":
        if s == "english":
            return [1, 2, 3, 5]
        return [1, 2, 3, 5]
    # CBSE: includes 5-mark long answers and 4-mark case-based
    if s in ("mathematics", "physics", "chemistry"):
        return [1, 2, 3, 4, 5]
    return [1, 2, 3, 5]


def get_mock_paper_blueprint(board: str, student_class: str, subject: str) -> Dict[str, Any]:
    """Return final-exam pattern blueprint for Mock Test Mode."""
    b = (board or "CBSE").strip().upper()
    if b == "ICSE":
        return {
            "paper_title": f"ICSE Class {student_class} {subject} — Final Exam Pattern Mock Paper",
            "duration_minutes": 45,
            "sections": [
                {"name": "Section A (Compulsory Objective & Short)", "marks": 1, "count": 4},
                {"name": "Section A (Short Analytical)", "marks": 2, "count": 2},
                {"name": "Section B (Structured Questions)", "marks": 3, "count": 2},
                {"name": "Section B (Extended Structured)", "marks": 4, "count": 1},
            ],
        }
    if b == "STATE BOARD":
        return {
            "paper_title": f"State Board (Bengal) Class {student_class} {subject} — Final Exam Mock Paper",
            "duration_minutes": 45,
            "sections": [
                {"name": "Part A (MCQ & Very Short)", "marks": 1, "count": 4},
                {"name": "Part A (Short Answer)", "marks": 2, "count": 2},
                {"name": "Part B (Analytical)", "marks": 3, "count": 2},
                {"name": "Part B (Long Descriptive)", "marks": 5, "count": 1},
            ],
        }
    return {
        "paper_title": f"CBSE Class {student_class} {subject} — Final Exam Pattern Mock Paper",
        "duration_minutes": 45,
        "sections": [
            {"name": "Section A (MCQs)", "marks": 1, "count": 4},
            {"name": "Section B (Very Short Answer)", "marks": 2, "count": 2},
            {"name": "Section C (Short Answer)", "marks": 3, "count": 1},
            {"name": "Section D (Long Answer)", "marks": 5, "count": 1},
            {"name": "Section E (Case-Based)", "marks": 4, "count": 1},
        ],
    }


@dataclass(frozen=True)
class MisconceptionPattern:
    tag: str
    category: str
    trigger_answers: List[str]
    trigger_keywords: List[str]
    why_wrong: str
    remediation_tip: str


@dataclass(frozen=True)
class Question:
    id: str
    subject: str
    topic: str
    class_bands: List[str]  # e.g. ["9", "10"] or ["11", "12"]
    boards: List[str]       # ["CBSE", "ICSE", "State Board"]
    marks: int              # 1, 2, 3, 4, or 5
    difficulty: str         # "Easy", "Medium", "Hard"
    q_type: str             # "mcq" or "subjective"
    prompt: str
    options: List[str]
    correct_answer: str
    accepted_answers: List[str]
    hint: str
    solution_steps: str
    default_mistake_category: str = "conceptual_gap"
    pyq_year: Optional[str] = None
    pyq_board_label: Optional[str] = None
    misconceptions: List[MisconceptionPattern] = field(default_factory=list)


@dataclass(frozen=True)
class RevisionTopic:
    id: str
    subject: str
    topic: str
    class_bands: List[str]
    boards: List[str]
    summary: str
    key_formulas: List[str]
    common_mistakes: List[str]
    worked_example: str


REVISION_TOPICS: List[RevisionTopic] = [
    RevisionTopic(
        id="rev_math_quad",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Solving linear equations by balancing terms and analyzing quadratic roots using the discriminant D = b^2 - 4ac.",
        key_formulas=[
            "Standard Quadratic: ax^2 + bx + c = 0 (a != 0)",
            "Discriminant: D = b^2 - 4ac",
            "Quadratic Formula: x = (-b +/- sqrt(D)) / (2a)",
            "Sum of roots = -b/a, Product of roots = c/a",
        ],
        common_mistakes=[
            "Sign-flip error: forgetting to change + to - (or - to +) when transposing across '='.",
            "Treating negative c as positive in -4ac (e.g., c = -3 gives -4(2)(-3) = +24, not -24).",
            "Squaring a negative b as negative: (-5)^2 is +25, never -25.",
        ],
        worked_example="Find D for 2x^2 - 5x - 3 = 0: a=2, b=-5, c=-3 -> D = (-5)^2 - 4(2)(-3) = 25 + 24 = 49.",
    ),
    RevisionTopic(
        id="rev_math_trig",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Core trigonometric identities, standard angle values, and derivative/integral rules for senior classes.",
        key_formulas=[
            "sin^2(theta) + cos^2(theta) = 1",
            "1 + tan^2(theta) = sec^2(theta)",
            "d/dx [sin(x)] = cos(x), d/dx [cos(x)] = -sin(x)",
            "d/dx [x^n] = n * x^(n-1)",
        ],
        common_mistakes=[
            "Dropping the negative sign in d/dx [cos(x)] = -sin(x).",
            "Confusing sin(30 deg) = 1/2 with cos(30 deg) = sqrt(3)/2.",
            "Forgetting the chain rule factor when differentiating sin(2x).",
        ],
        worked_example="d/dx [sin(3x)] = 3*cos(3x). Always multiply by the derivative of the inner angle 3x.",
    ),
    RevisionTopic(
        id="rev_phy_kin",
        subject="Physics",
        topic="Kinematics & Motion",
        class_bands=["9", "10", "11"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Uniformly accelerated motion, velocity-time graphs, and strict sign conventions for retardation.",
        key_formulas=[
            "v = u + at",
            "s = ut + (1/2)at^2",
            "v^2 = u^2 + 2as",
            "a = (v - u) / t",
        ],
        common_mistakes=[
            "Computing (u - v)/t instead of (v - u)/t and missing the negative sign for deceleration.",
            "Mixing up km/h and m/s without multiplying by 5/18.",
            "Using s = v*t when acceleration is non-zero.",
        ],
        worked_example="Train slows from u=20 m/s to v=0 in t=4s: a = (0 - 20)/4 = -5 m/s^2.",
    ),
    RevisionTopic(
        id="rev_phy_elec",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Ohm's Law, series vs. parallel resistor combinations, and electrical power calculations.",
        key_formulas=[
            "V = I * R",
            "Series: R_eq = R1 + R2 + ...",
            "Parallel: 1/R_eq = 1/R1 + 1/R2 + ...",
            "Power: P = V*I = I^2*R = V^2/R",
        ],
        common_mistakes=[
            "Adding resistors directly in parallel (R1 + R2) instead of summing reciprocals.",
            "Forgetting to take the final reciprocal after finding 1/R_eq.",
            "Applying total voltage across a single resistor in a series circuit.",
        ],
        worked_example="Two 6-ohm resistors in parallel: 1/R_eq = 1/6 + 1/6 = 1/3 -> R_eq = 3 ohms.",
    ),
    RevisionTopic(
        id="rev_chem_gas",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Charles's Law, Boyle's Law, Ideal Gas Equation, and Molarity/Colligative properties.",
        key_formulas=[
            "Kelvin Conversion: T(K) = T(deg C) + 273",
            "Charles's Law: V1/T1 = V2/T2 (T in Kelvin)",
            "Ideal Gas: PV = nRT",
            "Molarity M = moles of solute / volume of solution in Litres",
        ],
        common_mistakes=[
            "Plugging degrees Celsius directly into Charles's Law instead of converting to Kelvin (+273).",
            "Using volume in mL instead of Litres in Molarity without dividing by 1000.",
        ],
        worked_example="V1=300 mL at 27 C (300 K) -> at 327 C (600 K), V2 = 300 * (600/300) = 600 mL.",
    ),
    RevisionTopic(
        id="rev_eng_gram",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        summary="Accurate usage of since/for/from, subject-verb agreement, and active/passive voice rules.",
        key_formulas=[
            "since + specific starting point (since 2019, since Monday)",
            "for + duration of time (for 5 years, for two hours)",
            "Neither/Either + singular verb",
        ],
        common_mistakes=[
            "Using 'from' instead of 'since' in present perfect continuous tense.",
            "Matching verb to the nearest noun instead of the true subject in 'Neither of the boys...'.",
        ],
        worked_example="'She has been living in Kolkata since 2019.' (2019 is a starting point -> 'since').",
    ),
]


QUESTIONS: List[Question] = [
    # --- MATHEMATICS ---
    Question(
        id="m_alg_1m_e",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Easy",
        q_type="mcq",
        prompt="Solve for x: 3x - 7 = 2x + 5",
        options=["-2", "12", "2", "-12"],
        correct_answer="12",
        accepted_answers=["12", "x=12", "x = 12"],
        hint="Flip the sign of -7 to +7 when moving it across '='.",
        solution_steps="3x - 2x = 5 + 7 => x = 12.",
        default_mistake_category="sign_calculation_error",
        misconceptions=[
            MisconceptionPattern(
                tag="sign_flip_transposition",
                category="sign_calculation_error",
                trigger_answers=["-2", "2", "-12"],
                trigger_keywords=["5 - 7", "kept minus"],
                why_wrong="Forgot to flip the sign of -7 to +7 when transposing across '='.",
                remediation_tip="Add +7 to both sides and subtract 2x from both sides so signs never flip wrongly.",
            )
        ],
    ),
    Question(
        id="m_alg_1m_m",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Medium",
        q_type="mcq",
        prompt="What is the discriminant (b^2 - 4ac) of 2x^2 - 5x - 3 = 0?",
        options=["1", "49", "-49", "25"],
        correct_answer="49",
        accepted_answers=["49"],
        hint="Remember c = -3 is negative, so -4(2)(-3) becomes +24.",
        solution_steps="a=2, b=-5, c=-3. D = (-5)^2 - 4(2)(-3) = 25 + 24 = 49.",
        default_mistake_category="sign_calculation_error",
        pyq_year="2024",
        pyq_board_label="CBSE Class 10 PYQ 2024",
        misconceptions=[
            MisconceptionPattern(
                tag="discriminant_sign_error",
                category="sign_calculation_error",
                trigger_answers=["1", "-49", "25"],
                trigger_keywords=["25 - 24", "c = 3"],
                why_wrong="Treated c as +3 instead of -3 in -4ac, giving 25 - 24 = 1.",
                remediation_tip="Always substitute a, b, c inside parentheses with their signs: (-5)^2 - 4(2)(-3).",
            )
        ],
    ),
    Question(
        id="m_alg_2m_m",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=2,
        difficulty="Medium",
        q_type="mcq",
        prompt="Find the sum and product of roots of 3x^2 - 6x + 5 = 0.",
        options=["Sum = 2, Product = 5/3", "Sum = -2, Product = 5/3", "Sum = 2, Product = -5/3", "Sum = 6, Product = 5"],
        correct_answer="Sum = 2, Product = 5/3",
        accepted_answers=["Sum = 2, Product = 5/3"],
        hint="Sum of roots = -b/a and Product = c/a.",
        solution_steps="a=3, b=-6, c=5. Sum = -(-6)/3 = 2. Product = 5/3.",
        default_mistake_category="formula_mixup",
        pyq_year="2023",
        pyq_board_label="ICSE Class 10 PYQ 2023",
        misconceptions=[
            MisconceptionPattern(
                tag="vieta_sign_error",
                category="formula_mixup",
                trigger_answers=["Sum = -2, Product = 5/3", "Sum = 6, Product = 5"],
                trigger_keywords=["b/a", "forgot minus"],
                why_wrong="Used +b/a instead of -b/a for the sum of roots, or forgot to divide by a.",
                remediation_tip="Double-negative check: -(-6)/3 = +2.",
            )
        ],
    ),
    Question(
        id="m_alg_3m_h",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=3,
        difficulty="Hard",
        q_type="mcq",
        prompt="If x^2 + kx + 9 = 0 has equal real roots, what are the possible values of k?",
        options=["k = 6 or -6", "k = 6 only", "k = 3 or -3", "k = 9 or -9"],
        correct_answer="k = 6 or -6",
        accepted_answers=["k = 6 or -6"],
        hint="Equal roots means D = b^2 - 4ac = 0. Taking sqrt(36) gives both +6 and -6.",
        solution_steps="k^2 - 4(1)(9) = 0 => k^2 = 36 => k = +6 or -6.",
        default_mistake_category="conceptual_gap",
        pyq_year="2024",
        pyq_board_label="WBBSE Madhyamik PYQ 2024",
        misconceptions=[
            MisconceptionPattern(
                tag="missing_negative_root",
                category="conceptual_gap",
                trigger_answers=["k = 6 only", "k = 3 or -3"],
                trigger_keywords=["only positive"],
                why_wrong="Dropped the negative root when taking square root of k^2 = 36.",
                remediation_tip="Whenever k^2 = N, always write k = +/- sqrt(N).",
            )
        ],
    ),
    Question(
        id="m_alg_4m_m",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "ICSE"],
        marks=4,
        difficulty="Medium",
        q_type="mcq",
        prompt="A rectangular park has length 5 m more than its breadth and area 84 m^2. What is its breadth?",
        options=["7 m", "12 m", "6 m", "14 m"],
        correct_answer="7 m",
        accepted_answers=["7 m", "7"],
        hint="Let breadth = b, length = b + 5. Solve b(b + 5) = 84.",
        solution_steps="b^2 + 5b - 84 = 0 => (b + 12)(b - 7) = 0 => b = 7 m (reject negative -12).",
        default_mistake_category="misreading_question",
    ),
    Question(
        id="m_alg_5m_h",
        subject="Mathematics",
        topic="Linear & Quadratic Equations",
        class_bands=["9", "10"],
        boards=["CBSE", "State Board"],
        marks=5,
        difficulty="Hard",
        q_type="mcq",
        prompt="A train travels 360 km at uniform speed. If speed had been 5 km/h more, it would take 1 hour less. Find original speed.",
        options=["40 km/h", "45 km/h", "36 km/h", "50 km/h"],
        correct_answer="40 km/h",
        accepted_answers=["40 km/h", "40"],
        hint="Set up 360/v - 360/(v + 5) = 1.",
        solution_steps="360(v+5 - v) = v(v+5) => v^2 + 5v - 1800 = 0 => (v+45)(v-40)=0 => v = 40 km/h.",
        default_mistake_category="misreading_question",
        pyq_year="2023",
        pyq_board_label="CBSE Class 10 PYQ 2023",
    ),
    Question(
        id="m_calc_1m_e",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Easy",
        q_type="mcq",
        prompt="What is the value of sin^2(30 deg) + cos^2(30 deg)?",
        options=["1", "1/2", "sqrt(3)/2", "0"],
        correct_answer="1",
        accepted_answers=["1"],
        hint="Use the fundamental identity sin^2(theta) + cos^2(theta) = 1.",
        solution_steps="For any angle theta, sin^2(theta) + cos^2(theta) = 1.",
        default_mistake_category="formula_mixup",
    ),
    Question(
        id="m_calc_2m_m",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=2,
        difficulty="Medium",
        q_type="mcq",
        prompt="Find d/dx [cos(2x)].",
        options=["-2 sin(2x)", "2 sin(2x)", "-sin(2x)", "2 cos(2x)"],
        correct_answer="-2 sin(2x)",
        accepted_answers=["-2 sin(2x)"],
        hint="Derivative of cos(u) is -sin(u) * du/dx.",
        solution_steps="d/dx [cos(2x)] = -sin(2x) * d/dx(2x) = -2 sin(2x).",
        default_mistake_category="sign_calculation_error",
        pyq_year="2024",
        pyq_board_label="CBSE Class 12 PYQ 2024",
    ),
    Question(
        id="m_calc_3m_h",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=3,
        difficulty="Hard",
        q_type="mcq",
        prompt="Evaluate the definite integral of 3x^2 dx from x = 1 to x = 2.",
        options=["7", "8", "6", "9"],
        correct_answer="7",
        accepted_answers=["7"],
        hint="Antiderivative of 3x^2 is x^3. Evaluate [x^3] from 1 to 2.",
        solution_steps="[x^3]_1^2 = 2^3 - 1^3 = 8 - 1 = 7.",
        default_mistake_category="sign_calculation_error",
        pyq_year="2024",
        pyq_board_label="WBCHSE HS PYQ 2024",
    ),
    Question(
        id="m_calc_4m_m",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["11", "12"],
        boards=["CBSE", "ICSE"],
        marks=4,
        difficulty="Medium",
        q_type="mcq",
        prompt="Find the slope of the tangent to y = x^3 - 3x at x = 2.",
        options=["9", "12", "6", "3"],
        correct_answer="9",
        accepted_answers=["9"],
        hint="Slope = dy/dx evaluated at x = 2.",
        solution_steps="dy/dx = 3x^2 - 3. At x = 2, slope = 3(4) - 3 = 9.",
        default_mistake_category="conceptual_gap",
    ),
    Question(
        id="m_calc_5m_h",
        subject="Mathematics",
        topic="Trigonometric Identities & Calculus",
        class_bands=["11", "12"],
        boards=["CBSE", "State Board"],
        marks=5,
        difficulty="Hard",
        q_type="mcq",
        prompt="Find the maximum value of f(x) = -x^2 + 6x + 2.",
        options=["11", "9", "2", "13"],
        correct_answer="11",
        accepted_answers=["11"],
        hint="Set f'(x) = 0 to find critical point, then evaluate f(x).",
        solution_steps="f'(x) = -2x + 6 = 0 => x = 3. f(3) = -(9) + 18 + 2 = 11.",
        default_mistake_category="sign_calculation_error",
        pyq_year="2023",
        pyq_board_label="CBSE Class 12 PYQ 2023",
    ),

    # --- PHYSICS ---
    Question(
        id="p_kin_1m_e",
        subject="Physics",
        topic="Kinematics & Motion",
        class_bands=["9", "10", "11"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Easy",
        q_type="mcq",
        prompt="A train moving at 20 m/s brakes uniformly and stops in 4 s. What is its acceleration?",
        options=["-5 m/s^2", "5 m/s^2", "80 m/s^2", "-20 m/s^2"],
        correct_answer="-5 m/s^2",
        accepted_answers=["-5", "-5 m/s^2"],
        hint="a = (v - u)/t where final velocity v = 0 and initial velocity u = 20 m/s.",
        solution_steps="a = (0 - 20) / 4 = -5 m/s^2.",
        default_mistake_category="sign_calculation_error",
        misconceptions=[
            MisconceptionPattern(
                tag="acceleration_sign_omission",
                category="sign_calculation_error",
                trigger_answers=["5 m/s^2", "5"],
                trigger_keywords=["u - v", "positive"],
                why_wrong="Used (u - v)/t instead of (v - u)/t and omitted the negative sign for retardation.",
                remediation_tip="Always put final velocity v first in a = (v - u)/t.",
            )
        ],
    ),
    Question(
        id="p_elec_1m_m",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Medium",
        q_type="mcq",
        prompt="Two 6-ohm resistors are connected in PARALLEL. What is their equivalent resistance?",
        options=["3 ohms", "12 ohms", "1/3 ohm", "6 ohms"],
        correct_answer="3 ohms",
        accepted_answers=["3", "3 ohms"],
        hint="1/R_eq = 1/6 + 1/6, then take the reciprocal.",
        solution_steps="1/R_eq = 2/6 = 1/3 => R_eq = 3 ohms.",
        default_mistake_category="formula_mixup",
        pyq_year="2024",
        pyq_board_label="ICSE Class 10 PYQ 2024",
        misconceptions=[
            MisconceptionPattern(
                tag="series_parallel_mixup",
                category="formula_mixup",
                trigger_answers=["12 ohms", "1/3 ohm"],
                trigger_keywords=["6 + 6", "1/3"],
                why_wrong="Used the series formula (6+6) or forgot to take the reciprocal of 1/R_eq.",
                remediation_tip="Parallel R_eq is always smaller than the smallest resistor.",
            )
        ],
    ),
    Question(
        id="p_elec_2m_m",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=2,
        difficulty="Medium",
        q_type="mcq",
        prompt="A 12 V battery drives a 2 A current through a resistor. Find the power dissipated.",
        options=["24 W", "6 W", "48 W", "14 W"],
        correct_answer="24 W",
        accepted_answers=["24", "24 W"],
        hint="Power P = V * I.",
        solution_steps="P = V * I = 12 V * 2 A = 24 W.",
        default_mistake_category="formula_mixup",
        pyq_year="2023",
        pyq_board_label="CBSE Class 10 PYQ 2023",
    ),
    Question(
        id="p_elec_3m_h",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=3,
        difficulty="Hard",
        q_type="mcq",
        prompt="A wire of resistance 8 ohms is stretched to double its length (volume constant). New resistance is:",
        options=["32 ohms", "16 ohms", "4 ohms", "8 ohms"],
        correct_answer="32 ohms",
        accepted_answers=["32", "32 ohms"],
        hint="When length doubles at constant volume, area halves, so R' = 4R.",
        solution_steps="R = rho*L/A. New L' = 2L, A' = A/2 => R' = rho*(2L)/(A/2) = 4R = 4*8 = 32 ohms.",
        default_mistake_category="conceptual_gap",
        pyq_year="2024",
        pyq_board_label="CBSE Class 12 PYQ 2024",
    ),
    Question(
        id="p_elec_4m_m",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "ICSE"],
        marks=4,
        difficulty="Medium",
        q_type="mcq",
        prompt="Three resistors of 2, 3, and 5 ohms are in series with a 20 V supply. Voltage across the 3-ohm resistor is:",
        options=["6 V", "4 V", "10 V", "20 V"],
        correct_answer="6 V",
        accepted_answers=["6", "6 V"],
        hint="First find total R_eq, then current I = V/R_eq, then V_3 = I * 3.",
        solution_steps="R_eq = 2+3+5 = 10 ohms. I = 20/10 = 2 A. V_3 = 2 * 3 = 6 V.",
        default_mistake_category="conceptual_gap",
    ),
    Question(
        id="p_elec_5m_h",
        subject="Physics",
        topic="Current Electricity & Circuits",
        class_bands=["10", "12"],
        boards=["CBSE", "State Board"],
        marks=5,
        difficulty="Hard",
        q_type="mcq",
        prompt="An electric heater rated 1000 W, 200 V is used for 2 hours. Total electrical energy consumed in kWh is:",
        options=["2 kWh", "2000 kWh", "0.5 kWh", "4 kWh"],
        correct_answer="2 kWh",
        accepted_answers=["2", "2 kWh"],
        hint="Convert 1000 W to 1 kW, then multiply by hours.",
        solution_steps="Energy = Power(kW) * time(h) = 1 kW * 2 h = 2 kWh.",
        default_mistake_category="misreading_question",
        pyq_year="2023",
        pyq_board_label="WBCHSE HS PYQ 2023",
    ),

    # --- CHEMISTRY ---
    Question(
        id="c_gas_1m_e",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Easy",
        q_type="mcq",
        prompt="Convert 27 deg C to Kelvin.",
        options=["300 K", "246 K", "273 K", "27 K"],
        correct_answer="300 K",
        accepted_answers=["300", "300 K"],
        hint="K = deg C + 273.",
        solution_steps="27 + 273 = 300 K.",
        default_mistake_category="formula_mixup",
    ),
    Question(
        id="c_gas_2m_m",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=2,
        difficulty="Medium",
        q_type="mcq",
        prompt="At constant pressure, a gas at 27 deg C has volume 300 mL. What is its volume at 327 deg C?",
        options=["600 mL", "3633 mL", "150 mL", "900 mL"],
        correct_answer="600 mL",
        accepted_answers=["600", "600 mL"],
        hint="Convert both temperatures to Kelvin (+273) before using V1/T1 = V2/T2.",
        solution_steps="T1=300 K, T2=600 K. V2 = 300 * (600/300) = 600 mL.",
        default_mistake_category="formula_mixup",
        pyq_year="2024",
        pyq_board_label="WBBSE Madhyamik PYQ 2024",
        misconceptions=[
            MisconceptionPattern(
                tag="celsius_kelvin_omission",
                category="formula_mixup",
                trigger_answers=["3633 mL"],
                trigger_keywords=["327/27", "celsius"],
                why_wrong="Plugged Celsius directly into Charles's Law instead of converting to Kelvin (+273).",
                remediation_tip="Always convert Celsius to Kelvin first in every gas-law problem.",
            )
        ],
    ),
    Question(
        id="c_gas_3m_h",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=3,
        difficulty="Hard",
        q_type="mcq",
        prompt="Calculate the molarity of a solution containing 4 g of NaOH (molar mass 40 g/mol) in 500 mL of solution.",
        options=["0.2 M", "0.1 M", "2.0 M", "0.4 M"],
        correct_answer="0.2 M",
        accepted_answers=["0.2", "0.2 M"],
        hint="Moles = 4/40 = 0.1 mol. Volume in Litres = 500/1000 = 0.5 L.",
        solution_steps="M = 0.1 mol / 0.5 L = 0.2 M.",
        default_mistake_category="sign_calculation_error",
        pyq_year="2024",
        pyq_board_label="CBSE Class 12 PYQ 2024",
    ),
    Question(
        id="c_gas_4m_m",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE"],
        marks=4,
        difficulty="Medium",
        q_type="mcq",
        prompt="If pressure on 400 mL of gas is doubled at constant temperature, the new volume becomes:",
        options=["200 mL", "800 mL", "400 mL", "100 mL"],
        correct_answer="200 mL",
        accepted_answers=["200", "200 mL"],
        hint="Boyle's Law: P1*V1 = P2*V2.",
        solution_steps="V2 = (P1 * 400) / (2 * P1) = 200 mL.",
        default_mistake_category="conceptual_gap",
    ),
    Question(
        id="c_gas_5m_h",
        subject="Chemistry",
        topic="Gas Laws & Solutions",
        class_bands=["11", "12"],
        boards=["CBSE", "State Board"],
        marks=5,
        difficulty="Hard",
        q_type="mcq",
        prompt="At STP (273 K, 1 atm), what volume is occupied by 2 moles of an ideal gas? (1 mole = 22.4 L)",
        options=["44.8 L", "22.4 L", "11.2 L", "67.2 L"],
        correct_answer="44.8 L",
        accepted_answers=["44.8", "44.8 L"],
        hint="Multiply molar volume at STP (22.4 L) by number of moles.",
        solution_steps="V = n * 22.4 L = 2 * 22.4 = 44.8 L.",
        default_mistake_category="conceptual_gap",
    ),

    # --- ENGLISH ---
    Question(
        id="e_gram_1m_e",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=1,
        difficulty="Easy",
        q_type="mcq",
        prompt="Fill in the blank: 'She has been living in Kolkata ___ 2019.'",
        options=["since", "for", "from", "by"],
        correct_answer="since",
        accepted_answers=["since"],
        hint="Use 'since' for a specific starting point in time (2019).",
        solution_steps="Present perfect continuous + starting year '2019' requires 'since'.",
        default_mistake_category="syllabus_rule_gap",
        misconceptions=[
            MisconceptionPattern(
                tag="since_for_from_confusion",
                category="syllabus_rule_gap",
                trigger_answers=["from", "for"],
                trigger_keywords=["duration", "from"],
                why_wrong="Used 'from' or 'for' instead of 'since' for a specific starting year.",
                remediation_tip="'since' = starting point (2019), 'for' = duration (5 years).",
            )
        ],
    ),
    Question(
        id="e_gram_2m_m",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=2,
        difficulty="Medium",
        q_type="mcq",
        prompt="Choose the correct verb: 'Neither of the two brothers ___ present yesterday.'",
        options=["was", "were", "are", "have been"],
        correct_answer="was",
        accepted_answers=["was"],
        hint="'Neither of...' takes a singular verb, and 'yesterday' indicates past tense.",
        solution_steps="Singular subject 'Neither' + past time 'yesterday' -> 'was'.",
        default_mistake_category="syllabus_rule_gap",
        pyq_year="2024",
        pyq_board_label="ICSE Class 10 PYQ 2024",
    ),
    Question(
        id="e_gram_3m_h",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE", "State Board"],
        marks=3,
        difficulty="Hard",
        q_type="mcq",
        prompt="Convert to passive voice: 'The teacher praised the diligent student.'",
        options=[
            "The diligent student was praised by the teacher.",
            "The diligent student is praised by the teacher.",
            "The diligent student had praised by the teacher.",
            "The teacher was praised by the diligent student.",
        ],
        correct_answer="The diligent student was praised by the teacher.",
        accepted_answers=["The diligent student was praised by the teacher."],
        hint="Simple past active ('praised') becomes 'was/were + past participle'.",
        solution_steps="Object 'The diligent student' becomes subject; 'praised' -> 'was praised by'.",
        default_mistake_category="syllabus_rule_gap",
        pyq_year="2023",
        pyq_board_label="WBBSE Madhyamik PYQ 2023",
    ),
    Question(
        id="e_gram_4m_m",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["9", "10", "11", "12"],
        boards=["CBSE", "ICSE"],
        marks=4,
        difficulty="Medium",
        q_type="mcq",
        prompt="Identify the error in: 'Scarcely had he reached the station than the train left.'",
        options=[
            "Replace 'than' with 'when'",
            "Replace 'had' with 'has'",
            "Replace 'reached' with 'reach'",
            "No error",
        ],
        correct_answer="Replace 'than' with 'when'",
        accepted_answers=["Replace 'than' with 'when'"],
        hint="'Scarcely / Hardly' always pairs with 'when', whereas 'No sooner' pairs with 'than'.",
        solution_steps="Correlative conjunction rule: 'Scarcely... when', not 'Scarcely... than'.",
        default_mistake_category="syllabus_rule_gap",
    ),
    Question(
        id="e_gram_5m_h",
        subject="English",
        topic="Prepositions, Tense & Transformation",
        class_bands=["10", "11", "12"],
        boards=["CBSE", "State Board"],
        marks=5,
        difficulty="Hard",
        q_type="mcq",
        prompt="Choose the correct indirect speech: He said to me, 'Where are you going now?'",
        options=[
            "He asked me where I was going then.",
            "He asked me where was I going now.",
            "He told me where I am going then.",
            "He asked me that where I was going.",
        ],
        correct_answer="He asked me where I was going then.",
        accepted_answers=["He asked me where I was going then."],
        hint="In indirect questions: use statement word order ('I was'), shift tense back, and change 'now' -> 'then'.",
        solution_steps="'said to' -> 'asked', 'are you going' -> 'I was going', 'now' -> 'then'.",
        default_mistake_category="syllabus_rule_gap",
        pyq_year="2024",
        pyq_board_label="WBCHSE HS PYQ 2024",
    ),
]


def get_topics_for_profile(student_class: str, board: str) -> List[Dict[str, str]]:
    topics = []
    for rt in REVISION_TOPICS:
        if str(student_class) in rt.class_bands and board in rt.boards:
            topics.append({"subject": rt.subject, "topic": rt.topic, "id": rt.id})
    if not topics:
        return [{"subject": rt.subject, "topic": rt.topic, "id": rt.id} for rt in REVISION_TOPICS]
    return topics


def get_revision_topic(topic_id: str) -> Optional[RevisionTopic]:
    for rt in REVISION_TOPICS:
        if rt.id == topic_id:
            return rt
    return None


def get_questions_for_profile(
    *,
    student_class: str,
    board: str,
    subject: Optional[str] = None,
    marks: Optional[int] = None,
    difficulty: Optional[str] = None,
    pyq_only: bool = False,
) -> List[Question]:
    cls = str(student_class)
    result = []
    for q in QUESTIONS:
        if cls not in q.class_bands:
            continue
        if board not in q.boards:
            continue
        if subject and q.subject.lower() != subject.lower():
            continue
        if marks is not None and q.marks != marks:
            continue
        if difficulty and q.difficulty.lower() != difficulty.lower():
            continue
        if pyq_only and not q.pyq_year:
            continue
        result.append(q)
    return result


def get_question_by_id(question_id: str) -> Optional[Question]:
    for q in QUESTIONS:
        if q.id == question_id:
            return q
    return None


def diagnose_answer(question: Question, selected_answer: str, reasoning: str = "") -> Dict[str, Any]:
    norm_ans = (selected_answer or "").strip().lower()
    norm_reason = (reasoning or "").strip().lower()
    is_correct = norm_ans in {a.lower() for a in question.accepted_answers} or norm_ans == question.correct_answer.lower()

    if is_correct:
        return {
            "is_correct": True,
            "mistake_category": "none",
            "mistake_tag": "none",
            "why_wrong": "",
            "remediation_tip": "Great job! Your concept and execution are accurate.",
        }

    for pat in question.misconceptions:
        if norm_ans in {a.lower() for a in pat.trigger_answers} or any(
            kw.lower() in norm_reason for kw in pat.trigger_keywords
        ):
            return {
                "is_correct": False,
                "mistake_category": pat.category,
                "mistake_tag": pat.tag,
                "why_wrong": pat.why_wrong,
                "remediation_tip": pat.remediation_tip,
            }

    return {
        "is_correct": False,
        "mistake_category": question.default_mistake_category,
        "mistake_tag": f"{question.subject.lower()}_{question.default_mistake_category}",
        "why_wrong": (
            f"Selected '{selected_answer or 'No answer'}' instead of '{question.correct_answer}'. "
            f"This indicates a {MISTAKE_CATEGORIES.get(question.default_mistake_category, 'concept gap').lower()} in {question.topic}."
        ),
        "remediation_tip": question.hint,
    }
