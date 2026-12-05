---
name: standard-field
description: >-
  Enforces canonical Standard Field names across code generation, database schemas,
  API payloads, DTOs, and config files. Use whenever creating or modifying models,
  tables, structs, interfaces, JSON/YAML schemas, or any code containing user,
  organization, or system entity fields so one concept always uses one canonical term
  (e.g., distinguishing user_id vs username vs full_name, and preventing ad-hoc variants
  like userID, user_ID, userid, ident, e_mail, or tel_no).
---

# Standard Field Naming Skill

Use this skill whenever generating or refactoring code, SQL DDL, API contracts, or
data schemas that contain entity or PII fields.

The single source of truth is [reference/standard_fields.yml](../../../reference/standard_fields.yml),
where every canonical field maps to a 1–3 depth `data_category` in
[reference/taxonomy.yml](../../../reference/taxonomy.yml).

## Mandatory Workflow

### Step 1: Disambiguate Vague Prompt Terms First

When a prompt uses a broad noun (such as `"User"`, `"사용자"`, `"ID"`, `"Address"`,
`"Phone"`, or `"Secret"`), **never** collapse distinct concepts into one generic or
invented field name (`ident`, `user`, `userID`, `addr`).

| Ambiguous prompt term | Distinguish explicitly between |
|---|---|
| `"User"` / `"사용자"` / `"회원"` | `user_id` (immutable system key) · `username` (login handle) · `full_name` (person's name) |
| `"ID"` / `"아이디"` | `user_id` (account PK) · `username` (login handle) · `national_id` (SSN/RRN) · `device_id` · `advertising_id` |
| `"Address"` / `"주소"` | `street_address` (postal street) · `postal_code` · `email` · `ip_address` · `mac_address` |
| `"Phone"` / `"전화"` | `phone_number` (voice/mobile) · `fax_number` (facsimile) |
| `"Password"` / `"Secret"` / `"Key"` | `password_hash` (persisted digest) · `password` (transient input only) · `api_key` · `auth_token` · `access_key_id` · `secret_access_key` |
| `"Vehicle"` / `"차량"` | `vin` (17-char manufacturer VIN) · `license_plate` (registration plate) |

If the prompt's intent between two fields is genuinely unclear (e.g., `"store User"` could
mean `user_id`, `username`, or `full_name`), ask the user or explicitly state which
canonical fields are modeled.

### Step 2: Resolve the Canonical Term

Look up any candidate term before writing code:

```bash
python .agents/skills/standard-field/scripts/check_fields.py --lookup <term>
```

Examples:
- `userID`, `user_ID`, `userid`, `uid`, `ident` → **`user_id`** (`user.unique_id.pseudonymous`)
- `user_name`, `login_id`, `uname`, `account_name` → **`username`** (`user.account.username`)
- `e_mail`, `email_addr`, `emailAddress` → **`email`** (`user.contact.email`)
- `tel_no`, `phoneNo`, `mobile_no`, `hp_no` → **`phone_number`** (`user.contact.phone_number`)

Never invent a synonym when a canonical field already exists in
[reference/standard_fields.yml](../../../reference/standard_fields.yml).

### Step 3: Project Deterministically to Target Language Casing

Always derive the identifier from the canonical `snake_case` field name using the
target language's rule — never mix casing variants (`userID`, `user_ID`, `UserId`):

| Target | Convention | `user_id` | `username` | `phone_number` | `ip_address` | `api_key` |
|---|---|---|---|---|---|---|
| SQL / Python / YAML / JSON | `snake_case` | `user_id` | `username` | `phone_number` | `ip_address` | `api_key` |
| JavaScript / TypeScript / Java | `camelCase` | `userId` | `username` | `phoneNumber` | `ipAddress` | `apiKey` |
| Go (exported struct field) | `PascalCase` | `UserID` | `Username` | `PhoneNumber` | `IPAddress` | `APIKey` |

For Go structs with serialization tags, use `PascalCase` for the struct field and
`snake_case` for `json:` / `yaml:` / `db:` tags (e.g., ``UserID string `json:"user_id"` ``).

### Step 4: Validate Generated Files

Run the validator script on every newly generated or edited schema/code file:

```bash
python .agents/skills/standard-field/scripts/check_fields.py <file_or_dir>
```

Optionally override language detection with `--lang <sql|python|yaml|json|javascript|typescript|java|go>`.
The command exits with `0` when all fields conform and `1` if any forbidden alias or
wrong-casing variant is found.

## Quick Reference (Most Frequently Misused Fields)

| Concept | Canonical (`snake_case`) | Forbidden aliases (never emit) | `data_category` |
|---|---|---|---|
| System user key | `user_id` | `userid`, `userID`, `user_ID`, `uid`, `ident`, `usr_id` | `user.unique_id.pseudonymous` |
| Login handle | `username` | `user_name`, `userName`, `uname`, `login_id`, `loginName` | `user.account.username` |
| Person's name | `full_name` | `fullname`, `person_name`, `real_name`, `display_name` | `user.name` |
| Email | `email` | `e_mail`, `email_addr`, `emailAddress`, `mail_addr` | `user.contact.email` |
| Telephone | `phone_number` | `phone_no`, `phoneNo`, `tel_no`, `mobile_no`, `hp_no` | `user.contact.phone_number` |
| Postal code | `postal_code` | `zipcode`, `zip_code`, `postcode`, `pin_code` | `user.contact.postal_code` |
| Birth date | `date_of_birth` | `dob`, `birth_date`, `birthday`, `bday` | `user.demographic.date_of_birth` |
| Stored password | `password_hash` | `passwd_hash`, `pwd_hash`, `hashed_password`, `pw_hash` | `user.authorization.password` |
| National ID | `national_id` | `national_id_no`, `citizen_id`, `ssn_no`, `rrn_no` | `user.government_id.national_identification_number` |
| Device ID | `device_id` | `deviceID`, `device_ID`, `dev_id`, `android_id`, `ssaid` | `user.device.device_id` |
| API key | `api_key` | `apikey`, `api_Key`, `x_api_key`, `app_key` | `system.authentication.api_key` |

For the complete catalog (50+ fields), consult
[reference/standard_fields.yml](../../../reference/standard_fields.yml) or run:

```bash
python .agents/skills/standard-field/scripts/check_fields.py --list
```
