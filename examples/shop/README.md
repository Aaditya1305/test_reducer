# Example: an over-tested shopping cart

`shop/cart.py` is about 30 lines. `tests/test_cart.py` has 29 tests written the way an eager coding agent
writes them: duplicates, `is not None` checks, the same assertion under three names.

```bash
pip install test-reducer   # or `pip install -e ../..` from a clone
cd examples/shop
test-reducer               # 29 → 7 tests, same mutation score and line coverage
test-reducer prune         # see the diff
test-reducer report -f agent
```
