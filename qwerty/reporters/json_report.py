from __future__ import annotations

from ..models import QwertyMetricResult


def render_json_report(result: QwertyMetricResult) -> str:
    import json

    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
