# Pattern to Keyword Mapping

This document maps regex pattern files to their corresponding keyword files and
hierarchical `data_category` paths (defined in `reference/taxonomy.yml`, depth 1–3).

## Mapping Table

| Pattern File | Keyword File | Keyword Subcategory | `data_category` | Severity |
|---|---|---|---|---|
| **Financial** | | | | |
| `*/banks.yml` | `keyword/financial.yml` | `bank` | `user.financial.bank_account` | critical |
| `common/credit-cards.yml` | `keyword/financial.yml` | `credit_card` | `user.financial.credit_card` | critical |
| `iban.yml` | `keyword/financial.yml` | `iban` | `user.financial.bank_account` | critical |
| **Identification** | | | | |
| `us/ssn.yml` | `keyword/identification.yml` | `ssn` | `user.government_id.national_identification_number` | critical |
| `kr/rrn.yml` | `keyword/identification.yml` | `rrn` | `user.government_id.national_identification_number` | critical |
| `*/identification.yml` | `keyword/identification.yml` | `passport`, `national_id`, `drivers_license` | `user.government_id.*` | critical |
| **Contact & Address** | | | | |
| `common/email.yml` | `keyword/contact.yml` | `email` | `user.contact.email` | medium |
| `*/phone.yml` | `keyword/contact.yml` | `phone` | `user.contact.phone_number` | medium |
| `*/other.yml` (addresses) | `keyword/contact.yml`, `keyword/address.yml` | `address`, `address_*` | `user.contact.address` | medium |
| **Network & Device** | | | | |
| `common/ip.yml` | `keyword/network.yml` | `ip_address` | `user.device.ip_address` | low |
| `common/urls.yml` | `keyword/network.yml` | `url` | `user.contact.url` | low |
| `common/device.yml` | `keyword/network.yml`, `keyword/categories.yml` | `mac_address`, `device_id` | `user.device.*` | low |
| **Personal & Demographic** | | | | |
| `*/other.yml`, `common/name.yml`, `common/date.yml` | `keyword/personal.yml` | `name`, `date_of_birth`, `age`, `gender`, `nationality` | `user.name`, `user.demographic.*` | medium |
| **Extended & Semantic Categories** | | | | |
| `common/categories.yml` | `keyword/categories.yml` | `fax`, `postal_code`, `password`, `username`, `cookie`, `device_id`, `advertising_id`, `vehicle`, `medical_record`, `insurance_beneficiary`, `genetic`, plus semantic-only categories | `user.*` (see `keyword/CATEGORIES.md`) | medium |

## By Region

- **United States (`us/`)**: `ssn.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `identification.yml` → `identification.yml`, `other.yml` → `address.yml` (`address_us`) + `contact.yml`
- **Korea (`kr/`)**: `banks.yml` → `financial.yml`, `rrn.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `identification.yml` → `identification.yml`, `other.yml` → `address.yml` (`address_kr`) + `personal.yml`
- **China (`cn/`)**: `banks.yml` → `financial.yml`, `identification.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `other.yml` → `address.yml` (`address_cn`) + `personal.yml`
- **Japan (`jp/`)**: `banks.yml` → `financial.yml`, `identification.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `other.yml` → `address.yml` (`address_jp`) + `personal.yml`
- **Taiwan (`tw/`)**: `banks.yml` → `financial.yml`, `identification.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `other.yml` → `address.yml` (`address_tw`) + `personal.yml`
- **India (`in/`)**: `identification.yml` → `identification.yml`, `phone.yml` → `contact.yml`, `other.yml` → `contact.yml` + `financial.yml`
- **EU / ES / FR (`eu/`, `es/`, `fr/`, `iban.yml`)**: `iban.yml` → `financial.yml`, `identification.yml` / `passport.yml` → `identification.yml`, `phone.yml` → `contact.yml`, addresses → `address.yml` (`address_es`, `address_fr`)
- **Common (`common/`)**: `email.yml` → `contact.yml`, `ip.yml` / `urls.yml` → `network.yml`, `credit-cards.yml` → `financial.yml`, `categories.yml` → `categories.yml`

## See Also

- [Keyword README](README.md) — Keyword file format and `data_category` schema
- [Data Category Coverage](CATEGORIES.md) — Full category coverage across regex and keyword layers
- [Taxonomy](../reference/taxonomy.yml) — Canonical ≤ 3-depth category hierarchy
