"""A tiny shopping cart: the code under test."""


class Cart:
    def __init__(self):
        self.items = {}

    def add(self, name, price, qty=1):
        if qty <= 0:
            raise ValueError("quantity must be positive")
        if price < 0:
            raise ValueError("price cannot be negative")
        current = self.items.get(name, (price, 0))[1]
        self.items[name] = (price, current + qty)

    def remove(self, name):
        if name not in self.items:
            raise KeyError(name)
        del self.items[name]

    def count(self):
        return sum(qty for _, qty in self.items.values())

    def subtotal(self):
        return sum(price * qty for price, qty in self.items.values())

    def total(self, coupon=None):
        amount = self.subtotal()
        if coupon == "SAVE10" and amount >= 50:
            amount = amount * 0.9
        if amount > 100:
            shipping = 0
        else:
            shipping = 5
        return round(amount + shipping, 2)
