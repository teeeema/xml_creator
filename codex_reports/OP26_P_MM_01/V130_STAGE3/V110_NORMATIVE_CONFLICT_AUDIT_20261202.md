# v1.1.0 normative conflict audit — 2026-12-02

The three legacy runtime conflicts are retained fail-closed and are not treated as component rule gaps. The audit below links each conflict ID to its exact source table/item, referenced identifiers, and the runtime blocking status.

| Message | Transaction | Conflict ID | Rule ID | Source | Referenced identifiers | Runtime | Effect |
|---|---|---|---|---|---|---|---|
| P.MM.01.MSG.002 | P.MM.01.TRN.002 | NORMATIVE_CONFLICT-001 | P.MM.01.MSG.002.R22 | SRC-PMM01-068, table 19, item 22, p. 219 | hcsdo:ChildJuvenileIndicator | NORMATIVE_CONFLICT (NORMATIVE_CONFLICT-001) | BLOCKED; do not infer missing field mapping |
| P.MM.01.MSG.023 | P.MM.01.TRN.016 | NORMATIVE_CONFLICT-002 | P.MM.01.MSG.023.R4 | SRC-PMM01-068, table 21, item 4, p. 298 | hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName | NORMATIVE_CONFLICT (NORMATIVE_CONFLICT-002) | BLOCKED; do not infer missing field mapping |
| P.MM.01.MSG.023 | P.MM.01.TRN.016 | NORMATIVE_CONFLICT-003 | P.MM.01.MSG.023.R5 | SRC-PMM01-068, table 21, item 5, p. 298 | hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName | NORMATIVE_CONFLICT (NORMATIVE_CONFLICT-003) | BLOCKED; do not infer missing field mapping |
| P.MM.01.MSG.024 | P.MM.01.TRN.015 | NORMATIVE_CONFLICT-004 | P.MM.01.MSG.024.R6 | SRC-PMM01-068, table 22, item 6, p. 300 | hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName | NORMATIVE_CONFLICT (NORMATIVE_CONFLICT-004) | BLOCKED; do not infer missing field mapping |
| P.MM.01.MSG.024 | P.MM.01.TRN.015 | NORMATIVE_CONFLICT-005 | P.MM.01.MSG.024.R7 | SRC-PMM01-068, table 22, item 7, p. 300 | AttributeKindCode; AttributeKindName | NORMATIVE_CONFLICT (NORMATIVE_CONFLICT-005) | BLOCKED; do not infer missing field mapping |

## Exact conflict findings

### NORMATIVE_CONFLICT-001 — P.MM.01.MSG.002

- **Source:** SRC-PMM01-068; table 19, item 22, page 219; Решение Коллегии ЕЭК от 19.04.2022 №68
- **Source location:** Требования к заполнению электронных документов и сведений
- **Referenced identifiers:** `hcsdo:ChildJuvenileIndicator`
- **Conflict:** Таблица 19, пункт 22 ссылается на ChildJuvenileIndicator; таблица 10 структуры R.HC.MM.01.001 v1.1.0 содержит отдельные ChildIndicator и JuvenileIndicator, но не содержит указанный идентификатор.
- **Runtime:** `NORMATIVE_CONFLICT` with rule ID `NORMATIVE_CONFLICT-001`; the legacy message remains blocked.
- **Decision:** no guessed alias, field path or source interpretation is introduced.

### NORMATIVE_CONFLICT-002 — P.MM.01.MSG.023

- **Source:** SRC-PMM01-068; table 21, item 4, page 298; Решение Коллегии ЕЭК от 19.04.2022 №68
- **Source location:** Требования к заполнению электронных документов и сведений
- **Referenced identifiers:** `hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName`
- **Conflict:** Таблица 21, пункт 4 ссылается на реквизиты, отсутствующие в таблице 13 R.HC.MM.01.002 v1.1.0.
- **Runtime:** `NORMATIVE_CONFLICT` with rule ID `NORMATIVE_CONFLICT-002`; the legacy message remains blocked.
- **Decision:** no guessed alias, field path or source interpretation is introduced.

### NORMATIVE_CONFLICT-003 — P.MM.01.MSG.023

- **Source:** SRC-PMM01-068; table 21, item 5, page 298; Решение Коллегии ЕЭК от 19.04.2022 №68
- **Source location:** Требования к заполнению электронных документов и сведений
- **Referenced identifiers:** `hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName`
- **Conflict:** Таблица 21, пункт 5 ссылается на реквизиты, отсутствующие в таблице 13 R.HC.MM.01.002 v1.1.0.
- **Runtime:** `NORMATIVE_CONFLICT` with rule ID `NORMATIVE_CONFLICT-003`; the legacy message remains blocked.
- **Decision:** no guessed alias, field path or source interpretation is introduced.

### NORMATIVE_CONFLICT-004 — P.MM.01.MSG.024

- **Source:** SRC-PMM01-068; table 22, item 6, page 300; Решение Коллегии ЕЭК от 19.04.2022 №68
- **Source location:** Требования к заполнению электронных документов и сведений
- **Referenced identifiers:** `hcsdo:DrugAttributeEnumText; AttributeKindCode; AttributeKindName`
- **Conflict:** Таблица 22, пункт 6 ссылается на реквизиты, отсутствующие в таблице 13 R.HC.MM.01.002 v1.1.0.
- **Runtime:** `NORMATIVE_CONFLICT` with rule ID `NORMATIVE_CONFLICT-004`; the legacy message remains blocked.
- **Decision:** no guessed alias, field path or source interpretation is introduced.

### NORMATIVE_CONFLICT-005 — P.MM.01.MSG.024

- **Source:** SRC-PMM01-068; table 22, item 7, page 300; Решение Коллегии ЕЭК от 19.04.2022 №68
- **Source location:** Требования к заполнению электронных документов и сведений
- **Referenced identifiers:** `AttributeKindCode; AttributeKindName`
- **Conflict:** Таблица 22, пункт 7 ссылается на атрибуты, отсутствующие в табице 13 R.HC.MM.01.002 v1.1.0.
- **Runtime:** `NORMATIVE_CONFLICT` with rule ID `NORMATIVE_CONFLICT-005`; the legacy message remains blocked.
- **Decision:** no guessed alias, field path or source interpretation is introduced.

## Regression boundary

The v1.1.0 all-message smoke remains **25/28** complete semantic roundtrips; these three messages are the known conflict branches. v1.1.0 remains the production default. v1.3.0 remains isolated draft-only and is not activated by this audit.
