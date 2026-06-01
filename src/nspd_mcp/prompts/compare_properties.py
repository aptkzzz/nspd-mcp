"""Prompt: compare_properties — side-by-side comparison of multiple properties.

This prompt guides the LLM through comparing 2-4 properties:
1. Look up each cadastral number
2. Extract comparable metrics (area, category, permitted uses)
3. Generate a structured comparison table.
"""

from __future__ import annotations

from fastmcp import FastMCP


def _handler(cadastral_numbers: str) -> str:
    """Generate the compare_properties prompt template.

    Args:
        cadastral_numbers: Comma-separated list of cadastral numbers to compare.
            Example: "77:01:0001001:1, 77:01:0001002:3"
    """
    numbers_list = [cn.strip() for cn in cadastral_numbers.split(",") if cn.strip()]
    if not numbers_list:
        return (
            "Ошибка: не указаны кадастровые номера. "
            "Укажите минимум один кадастровый номер в формате XX:XX:XXXXXX:XXXX."
        )
    if len(numbers_list) < 2:
        return (
            f"Ошибка: для сравнения нужно минимум два кадастровых номера. "
            f"Указан только один: {numbers_list[0]}. "
            "Укажите номера через запятую, например: "
            "'77:01:0001001:1, 77:01:0001002:3'."
        )
    primary = numbers_list[0]
    others = numbers_list[1:]

    others_list = "\n".join(f"  - {cn}" for cn in others)

    return f"""# Сравнение объектов недвижимости

## Задача
Проведи сравнительный анализ объектов недвижимости с кадастровыми номерами:
- {primary}
{others_list}

## План сравнения

### 1. Сбор данных
Для каждого кадастрового номера:
- Вызови `get_feature_by_cn` с cadastral_number="<номер>" и human_readable=True
- Если нужно, вызови `get_feature_details` для вкладки permission_type

### 2. Параметры для сравнения
По каждому объекту собери:
- Площадь (м²)
- Категорию земель / назначение здания
- Адрес
- Виды разрешенного использования
- Кадастровую стоимость (если доступна)
- Статус (активен/архивный/временный)

### 3. Формат отчета
Составь отчет на русском языке:

```
## 📊 Сравнительный анализ

### Сводная таблица
| Параметр | {primary} | {others[0] if others else "..."} |
|----------|-----------|------|
| Площадь  | {{area_1}} | {{area_2}} |
| Категория| {{category_1}} | {{category_2}} |
| Адрес    | {{address_1}} | {{address_2}} |
| Статус   | {{status_1}} | {{status_2}} |

### Детальный анализ

#### {primary}
{{analysis_1}}

#### {others[0] if others else "Второй объект"}
{{analysis_2}}

### Выводы
{{conclusions}}
```

## Важно
- Используй human_readable=True для получения данных на русском языке
- Для численных сравнений указывай абсолютные значения и разницу
- Если объект не найден, отметь это в таблице как "Н/Д"
- Сравнивай только сопоставимые параметры
"""


def register(server: FastMCP) -> None:
    """Register the compare_properties prompt template."""
    server.prompt(
        name="compare_properties",
        description=(
            "Compare multiple properties by their cadastral numbers. "
            "Guides the agent through looking up each property, extracting "
            "comparable metrics (area, category, permitted uses), and "
            "generating a structured Russian-language comparison table."
        ),
    )(_handler)
