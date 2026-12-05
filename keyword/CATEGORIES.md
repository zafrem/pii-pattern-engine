# Data Category Coverage

Hierarchical data categories use dotted paths with at most **3 depths** (`<domain>.<category>.<subcategory>`),
defined in `reference/taxonomy.yml`. Every regex pattern `id` follows the 3-depth form
`<domain>.<category>.<pattern_name>` (for example, `user.contact.email_01`, `user.government_id.ssn_01`).

**Detection layers**

- **Regex** — the value has a recognisable format (or a label that makes it recognisable).
- **Keyword** — context terms in `keyword/*.yml`. These feed the re-rank score and are the *only*
  signal for categories that have no fixed text format.
- **Scope note** — a regex cannot detect the *meaning* of free text (a religion, a browsing
  history), so those categories are keyword-only by design, not by omission.

Extended common patterns live in `regex/pii/common/categories.yml` (re-rank/reference codes 9024–9039);
keywords in `keyword/categories.yml`.

## `user.contact`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.contact.email` | `user.contact.email_01` | contact.yml |
| `user.contact.phone_number` | `*/phone.yml` (`user.contact.*`) | contact.yml |
| `user.contact.fax_number` | **`user.contact.fax_number_01`** | categories.yml `fax` |
| `user.contact.url` | `user.contact.url_01`, **`user.contact.social_profile_url_01`** | network.yml, categories.yml `social_profile` |
| `user.contact.organization` | — (semantic) | categories.yml `workplace` |
| `user.contact.address` | `*/other.yml` address patterns (KR, JP, CN, TW, US) | address.yml, contact.yml |
| `user.contact.postal_code` | `user.contact.zipcode_01` (regional), **`user.contact.uk_postcode_01`**, **`user.contact.ca_postal_code_01`** | categories.yml `postal_code` |

## `user.name`, `user.demographic`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.name` | `user.name.name_en_01`, KR/JP/CN/TW name patterns | personal.yml |
| `user.demographic.date_of_birth` | `user.demographic.date_iso_01`, `user.demographic.date_slash_01` | personal.yml |
| `user.demographic.race_ethnicity` | — (semantic) | **categories.yml** |
| `user.demographic.religious_belief` | — (semantic) | **categories.yml** |
| `user.demographic.political_opinion` | — (semantic) | **categories.yml** |
| `user.demographic.sexual_orientation` | — (semantic) | **categories.yml** |
| `user.demographic.marital_status` | — (semantic) | **categories.yml** |
| `user.demographic.language` | — (semantic) | **categories.yml** |

## `user.government_id`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.government_id.national_identification_number` | SSN, RRN, My Number, Aadhaar, national IDs (US/KR/JP/CN/TW/IN/EU/ES/FR) | identification.yml |
| `user.government_id.passport_number` | `*/passport.yml` (`user.government_id.*`) | identification.yml |
| `user.government_id.drivers_license_number` | `user.government_id.driver_license_*`, `user.government_id.driving_license_01` | identification.yml |
| `user.government_id.vehicle_registration` | `user.government_id.vehicle_registration_01` (KR), **`user.government_id.vin_01`**, **`user.government_id.license_plate_01`** | categories.yml `vehicle` |
| `user.government_id.immigration` | `user.government_id.alien_registration_01` (KR) | **categories.yml `immigration`** |
| `user.government_id.birth_certificate` | — (no fixed format) | **categories.yml `birth_certificate`** |

## `user.financial`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.financial.bank_account` | `*/banks.yml`, `iban.yml` (`user.financial.*`) | financial.yml |
| `user.financial.bank_identifier` | `user.financial.swift_bic`, `user.financial.ifsc_01` | financial.yml |
| `user.financial.credit_card` | `credit-cards.yml` (`user.financial.*`) | financial.yml |
| `user.financial.crypto_wallet` | `crypto.yml` (`user.financial.*`) | financial.yml |

## `user.device`, `user.unique_id`, `user.location`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.device.ip_address` | `user.device.ipv4_01`, `user.device.ipv6_01` | network.yml |
| `user.device.mac_address` | `user.device.mac_address_01`, `user.device.mac_address` | network.yml |
| `user.device.cookie` | **`user.device.cookie_header_01`** | categories.yml `cookie` |
| `user.device.cookie_id` | **`user.device.ga_cookie_id_01`** (other cookie IDs are opaque) | categories.yml `cookie` |
| `user.device.device_id` | `user.device.imei_01`, **`user.device.android_id_01`** | categories.yml `device_id` |
| `user.unique_id.pseudonymous` | `user.unique_id.uuid_01`, `user.unique_id.uuid_guid`, **`user.unique_id.advertising_id_01`** | categories.yml `advertising_id` |
| `user.location.precise` | `user.location.latitude_01`, `user.location.longitude_01`, `user.location.dms_coordinate_01` | categories.yml `precise_location` |
| `user.location.imprecise` | — (city/region level) | categories.yml `imprecise_location` |

## `user.health_and_medical`, `user.biometric`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.health_and_medical.record_id` | **`user.health_and_medical.medical_record_number_01`** | categories.yml `medical_record` |
| `user.health_and_medical.diagnosis_code` | `user.health_and_medical.icd10_code` | categories.yml `medical_record` |
| `user.health_and_medical.insurance_beneficiary_id` | `user.health_and_medical.medicare_01` (US), **`user.health_and_medical.insurance_member_id_01`** | categories.yml `insurance_beneficiary` |
| `user.health_and_medical.provider_id` | `user.health_and_medical.npi_01` | categories.yml `insurance_beneficiary` |
| `user.health_and_medical.genetic` | **`user.health_and_medical.genetic_rsid_01`**, **`user.health_and_medical.dna_sequence_01`** | categories.yml `genetic` |
| `user.biometric` | — (binary templates, no text format) | **categories.yml `biometric`** |

## `user.account`, `user.authorization`, `system.authentication`

| Data category | Regex ID / source | Keyword |
|---|---|---|
| `user.account.username` | **`user.account.username_assignment_01`** | categories.yml `username` |
| `user.account.settings` | — (semantic) | categories.yml `account_settings` |
| `user.authorization.password` | **`user.authorization.password_assignment_01`** | categories.yml `password` |
| `system.authentication` | `hash/tokens.yml` (`system.authentication.*`) | categories.yml `authorization` |

## Keyword-only categories (no stable text format)

| Data category | Keyword entry (`keyword/categories.yml`) |
|---|---|
| `user.behavior.browsing_history` | `browsing_history` |
| `user.behavior.search_history` | `search_history` |
| `user.behavior.purchase_history` | `purchase_history` |
| `user.behavior.media_consumption` | `media_consumption` |
| `user.content` | `content` |
| `user.workplace`, `user.job_title` | `workplace`, `job_title` |
| `user.criminal_history` | `criminal_history` |
| `user.privacy_preferences` | `privacy_preferences` |
| `user.childrens` | `childrens` |
| `user.social` | `social` |
| `user.sensor` | `sensor` |
