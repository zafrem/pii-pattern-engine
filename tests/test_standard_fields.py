"""Tests for reference/standard_fields.yml and the .agents/skills/standard-field skill."""

import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / ".agents" / "skills" / "standard-field"
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from check_fields import StandardFieldRegistry, validate_text  # noqa: E402

TAXONOMY = yaml.safe_load((ROOT / "reference" / "taxonomy.yml").read_text(encoding="utf-8"))["categories"]
STD_DATA = yaml.safe_load((ROOT / "reference" / "standard_fields.yml").read_text(encoding="utf-8"))
FIELDS = STD_DATA["fields"]
GROUPS = STD_DATA["disambiguation_groups"]


@pytest.fixture(scope="module")
def registry():
    return StandardFieldRegistry()


class TestStandardFieldsSchema:
    def test_has_required_top_level_sections(self):
        assert STD_DATA.get("casing_rules")
        assert STD_DATA.get("disambiguation_groups")
        assert len(FIELDS) >= 40

    @pytest.mark.parametrize("name,spec", sorted(FIELDS.items()))
    def test_field_schema_and_taxonomy_alignment(self, name, spec):
        assert re.match(r"^[a-z][a-z0-9_]*$", name), f"Canonical field '{name}' must be snake_case"
        cat = spec.get("data_category", "")
        assert cat in TAXONOMY, f"{name}: data_category '{cat}' not in reference/taxonomy.yml"
        assert 1 <= len(cat.split(".")) <= 3, f"{name}: data_category '{cat}' exceeds 3 depths"
        assert spec.get("description"), f"{name}: missing description"
        assert spec.get("type"), f"{name}: missing type"
        assert "fideslang" not in spec, f"{name}: must not contain 'fideslang' field"

        projs = spec.get("projections") or {}
        assert projs.get("snake_case") == name, f"{name}: snake_case projection must equal canonical name"
        assert projs.get("camelCase"), f"{name}: missing camelCase projection"
        assert projs.get("PascalCase"), f"{name}: missing PascalCase projection"

        for other in spec.get("distinct_from") or []:
            assert other in FIELDS, f"{name}: distinct_from '{other}' is not a canonical field"

    def test_no_alias_collisions_across_canonical_fields(self):
        seen_lower = {}
        for name, spec in FIELDS.items():
            for alias in spec.get("aliases") or []:
                low = alias.lower()
                assert alias not in FIELDS, f"Alias '{alias}' in '{name}' collides with canonical field"
                if low in seen_lower and seen_lower[low] != name:
                    pytest.fail(
                        f"Alias collision on '{alias}' (case-insensitive '{low}'): "
                        f"'{seen_lower[low]}' vs '{name}'"
                    )
                seen_lower[low] = name

    @pytest.mark.parametrize("group_name,group", sorted(GROUPS.items()))
    def test_disambiguation_groups_valid(self, group_name, group):
        assert group.get("prompt_triggers"), f"{group_name}: missing prompt_triggers"
        assert group.get("rule"), f"{group_name}: missing rule"
        choices = group.get("choices") or []
        assert len(choices) >= 2, f"{group_name}: needs at least 2 distinct choices"
        for ch in choices:
            assert ch["field"] in FIELDS, f"{group_name}: unknown field '{ch['field']}'"
            assert ch.get("meaning"), f"{group_name}: choice '{ch['field']}' missing meaning"


class TestStandardFieldSkillFile:
    def test_skill_frontmatter_valid(self):
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", skill_md, re.DOTALL)
        assert m, "SKILL.md missing YAML frontmatter"
        fm = yaml.safe_load(m.group(1))
        assert fm.get("name") == "standard-field"
        assert fm.get("description")


class TestStandardFieldValidator:
    @pytest.mark.parametrize(
        "alias,expected_canonical",
        [
            ("userid", "user_id"),
            ("userID", "user_id"),
            ("user_ID", "user_id"),
            ("ident", "user_id"),
            ("uid", "user_id"),
            ("user_name", "username"),
            ("userName", "username"),
            ("login_id", "username"),
            ("uname", "username"),
            ("e_mail", "email"),
            ("emailAddress", "email"),
            ("tel_no", "phone_number"),
            ("zipcode", "postal_code"),
            ("dob", "date_of_birth"),
            ("apikey", "api_key"),
        ],
    )
    def test_lookup_distinguishes_aliases(self, registry, alias, expected_canonical):
        assert registry.lookup(alias) == expected_canonical

    @pytest.mark.parametrize("prompt_word", ["User", "user", "사용자", "회원", "ユーザー", "用户"])
    def test_disambiguate_user_prompt(self, registry, prompt_word):
        groups = registry.disambiguate(prompt_word)
        assert groups
        choice_fields = {c["field"] for _, g in groups for c in g["choices"]}
        assert {"user_id", "username", "full_name"}.issubset(choice_fields)

    def test_validate_sql_catches_misnamed_columns(self, registry):
        sql = """
        CREATE TABLE users (
            userID VARCHAR(64) PRIMARY KEY,
            user_name VARCHAR(64) NOT NULL,
            e_mail VARCHAR(255),
            tel_no VARCHAR(32),
            ident VARCHAR(64)
        );
        """
        violations = validate_text(registry, sql, "sql", "schema.sql")
        found_map = {v.found: v.expected for v in violations}
        assert found_map == {
            "userID": "user_id",
            "user_name": "username",
            "e_mail": "email",
            "tel_no": "phone_number",
            "ident": "user_id",
        }

    def test_validate_sql_passes_canonical_columns(self, registry):
        sql = """
        CREATE TABLE users (
            user_id VARCHAR(64) PRIMARY KEY,
            username VARCHAR(64) NOT NULL,
            full_name VARCHAR(128),
            email VARCHAR(255),
            phone_number VARCHAR(32),
            postal_code VARCHAR(16),
            password_hash VARCHAR(255)
        );
        """
        assert validate_text(registry, sql, "sql", "schema.sql") == []

    def test_validate_typescript_enforces_camel_case(self, registry):
        ts = """
        export interface UserDTO {
            user_id: string;
            userID: string;
            login_id: string;
            phoneNumber: string;
            email: string;
        }
        """
        violations = validate_text(registry, ts, "typescript", "user.ts")
        found_map = {v.found: v.expected for v in violations}
        assert found_map == {
            "user_id": "userId",
            "userID": "userId",
            "login_id": "username",
        }

    def test_validate_go_enforces_pascal_and_snake_tags(self, registry):
        go_src = """
        type User struct {
            UserId   string `json:"userID"`
            Username string `json:"username"`
            Email    string `json:"email"`
        }
        """
        violations = validate_text(registry, go_src, "go", "user.go")
        found_map = {v.found: v.expected for v in violations}
        assert found_map == {
            "UserId": "UserID",
            "userID": "user_id",
        }

    def test_validate_python_passes_canonical_and_catches_aliases(self, registry):
        bad_py = """
        class User:
            user_ID: str
            user_name: str
            dob: str
        """
        violations = validate_text(registry, bad_py, "python", "user.py")
        assert {v.found: v.expected for v in violations} == {
            "user_ID": "user_id",
            "user_name": "username",
            "dob": "date_of_birth",
        }

        good_py = """
        class User:
            user_id: str
            username: str
            date_of_birth: str
        """
        assert validate_text(registry, good_py, "python", "user.py") == []
