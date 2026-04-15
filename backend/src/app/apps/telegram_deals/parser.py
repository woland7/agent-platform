from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

from app.apps.telegram_deals.schemas import ParsedDealMessage, TelegramMessage


EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)
WHITESPACE_PATTERN = re.compile(r"\s+")
DISCOUNT_PATTERNS = [
    re.compile(r"\(\s*-\s*(\d{1,3})\s*%\s*\)", flags=re.IGNORECASE),
    re.compile(r"(?<!\w)-\s*(\d{1,3})\s*%", flags=re.IGNORECASE),
    re.compile(r"\b(\d{1,3})\s*%\s*(?:di\s+sconto|sconto|off|discount)\b", flags=re.IGNORECASE),
    re.compile(r"\bsconto\s+del\s+(\d{1,3})\s*%", flags=re.IGNORECASE),
    re.compile(r"\bdiscount\s+(\d{1,3})\s*%", flags=re.IGNORECASE),
]
PRICE_PATTERN = re.compile(
    r"(?P<currency>€|\$|£)\s?(?P<amount>\d+(?:[.,]\d{1,2})?)|"
    r"(?P<amount_after>\d+(?:[.,]\d{1,2})?)\s?(?P<currency_after>€|\$|£)",
    flags=re.IGNORECASE,
)
ORIGINAL_PRICE_PATTERN = re.compile(
    r"(?:instead\s+of|was|da|prima|anziche|original(?:ly)?|listino)\s*"
    r"(?:(€|\$|£)\s?(\d+(?:[.,]\d{1,2})?)|(\d+(?:[.,]\d{1,2})?)\s?(€|\$|£))",
    flags=re.IGNORECASE,
)
URL_PATTERN = re.compile(r"https?://[^\s)>\]]+", flags=re.IGNORECASE)
AMAZON_HOST_PATTERN = re.compile(r"(^|\.)amazon\.[a-z.]+$|(^|\.)amzn\.to$", flags=re.IGNORECASE)


def normalize_text(text: str) -> str:
    without_emoji = EMOJI_PATTERN.sub(" ", text)
    normalized = unicodedata.normalize("NFKC", without_emoji)
    return WHITESPACE_PATTERN.sub(" ", normalized).strip()


def build_telegram_message(index: int, raw_text: str, link: str | None = None) -> TelegramMessage | None:
    normalized_text = normalize_text(raw_text)
    if not normalized_text:
        return None
    return TelegramMessage(index=index, raw_text=raw_text, normalized_text=normalized_text, link=link)


def extract_discount(text: str) -> int | None:
    matches: list[int] = []
    for pattern in DISCOUNT_PATTERNS:
        for match in pattern.finditer(text):
            value = int(match.group(1))
            if 0 <= value <= 100:
                matches.append(value)
    if not matches:
        return None
    unique_values = set(matches)
    if len(unique_values) > 1:
        return None
    return unique_values.pop()


def extract_prices(text: str) -> tuple[str | None, str | None]:
    current_price = None
    original_price = None
    original_match = ORIGINAL_PRICE_PATTERN.search(text)
    if original_match:
        groups = original_match.groups()
        original_price = "".join(filter(None, [groups[0], groups[1]])) or "".join(filter(None, [groups[2], groups[3]]))
    prices: list[str] = []
    for match in PRICE_PATTERN.finditer(text):
        currency = match.group("currency") or match.group("currency_after") or ""
        amount = match.group("amount") or match.group("amount_after") or ""
        prices.append(f"{currency}{amount}".strip())
    if prices:
        current_price = prices[0]
        if original_price is None and len(prices) > 1:
            original_price = prices[1]
    return current_price, original_price


def extract_link(text: str) -> str | None:
    valid_urls: list[str] = []
    for match in URL_PATTERN.finditer(text):
        candidate = match.group(0).rstrip(".,;:")
        parsed = urlparse(candidate)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            continue
        valid_urls.append(candidate)
    if not valid_urls:
        return None
    amazon_urls = [
        url
        for url in valid_urls
        if AMAZON_HOST_PATTERN.search(urlparse(url).netloc.lower())
    ]
    return amazon_urls[0] if amazon_urls else valid_urls[0]


def build_parsed_deal(message: TelegramMessage) -> ParsedDealMessage | None:
    discount = extract_discount(message.normalized_text)
    if discount is None:
        return None
    price, original_price = extract_prices(message.normalized_text)
    link = message.link or extract_link(message.normalized_text)
    return ParsedDealMessage(
        index=message.index,
        text=message.normalized_text,
        discount_percent=discount,
        price=price,
        original_price=original_price,
        link=link,
    )
