# Fideslang Data Category Coverage

Source: <https://ethyca.github.io/fideslang/taxonomy/data_categories/> (roughly 100 keys across the
`system` and `user` trees: 2 `system.*` children, 24 `user.*` children and about 70 leaf/sub-level keys).

**Detection layers**

- **Regex** — the value has a recognisable format (or a label that makes it recognisable).
- **Keyword** — context terms in `keyword/*.yml`. These feed the re-rank score and are the *only*
  signal for categories that have no fixed text format.
- **Scope note** — a regex cannot detect the *meaning* of free text (a religion, a browsing
  history), so those categories are keyword-only by design, not by omission.

The engine's own category tree (`reference/taxonomy.yml`) mirrors this structure; each node lists its Fideslang equivalent.

Patterns added for Fideslang live in `regex/pii/common/fideslang.yml`
(re-rank/reference codes 9024–9039); keywords in `keyword/fideslang.yml`. Every new pattern carries
`metadata.fideslang` with its fides_key.

## `user.contact`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `user.contact.email` | `email_01` | contact.yml |
| `user.contact.phone_number` | `*/phone.yml` | contact.yml |
| `user.contact.fax_number` | **`fax_number_01`** | fideslang.yml `fax` |
| `user.contact.url` | `url_01`, **`social_profile_url_01`** | network.yml, fideslang.yml `social_profile` |
| `user.contact.organization` | — (semantic) | fideslang.yml `workplace` |
| `user.contact.address` / `.street` / `.city` / `.state` | `*/other.yml` address patterns (KR, JP, CN, TW, US) | address.yml, contact.yml |
| `user.contact.address.postal_code` | `*/zipcode_01`, **`uk_postcode_01`**, **`ca_postal_code_01`** | fideslang.yml `postal_code` |
| `user.contact.address.country` | — (semantic) | address.yml |

## `user.name`, `user.demographic`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `user.name`, `.first`, `.last` | `name_en_01`, KR/JP/CN/TW name patterns | personal.yml |
| `user.demographic.date_of_birth` | `date_iso_01`, `date_slash_01` | personal.yml |
| `user.demographic.age_range`, `.gender` | — (semantic) | personal.yml |
| `user.demographic.race_ethnicity` | — (semantic) | **fideslang.yml** |
| `user.demographic.religious_belief` | — (semantic) | **fideslang.yml** |
| `user.demographic.political_opinion` | — (semantic) | **fideslang.yml** |
| `user.demographic.sexual_orientation` | — (semantic) | **fideslang.yml** |
| `user.demographic.marital_status` | — (semantic) | **fideslang.yml** |
| `user.demographic.language` | — (semantic) | **fideslang.yml** |
| `user.demographic.profile` | — (semantic) | fideslang.yml `account_settings` |

## `user.government_id`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `.national_identification_number` | SSN, RRN, My Number, Aadhaar, PAN, national IDs (US/KR/JP/CN/TW/IN/EU/ES/FR) | identification.yml |
| `.passport_number` | `*/passport.yml` (all regions) | identification.yml |
| `.drivers_license_number` | `driver_license_*`, `driving_license_01` | identification.yml |
| `.vehicle_registration` | `vehicle_registration_01` (KR), **`vin_01`**, **`license_plate_01`** | fideslang.yml `vehicle` |
| `.immigration` | `alien_registration_01` (KR) | **fideslang.yml `immigration`** |
| `.birth_certificate` | — (no fixed format) | **fideslang.yml `birth_certificate`** |

## `user.financial`, `user.payment`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `user.financial.bank_account` | `*/banks.yml`, `iban*.yml`, `swift_bic` | financial.yml |
| `user.financial.credit_card` | `credit_card_*` | financial.yml |
| `user.financial` / `user.payment` | crypto wallets (`crypto_btc_*`, `crypto_eth_01`) | financial.yml |

## `user.device`, `user.unique_id`, `user.location`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `user.device.ip_address` | `ipv4_01`, `ipv6_01` | network.yml |
| `user.device.cookie` | **`cookie_header_01`** | fideslang.yml `cookie` |
| `user.device.cookie_id` | **`ga_cookie_id_01`** (other cookie IDs are opaque) | fideslang.yml `cookie` |
| `user.device.device_id` | `mac_address_01`, `imei_01`, `uuid_01`, **`android_id_01`** | fideslang.yml `device_id` |
| `user.device` | — | fideslang.yml `device_id` |
| `user.unique_id.pseudonymous` | `uuid_01`, **`advertising_id_01`** | fideslang.yml `advertising_id` |
| `user.location.precise` | `latitude_01`, `longitude_01`, `coordinates_dms_01` | fideslang.yml `precise_location` |
| `user.location.imprecise` | — (city/region level) | fideslang.yml `imprecise_location` |

## `user.health_and_medical`, `user.biometric`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `.record_id` | **`medical_record_number_01`**, `icd10_code` | fideslang.yml `medical_record` |
| `.insurance_beneficiary_id` | `medicare_01` (US), **`insurance_member_id_01`**, `npi_id` | fideslang.yml `insurance_beneficiary` |
| `.genetic` | **`genetic_rsid_01`**, **`dna_sequence_01`** | fideslang.yml `genetic` |
| `user.biometric.fingerprint` / `.retinal` / `.voice` / `.health` | — (binary templates, no text format) | **fideslang.yml `biometric`** |

## `user.account`, `user.authorization`, `system.authentication`

| Fideslang key | Regex | Keyword |
|---|---|---|
| `user.account.username` | **`username_assignment_01`** | fideslang.yml `username` |
| `user.account.settings` | — (semantic) | fideslang.yml `account_settings` |
| `user.authorization.password` | **`password_assignment_01`** | fideslang.yml `password` |
| `user.authorization.credentials` | `hash/tokens.yml` (API keys, JWT, AWS, GitHub, Stripe, Slack, private keys) | fideslang.yml `authorization` |
| `user.authorization.biometric` | — | fideslang.yml `biometric` |
| `system.authentication` | `hash/tokens.yml` | fideslang.yml `authorization` |

## Keyword-only categories (no stable text format)

| Fideslang key | Keyword category (`fideslang.yml`) |
|---|---|
| `user.behavior.browsing_history` | `browsing_history` |
| `user.behavior.search_history` | `search_history` |
| `user.behavior.purchase_history` | `purchase_history` |
| `user.behavior.media_consumption` | `media_consumption` |
| `user.content.private` / `.public` / `.self_image` | `content` |
| `user.workplace`, `user.job_title` | `workplace`, `job_title` |
| `user.criminal_history` | `criminal_history` |
| `user.privacy_preferences` | `privacy_preferences` |
| `user.childrens` | `childrens` |
| `user.social` | `social` |
| `user.sensor`, `user.telemetry`, `user.user_sensor` | `sensor` |
| `system.operations` | out of scope (system-controlled, not personal data) |

## Not covered, and why

- **`system.operations`** — data the *system* controls (logs, metrics, internal IDs); not personal
  data about a subject, so there is nothing for a PII detector to find.
- **Data uses and data subjects** (the other two Fideslang taxonomies) describe *why* data is
  processed and *whose* it is. They are policy metadata, not content, and cannot be detected in text.
- **Opaque identifiers** (non-GA cookie IDs, arbitrary account IDs, biometric templates) have no
  recognisable format; they are only detectable when labeled (`cookie:`, `device_id=`) or by keyword.
- **Country-level and generic address parts** (`address.country`, bare city/state names) are matched
  only through the regional address patterns and keywords, not by standalone regex.
