import re
from typing import List, Union, Optional
import argparse


SExp = Union[str, List["SExp"]]

LOGICAL_KEYWORDS = {"and", "or", "not", "when", "exists", "forall", "imply"}


# ----------------------------
# 1) Parsing (S-expressions)
# ----------------------------
def _strip_pddl_comments(pddl: str) -> str:
    """Remove PDDL '; ...' comments."""
    return re.sub(r";[^\n]*", "", pddl)


def _tokenize_sexp(pddl: str) -> List[str]:
    """Tokenize into (, ), and atoms."""
    return re.findall(r"\(|\)|[^\s()]+", pddl)


def _parse_sexp(tokens: List[str]) -> SExp:
    """Recursive descent parser for S-expressions."""
    if not tokens:
        raise ValueError("Empty token stream")

    tok = tokens.pop(0)
    if tok != "(":
        return tok  # atom

    out: List[SExp] = []
    while tokens:
        if tokens[0] == ")":
            tokens.pop(0)
            return out
        out.append(_parse_sexp(tokens))

    raise ValueError("Unbalanced parentheses: missing ')'")


def _loads_sexp(pddl: str) -> SExp:
    """Parse a PDDL string into a nested list representation."""
    pddl = _strip_pddl_comments(pddl)
    tokens = _tokenize_sexp(pddl)
    sexp = _parse_sexp(tokens)
    if tokens:
        raise ValueError(f"Unexpected trailing tokens: {tokens[:30]}")
    return sexp


# ----------------------------
# 2) Load predicate list from .txt
# ----------------------------
def load_predicates_from_txt(path: str) -> List[str]:
    """
    Load predicate names from a text file:
      - one predicate name per line
      - ignores blank lines
      - ignores lines starting with '#' or ';' (comments)
    """
    preds: List[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or s.startswith(";"):
                continue
            preds.append(s)
    return preds


# ----------------------------
# 3) Helpers to filter atoms/goals/inits
# ----------------------------
def _is_predicate_atom(sexp: SExp) -> bool:
    """True if sexp looks like (pred ...)"""
    return isinstance(sexp, list) and len(sexp) >= 1 and isinstance(sexp[0], str)


def _atom_pred_name(sexp: SExp) -> Optional[str]:
    """(has-x a b) -> 'has-x'"""
    if _is_predicate_atom(sexp):
        return sexp[0]
    return None


def _filter_formula(exp: SExp, remove_lower: set) -> Optional[SExp]:
    """
    Removes atomic predicate applications whose predicate name is in remove_lower.
    Works for 0-arity predicates like (has-fault-flare-flameout).
    """
    if isinstance(exp, str):
        return exp

    if not exp:
        return exp

    head = exp[0]
    if isinstance(head, str):
        head_lower = head.lower()

        # Atomic predicate application
        if head_lower not in LOGICAL_KEYWORDS and head_lower in remove_lower:
            return None

        # Logical constructs
        if head_lower == "and":
            children: List[SExp] = []
            for c in exp[1:]:
                fc = _filter_formula(c, remove_lower)
                if fc is not None:
                    children.append(fc)
            return ["and", *children]  # allow empty (and)

        if head_lower == "or":
            children: List[SExp] = []
            for c in exp[1:]:
                fc = _filter_formula(c, remove_lower)
                if fc is not None:
                    children.append(fc)
            return ["or", *children] if children else None

        if head_lower == "not":
            if len(exp) != 2:
                return exp
            inner = _filter_formula(exp[1], remove_lower)
            return ["not", inner] if inner is not None else None

    # Default recurse
    new_list: List[SExp] = []
    for child in exp:
        fc = _filter_formula(child, remove_lower)
        if fc is not None:
            new_list.append(fc)
    return new_list if new_list else None


# ----------------------------
# 4) Locate & patch problem sections
# ----------------------------
def _find_first_form(exp: SExp, head: str) -> Optional[List[SExp]]:
    """Find first list whose first element matches head (case-insensitive)."""
    if isinstance(exp, list):
        if exp and isinstance(exp[0], str) and exp[0].lower() == head.lower():
            return exp
        for child in exp:
            found = _find_first_form(child, head)
            if found is not None:
                return found
    return None


def _project_problem_init(problem_sexp: SExp, remove_lower: set) -> None:
    """
    In-place: remove any init atoms whose predicate is in remove_lower.
    Assumes :init is a list like (:init (p ...) (q ...) ...)
    """
    init_form = _find_first_form(problem_sexp, ":init")
    if init_form is None:
        raise ValueError("No (:init ...) block found in problem.")

    kept: List[SExp] = [init_form[0]]
    for atom in init_form[1:]:
        name = _atom_pred_name(atom)
        if name is None or name.lower() not in remove_lower:
            kept.append(atom)
    init_form[:] = kept


def _project_problem_goal(problem_sexp: SExp, remove_lower: set) -> None:
    """
    In-place: remove goal atoms that reference removed predicates.
    Supports goals like (:goal (and ...)) or (:goal (p ...)).
    """
    goal_form = _find_first_form(problem_sexp, ":goal")
    if goal_form is None:
        raise ValueError("No (:goal ...) block found in problem.")

    if len(goal_form) < 2:
        return

    filtered = _filter_formula(goal_form[1], remove_lower)
    goal_form[1] = filtered if filtered is not None else ["and"]


# ----------------------------
# 5) PDDL pretty printer (problem)
# ----------------------------
def _dump(exp: SExp, indent: int = 0) -> str:
    IND = "  "
    if isinstance(exp, str):
        return exp
    if not exp:
        return "()"

    head = exp[0]
    head_lower = head.lower() if isinstance(head, str) else ""

    if head_lower == "define":
        lines = ["(define"]
        for item in exp[1:]:
            lines.append(f"{IND}{_dump(item, indent + 1)}")
        lines.append(")")
        return "\n".join(lines)

    if head_lower in {":domain", ":objects"}:
        # keep inline-ish
        return "(" + " ".join(_dump(x, indent) for x in exp) + ")"

    if head_lower == ":init":
        lines = [f"({head}"]
        for atom in exp[1:]:
            lines.append(f"{IND * (indent + 1)}{_dump(atom, indent + 1)}")
        lines.append(f"{IND * indent})")
        return "\n".join(lines)

    if head_lower == ":goal":
        rendered = _dump(exp[1], indent + 1) if len(exp) > 1 else "(and)"
        if "\n" in rendered:
            lines = [f"({head}"]
            for ln in rendered.splitlines():
                lines.append(f"{IND * (indent + 1)}{ln}")
            lines.append(f"{IND * indent})")
            return "\n".join(lines)
        return f"({head} {rendered})"

    if isinstance(head, str) and head_lower in {"and", "or"}:
        if len(exp) <= 2:
            return f"({head}" + (f" {_dump(exp[1], indent)}" if len(exp) == 2 else "") + ")"
        lines = [f"({head}"]
        for c in exp[1:]:
            lines.append(f"{IND * (indent + 1)}{_dump(c, indent + 1)}")
        lines.append(f"{IND * indent})")
        return "\n".join(lines)

    # Default: inline if short
    parts = [_dump(x, indent + 1) for x in exp]
    inline = "(" + " ".join(parts) + ")"
    if len(inline) <= 110 and all("\n" not in p for p in parts):
        return inline

    # Multiline fallback
    lines = ["(" + parts[0]]
    for p in parts[1:]:
        lines.append(f"{IND * (indent + 1)}{p}")
    lines.append(f"{IND * indent})")
    return "\n".join(lines)


# ----------------------------
# 6) Public APIs
# ----------------------------
def project_out_predicates_from_problem(problem_text: str, predicates_to_project_out: List[str]) -> str:
    """
    Removes any init atoms and goal atoms whose predicate name is in predicates_to_project_out.
    """
    remove_lower = {p.strip().lower() for p in predicates_to_project_out if p.strip()}
    sexp = _loads_sexp(problem_text)

    _project_problem_init(sexp, remove_lower)
    _project_problem_goal(sexp, remove_lower)

    return _dump(sexp).rstrip() + "\n"


def project_out_predicates_problem_file_with_txt(
    input_problem_path: str,
    output_problem_path: str,
    predicates_txt_path: str,
) -> None:
    preds = load_predicates_from_txt(predicates_txt_path)

    with open(input_problem_path, "r", encoding="utf-8") as f:
        problem_text = f.read()

    new_problem = project_out_predicates_from_problem(problem_text, preds)

    with open(output_problem_path, "w", encoding="utf-8") as f:
        f.write(new_problem)


# ----------------------------
# Example usage
# ----------------------------
# if __name__ == "__main__":
#     project_out_predicates_problem_file_with_txt(
#         input_problem_path="flare-smallProblem.pddl",
#         output_problem_path="flare-smallProblem-abstractedTest.pddl",
#         predicates_txt_path="remove_preds.txt",
#     )

def main():
    parser = argparse.ArgumentParser(description="Project predicates out of problem file.")
    parser.add_argument("--input_problem_path", required=True, help="Input problem PDDL file")
    parser.add_argument("--output_problem_path", required=True, help="Output problem PDDL file")
    parser.add_argument("--predicates_txt_path", required=True, help="Path to predicates txt file")

    args = parser.parse_args()

    project_out_predicates_problem_file_with_txt(
        input_problem_path=args.input_problem_path,
        output_problem_path=args.output_problem_path,
        predicates_txt_path=args.predicates_txt_path,
    )


if __name__ == "__main__":
    main()
