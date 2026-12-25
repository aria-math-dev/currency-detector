"""Numbers, prices and changing values as text for the screen."""

import math

MOMENTS = 40    # ticks a recording plays before it starts again
STEPS = 60      # ticks of history shown in the small price lines


def number(value, digits=6):
    """Format with a fixed count of meaningful digits and no exponent."""
    if value == 0:
        return "0"
    decimals = max(0, digits - 1 - math.floor(math.log10(abs(value))))
    text = f"{value:,.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def percent(value, decimals=4):
    return f"{value:+.{decimals}f}%".replace("-", "\u2212")


def fee_name(fee):
    if fee == 0:
        return "No fee"
    return number(fee * 100, 3) + "%"


def fee_words(fee):
    return "no fee" if fee == 0 else f"{fee_name(fee)} fee"


def colour(value):
    if value > 0:
        return "up"
    return "down"


def price(value):
    """Five meaningful digits, zeros kept, so a changing price does not jump about."""
    return f"{value:,.{max(0, 4 - math.floor(math.log10(value)))}f}"


def middle_price(quote):
    return (quote["bid"] + quote["ask"]) / 2


def turns(pieces, tag="div"):
    """Show several versions of one piece of the page in turn, one per tick.

    They are stacked in the same place. CSS makes number i visible at tick i.
    """
    if all(piece == pieces[0] for piece in pieces):
        return pieces[0]
    parts = "".join(f'<{tag} style="--i:{i}">{piece}</{tag}>' for i, piece in enumerate(pieces))
    return f'<{tag} class="turns">{parts}</{tag}>'


def price_turns(moments, place):
    """The price of one pair at every tick. It flashes green or red when it moves."""
    pieces = ""
    for i, quotes in enumerate(moments):
        quote = quotes[place]
        now, last = middle_price(quote), quote.get("last")
        change = day_change(quote)
        tone = colour(change) if change is not None else ""
        if last is not None and price(now) != price(last):
            tone += " rise" if now > last else " fall"
        if len(moments) == 1:
            return f'<span class="{tone}">{price(now)}</span>'
        pieces += f'<span class="{tone}" style="--i:{i}">{price(now)}</span>'
    return f'<span class="turns">{pieces}</span>'


def day_change(quote):
    """Percent change since the price 24 hours ago, or None if not known."""
    if "open" not in quote:
        return None
    return ((quote["bid"] + quote["ask"]) / 2 / quote["open"] - 1) * 100


def signed(value):
    return f"{value:+.6f}".replace("-", "\u2212")
