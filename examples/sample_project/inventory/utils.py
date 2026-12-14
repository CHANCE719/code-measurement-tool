from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .models import Item, Order, Warehouse
from .service import ImportSummary, classify_order, export_report


@dataclass(slots=True)
class AuditEntry:
    moment: datetime
    action: str
    detail: str = ""


@dataclass(slots=True)
class PriceRule:
    sku_prefix: str
    discount: float

    def apply(self, item: Item) -> float:
        if item.sku.startswith(self.sku_prefix):
            return item.price * (1 - self.discount)
        return item.price


class DiscountPolicy:
    def __init__(self, rules: list[PriceRule]) -> None:
        self.rules = rules

    def price_for(self, item: Item) -> float:
        for rule in self.rules:
            price = rule.apply(item)
            if price != item.price:
                return price
        return item.price


class InventoryConsole:
    def __init__(
        self,
        warehouse: Warehouse,
        summary: ImportSummary,
        policy: DiscountPolicy,
    ) -> None:
        self.warehouse = warehouse
        self.summary = summary
        self.policy = policy
        self.audit: list[AuditEntry] = []

    def record(self, action: str, detail: str = "") -> AuditEntry:
        entry = AuditEntry(moment=datetime.now(), action=action, detail=detail)
        self.audit.append(entry)
        return entry

    def render_order(self, order: Order) -> str:
        lines = [f"订单 {order.order_id} [{classify_order(order)}]"]
        for item in order.items:
            price = self.policy.price_for(item)
            lines.append(f"  {item.sku} x{item.quantity} @ {price:.2f}")
        lines.append(f"  合计 {order.total():.2f}")
        return "\n".join(lines)

    def snapshot(self, target: Path) -> Path:
        target = export_report(self.warehouse, target)
        self.record("snapshot", str(target))
        return target

    def overview(self) -> dict[str, object]:
        return {
            "warehouse": self.warehouse.name,
            "items": len(self.warehouse.items),
            "orders": len(self.warehouse.orders),
            "today": date.today().isoformat(),
            "summary_rows": len(self.summary.rows),
        }


class LegacyExporter:
    def __init__(
        self,
        warehouse: Warehouse,
        summary: ImportSummary,
        console: InventoryConsole,
        policy: DiscountPolicy,
    ) -> None:
        self.warehouse = warehouse
        self.summary = summary
        self.console = console
        self.policy = policy
        self.history: list[AuditEntry] = []

    def build(self, order: Order, rule: PriceRule) -> dict[str, object]:
        lines = []
        for item in order.items:
            discount = rule.apply(item)
            lines.append(
                {
                    "sku": item.sku,
                    "price": self.policy.price_for(item),
                    "discount": discount,
                    "value": item.total_value,
                }
            )
        self.history.append(AuditEntry(moment=datetime.now(), action="build", detail=order.order_id))
        return {
            "order": order.order_id,
            "warehouse": self.warehouse.name,
            "summary": self.summary.rows,
            "date": date.today().isoformat(),
            "lines": lines,
        }

    def save(self, payload: dict[str, object], target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.console.record("export", str(target))
        return target

