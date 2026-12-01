import math


def optimize(p, monthly):
    # Follow the inventory convention in the professor's answer.
    factor = p['volume'] * (1 - p['turnover']) / (p['height'] * p['storage_share'] * p['utilization'])
    maximum = math.ceil(max(q for month, q in monthly) * factor / p['block'])
    results = []
    best_cost = float('inf')
    for blocks in range(maximum + 1):
        size = blocks * p['block']
        cost = size * (p['construction'] / p['life'] + p['fixed'])
        rows = []
        for month, q in monthly:
            area = q * factor
            private = min(size, area)
            rental = area - private
            share = private / area if area > 0 else 1
            cost += q * share * p['private_operating']
            cost += q * (1-share) * p['rental_handling']
            cost += q * (1-p['turnover']) * (1-share) * p['rental_storage']
            rows.append([month, area, private, rental])
        results.append([size, cost])
        if cost < best_cost:
            best_cost = cost
            best_size = size
            best_rows = rows
    return best_size, best_cost, best_rows, results


def cost_breakdown(p, monthly, size):
    """Annual cost components for a given private size (same as Excel cells E25:E29)."""
    factor = p['volume'] * (1 - p['turnover']) / (p['height'] * p['storage_share'] * p['utilization'])
    parts = {
        'Annual private operating cost': 0.0,
        'Annual Private fixed cost': size * p['fixed'],
        'Annual Fixed Amotization cost': size * p['construction'] / p['life'],
        'Annual Rental storage cost': 0.0,
        'Annual Rental handling cost': 0.0,
    }
    for month, q in monthly:
        area = q * factor
        share = min(size, area) / area if area > 0 else 1
        parts['Annual private operating cost'] += q * share * p['private_operating']
        parts['Annual Rental storage cost'] += q * (1 - p['turnover']) * (1 - share) * p['rental_storage']
        parts['Annual Rental handling cost'] += q * (1 - share) * p['rental_handling']
    return parts
