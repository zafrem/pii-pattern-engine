#!/usr/bin/env python3
"""Standard Field lookup, disambiguation, and schema/code validator.

Reads ``reference/standard_fields.yml`` to:
1. Resolve aliases (``userID``, ``user_ID``, ``ident``, ``e_mail``, ...) to their
   canonical field, ``data_category``, and per-language casing projections.
2. Disambiguate vague prompt nouns (``User``, ``사용자``, ``ID``, ``Address``, ...).
3. Scan SQL, Python, YAML, JSON, JavaScript, TypeScript, Java, and Go files for
   forbidden aliases or wrong-casing variants of canonical fields.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import yaml

DEFAULT_DICT = Path(__file__).resolve().parents[4] / "reference" / "standard_fields.yml"

EXT_TO_LANG = {
    ".sql": "sql",
    ".py": "python",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".json": "json",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
}


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    found: str
    canonical: str
    expected: str
    data_category: str
    reason: str


class StandardFieldRegistry:
    """Loaded canonical field catalog with fast alias and projection lookup."""

    def __init__(self, dict_path: Optional[Path] = None) -> None:
        self.dict_path = Path(dict_path) if dict_path else DEFAULT_DICT
        raw = yaml.safe_load(self.dict_path.read_text(encoding="utf-8")) or {}
        self.casing_rules: Dict[str, str] = raw.get("casing_rules") or {}
        self.disambiguation_groups: Dict[str, dict] = raw.get("disambiguation_groups") or {}
        self.fields: Dict[str, dict] = raw.get("fields") or {}

        # Exact alias -> canonical
        self.alias_to_canonical: Dict[str, str] = {}
        # Lowercase alias -> canonical (catches case variants like USER_ID / User_ID / UsrId)
        self.alias_lower_to_canonical: Dict[str, str] = {}
        # Exact projection -> (canonical, style)
        self.projection_to_canonical: Dict[str, Tuple[str, str]] = {}
        # Normalized (lowercase, no underscores) -> canonical (catches UserId vs UserID, userID vs userId)
        self.norm_to_canonical: Dict[str, str] = {}

        for canonical, spec in self.fields.items():
            norm = canonical.replace("_", "").lower()
            self.norm_to_canonical[norm] = canonical
            for style, proj in (spec.get("projections") or {}).items():
                self.projection_to_canonical[proj] = (canonical, style)
            for alias in spec.get("aliases") or []:
                self.alias_to_canonical[alias] = canonical
                self.alias_lower_to_canonical[alias.lower()] = canonical

    def expected_name(self, canonical: str, lang: str) -> str:
        style = self.casing_rules.get(lang, "snake_case")
        projections = self.fields[canonical].get("projections") or {}
        return projections.get(style, canonical)

    def disambiguate(self, term: str) -> List[Tuple[str, dict]]:
        low = term.strip().lower()
        matches = []
        for group_name, group in self.disambiguation_groups.items():
            triggers = [t.lower() for t in (group.get("prompt_triggers") or [])]
            if low == group_name.lower() or low in triggers:
                matches.append((group_name, group))
        return matches

    def lookup(self, term: str) -> Optional[str]:
        """Return canonical field name for an exact field, projection, or alias."""
        t = term.strip()
        if t in self.fields:
            return t
        if t in self.projection_to_canonical:
            return self.projection_to_canonical[t][0]
        if t in self.alias_to_canonical:
            return self.alias_to_canonical[t]
        if t.lower() in self.alias_lower_to_canonical:
            return self.alias_lower_to_canonical[t.lower()]
        norm = t.replace("_", "").replace("-", "").lower()
        if norm in self.norm_to_canonical:
            return self.norm_to_canonical[norm]
        return None

    def check_identifier(self, ident: str, lang: str) -> Optional[Tuple[str, str, str]]:
        """Check one identifier against target language conventions.

        Returns ``(canonical, expected, reason)`` on violation, or ``None`` if valid/unrelated.
        """
        if not ident or len(ident) < 2:
            return None

        # 1. Explicit forbidden alias (exact or case-insensitive)
        if ident in self.alias_to_canonical:
            canonical = self.alias_to_canonical[ident]
            expected = self.expected_name(canonical, lang)
            if ident != expected:
                return canonical, expected, "forbidden alias"
            return None

        if ident.lower() in self.alias_lower_to_canonical:
            canonical = self.alias_lower_to_canonical[ident.lower()]
            expected = self.expected_name(canonical, lang)
            if ident != expected:
                return canonical, expected, "forbidden alias"
            return None

        # 2. Canonical field or projection in wrong casing for target language
        if ident in self.fields:
            expected = self.expected_name(ident, lang)
            if ident != expected:
                return ident, expected, f"wrong casing for {lang} ({self.casing_rules.get(lang)})"
            return None

        if ident in self.projection_to_canonical:
            canonical, _ = self.projection_to_canonical[ident]
            expected = self.expected_name(canonical, lang)
            if ident != expected:
                return canonical, expected, f"wrong casing for {lang} ({self.casing_rules.get(lang)})"
            return None

        # 3. Non-canonical casing variant of a canonical field (e.g. userID, user_ID, UserId)
        norm = ident.replace("_", "").lower()
        if norm in self.norm_to_canonical:
            canonical = self.norm_to_canonical[norm]
            expected = self.expected_name(canonical, lang)
            if ident != expected:
                return canonical, expected, f"non-standard casing variant for {lang}"

        return None


# --------------------------------------------------------------------------- #
# Language-aware field name extractors: yield (line_number, identifier, lang_override)
# --------------------------------------------------------------------------- #

_SQL_COL_RE = re.compile(
    r"^\s*(?:ADD\s+COLUMN\s+)?[`\"\[]?([A-Za-z_][A-Za-z0-9_]*)[`\"\]]?\s+"
    r"(?:VARCHAR|CHAR|TEXT|INT|INTEGER|BIGINT|SMALLINT|SERIAL|BIGSERIAL|UUID|DATE|TIMESTAMP|DECIMAL|NUMERIC|FLOAT|DOUBLE|BOOLEAN|BOOL|JSON|JSONB|BYTEA|BLOB|NVARCHAR)\b",
    re.IGNORECASE,
)
_PY_FIELD_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*[^=]")
_PY_DICT_KEY_RE = re.compile(r'["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*:')
_JS_TS_PROP_RE = re.compile(
    r"^\s*(?:readonly\s+|public\s+|private\s+|protected\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\??\s*:"
)
_JAVA_FIELD_RE = re.compile(
    r"^\s*(?:private|protected|public)\s+(?:static\s+)?(?:final\s+)?[A-Za-z0-9_<>, ?\[\]]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*[;=]"
)
_GO_STRUCT_FIELD_RE = re.compile(
    r"^\s*([A-Z][A-Za-z0-9_]*)\s+[*\[\]A-Za-z0-9_.]+\s*(?:`([^`]+)`)?"
)
_GO_TAG_RE = re.compile(r'(?:json|yaml|db):"([A-Za-z_][A-Za-z0-9_]*)(?:,[^"]*)?"')
_YAML_KEY_RE = re.compile(r"^\s*(?:-\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*:")
_JSON_KEY_RE = re.compile(r'"([A-Za-z_][A-Za-z0-9_]*)"\s*:')


def extract_fields(text: str, lang: str) -> Iterable[Tuple[int, str, str]]:
    """Yield ``(line_no, identifier, effective_lang)`` candidates from source text."""
    lines = text.splitlines()

    if lang == "json":
        for idx, line in enumerate(lines, 1):
            for m in _JSON_KEY_RE.finditer(line):
                yield idx, m.group(1), "json"
        return

    if lang == "yaml":
        for idx, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            m = _YAML_KEY_RE.match(line)
            if m:
                yield idx, m.group(1), "yaml"
        return

    if lang == "sql":
        for idx, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("--"):
                continue
            m = _SQL_COL_RE.match(line)
            if m:
                yield idx, m.group(1), "sql"
        return

    if lang == "python":
        for idx, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("#") or stripped.startswith(("def ", "class ", "if ", "elif ", "else:", "for ", "while ", "try:", "except", "finally:", "return ")):
                continue
            m = _PY_FIELD_RE.match(line)
            if m:
                yield idx, m.group(1), "python"
            for km in _PY_DICT_KEY_RE.finditer(line):
                yield idx, km.group(1), "python"
        return

    if lang in ("javascript", "typescript"):
        for idx, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("//") or stripped.startswith(("case ", "default:")):
                continue
            m = _JS_TS_PROP_RE.match(line)
            if m:
                yield idx, m.group(1), lang
        return

    if lang == "java":
        for idx, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("//"):
                continue
            m = _JAVA_FIELD_RE.match(line)
            if m:
                yield idx, m.group(1), "java"
        return

    if lang == "go":
        in_struct = False
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            if re.search(r"\bstruct\s*\{", stripped):
                in_struct = True
                continue
            if in_struct and stripped.startswith("}"):
                in_struct = False
                continue
            if in_struct:
                m = _GO_STRUCT_FIELD_RE.match(line)
                if m:
                    yield idx, m.group(1), "go"
                    tag_blob = m.group(2) or ""
                    for tm in _GO_TAG_RE.finditer(tag_blob):
                        yield idx, tm.group(1), "json"
        return


def validate_text(
    registry: StandardFieldRegistry,
    text: str,
    lang: str,
    path_label: str = "<stdin>",
) -> List[Violation]:
    violations: List[Violation] = []
    seen = set()
    for line_no, ident, eff_lang in extract_fields(text, lang):
        res = registry.check_identifier(ident, eff_lang)
        if res is None:
            continue
        canonical, expected, reason = res
        key = (line_no, ident, expected)
        if key in seen:
            continue
        seen.add(key)
        violations.append(
            Violation(
                path=path_label,
                line=line_no,
                found=ident,
                canonical=canonical,
                expected=expected,
                data_category=registry.fields[canonical]["data_category"],
                reason=reason,
            )
        )
    return violations


def validate_paths(
    registry: StandardFieldRegistry,
    paths: List[Path],
    lang_override: Optional[str] = None,
) -> List[Violation]:
    violations: List[Violation] = []
    files: List[Path] = []
    for p in paths:
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in EXT_TO_LANG:
                    files.append(child)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"Path not found: {p}")

    for f in files:
        lang = lang_override or EXT_TO_LANG.get(f.suffix.lower())
        if not lang:
            continue
        text = f.read_text(encoding="utf-8")
        violations.extend(validate_text(registry, text, lang, str(f)))
    return violations


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Look up, disambiguate, or validate Standard Field names."
    )
    parser.add_argument("paths", nargs="*", help="Files or directories to validate")
    parser.add_argument("--dict", dest="dict_path", help="Path to standard_fields.yml")
    parser.add_argument("--lookup", help="Resolve a term or alias to its canonical field")
    parser.add_argument("--disambiguate", help="Show disambiguation choices for an ambiguous prompt noun")
    parser.add_argument("--list", action="store_true", help="List all canonical fields")
    parser.add_argument(
        "--lang",
        choices=sorted(set(EXT_TO_LANG.values())),
        help="Override target language/schema casing rule",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    registry = StandardFieldRegistry(Path(args.dict_path) if args.dict_path else None)

    if args.list:
        if args.json:
            print(json.dumps(registry.fields, indent=2, ensure_ascii=False))
        else:
            for name, spec in registry.fields.items():
                projs = spec.get("projections") or {}
                print(
                    f"{name:32} | {spec['data_category']:48} | "
                    f"camel={projs.get('camelCase')}  go={projs.get('PascalCase')}"
                )
        return 0

    if args.disambiguate:
        groups = registry.disambiguate(args.disambiguate)
        if not groups:
            print(f"No disambiguation group found for {args.disambiguate!r}.")
            return 1
        if args.json:
            print(json.dumps({g: d for g, d in groups}, indent=2, ensure_ascii=False))
        else:
            for group_name, group in groups:
                print(f"[{group_name}] {group['rule'].strip()}")
                for choice in group.get("choices") or []:
                    fname = choice["field"]
                    cat = registry.fields[fname]["data_category"]
                    print(f"  - {fname:20} ({cat}): {choice['meaning']}")
        return 0

    if args.lookup:
        groups = registry.disambiguate(args.lookup)
        canonical = registry.lookup(args.lookup)
        if groups and not canonical:
            if args.json:
                print(json.dumps({"ambiguous": True, "groups": {g: d for g, d in groups}}, indent=2, ensure_ascii=False))
            else:
                print(f"{args.lookup!r} is ambiguous — choose an explicit canonical field:")
                for group_name, group in groups:
                    for choice in group.get("choices") or []:
                        fname = choice["field"]
                        cat = registry.fields[fname]["data_category"]
                        print(f"  - {fname:20} ({cat}): {choice['meaning']}")
            return 0
        if canonical:
            spec = registry.fields[canonical]
            if args.json:
                print(json.dumps({"canonical": canonical, **spec}, indent=2, ensure_ascii=False))
            else:
                print(f"Canonical     : {canonical}")
                print(f"data_category : {spec['data_category']}")
                print(f"Projections   : {spec.get('projections')}")
                if spec.get("distinct_from"):
                    print(f"Distinct from : {', '.join(spec['distinct_from'])}")
                print(f"Description   : {spec['description']}")
            return 0
        print(f"No standard field found for {args.lookup!r}.")
        return 1

    if not args.paths:
        parser.print_help()
        return 2

    violations = validate_paths(registry, [Path(p) for p in args.paths], lang_override=args.lang)
    if args.json:
        print(json.dumps([v.__dict__ for v in violations], indent=2, ensure_ascii=False))
    elif not violations:
        print("OK: all checked fields conform to reference/standard_fields.yml")
    else:
        for v in violations:
            print(
                f"{v.path}:{v.line}: '{v.found}' -> use '{v.expected}' "
                f"(canonical: {v.canonical}, category: {v.data_category}; {v.reason})"
            )
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
