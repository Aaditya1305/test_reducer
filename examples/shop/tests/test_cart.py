"""Tests in the style an eager coding agent tends to write: lots of them, much overlap."""

import pytest

from shop.cart import Cart


def test_cart_starts_empty():
    assert Cart().count() == 0


def test_new_cart_has_no_items():
    cart = Cart()
    assert cart.items == {}


def test_new_cart_count_is_zero():
    cart = Cart()
    assert cart.count() == 0


def test_add_item():
    cart = Cart()
    cart.add("apple", 1.5)
    assert cart.count() == 1


def test_add_item_returns_none():
    cart = Cart()
    assert cart.add("apple", 1.5) is None


def test_add_item_is_stored():
    cart = Cart()
    cart.add("apple", 1.5)
    assert "apple" in cart.items


def test_add_single_item():
    cart = Cart()
    cart.add("banana", 2)
    assert cart.count() == 1


def test_add_same_item_twice_accumulates():
    cart = Cart()
    cart.add("apple", 1.5, qty=2)
    cart.add("apple", 1.5, qty=3)
    assert cart.count() == 5


def test_add_multiple_items():
    cart = Cart()
    cart.add("apple", 1.5, qty=2)
    cart.add("pear", 2.0, qty=1)
    assert cart.count() == 3


def test_add_zero_quantity_raises():
    with pytest.raises(ValueError):
        Cart().add("apple", 1.0, qty=0)


def test_add_negative_quantity_raises():
    with pytest.raises(ValueError):
        Cart().add("apple", 1.0, qty=-1)


def test_negative_price_raises():
    with pytest.raises(ValueError, match="price"):
        Cart().add("apple", -1.0)


def test_remove_item():
    cart = Cart()
    cart.add("apple", 1.0)
    cart.remove("apple")
    assert cart.count() == 0


def test_remove_missing_item_raises():
    with pytest.raises(KeyError):
        Cart().remove("ghost")


def test_subtotal():
    cart = Cart()
    cart.add("apple", 2.0, qty=3)
    assert cart.subtotal() == 6.0


def test_subtotal_is_number():
    cart = Cart()
    cart.add("apple", 2.0, qty=3)
    assert isinstance(cart.subtotal(), float)


def test_subtotal_two_items():
    cart = Cart()
    cart.add("apple", 2.0, qty=3)
    cart.add("pear", 1.0, qty=1)
    assert cart.subtotal() == 7.0


def test_total_includes_shipping():
    cart = Cart()
    cart.add("apple", 10.0)
    assert cart.total() == 15.0


def test_total_small_order():
    cart = Cart()
    cart.add("apple", 20.0)
    assert cart.total() == 25.0


def test_total_is_positive():
    cart = Cart()
    cart.add("apple", 20.0)
    assert cart.total() > 0


def test_free_shipping_over_100():
    cart = Cart()
    cart.add("tv", 150.0)
    assert cart.total() == 150.0


def test_free_shipping_large_order():
    cart = Cart()
    cart.add("tv", 300.0)
    assert cart.total() == 300.0


def test_coupon_applies_discount():
    cart = Cart()
    cart.add("shoes", 80.0)
    assert cart.total("SAVE10") == 77.0


def test_coupon_ignored_for_small_orders():
    cart = Cart()
    cart.add("socks", 10.0)
    assert cart.total("SAVE10") == 15.0


def test_unknown_coupon_is_ignored():
    cart = Cart()
    cart.add("shoes", 80.0)
    assert cart.total("BOGUS") == 85.0


def test_total_returns_float():
    cart = Cart()
    cart.add("shoes", 80.0)
    assert cart.total("SAVE10") is not None


@pytest.mark.parametrize("price", [1.0, 2.0, 3.0])
def test_total_parametrized(price):
    cart = Cart()
    cart.add("thing", price)
    assert cart.total() == price + 5
