# 11. Нормативные противоречия ОП №26 (`P.MM.01`)

Все выявленные противоречия проверены по официальным текстам и XSD-моделям (`M.HC-SDO` / `M.HC-CDO` v1.4.0 и v1.4.3). Произвольное разрешение противоречий запрещено; блокировки сохраняются.

---

## 1. GAP-REQ-183 — Область действия `SubstanceMeasureCode` (v1.3.0)

- **Статус:** `OFFICIAL_CLARIFICATION_REQUIRED` (P0)
- **Затрагиваемые сообщения:** `P.MM.01.MSG.001`, `MSG.002`, `MSG.034`, `MSG.035`
- **Источник и фрагмент:**
  - Решение Коллегии ЕЭК от 24.12.2025 № 140 (приложение `00.docx`, MSG.001 и MSG.034):
  - Решение Коллегии ЕЭК от 29.06.2026 № 77 (`приложение к решению № 77.docx`, MSG.034, табл. 44, пп. 25–26):
    > «25: если атрибут «код единицы измерения дозировки и концентрации» (атрибут SubstanceMeasureCode) не заполнен, то атрибут «наименование единицы измерения дозировки и концентрации» (атрибут SubstanceMeasureName) заполняется обязательно»
    > «26: если атрибут «код единицы измерения дозировки и концентрации» (атрибут SubstanceMeasureCode) заполнен, то его значение должно соответствовать коду из классификатора единиц измерения дозировки и концентрации действующих веществ в составе лекарственных препаратов, указанного в разделе VII Правил информационного взаимодействия» (ЕС НСИ `2044`)
- **Противоречащая структура (`M.HC-SDO` v1.4.3):** атрибут `@SubstanceMeasureCode` присутствует в двух ветвях:
  1. `DrugDosageUnitDetails/DosageUnitMeasure/@SubstanceMeasureCode`
  2. `DrugSubstanceDetails/SubstanceMeasure/@SubstanceMeasureCode`
  Обе ветви имеют `@codeListId` в `EEC_M_HC_SimpleDataObjects_v1.4.3.xsd`.
- **Альтернативные интерпретации:** правило относится только к `DosageUnitMeasure`, только к `SubstanceMeasure`, или к обоим путям.
- **Итог:** блокировка сохраняется до получения официального разъяснения ЕЭК.

---

## 2. NORMATIVE_CONFLICT-001 — `ChildJuvenileIndicator` vs `ChildIndicator` / `JuvenileIndicator` (v1.1.0)

- **Статус:** `NORMATIVE_CONFLICT` (P1 для legacy `v1.1.0`)
- **Затрагиваемые сообщения:** `P.MM.01.MSG.002` (v1.1.0)
- **Источник и фрагмент:** Решение Коллегии ЕЭК от 19.04.2022 № 68 (`Приложение к Решению.docx.txt`):
  > «реквизит «Признак применимости лекарственного препарата в ювенильном периоде» (hcsdo:ChildJuvenileIndicator) не заполняется»
- **Противоречащая структура (`M.HC-CDO` / `M.HC-SDO` v1.4.0 и v1.4.3):** элемент `hcsdo:ChildJuvenileIndicator` отсутствует в модели; в `EEC_M_HC_ComplexDataObjects_v1.4.0.xsd` (строки 1768–1769) определены два раздельных элемента: `hcsdo:ChildIndicator` и `hcsdo:JuvenileIndicator`.
- **Итог:** сохраняется fail-closed в `v1.1.0` (`25/28`).

---

## 3. NORMATIVE_CONFLICT-002..005 — `R.HC.MM.01.002`, `DrugAttributeEnumText`, `AttributeKindCode`, `AttributeKindName` (v1.1.0)

- **Статус:** `NORMATIVE_CONFLICT` (P1 для legacy `v1.1.0`; **в `v1.3.0` устранено нормативно**)
- **Затрагиваемые сообщения:** `P.MM.01.MSG.023`, `P.MM.01.MSG.024` (v1.1.0)
- **Суть противоречия в `v1.1.0` (Решение № 68/2022):**
  - Текст Решения № 68/2022 ссылается на `AttributeKindCode` (`29` упоминаний) и структуру `R.HC.MM.01.002` (`12` упоминаний).
  - В схеме `EEC_M_HC_SimpleDataObjects_v1.4.0.xsd` (строки 331–352, 1158) элемент `DrugAttributeEnumText` имеет тип `hcsdo:AttributeTextType` с атрибутом `DrugAttributeKindEnumCode` (и `AttributeKindName`), а не `AttributeKindCode`.
- **Разрешение в `v1.3.0` (Решение № 140/2025):**
  - Структура `R.HC.MM.01.002` полностью исключена из `v1.3.0`.
  - В `140/2025` (`00.docx`) для `hcsdo:DrugAttributeEnumText` прямо указан корректный атрибут `DrugAttributeKindEnumCode` и `AttributeKindName`.
- **Итог:** в `v1.1.0` конфликт сохранён fail-closed (`25/28`); в `v1.3.0` конфликт снят самим текстом Решения № 140/2025.
