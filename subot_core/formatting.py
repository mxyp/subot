"""Text shared by every notification channel."""


def fmt_price(p):
    return str(int(p)) if p == int(p) else str(p)


def listing_text(item):
    """Return the subject, price, location and URL lines of a listing."""

    location = " ".join(
        x
        for x in [
            item["town"],
            f"({item['city']})" if item["city"] else "",
        ]
        if x
    )
    return "\n".join(
        x
        for x in [
            item["subject"],
            f"{fmt_price(item['price'])} \u20ac",
            location,
            item["url"],
        ]
        if x
    )
