"""Tests for the hierarchical data-category taxonomy (reference/taxonomy.yml).

Every entity in reference/*.yml carries a ``data_category`` — a dotted, Fideslang-style key
(e.g. ``user.contact.email``) that must exist in the taxonomy, and whose parents must too.
"""

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "re-rank"))

from rerank import ReRankScorer, _load_reference_entities  # noqa: E402

TAXONOMY = yaml.safe_load((ROOT / "reference" / "taxonomy.yml").read_text(encoding="utf-8"))["categories"]
ENTITIES = _load_reference_entities()


def _parent(key: str):
    return key.rsplit(".", 1)[0] if "." in key else None


class TestTaxonomyStructure:
    def test_top_level_domains(self):
        roots = {k for k in TAXONOMY if "." not in k}
        assert roots == {"user", "organization", "system"}

    @pytest.mark.parametrize("key", sorted(TAXONOMY))
    def test_parent_exists(self, key):
        parent = _parent(key)
        assert parent is None or parent in TAXONOMY, f"{key}: parent '{parent}' missing"

    @pytest.mark.parametrize("key", sorted(TAXONOMY))
    def test_node_has_description_and_crosswalk_field(self, key):
        node = TAXONOMY[key]
        assert node.get("description"), f"{key}: missing description"
        assert "fideslang" in node, f"{key}: missing 'fideslang' crosswalk (use null if none)"

    @pytest.mark.parametrize("key", sorted(TAXONOMY))
    def test_fideslang_crosswalk_shares_domain(self, key):
        fides = TAXONOMY[key]["fideslang"]
        if fides is not None:
            assert fides == key, f"{key}: crosswalk '{fides}' should be identical (same fides_key)"

    def test_organization_nodes_have_no_fideslang_equivalent(self):
        for key, node in TAXONOMY.items():
            if key.startswith("organization"):
                assert node["fideslang"] is None, key

    def test_every_node_is_used(self):
        used = {e["data_category"] for e in ENTITIES.values()}
        unused = [
            k for k in TAXONOMY
            if k not in used and not any(u.startswith(k + ".") for u in used)
        ]
        assert not unused, f"taxonomy nodes with no entity: {unused}"


class TestEntityCategories:
    @pytest.mark.parametrize("code,entity", sorted(ENTITIES.items()))
    def test_entity_has_valid_data_category(self, code, entity):
        key = entity.get("data_category")
        assert key, f"{code} ({entity['entity']}): missing data_category"
        assert key in TAXONOMY, f"{code} ({entity['entity']}): '{key}' not in taxonomy"

    def test_all_entities_covered(self):
        assert len(ENTITIES) == 205

    def test_fideslang_metadata_matches_taxonomy(self):
        """A pattern's metadata.fideslang must agree with its entity's data_category."""
        pattern_meta = {}
        for f in (ROOT / "regex").rglob("*.yml"):
            data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            for p in data.get("patterns") or []:
                fides = (p.get("metadata") or {}).get("fideslang")
                if fides:
                    pattern_meta[(f.relative_to(ROOT).as_posix(), p["id"])] = fides
        assert pattern_meta, "expected patterns carrying metadata.fideslang"
        checked = 0
        for entity in ENTITIES.values():
            for rx in entity.get("regex") or []:
                fides = pattern_meta.get((rx.get("source"), rx.get("pattern_id")))
                if fides:
                    checked += 1
                    assert entity["data_category"] == fides, (
                        f"{entity['entity']}: data_category {entity['data_category']} "
                        f"!= pattern metadata.fideslang {fides}"
                    )
        assert checked == len(pattern_meta)


class TestScorerExposesCategory:
    @pytest.fixture(scope="class")
    def scorer(self):
        return ReRankScorer()

    def test_score_returns_data_category(self, scorer):
        result = scorer.score("Email: john@example.com", 9001)
        assert result["data_category"] == "user.contact.email"

    def test_findings_carry_data_category(self, scorer):
        text = "Password: hunter2secret"
        findings = scorer.score_finding(text, "regex/pii/common/fideslang.yml::password_assignment_01",
                                        text, 0, len(text))
        assert findings and findings[0].data_category == "user.authorization.password"
