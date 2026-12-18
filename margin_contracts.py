"""Integer settlement for one complete customer billing period."""


def natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("contract values must be nonnegative integers")
    return value


def validate(plan):
    if type(plan) is int:
        natural(plan)
        return
    if not isinstance(plan, dict) or set(plan) != {"fee", "included", "tiers"}:
        raise ValueError("expected fee, included and tiers")
    natural(plan["fee"])
    natural(plan["included"])
    tiers = plan["tiers"]
    if not isinstance(tiers, list) or not tiers:
        raise ValueError("missing tiers")
    for index, tier in enumerate(tiers):
        if not isinstance(tier, dict) or set(tier) != {"units", "price"}:
            raise ValueError("expected tier units and price")
        natural(tier["price"])
        if index == len(tiers) - 1:
            if tier["units"] is not None:
                raise ValueError("last tier must be unlimited")
        elif not natural(tier["units"]):
            raise ValueError("empty tier")


def settle(plan, wins):
    natural(wins)
    validate(plan)
    if type(plan) is int:
        return wins * plan
    remaining = max(0, wins - plan["included"])
    total = plan["fee"]
    for tier in plan["tiers"]:
        width = tier["units"]
        billed = remaining if width is None else min(width, remaining)
        total += billed * tier["price"]
        remaining -= billed
        if not remaining:
            break
    return total


def target(cost, wins, margin):
    """Ceiling revenue and equivalent flat price to satisfy a margin floor."""
    if margin == 10000 and cost:
        return None, None
    divisor = max(1, 10000 - margin)
    revenue = max(1, (cost * 10000 + divisor - 1) // divisor)
    return revenue, (revenue + wins - 1) // wins if wins else None


def simulate(report, scenarios):
    """Reprice identical observed outcomes without changing the deployment gate."""
    if not isinstance(scenarios, dict) or not scenarios:
        raise ValueError("expected named scenarios")
    for name, plans in scenarios.items():
        if not name.strip() or not isinstance(plans, dict) or plans.keys() != report.keys():
            raise ValueError("every scenario must cover exactly the measured accounts")
        for account, plan in plans.items():
            row = report[account]
            candidate = row["candidate"]
            revenue = settle(plan, candidate["wins"])
            floor = row["minimum_revenue"]
            row.setdefault("scenarios", {})[name] = {
                "revenue": revenue,
                "profit": revenue - candidate["cost"],
                "meets_margin": floor is not None and revenue >= floor,
            }
