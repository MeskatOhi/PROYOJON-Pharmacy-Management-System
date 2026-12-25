"""Small integer currency calculations used by screens and reports."""


def line_total(unit_price, quantity):
    if unit_price < 0 or quantity < 0:
        raise ValueError("Price and quantity must be non-negative")
    return int(unit_price) * int(quantity)


def sale_total(items, discount=0):
    if discount < 0:
        raise ValueError("Discount must be non-negative")
    subtotal = sum(line_total(item["unit_price"], item["quantity"]) for item in items)
    if discount > subtotal:
        raise ValueError("Discount cannot exceed subtotal")
    return subtotal, subtotal - discount
