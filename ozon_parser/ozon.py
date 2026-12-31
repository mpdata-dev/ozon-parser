"""Ozon: its links, its columns and what its lists do not say."""

from __future__ import annotations

import re
from datetime import date

from mpdata import Product

from .core import columns as shared
from .core.market import Column, HeaderColors, Kind, ListLink, Marketplace, Target

_CARD_PRICE = "Цена по карте, ₽"
_PRICE = "Цена для всех, ₽"
_NUMBER_AT_THE_END = r"(?:[^/]*-)?([1-9][0-9]*)(?:/|$)"


def _first_day(product: Product) -> date | None:
    return date.fromisoformat(product.first_day) if product.first_day else None


class Ozon(Marketplace):
    """The Ozon marketplace."""

    code = "ozon"
    title = "Ozon"
    command = "ozon-parser"
    host = re.compile(r"(?:www\.|m\.)?ozon\.ru")
    other_host = re.compile(r"(?:^|\.)(?:wildberries\.[a-z]{2,3}|wb\.ru)$")
    other_command = "wildberries-parser"
    product_path = re.compile("/product/" + _NUMBER_AT_THE_END)
    list_links = (
        ListLink(re.compile("/seller/" + _NUMBER_AT_THE_END), "seller_ids", "магазин"),
        ListLink(re.compile("/brand/" + _NUMBER_AT_THE_END), "brand_ids", "бренд"),
        ListLink(re.compile("/category/" + _NUMBER_AT_THE_END), "category_id", "категория"),
    )
    words_param = "text"
    link_examples = (
        "  https://www.ozon.ru/product/название-6216642010/\n"
        "  https://www.ozon.ru/seller/название-50771/\n"
        "  https://www.ozon.ru/brand/название-102064954/\n"
        "  https://www.ozon.ru/category/название-15502/"
    )
    columns = (
        *shared.PRODUCT,
        Column(_CARD_PRICE, Kind.MONEY, 14, lambda one: one.special_price),
        Column(_PRICE, Kind.MONEY, 14, lambda one: one.price),
        shared.OLD_PRICE,
        shared.PRICE_IS_FROM,
        *shared.STOCK,
        *shared.RATING,
        *shared.MAKERS,
        Column("Доставка", Kind.DATE, 12, _first_day),
        shared.not_by_query(title),
        shared.PAGE,
    )
    prices = {_CARD_PRICE: "по карте", _PRICE: "для всех"}
    rows_per_credit = 7
    most_rows = 9500
    price_in_list = False
    card_credits = 2
    header_colors = HeaderColors("#0B0D0C", "#4AF28A", "#4AF28A")
    gone_note = "Товар мог сместиться дальше по списку, это не значит, что его сняли с продажи"

    def price_note(self, target: Target, *, full: bool) -> str:
        """A list has the price with a card alone, a card of a product has both."""
        card = "«Цена по карте» действует с картой Ozon Банка или банка-партнёра"
        if full or target.product_ids:
            return card
        return f"{card}. Цену для всех, бренд и продавца добавит --full"
