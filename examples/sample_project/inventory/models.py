from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Item:
    sku: str
    name: str
    price: float
    quantity: int = 0

    def restock(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("补货数量必须为正数")
        self.quantity += amount

    def withdraw(self, amount: int) -> None:
        if amount <= 0 or amount > self.quantity:
            raise ValueError("库存不足或数量非法")
        self.quantity -= amount

    @property
    def total_value(self) -> float:
        return self.price * self.quantity


@dataclass(slots=True)
class Order:
    order_id: str
    items: list[Item] = field(default_factory=list)
    status: str = "draft"

    def add(self, item: Item, count: int) -> None:
        if self.status != "draft":
            raise RuntimeError("只有草稿订单可以修改")
        if count <= 0:
            raise ValueError("数量必须为正数")
        for existing in self.items:
            if existing.sku == item.sku:
                existing.quantity += count
                return
        clone = Item(sku=item.sku, name=item.name, price=item.price, quantity=count)
        self.items.append(clone)

    def total(self) -> float:
        return sum(item.price * item.quantity for item in self.items)

    def submit(self) -> None:
        if not self.items:
            raise RuntimeError("空订单不能提交")
        self.status = "submitted"


class Warehouse:
    def __init__(self, name: str, capacity: int = 10000) -> None:
        self.name = name
        self.capacity = capacity
        self.items: dict[str, Item] = {}
        self.orders: list[Order] = []

    def register(self, item: Item) -> None:
        if item.sku in self.items:
            raise KeyError(f"商品已存在: {item.sku}")
        self.items[item.sku] = item

    def used_capacity(self) -> int:
        return sum(item.quantity for item in self.items.values())

    def create_order(self, order_id: str, sku: str, count: int) -> Order:
        if sku not in self.items:
            raise KeyError(f"未知商品: {sku}")
        order = Order(order_id=order_id)
        order.add(self.items[sku], count)
        self.orders.append(order)
        return order

    def fulfil(self, order: Order) -> None:
        if order.status != "submitted":
            raise RuntimeError("订单未提交")
        if self.used_capacity() + sum(item.quantity for item in order.items) > self.capacity:
            raise RuntimeError("超出仓库容量")
        for item in order.items:
            source = self.items.get(item.sku)
            if source is None:
                raise KeyError(f"未知商品: {item.sku}")
            source.withdraw(item.quantity)
        order.status = "fulfilled"
