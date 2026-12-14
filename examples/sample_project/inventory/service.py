from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .models import Item, Order, Warehouse


class ImportSummary:
    def __init__(self, warehouse: Warehouse) -> None:
        self.warehouse = warehouse
        self.rows: list[dict[str, object]] = []

    def load(self, path: Path) -> int:
        payload = json.loads(path.read_text(encoding="utf-8"))
        count = 0
        for record in payload.get("items", []):
            item = Item(
                sku=str(record.get("sku", "")),
                name=str(record.get("name", "")),
                price=float(record.get("price", 0)),
                quantity=int(record.get("quantity", 0)),
            )
            self.warehouse.register(item)
            self.rows.append({"sku": item.sku, "value": item.total_value})
            count += 1
        return count


def classify_order(order: Order) -> str:
    total = order.total()
    if order.status == "draft":
        return "草稿"
    if total <= 0:
        return "异常"
    if total < 100:
        return "小额"
    if total < 1000:
        return "普通"
    if total < 10000:
        return "大额"
    return "批发"


def legacy_import_records(
    warehouse: Warehouse,
    records: list[dict[str, object]],
    strict: bool = False,
) -> dict[str, int]:
    stats = {"created": 0, "updated": 0, "skipped": 0, "failed": 0}
    for record in records:
        sku = str(record.get("sku") or "").strip()
        name = str(record.get("name") or "").strip()
        if not sku or not name:
            stats["skipped"] += 1
            continue
        try:
            price = float(record.get("price") or 0)
            quantity = int(record.get("quantity") or 0)
        except (TypeError, ValueError):
            stats["failed"] += 1
            if strict:
                raise
            continue
        if price < 0:
            stats["failed"] += 1
            if strict:
                raise ValueError(f"价格非法: {sku}")
            continue
        if quantity < 0:
            quantity = 0
        existing = warehouse.items.get(sku)
        if existing is None:
            warehouse.register(Item(sku=sku, name=name, price=price, quantity=quantity))
            stats["created"] += 1
        else:
            existing.price = price
            existing.name = name
            existing.quantity += quantity
            stats["updated"] += 1
    return stats


def export_report(warehouse: Warehouse, target: Path) -> Path:
    payload = {
        "warehouse": warehouse.name,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "used": warehouse.used_capacity(),
        "capacity": warehouse.capacity,
        "items": [
            {
                "sku": item.sku,
                "name": item.name,
                "price": item.price,
                "quantity": item.quantity,
                "value": item.total_value,
            }
            for item in warehouse.items.values()
        ],
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def legacy_price_calculator(
    item: Item,
    quantity: int,
    member: str | None = None,
    coupon: float | None = None,
    region: str = "east",
    expedited: bool = False,
    gift_wrap: bool = False,
) -> float:
    if quantity <= 0:
        raise ValueError("数量必须为正数")
    total = item.price * quantity
    if member == "diamond":
        total *= 0.85
    elif member == "gold":
        total *= 0.9
    elif member == "silver":
        total *= 0.95
    elif member is None:
        if region == "east":
            total *= 1.0
        elif region == "west":
            total *= 1.05
        elif region == "north":
            total *= 1.02
        elif region == "south":
            total *= 1.03
        else:
            total *= 1.08
    else:
        total *= 1.1
    if coupon is not None and coupon > 0:
        if coupon < 1:
            total *= 1 - coupon
        elif coupon < 100:
            total -= coupon
        else:
            total = 0.0
    if expedited:
        if total < 100:
            total += 12
        elif total < 500:
            total += 18
        else:
            total += 25
    if gift_wrap:
        if quantity <= 3:
            total += 5
        else:
            total += 5 + (quantity - 3) * 2
    if total < 0:
        total = 0.0
    if total > 50000:
        total = 50000
    try:
        total = round(total, 2)
    except TypeError:
        total = 0.0
    assert total >= 0
    return total
