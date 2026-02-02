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
    """Parse a PDDL domain string into a nested list representation."""
    pddl = _strip_pddl_comments(pddl)
    tokens = _tokenize_sexp(pddl)
    sexp = _parse_sexp(tokens)
    if tokens:
        raise ValueError(f"Unexpected trailing tokens: {tokens[:30]}")
    return sexp


# ----------------------------
# 2) Tree search helpers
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


def _predicate_name_from_decl(pred_decl: SExp) -> Optional[str]:
    """(has-x ?a - node) -> 'has-x'"""
    if isinstance(pred_decl, list) and pred_decl and isinstance(pred_decl[0], str):
        return pred_decl[0]
    return None


# -----------------------------------------
# 3) Load predicate list from .txt
# -----------------------------------------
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


# -----------------------------------------
# 4) Projection: remove decls + occurrences
# -----------------------------------------
def _remove_predicate_decls(predicates_form: List[SExp], remove_lower: set) -> None:
    """
    predicates_form: [":predicates", (p1 ...), (p2 ...), ...]
    Mutates in place to remove decls whose name is in remove_lower.
    """
    kept: List[SExp] = [predicates_form[0]]
    for decl in predicates_form[1:]:
        name = _predicate_name_from_decl(decl)
        if name is None or name.lower() not in remove_lower:
            kept.append(decl)
    predicates_form[:] = kept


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

        # Atomic predicate application: (p ...) or (p)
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


def _project_actions(domain_sexp: SExp, remove_lower: set) -> None:
    """
    Patch both common encodings of PDDL action fields:
      A) flat:  :effect <FORMULA>
      B) nested: (:effect <FORMULA>)
    """
    def patch_action(action_list: List[SExp]) -> None:
        i = 0
        while i < len(action_list):
            item = action_list[i]

            # A) Flat key/value style
            if isinstance(item, str) and item.lower() in {":precondition", ":effect"}:
                if i + 1 < len(action_list):
                    filtered = _filter_formula(action_list[i + 1], remove_lower)
                    action_list[i + 1] = filtered if filtered is not None else ["and"]
                i += 2
                continue

            # B) Nested (:effect <formula>) style
            if isinstance(item, list) and item and isinstance(item[0], str) and item[0].lower() in {":precondition", ":effect"}:
                if len(item) >= 2:
                    filtered = _filter_formula(item[1], remove_lower)
                    item[1] = filtered if filtered is not None else ["and"]
                i += 1
                continue

            i += 1

    def walk(node: SExp):
        if not isinstance(node, list):
            return
        if node and isinstance(node[0], str) and node[0].lower() == ":action":
            patch_action(node)
        for c in node:
            walk(c)

    walk(domain_sexp)


# ----------------------------
# 5) PDDL pretty-printer
# ----------------------------
def _dump(exp: SExp, indent: int = 0) -> str:
    """
    PDDL-friendly formatting with 2-space indentation.
    Keeps :types and :requirements inline.
    Prints :predicates and (and ...) in multi-line style.
    Prints :action with flat fields.
    """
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

    if head_lower == ":predicates":
        lines = [f"({head}"]
        for decl in exp[1:]:
            lines.append(f"{IND * (indent + 1)}{_dump(decl, indent + 1)}")
        lines.append(f"{IND * indent})")
        return "\n".join(lines)

    if head_lower in {":types", ":requirements"}:
        return "(" + " ".join(_dump(x, indent) for x in exp) + ")"

    if head_lower == ":action":
        name = exp[1] if len(exp) > 1 else "UNKNOWN"
        lines = [f"(:action {name}"]
        i = 2
        while i < len(exp):
            key = exp[i]
            if isinstance(key, str) and key.lower() in {":parameters", ":precondition", ":effect"} and i + 1 < len(exp):
                val = exp[i + 1]
                if key.lower() == ":parameters":
                    lines.append(f"{IND * (indent + 1)}:parameters {_dump(val, indent + 1)}")
                else:
                    rendered = _dump(val, indent + 1)
                    if "\n" in rendered:
                        lines.append(f"{IND * (indent + 1)}{key}")
                        for ln in rendered.splitlines():
                            lines.append(f"{IND * (indent + 2)}{ln}")
                    else:
                        lines.append(f"{IND * (indent + 1)}{key} {rendered}")
                i += 2
            else:
                lines.append(f"{IND * (indent + 1)}{_dump(exp[i], indent + 1)}")
                i += 1
        lines.append(f"{IND * indent})")
        return "\n".join(lines)

    if isinstance(head, str) and head_lower in {"and", "or"}:
        if len(exp) <= 2:
            return f"({head}" + (f" {_dump(exp[1], indent)}" if len(exp) == 2 else "") + ")"
        lines = [f"({head}"]
        for c in exp[1:]:
            lines.append(f"{IND * (indent + 1)}{_dump(c, indent + 1)}")
        lines.append(f"{IND * indent})")
        return "\n".join(lines)

    # default: inline if short and single-line
    parts = [_dump(x, indent + 1) for x in exp]
    inline = "(" + " ".join(parts) + ")"
    if len(inline) <= 100 and all("\n" not in p for p in parts):
        return inline

    # multiline fallback
    lines = ["(" + parts[0]]
    for p in parts[1:]:
        lines.append(f"{IND * (indent + 1)}{p}")
    lines.append(f"{IND * indent})")
    return "\n".join(lines)


# ----------------------------
# 6) Public API
# ----------------------------
def project_out_predicates_from_domain(domain_text: str, predicates_to_project_out: List[str]) -> str:
    remove_lower = {p.strip().lower() for p in predicates_to_project_out if p.strip()}

    sexp = _loads_sexp(domain_text)

    preds_form = _find_first_form(sexp, ":predicates")
    if preds_form is None:
        raise ValueError("No (:predicates ...) block found in domain.")

    _remove_predicate_decls(preds_form, remove_lower)
    _project_actions(sexp, remove_lower)

    return _dump(sexp).rstrip() + "\n"


def project_out_predicates_domain_file_with_txt(
    input_domain_path: str,
    output_domain_path: str,
    predicates_txt_path: str,
) -> None:
    """
    Read predicates-to-remove from predicates_txt_path (one per line),
    project them out of input_domain_path, and write output_domain_path.
    """
    predicates_to_project_out = load_predicates_from_txt(predicates_txt_path)

    with open(input_domain_path, "r", encoding="utf-8") as f:
        domain_text = f.read()

    new_domain = project_out_predicates_from_domain(domain_text, predicates_to_project_out)

    with open(output_domain_path, "w", encoding="utf-8") as f:
        f.write(new_domain)

# ----------------------------
# Example
# ----------------------------
# if __name__ == "__main__":
#     project_out_predicates_domain_file_with_txt(
#         "flare-smallDomain.pddl",
#         "flare-smallDomain-IT.pddl",
#         predicates_txt_path="pred_IT.txt",
#     )

def main():
    parser = argparse.ArgumentParser(description="Project predicates out of domain file.")
    parser.add_argument("--input_domain_path", required=True, help="Input domain PDDL file")
    parser.add_argument("--output_domain_path", required=True, help="Output domain PDDL file")
    parser.add_argument("--predicates_txt_path", required=True, help="Path to predicates txt file")

    args = parser.parse_args()

    project_out_predicates_domain_file_with_txt(
        input_domain_path=args.input_domain_path,
        output_domain_path=args.output_domain_path,
        predicates_txt_path=args.predicates_txt_path,
    )

if __name__ == "__main__":
    main()