def place_order(stock, sku, quantity, authenticated):
    if not authenticated:
        return 401, None
    if quantity <= 0 or stock.get(sku, 0) < quantity:
        return 409, None
    stock[sku] -= quantity
    return 201, {"sku": sku, "quantity": quantity, "state": "placed"}


def cancel_order(stock, order, owner):
    if not owner:
        return 403
    if order["state"] != "placed":
        return 409
    stock[order["sku"]] += order["quantity"]
    order["state"] = "cancelled"
    return 204


def payment_webhook(event, order):
    if event == "refund.succeeded" and order["state"] == "cancelled":
        order["state"] = "refunded"
        return 204
    return 409
