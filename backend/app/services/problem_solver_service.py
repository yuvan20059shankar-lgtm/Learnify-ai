"""
Learnify AI - Multi-Subject AI Problem Solver & Verification Service
Supports Mathematics, Physics, Chemistry, Biology, Programming, Statistics, Economics, Accounting & Engineering.
Includes safe AST math verification and chemical equation balance checking.
Never simulates solutions or claims verification when none was performed.
"""
import ast
import math
import operator
import re
from typing import Any, Dict, List, Optional, Tuple
from app.services.ai.ai_manager import execute_chat_with_fallback

SUPPORTED_SOLVER_SUBJECTS = [
    "Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
    "Computer Science",
    "Programming",
    "Statistics",
    "Economics",
    "Accounting",
    "Engineering",
    "General",
]

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_SAFE_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "factorial": math.factorial,
}

_SAFE_CONSTS = {"pi": math.pi, "e": math.e}


def safe_eval_math_expr(expr: str) -> Optional[float]:
    """Safely evaluate pure arithmetic/math expressions via AST. Never uses eval()."""
    cleaned = (expr or "").strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    if not cleaned or len(cleaned) > 120:
        return None
    try:
        node = ast.parse(cleaned, mode="eval").body
    except SyntaxError:
        return None

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id in _SAFE_CONSTS:
            return _SAFE_CONSTS[n.id]
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            right = _eval(n.right)
            if isinstance(n.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return _SAFE_OPS[type(n.op)](_eval(n.left), right)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _SAFE_FUNCS:
            args = [_eval(a) for a in n.args]
            return float(_SAFE_FUNCS[n.func.id](*args))
        raise ValueError("Unsupported expression node")

    try:
        return round(_eval(node), 6)
    except Exception:
        return None


def _parse_formula_atoms(formula: str) -> Dict[str, int]:
    """Parse a chemical formula like '2H2O' or 'Fe2(SO4)3' into element counts."""
    m = re.match(r"^\s*(\d*)\s*(.+?)\s*$", formula)
    if not m:
        return {}
    coeff = int(m.group(1)) if m.group(1) else 1
    body = m.group(2)

    def parse_group(s: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        i = 0
        while i < len(s):
            if s[i] == "(":
                depth = 1
                j = i + 1
                while j < len(s) and depth > 0:
                    if s[j] == "(":
                        depth += 1
                    elif s[j] == ")":
                        depth -= 1
                    j += 1
                inner = parse_group(s[i + 1 : j - 1])
                num_m = re.match(r"(\d+)", s[j:])
                mult = int(num_m.group(1)) if num_m else 1
                for el, cnt in inner.items():
                    counts[el] = counts.get(el, 0) + cnt * mult
                i = j + (len(num_m.group(1)) if num_m else 0)
            else:
                el_m = re.match(r"([A-Z][a-z]?)(\d*)", s[i:])
                if not el_m:
                    i += 1
                    continue
                el = el_m.group(1)
                cnt = int(el_m.group(2)) if el_m.group(2) else 1
                counts[el] = counts.get(el, 0) + cnt
                i += len(el_m.group(0))
        return counts

    base = parse_group(body)
    return {k: v * coeff for k, v in base.items()}


def verify_chemical_equation(equation: str) -> Optional[Dict[str, Any]]:
    """Verify whether a chemical equation (e.g. '2H2 + O2 -> 2H2O') is balanced."""
    if "->" not in equation and "=" not in equation:
        return None
    sep = "->" if "->" in equation else "="
    parts = equation.split(sep)
    if len(parts) != 2:
        return None

    def sum_side(side: str) -> Dict[str, int]:
        total: Dict[str, int] = {}
        for term in side.split("+"):
            for el, cnt in _parse_formula_atoms(term).items():
                total[el] = total.get(el, 0) + cnt
        return total

    lhs = sum_side(parts[0])
    rhs = sum_side(parts[1])
    if not lhs or not rhs:
        return None
    return {"balanced": lhs == rhs, "lhs_atoms": lhs, "rhs_atoms": rhs}


def solve_academic_problem(
    problem: str,
    subject: str = "Mathematics",
    education_level: str = "High School",
    code_snippet: Optional[str] = None,
    document_context: Optional[str] = None,
    image_paths: Optional[List[Tuple[str, str]]] = None,
    follow_up_instruction: Optional[str] = None,
    programming_language: Optional[str] = None,
    topic: Optional[str] = None,
) -> Dict[str, Any]:
    """Solve an academic problem step-by-step via the configured AI provider + deterministic verification."""
    subj = subject if subject in SUPPORTED_SOLVER_SUBJECTS else "General"

    subject_notes = {
        "Mathematics": "Show exact formulas, step-by-step algebraic/calculus manipulations, and LaTeX notation ($...$ / $$...$$).",
        "Physics": "List formulas, SI units, substitutions, and final answer with units.",
        "Chemistry": "Show balanced chemical equations, molar ratios, stoichiometry, and units.",
        "Biology": "Explain cellular/physiological/genetic mechanisms clearly using accurate biological terminology.",
        "Programming": (
            "Provide code explanation, error identification, debugging suggestions, corrected code, "
            "time complexity, space complexity, and example input/output. "
            "IMPORTANT: Never claim code was executed unless it was actually run in a sandbox."
        ),
        "Computer Science": (
            "Provide algorithm/system explanation, error identification, corrected code or pseudocode, "
            "time/space complexity, and example input/output. Never claim code was executed."
        ),
    }.get(subj, "Provide clear, accurate step-by-step reasoning appropriate for the student's level.")

    # Attempt deterministic verification on input problem if applicable
    verification: Dict[str, Any] = {"verified": False, "method": "none", "details": None}
    if subj in {"Mathematics", "Physics", "Statistics"}:
        # Look for an arithmetic/math expression like "25 * 48" or "sqrt(144)"
        expr_match = re.search(r"([0-9\.\+\-\*/\^\(\)\s]{3,}|(?:sqrt|sin|cos|tan|log)\([0-9\.\+\-\*/\s]+\))", problem)
        if expr_match:
            val = safe_eval_math_expr(expr_match.group(1))
            if val is not None:
                verification = {
                    "verified": True,
                    "method": "ast_math_evaluator",
                    "expression": expr_match.group(1).strip(),
                    "computed_value": val,
                }
    elif subj == "Chemistry":
        eq_match = re.search(
            r"((?:\d*\s*[A-Z][A-Za-z0-9\(\)]*\s*(?:\+\s*)?)+(?:->|=)(?:\s*\d*\s*[A-Z][A-Za-z0-9\(\)]*\s*(?:\+\s*)?)+)",
            problem,
        )
        if eq_match:
            eq_res = verify_chemical_equation(eq_match.group(1))
            if eq_res is not None:
                verification = {
                    "verified": True,
                    "method": "chemical_atom_balance",
                    **eq_res,
                }

    system_prompt = f"""You are Learnify AI Problem Solver teaching a {education_level} student in {subj}.
{subject_notes}

Always structure your response cleanly using these 7 numbered sections (in Markdown + LaTeX):
1. **Problem Understanding**
2. **Given Information**
3. **Required Result**
4. **Relevant Formula or Concept**
5. **Step-by-Step Solution**
6. **Final Answer**
7. **Verification & Assumptions** (State clearly if checked or note assumptions; if the problem is ambiguous or missing data, ask a clarifying question instead of guessing.)
"""

    user_content = f"Subject: {subj}"
    if topic:
        user_content += f" | Topic: {topic}"
    if programming_language:
        user_content += f" | Language: {programming_language}"
    user_content += f"\nProblem: {problem}"
    if code_snippet:
        lang_tag = (programming_language or "").lower()
        user_content += f"\n\nCode Snippet:\n```{lang_tag}\n{code_snippet}\n```"
    if document_context:
        user_content += f"\n\nReference Document / OCR Context:\n{document_context[:4000]}"
    if verification["verified"]:
        user_content += f"\n\n[Automated Pre-Verification Result]: {verification}"
    if follow_up_instruction:
        user_content += f"\n\nStudent Request: {follow_up_instruction}"

    res = execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": user_content}],
        image_paths=image_paths,
    )
    return {**res, "verification": verification}


def extract_ocr_text(file_path: str, ext: str) -> Optional[str]:
    """Extract text from PDF via PyMuPDF or from an image via pytesseract when available."""
    ext_clean = ext.lower().lstrip(".")
    if ext_clean == "pdf":
        try:
            import fitz
            doc = fitz.open(file_path)
            pages = [page.get_text("text").strip() for page in doc]
            doc.close()
            joined = "\n\n".join(p for p in pages if p)
            return joined[:8000] if joined else None
        except Exception:
            return None

    if ext_clean in {"png", "jpg", "jpeg", "webp"}:
        try:
            from PIL import Image
            import pytesseract
            text = pytesseract.image_to_string(Image.open(file_path)).strip()
            return text[:4000] if text else None
        except Exception:
            return None
    return None


def follow_up_problem(
    problem_text: str,
    subject: str,
    solution_markdown: str,
    follow_up_question: str,
    action: str = "custom",
    education_level: str = "High School",
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Answer follow-up questions, simplify, give alternative methods, or generate similar problems."""
    action_prompts = {
        "simpler": "Explain the solution much more simply, breaking down every step intuitively.",
        "alternative": "Provide a valid alternative method to solve this exact problem.",
        "similar": "Generate 1 similar practice problem on the same concept with its step-by-step solution.",
        "why_step": f"Explain why the method/step was used in response to: {follow_up_question}",
    }
    prompt_text = action_prompts.get(action, follow_up_question.strip())

    messages: List[Dict[str, str]] = [
        {
            "role": "user",
            "content": f"Original {subject} Problem:\n{problem_text}\n\nPrevious Solution:\n{solution_markdown[:4000]}",
        },
        {"role": "assistant", "content": "Understood. What would you like to explore about this problem?"},
    ]
    for h in (history or [])[-6:]:
        if h.get("role") in {"user", "assistant"} and h.get("content"):
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": prompt_text})

    return execute_chat_with_fallback(
        system_prompt=(
            f"You are Learnify AI Problem Solver assisting a {education_level} student in {subject}. "
            "Use clean Markdown and LaTeX ($...$ / $$...$$). Never claim code was executed unless actually run."
        ),
        history=messages,
    )
