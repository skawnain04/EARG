import os
import re
from typing import List, Union, Optional, Set

SExp = Union[str, List["SExp"]]

# Logical/connective keywords that can appear inside goals
LOGICAL = note = {"and", "or", "not", "when", "exists", "forall", "imply"}


# ----------------------------
# 1) S-expression parsing
# ----------------------------
def _strip_pddl_comments(pddl: str) -> str:
    """Remove PDDL '; ...' comments."""
    return re.sub(r";[^\n]*", "", pddl)


def _tokenize(pddl: str) -> List[str]:
    """Tokenize into parentheses and atoms."""
    return re.findall(r"\(|\)|[^\s()]+", pddl)


def _parse_one(tokens: List[str]) -> SExp:
    """Parse a single S-expression from tokens."""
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
        out.append(_parse_one(tokens))

    raise ValueError("Unbalanced parentheses (missing ')')")


def _loads_sexp_allow_multi(pddl: str) -> SExp:
    """
    Parse 1+ top-level S-expressions.
    If multiple top-level forms exist, wrap them:
      ['__toplevel__', expr1, expr2, ...]
    """
    pddl = _strip_pddl_comments(pddl)
    tokens = _tokenize(pddl)
    exprs: List[SExp] = []
    while tokens:
        exprs.append(_parse_one(tokens))
    return exprs[0] if len(exprs) == 1 else ["__toplevel__", *exprs]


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


# ----------------------------
# 2) Fallback goal extraction (balanced paren scan)
# ----------------------------
def _extract_goal_block_fallback(pddl: str) -> Optional[str]:
    """
    Return the substring "(:goal ...)" including parentheses, or None.
    Uses a balanced-parentheses scan starting from "(:goal".
    """
    s = _strip_pddl_comments(pddl)
    m = re.search(r"\(\s*:goal\b", s, flags=re.IGNORECASE)
    if not m:
        return None

    start = m.start()
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return s[start : i + 1]
    return None


# ----------------------------
# 3) Collect predicate names from goal tree
# ----------------------------
def _collect_pred_names_from_goal_tree(goal_tree: SExp, unique: bool = True) -> List[str]:
    out: List[str] = []
    seen: Set[str] = set()

    def walk(node: SExp):
        if isinstance(node, list) and node:
            head = node[0]
            if isinstance(head, str):
                hl = head.lower()
                if hl in LOGICAL:
                    for child in node[1:]:
                        walk(child)
                else:
                    # predicate application: (pred arg1 arg2 ...)
                    if unique:
                        if head not in seen:
                            seen.add(head)
                            out.append(head)
                    else:
                        out.append(head)
            else:
                for child in node:
                    walk(child)
        # atoms (strings) ignored

    walk(goal_tree)
    return out


# ----------------------------
# 4) Public API: FILE PATH ONLY
# ----------------------------
def extract_goal_predicates_from_problem_file(problem_path: str, unique: bool = True) -> List[str]:
    """
    Extract predicate NAMES appearing in the (:goal ...) of a PDDL problem file.

    Args:
        problem_path: path to .pddl problem file
        unique: de-duplicate predicate names while preserving order

    Returns:
        list of predicate names (strings), e.g. ["has-fault-flare-flameout"]
    """
    if not os.path.exists(problem_path):
        raise FileNotFoundError(f"Problem file not found: {problem_path}")

    with open(problem_path, "r", encoding="utf-8") as f:
        problem_text = f.read()

    # Try full parse first (most accurate)
    try:
        sexp = _loads_sexp_allow_multi(problem_text)
        goal_form = _find_first_form(sexp, ":goal")
        if goal_form is None or len(goal_form) < 2:
            return []
        return _collect_pred_names_from_goal_tree(goal_form[1], unique=unique)
    except Exception:
        # Fallback: extract goal block text and regex predicate heads
        goal_block = _extract_goal_block_fallback(problem_text)
        if not goal_block:
            return []
        # Grab all "(NAME" in goal block, remove keywords
        candidates = re.findall(r"\(\s*([A-Za-z0-9_\-]+)", goal_block)
        out: List[str] = []
        seen: Set[str] = set()
        for name in candidates:
            nl = name.lower()
            if nl == ":goal" or nl in LOGICAL:
                continue
            if unique:
                if name not in seen:
                    seen.add(name)
                    out.append(name)
            else:
                out.append(name)
        return out

def remove_predicates_from_txt(
    predicates_to_remove: List[str],
    txt_path: str,
) -> None:
    """
    Remove only the predicates listed in `predicates_to_remove`
    from the text file at `txt_path`.

    - File format: one predicate per line
    - Ignores lines starting with '#' or ';'
    - Preserves comments, blank lines, and order
    - Case-sensitive by default (matches PDDL behavior)

    The file is modified IN PLACE.
    """
    to_remove = set(p.strip() for p in predicates_to_remove if p.strip())

    with open(txt_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    for line in lines:
        stripped = line.strip()

        # Keep comments and empty lines untouched
        if not stripped or stripped.startswith("#") or stripped.startswith(";"):
            new_lines.append(line)
            continue

        # Remove only if the predicate is explicitly in the list
        if stripped in to_remove:
            continue

        new_lines.append(line)

    with open(txt_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)


# ----------------------------
# Example usage
# ----------------------------
if __name__ == "__main__":
    
    # Change this to your file path:
    problem_file = "flare-smallProblem.pddl"
    goal = extract_goal_predicates_from_problem_file(problem_file)
    # print("Goal predicates found:", goal)

    # making sure the goal are not removed from domain/predicate file
    remove_predicates_from_txt(goal, "remove_preds.txt")
