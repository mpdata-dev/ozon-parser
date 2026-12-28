import pytest

from ozon_parser.core.market import UsageError
from ozon_parser.ozon import Ozon


@pytest.mark.parametrize(
    ("words", "search", "product_ids"),
    [
        (["термокружка"], {"query": "термокружка"}, ()),
        (["термокружка", "500", "мл"], {"query": "термокружка 500 мл"}, ()),
        (["https://www.ozon.ru/seller/tasty-coffee-50771/"], {"seller_ids": "50771"}, ()),
        (["ozon.ru/seller/50771/products/?miniapp=seller_50771"], {"seller_ids": "50771"}, ()),
        (["https://www.ozon.ru/brand/pix-coffee-102064954/"], {"brand_ids": "102064954"}, ()),
        (["https://www.ozon.ru/category/smartfony-15502/"], {"category_id": "15502"}, ()),
        (
            ["https://ozon.ru/search/?text=%D1%87%D0%B0%D0%B9&from_global=true"],
            {"query": "чай"},
            (),
        ),
        (["https://www.ozon.ru/seller/a-1/?text=чай"], {"query": "чай", "seller_ids": "1"}, ()),
        (["https://www.ozon.ru/product/xiaomi-18-pro-6216642010/?at=x"], {}, ("6216642010",)),
        (["6216642010", "https://ozon.ru/product/1173395288"], {}, ("6216642010", "1173395288")),
    ],
)
def test_target(words, search, product_ids):
    target = Ozon().target(words)
    assert (target.search, target.product_ids, target.ignored) == (search, product_ids, ())


def test_filters_of_a_link_that_are_not_applied_are_named():
    link = "https://www.ozon.ru/category/smartfony-15502/apple-26303000/?color=1&utm_source=x"
    assert Ozon().target([link]).ignored == ("color", "apple-26303000")


@pytest.mark.parametrize(
    ("words", "text"),
    [
        (["https://www.wildberries.ru/seller/592198"], "wildberries-parser"),
        (["https://www.ozon.ru/t/AbCdEf"], "Не вижу в ссылке номера"),
        (["https://ozon.ru/seller/a-1", "https://ozon.ru/seller/b-2"], "одна ссылка"),
        (["https://www.ozon.kz/seller/a-1"], "Подойдут такие"),
        (["https://ozon.ru.example.com/seller/a-1"], "не ссылка Ozon"),
        ([" "], "что искать"),
    ],
)
def test_wrong_target(words, text):
    with pytest.raises(UsageError, match=text):
        Ozon().target(words)
