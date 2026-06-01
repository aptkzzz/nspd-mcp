"""Prompt: analyze_land_plot — deep-dive analysis of a single property.

This prompt guides the LLM through a structured analysis workflow:
1. Look up the cadastral number via search_objects / get_feature_by_cn
2. Fetch additional details (land parts, permitted uses)
3. Generate a comprehensive Russian-language analysis.
"""

from __future__ import annotations

from fastmcp import FastMCP


def _handler(cadastral_number: str) -> str:
    """Generate the analyze_land_plot prompt template.

    Args:
        cadastral_number: Cadastral number in XX:XX:XXXXXX:XXXX format.
    """
    return f"""# Анализ земельного участка: {cadastral_number}

## Задача
Проведи детальный анализ земельного участка с кадастровым номером {cadastral_number}.
Используй доступные инструменты НСПД для сбора информации.

## План анализа

### 1. Получение основной информации
- Вызови `get_feature_by_cn` с cadastral_number="{cadastral_number}"
- Запиши: адрес, площадь, категорию, статус

### 2. Дополнительные вкладки
- Вызови `get_feature_details` для каждой доступной вкладки:
  - land_parts — части земельного участка
  - permission_type — виды разрешенного использования
  - land_links — связанные земельные участки
  - composition_land — состав ЕЗП (если применимо)

### 3. Формат отчета
Составь отчет на русском языке в следующей структуре:

```
## 📋 Земельный участок {cadastral_number}

**Адрес:** {{address}}
**Площадь:** {{area}} м²
**Категория:** {{category}}

### Разрешенное использование
{{permitted_uses}}

### Части участка
{{parts_info}}

### Связанные объекты
{{linked_objects}}

### Анализ
{{analysis}}
```

## Важно
- Если объект не найден, сообщи об этом пользователю
- Если какие-то вкладки недоступны, пропусти их
- Используй human_readable=True для получения данных на русском языке
- Площадь указывай в квадратных метрах (м²)
- Если площадь в гектарах (га), переведи в м² (1 га = 10 000 м²)
"""


def register(server: FastMCP) -> None:
    """Register the analyze_land_plot prompt template."""
    server.prompt(
        name="analyze_land_plot",
        description=(
            "Analyze a land plot by cadastral number. "
            "Guides the agent through a structured deep-dive: feature lookup, "
            "additional tabs (land parts, permitted uses, linked objects), "
            "and generates a comprehensive Russian-language analysis report."
        ),
    )(_handler)
