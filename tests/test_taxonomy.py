"""Tests for the hierarchical data-category taxonomy (reference/taxonomy.yml).

Every entity in reference/*.yml carries a ``data_category`` — a dotted hierarchical key
with at most 3 depths (e.g. ``user.contact.email``) that must exist in the taxonomy,
and whose parent must too. Every regex pattern ``id`` uses the 3-depth form
``<domain>.<category>.<pattern_name>`` whose 2-depth prefix matches its entity's
``data_category``.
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
    def test_depth_at_most_three(self, key):
        depth = len(key.split("."))
        assert 1 <= depth <= 3, f"{key}: depth {depth} exceeds max depth 3"

    @pytest.mark.parametrize("key", sorted(TAXONOMY))
    def test_parent_exists(self, key):
        parent = _parent(key)
        assert parent is None or parent in TAXONOMY, f"{key}: parent '{parent}' missing"

    @pytest.mark.parametrize("key", sorted(TAXONOMY))
    def test_node_has_description_and_no_fideslang_field(self, key):
        node = TAXONOMY[key]
        assert node.get("description"), f"{key}: missing description"
        assert "fideslang" not in node, f"{key}: unexpected 'fideslang' field"

    def test_every_node_is_used(self):
        used = {e["data_category"] for e in ENTITIES.values()}
        for kf in (ROOT / "keyword").glob("*.yml"):
            kw_data = yaml.safe_load(kf.read_text(encoding="utf-8")) or {}
            cats = kw_data.get("categories")
            if isinstance(cats, dict):
                for cfg in cats.values():
                    if cfg.get("data_category"):
                        used.add(cfg["data_category"])
        unused = [
            k for k in TAXONOMY
            if k not in used and not any(u.startswith(k + ".") for u in used)
        ]
        assert not unused, f"taxonomy nodes with no entity or keyword category: {unused}"


class TestEntityCategories:
    @pytest.mark.parametrize("code,entity", sorted(ENTITIES.items()))
    def test_entity_has_valid_data_category(self, code, entity):
        key = entity.get("data_category")
        assert key, f"{code} ({entity['entity']}): missing data_category"
        assert key in TAXONOMY, f"{code} ({entity['entity']}): '{key}' not in taxonomy"

    def test_all_entities_covered(self):
        assert len(ENTITIES) == 191

    def test_no_fideslang_fields_in_regex_or_keywords(self):
        for f in (ROOT / "regex").rglob("*.yml"):
            data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            for p in data.get("patterns") or []:
                meta = p.get("metadata") or {}
                assert "fideslang" not in p, f"{f}::{p.get('id')} has 'fideslang' field"
                assert "fideslang" not in meta, f"{f}::{p.get('id')} has 'metadata.fideslang' field"

        keyword_files_checked = 0
        for kf in sorted((ROOT / "keyword").glob("*.yml")):
            kw_data = yaml.safe_load(kf.read_text(encoding="utf-8")) or {}
            cats = kw_data.get("categories")
            if not isinstance(cats, dict):
                continue
            keyword_files_checked += 1
            for name, cfg in cats.items():
                assert "fideslang" not in cfg, f"{kf.name}::{name} has 'fideslang' field"
                cat = cfg.get("data_category", "")
                parts = cat.split(".") if cat else []
                assert cat and 1 <= len(parts) <= 3, (
                    f"{kf.name}::{name} has missing or invalid data_category '{cat}'"
                )
                assert cat in TAXONOMY, (
                    f"{kf.name}::{name} data_category '{cat}' not defined in reference/taxonomy.yml"
                )
                assert cfg.get("description"), f"{kf.name}::{name} missing description"
                assert cfg.get("patterns"), f"{kf.name}::{name} missing patterns"
                assert cfg.get("contexts"), f"{kf.name}::{name} missing contexts"
        assert keyword_files_checked == 7

    def test_regex_pattern_ids_align_with_taxonomy(self):
        """Every regex pattern ID has 3 depths (<domain>.<category>.<name>) matching its entity."""
        checked = 0
        for entity in ENTITIES.values():
            cat_prefix = ".".join(entity["data_category"].split(".")[:2])
            for rx in entity.get("regex") or []:
                pid = rx.get("pattern_id")
                if not pid:
                    continue
                parts = pid.split(".")
                assert len(parts) == 3, f"{entity['entity']}: pattern_id '{pid}' is not 3 depths"
                prefix = f"{parts[0]}.{parts[1]}"
                assert prefix in TAXONOMY, f"{entity['entity']}: prefix '{prefix}' not in taxonomy"
                assert prefix == cat_prefix, (
                    f"{entity['entity']}: pattern_id prefix '{prefix}' != entity prefix '{cat_prefix}'"
                )
                checked += 1
        assert checked >= 213


class TestScorerExposesCategory:
    @pytest.fixture(scope="class")
    def scorer(self):
        return ReRankScorer()

    def test_score_returns_data_category(self, scorer):
        result = scorer.score("Email: john@example.com", 9001)
        assert result["data_category"] == "user.contact.email"

    def test_findings_carry_data_category(self, scorer):
        text = "Password: hunter2secret"
        findings = scorer.score_finding(
            text,
            "regex/pii/common/categories.yml::user.authorization.password_assignment_01",
            text,
            0,
            len(text),
        )
        assert findings and findings[0].data_category == "user.authorization.password"
