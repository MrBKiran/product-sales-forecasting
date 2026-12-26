"""How much to order for the next week. Every stock figure comes from the user."""
import math


def order(demand, on_hand, incoming, safety):
    if min(on_hand, incoming, safety) < 0:
        raise ValueError("Stock figures cannot be negative")
    # round first so floating-point dust such as 55.0000001 does not order an extra unit
    return max(0, math.ceil(round(demand + safety - on_hand - incoming, 6)))
