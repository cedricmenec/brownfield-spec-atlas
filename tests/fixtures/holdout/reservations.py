def reserve(capacity, group_size, opens_at, now):
    if now < opens_at:
        return 425, capacity
    if group_size < 1:
        return 400, capacity
    if group_size > capacity:
        return 409, capacity
    return 201, capacity - group_size
