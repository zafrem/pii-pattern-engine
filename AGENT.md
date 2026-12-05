# AGENT.md

Guidelines for contributors and coding agents working in `pii-pattern-engine`.

## 1. Data Categorization Standard (Required)

All data in this repository is categorized using a **hierarchical dotted path syntax with at most 3 depths**:

```text
<domain>
<domain>.<category>
<domain>.<category>.<subcategory>
```

- **Allowed root domains**: `user`, `organization`, `system`.
- **Maximum depth**: **3 segments** (`1 <= len(key.split(".")) <= 3`). Never introduce 4-depth categories (for example, use `user.contact.postal_code`, not `user.contact.address.postal_code`).
- **Source of truth**: [`reference/taxonomy.yml`](reference/taxonomy.yml). Every parent of a key must also exist in `reference/taxonomy.yml`, and every leaf must be referenced by at least one entity.
- **No external taxonomy fields**: Follow the dotted syntax directly. Do **not** add external crosswalk fields such as `fideslang` or `metadata.fideslang`, and use neutral filenames (e.g., `categories.yml`, `CATEGORIES.md`).

### Where Categories Appear

| Layer | Field | Format | Example |
|---|---|---|---|
| Taxonomy (`reference/taxonomy.yml`) | top-level key under `categories:` | 1–3 depths | `user.contact.email` |
| Entity reference (`reference/*.yml`) | `data_category` | 1–3 depths (must exist in `taxonomy.yml`) | `user.government_id.national_identification_number` |
| Regex patterns (`regex/**/*.yml`) | `id` | **exact 3 depths**: `<domain>.<category>.<pattern_name>` | `user.government_id.ssn_01` |
| Keyword categories (`keyword/*.yml`) | `categories.<subcat>.data_category` | 1–3 depths | `user.contact.phone_number` |
| Standard fields (`reference/standard_fields.yml`) | `fields.<name>.data_category` | 1–3 depths + canonical `snake_case` field name | `user_id`, `username`, `phone_number` |
| Re-Rank (`re-rank/*.yml`) | `regex_scores` keys | exact 3-depth pattern `id` (or `default`) | `user.government_id.ssn_01: 50` |

## 2. Regex Pattern Rules (`regex/**/*.yml`)

1. **3-depth `id` format**:
   - Every pattern `id` must match `^[a-z0-9_]+\.[a-z0-9_]+\.[a-z0-9_\-]+$`.
   - Its 2-depth prefix (`<domain>.<category>`) must exist in `reference/taxonomy.yml` and match the first 2 segments of its linked entity's `data_category`.
2. **RE2 / ReDoS safety**:
   - The default `pattern` (and `langs.go` if language overrides are used) **must compile under `google-re2`** — no lookaround (`(?=`, `(?!`, `(?<=`, `(?<!`) or backreferences.
   - If Python/Java/JS need lookaround guards, place them in `langs.{python,java,javascript}` and keep `pattern` and `langs.go` RE2-safe.
3. **Pre-filter soundness**:
   - `hit_keywords` must cover **every** alternation branch of the regex (case-insensitively). Never omit an alternative (e.g., `(?:fax|facsimile)` requires `['fax', 'facsimile']`).
   - `min_digit_run` must never exceed `prefilter.min_digit_run(pattern)`.
   - Pre-filtered detection (`use_prefilter=True`) must always produce the exact same findings as brute-force detection (`use_prefilter=False`).
4. **Precision & examples**:
   - Use `\b` word boundaries where appropriate to avoid matching substrings inside longer identifiers, hashes, or prose.
   - Avoid `IGNORECASE` on patterns that can match ordinary words unless constrained by structure or verification.
   - Every pattern must provide both `examples.match` and `examples.nomatch`.

## 3. Keyword File Rules (`keyword/*.yml`)

All keyword category files (`address.yml`, `categories.yml`, `contact.yml`, `financial.yml`, `identification.yml`, `network.yml`, `personal.yml`) must follow the same structure:

```yaml
category: <file_category>
description: <summary>

categories:
  <subcategory>:
    data_category: <domain>.<category>[.<subcategory>]
    description: <subcategory description>
    patterns:
      - ...
    contexts:
      - ...

metadata:
  related_categories:
    - ...
  severity: <low|medium|high|critical>
  common_contexts:
    - ...
```

- Every entry under `categories:` must include a valid ≤ 3-depth `data_category` (under `user`, `organization`, or `system`), `description`, `patterns`, and `contexts`.
- `keyword/no_words.yml` and `keyword/stopwords.yml` are negative/stopword lists and keep their own top-level structure (`no_words:` / `stopwords:`).

## 4. Standard Field Naming (AI Skill)

When generating code, SQL schemas, API payloads, DTOs, or data models, activate the
[`.agents/skills/standard-field/SKILL.md`](.agents/skills/standard-field/SKILL.md) skill and
use canonical names from [`reference/standard_fields.yml`](reference/standard_fields.yml):

- Always disambiguate broad nouns (`"User"` → `user_id` vs `username` vs `full_name`; never emit `userID`, `user_ID`, `userid`, or `ident`).
- Project canonical `snake_case` deterministically to target language casing (`snake_case` for SQL/Python/YAML/JSON, `camelCase` for JS/TS/Java, `PascalCase` for Go).
- Validate generated files with:
  ```bash
  python .agents/skills/standard-field/scripts/check_fields.py <file_or_dir>
  ```

## 5. Reference, Re-Rank, and Verification Parity

- **Full mapping**: Every new pattern in `regex/**/*.yml` must be wired into:
  1. `reference/registry.yml` (stable numeric code, if adding a new entity)
  2. `reference/<region>.yml` (`data_category`, `regex[].source`, `regex[].pattern_id`)
  3. `re-rank/<region>.yml` (`regex_scores` using the exact 3-depth pattern `id`)
- **4-language verification parity**: Any addition or change to a verification function must be kept behaviorally identical across all 4 implementations:
  - `verification/python/verification.py`
  - `verification/golang/verification.go`
  - `verification/java/src/main/java/com/piipatternengine/verification/Verification.java`
  - `verification/javascript/verification.js`

## 6. Verification Checklist Before Committing

Run all checks and confirm zero failures:

```bash
pytest -q
python tests/redos_checker.py
python examples/detect.py
```

When touching `verification/`:

```bash
(cd verification/golang && go vet ./... && go build ./...)
node --check verification/javascript/verification.js
```
