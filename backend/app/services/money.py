"""Formatting money in the active dataset's currency."""

from src.dataset_profile import Profile


def money(value: float, profile: Profile, lang: str = "en") -> str:
    """A short, readable amount: '₹7.03 Cr', '₹8.56 L', '$1.25M', '£45.6K', '€320'.

    Indian rupees use lakh (1,00,000) and crore (1,00,00,000); every other
    currency uses thousands (K), millions (M) and billions (B). In Hindi the
    rupee units are written out: '₹7.03 करोड़', '₹8.56 लाख'.
    """
    symbol = profile.currency_symbol
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    if profile.currency == "INR":
        crore, lakh = (" करोड़", " लाख") if lang == "hi" else (" Cr", " L")
        steps = [(1e7, 1e7, crore), (1e5, 1e5, lakh)]
    else:
        # Thousands start at 10,000 so that '£1,250' stays exact.
        steps = [(1e9, 1e9, "B"), (1e6, 1e6, "M"), (1e4, 1e3, "K")]
    for threshold, divisor, suffix in steps:
        if magnitude >= threshold:
            return f"{sign}{symbol}{magnitude / divisor:.2f}{suffix}"
    return f"{sign}{symbol}{magnitude:,.0f}"
