from collections import Counter


def analyze(events):
    counts = Counter()
    for event in events:
        if not isinstance(event, dict) or type(event.get("update_id")) is not int or event["update_id"] < 0:
            raise ValueError("Expected objects with non-negative integer update_id")
        counts[event["update_id"]] += 1

    ids = sorted(counts)
    rows = [("Unique updates", len(ids)), ("Extra deliveries", len(events) - len(ids))]
    for index, key in enumerate(ids):
        if index and key > ids[index - 1] + 1:
            rows.append(("Gap (inclusive)", f"{ids[index - 1] + 1} to {key - 1}"))
        if counts[key] > 1:
            rows.append((f"Update {key}", f"{counts[key]} deliveries"))
    return rows
