import json
import os
import re
import subprocess
import sys
from datetime import datetime
from io import BytesIO
from pathlib import Path

import openpyxl
import pytest
import xlsxwriter
from conftest import cards, listing, problem
from PIL import Image
from typer.testing import CliRunner

from ozon_parser.cli import app
from ozon_parser.core import collect
from ozon_parser.core import run as run_module


def product(number, price=1000, **fields):
    return {
        "id": str(number),
        "title": f"Термокружка {number}",
        "url": f"https://www.ozon.ru/product/{number}/",
        "availability": "in_stock" if price else "sold_out",
        "special_price": price,
        "stock": 72,
        "stock_precision": "approximate",
        "unknown": {"price": "not_loaded"},
    } | fields


def run(*args):
    return CliRunner().invoke(app, list(args))


def rows(name, sheet="Товары"):
    header, *lines = openpyxl.load_workbook(name)[sheet].iter_rows(values_only=True)
    return [dict(zip(header, line, strict=True)) for line in lines]


def test_cells_have_types(api):
    api.will_answer(
        listing(
            product(
                6229033529,
                1890,
                title="=1+1 кружка «Ёж» 😀",
                old_price=15000,
                rating=4.9,
                delivery=[{"text": "Завтра", "date": "2026-12-18"}],
            )
        )
    )
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 0, result.output

    sheet = openpyxl.load_workbook("ozon.xlsx")["Товары"]
    assert sheet.freeze_panes == "D2"
    cells = dict(zip([cell.value for cell in sheet[1]], sheet[2], strict=True))
    assert {title: (cell.value, cell.data_type) for title, cell in cells.items()} == {
        "Место": (1, "n"),
        "Артикул": (6229033529, "n"),
        "Название": ("=1+1 кружка «Ёж» 😀", "s"),
        "Цена по карте, ₽": (1890, "n"),
        "Зачёркнутая цена, ₽": (15000, "n"),
        "Наличие": ("в наличии", "s"),
        "Остаток": (72, "n"),
        "Точность остатка": ("примерно", "s"),
        "Рейтинг": (4.9, "n"),
        "Доставка": (datetime(2026, 12, 18), "d"),
        "Ссылка": ("https://www.ozon.ru/product/6229033529/", "s"),
    }
    assert cells["Ссылка"].hyperlink.target == "https://www.ozon.ru/product/6229033529/"


def test_text_is_cut_at_the_limit_of_excel(api):
    # An emoji is two UTF-16 units; an odd limit would split the last one
    api.will_answer(listing(product(11111, title="😀" * 20_000)))
    run("термокружка", "-o", "ozon.xlsx")
    assert rows("ozon.xlsx")[0]["Название"] == "😀" * 16_383


def test_second_run_shows_changes(api):
    api.will_answer(
        listing(product(11111, 1000), product(22222, 500), product(33333, 700), product(44444, 90))
    )
    first = run("термокружка", "-o", "ozon.xlsx")
    assert "Изменения" not in openpyxl.load_workbook("ozon.xlsx").sheetnames
    assert "появится лист «Изменения»" in first.output

    api.will_answer(
        listing(product(11111, 800), product(22222, 500), product(33333, None), product(55555, 60))
    )
    second = run("термокружка", "-o", "ozon.xlsx")
    assert "подешевели: 1, закончились: 1, новые: 1, пропали: 1" in second.output
    assert "Подробно на листе «Изменения»" in second.output
    assert openpyxl.load_workbook("ozon.xlsx").active.title == "Изменения"
    changes = rows("ozon.xlsx", "Изменения")
    assert [(one["Артикул"], one["Что изменилось"]) for one in changes] == [
        (11111, "Подешевел"),
        (33333, "Закончился"),
        (55555, "Новый"),
        (44444, "Пропал"),
    ]
    assert (changes[0]["Разница, ₽"], changes[0]["Разница, %"]) == (-200, -0.2)


def test_products_below_the_shorter_list_are_not_new_or_gone(api):
    more = {"reason": "not_loaded", "cursor": "next"}
    api.will_answer(listing(product(11111), product(22222), **more))
    run("термокружка", "--limit", "2", "-o", "ozon.xlsx")
    api.will_answer(listing(product(11111), product(33333), product(44444), **more))
    result = run("термокружка", "--limit", "3", "-o", "ozon.xlsx")
    assert "новые в списке: 1, выпали из списка: 1" in result.output
    assert "Готово: 3 товара" in result.output, "as many as asked is everything"
    assert "Это первые 3, дальше есть ещё" in result.output


@pytest.mark.parametrize(
    ("answer", "text"),
    [
        (listing(), "Ничего не нашлось"),
        (listing(reason="failed"), "не отдал ни одного товара"),
        (problem(401, "unauthorized"), "Ключ не подошёл"),
        (problem(402, "insufficient_credits", credits_required=1), "Не хватило кредитов"),
        (problem(429, "rate_limited", retry_after_seconds=300), "Подождите 300 с"),
        (problem(500, "internal_error"), "сейчас не отвечает"),
    ],
)
def test_no_products_is_a_failure(api, answer, text):
    api.will_answer(answer)
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert text in result.output
    assert "Готово" not in result.output
    assert not Path("ozon.xlsx").exists()


def test_a_short_limit_is_waited_out(api):
    api.will_answer(problem(429, "rate_limited", retry_after_seconds=1), listing(product(11111)))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 0
    assert "Слишком частые запросы, повтор через" in result.output


def test_without_a_key_it_says_where_to_get_one(api, monkeypatch):
    monkeypatch.delenv("MPDATA_API_KEY")
    api.will_answer(problem(401, "unauthorized"))
    result = run("термокружка")
    assert result.exit_code == 1
    assert "Данные даёт MPData. Есть бесплатный тариф, без карты." in result.output
    assert "https://app.mpdata.dev/keys" in result.output


def test_a_run_that_stopped_halfway_keeps_the_whole_file(api):
    api.will_answer(listing(product(11111, 1000), product(22222, 500)))
    run("термокружка", "-o", "ozon.xlsx")
    whole = Path("ozon.xlsx").read_bytes()

    api.will_answer(
        listing(product(11111, 800), reason="not_loaded", cursor="next"),
        problem(402, "insufficient_credits", credits_required=1),
    )
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "Собрано не всё: 1 товар" in result.output
    assert str(Path("ozon-неполный.xlsx").resolve()) in result.output
    assert result.output.index("Не хватило кредитов") < result.output.index("«Цена по карте»")
    assert Path("ozon.xlsx").read_bytes() == whole
    assert [one["Артикул"] for one in rows("ozon-неполный.xlsx")] == [11111]


def test_full_names_the_cost_first_and_adds_the_price_for_everyone(api):
    card = {
        "id": "11111",
        "price": 1100,
        "special_price": 990,
        "seller": {"id": "1", "name": "Лавка"},
    }
    api.will_answer(
        listing(product(11111, 1000), product(22222, 500)), cards(card, missing=["22222"])
    )
    result = run("термокружка", "--limit", "2", "--full", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "Остались без цены для всех: 22222" in result.output
    assert "кредит" not in result.output, "a small run says nothing of its cost"
    first, second = rows("ozon.xlsx")
    assert (first["Цена для всех, ₽"], first["Цена по карте, ₽"]) == (1100, 990)
    assert (first["Название"], first["Продавец"]) == ("Термокружка 11111", "Лавка")
    assert (second["Цена для всех, ₽"], second["Цена по карте, ₽"]) == (None, 500)


def test_a_card_that_could_not_be_read_is_a_failure(api):
    api.will_answer(
        listing(product(11111), product(22222)),
        cards(product(11111), missing=["22222"], code="internal_error"),
    )
    result = run("термокружка", "--full", "--yes", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "22222. Ozon не ответил" in result.output
    assert len(rows("ozon-неполный.xlsx")) == 2


def test_an_answer_that_was_paid_for_and_lost(api):
    damaged = cards(product(11111))
    del damaged["not_read"]
    numbers = range(11111, 11121)
    api.will_answer(listing(*[product(one) for one in numbers]), damaged)
    result = run("термокружка", "--full", "--yes", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "не удалось прочитать, но списано 2 кредита" in result.output
    assert "Потрачено: 3 кредита" in result.output
    assert len(api.asked) == 2, "the next cards could be paid for and lost too"
    assert len(rows("ozon-неполный.xlsx")) == 10


def test_lost_rows_are_a_failure(api):
    api.will_answer(listing(product(11111), reason="failed"))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "не все строки" in result.output
    assert "Готово" not in result.output


def test_products_that_ozon_added_itself_are_marked(api):
    api.will_answer(
        listing(product(11111, matches_query=True), product(22222, matches_query=False))
    )
    result = run("термокружка", "-o", "ozon.xlsx")
    assert "1 товар не по запросу" in result.output
    assert [one["Не по запросу"] for one in rows("ozon.xlsx")] == [None, "добавил Ozon"]


def _own_table(path):
    with xlsxwriter.Workbook(path) as book:
        book.add_worksheet("Мои закупки").write(0, 0, "Важное")


def _column_added(path):
    run("термокружка", "-o", path)
    book = openpyxl.load_workbook(path)
    book["Товары"].cell(1, book["Товары"].max_column + 1, "Моя заметка")
    book.save(path)


@pytest.mark.parametrize(
    ("make", "text"),
    [
        (_own_table, "не таблица этого парсера"),
        (lambda path: run("чайник", "-o", path), "другой сбор: поиск «чайник»"),
        (
            lambda path: Path(path).write_text("не Excel", encoding="utf-8"),
            "не таблица этого парсера",
        ),
        (_column_added, "ваши столбцы: Моя заметка"),
    ],
)
def test_a_file_with_something_else_is_not_touched(api, make, text):
    api.will_answer(listing(product(11111)))
    make("my.xlsx")
    before, asked = Path("my.xlsx").read_bytes(), len(api.asked)
    result = run("термокружка", "-o", "my.xlsx")
    assert result.exit_code == 2
    assert text in result.output
    assert Path("my.xlsx").read_bytes() == before
    assert len(api.asked) == asked, "a credit was spent on a file that cannot be written"


def test_a_failed_write_leaves_the_old_file(api, monkeypatch):
    api.will_answer(listing(product(11111)))
    run("термокружка", "-o", "ozon.xlsx")
    before = Path("ozon.xlsx").read_bytes()

    def fail(self):
        raise OSError("disk full")

    monkeypatch.setattr(xlsxwriter.Workbook, "close", fail)
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert "disk full" in result.output
    assert Path("ozon.xlsx").read_bytes() == before
    assert os.listdir() == ["ozon.xlsx"]


def test_output_in_the_old_code_page_of_windows(api):
    api.will_answer(listing(product(11111)))
    program = "from ozon_parser.cli import cli; cli()"
    result = subprocess.run(
        [sys.executable, "-c", program, "термокружка", "--peek"],
        capture_output=True,
        env=os.environ | {"PYTHONIOENCODING": "cp1252"},
        check=True,
    )
    assert json.loads(result.stdout)["Цена по карте, ₽"] == 1000


def full_card(number, price, special):
    return product(number, special) | {"price": price, "unknown": {}}


def full_run(api, *products):
    api.will_answer(listing(*[product(one["id"]) for one in products]), cards(*products))
    return run("термокружка", "--full", "--yes", "-o", "ozon.xlsx")


def test_each_kind_of_price_is_compared_with_itself(api):
    full_run(api, full_card(11111, 1100, 990), full_card(22222, 500, 480))
    result = full_run(api, full_card(11111, 1500, 990), full_card(22222, 450, 490))
    assert "подешевели: 1, подорожали: 2" in result.output
    changes = rows("ozon.xlsx", "Изменения")
    assert {
        (one["Артикул"], one["Какая цена"], one["Было, ₽"], one["Стало, ₽"]) for one in changes
    } == {
        (11111, "для всех", 1100, 1500),
        (22222, "для всех", 500, 450),
        (22222, "по карте", 480, 490),
    }


def test_nothing_changed_is_said_only_of_prices_that_were_compared(api):
    same = full_card(11111, 1100, 990)
    api.will_answer(listing(product(11111, 990)))
    run("термокружка", "-o", "ozon.xlsx")
    first_full = full_run(api, same)
    assert "не изменились" not in first_full.output
    assert "Не с чем сравнить цену: для всех (товаров: 1)" in first_full.output
    second_full = full_run(api, same)
    assert "цены и список товаров не изменились" in second_full.output


@pytest.mark.parametrize(
    ("status", "said"),
    [
        ("not_delivered", "Не доставляют"),
        ("not_for_sale", "Снят с продажи"),
        ("sold_out", "Закончился"),
    ],
)
def test_a_product_that_left_the_sale(api, status, said):
    api.will_answer(listing(product(11111, 1000)))
    run("термокружка", "-o", "ozon.xlsx")
    left = product(11111, None, availability=status) | {"price": 1300, "unknown": {}}
    api.will_answer(listing(left))
    run("термокружка", "-o", "ozon.xlsx")
    [change] = rows("ozon.xlsx", "Изменения")
    assert (change["Что изменилось"], change["Какая цена"], change["Было, ₽"]) == (
        said,
        "по карте",
        1000,
    )
    assert "Стало, ₽" not in change, "the new price is of another kind"


FAILED = {"special_price": None, "unknown": {"price": "failed"}}


@pytest.mark.parametrize("unread", [1, 3])
def test_unread_prices_are_named(api, unread):
    api.will_answer(listing(product(11111), product(22222), product(33333)))
    run("термокружка", "-o", "ozon.xlsx")
    whole = Path("ozon.xlsx").read_bytes()
    numbers = (11111, 22222, 33333)
    api.will_answer(
        listing(
            *[product(one, **(FAILED if at < unread else {})) for at, one in enumerate(numbers)]
        )
    )
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert f"Цены не прочитались у {unread} товар" in result.output
    assert "11111" in result.output
    assert "Готово" not in result.output and "весь список" not in result.output
    assert Path("ozon.xlsx").read_bytes() == whole
    assert len(rows("ozon-неполный.xlsx")) == 3


def test_a_sold_out_product_without_a_price_is_read(api):
    api.will_answer(listing(product(11111), product(22222, None)))
    assert run("термокружка", "-o", "ozon.xlsx").exit_code == 0


@pytest.mark.parametrize(
    ("reason", "text", "name"),
    [
        ("reordered", "часть могла выпасть", "ozon-неполный.xlsx"),
        ("not_shown", "дальше не показывает. Сузьте запрос", "ozon.xlsx"),
    ],
)
def test_a_list_that_is_not_whole_is_not_ready(api, reason, text, name):
    api.will_answer(listing(product(11111), product(22222), reason=reason))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 1
    assert text in result.output
    assert "Готово" not in result.output
    assert len(rows(name)) == 2


def test_a_shorter_run_does_not_replace_the_table(api):
    api.will_answer(listing(product(11111), product(22222), product(33333)))
    run("термокружка", "-o", "ozon.xlsx")
    whole = Path("ozon.xlsx").read_bytes()
    api.will_answer(listing(product(11111), reason="not_loaded", cursor="next"))
    result = run("термокружка", "--limit", "1", "-o", "ozon.xlsx")
    assert "таблица полнее, она останется" in result.output
    assert Path("ozon.xlsx").read_bytes() == whole
    assert len(rows("ozon-первые-1.xlsx")) == 1


def test_a_run_without_cards_does_not_replace_the_one_with_them(api):
    full_run(api, full_card(11111, 1100, 990))
    whole = Path("ozon.xlsx").read_bytes()
    api.will_answer(listing(product(11111, 990)))
    run("термокружка", "-o", "ozon.xlsx")
    assert Path("ozon.xlsx").read_bytes() == whole
    assert "Цена для всех, ₽" not in rows("ozon-без-карточек.xlsx")[0]


def test_a_second_failure_keeps_the_first_file(api):
    Path("ozon-неполный.xlsx").write_text("мой файл", encoding="utf-8")
    api.will_answer(listing(product(11111), reason="failed"))
    run("термокружка", "-o", "ozon.xlsx")
    assert Path("ozon-неполный.xlsx").read_text(encoding="utf-8") == "мой файл"
    assert len(rows("ozon-неполный-2.xlsx")) == 1


@pytest.mark.parametrize(
    ("args", "is_person", "reply", "code"),
    [
        (["--full"], True, "нет", 2),
        (["--full"], True, "", 2),
        (["--full"], True, "да", 0),
        (["--full"], False, "да", 2),
        (["--full", "--yes"], False, "", 0),
        (["--limit", "600"], False, "", 0),
    ],
)
def test_a_large_cost_needs_consent(api, monkeypatch, args, is_person, reply, code):
    monkeypatch.setattr(run_module, "_is_person_here", lambda: is_person)
    card = full_card(11111, 1100, 990)
    api.will_answer(listing(product(11111)), cards(card))
    result = CliRunner().invoke(app, ["термокружка", "-o", "ozon.xlsx", *args], input=reply + "\n")
    assert result.exit_code == code, result.output
    is_large = "--full" in args
    assert ("до 217 кредитов" in result.output) == is_large
    assert ("Потрачено: " in result.output) == (is_large and code == 0)
    assert bool(api.asked) == (code == 0), "nothing is spent without consent"


def _edit(change):
    def edited(path):
        run("термокружка", "-o", path)
        book = openpyxl.load_workbook(path)
        change(book["Товары"])
        book.save(path)

    return edited


@pytest.mark.parametrize(
    ("change", "text"),
    [
        (lambda sheet: sheet.delete_cols(2), "нет столбца «Артикул»"),
        (
            lambda sheet: sheet.cell(2, 4, "634 руб"),
            "в строке 2 «Цена по карте, ₽» не число: 634 руб",
        ),
        (lambda sheet: sheet.append([None, "Итого", None, 3170]), "вместо артикула «Итого»"),
        (lambda sheet: sheet.append(["Итого", None, None, 3170]), "вместо артикула «пусто»"),
    ],
)
def test_an_edited_table_is_checked_before_a_credit_is_spent(api, change, text):
    api.will_answer(listing(product(11111)))
    _edit(change)("my.xlsx")
    before, asked = Path("my.xlsx").read_bytes(), len(api.asked)
    result = run("термокружка", "-o", "my.xlsx")
    assert result.exit_code == 2
    assert text in result.output
    assert Path("my.xlsx").read_bytes() == before
    assert len(api.asked) == asked


@pytest.mark.parametrize(
    ("system", "shell", "command"),
    [
        ("nt", "", 'setx MPDATA_API_KEY "ваш ключ"'),
        ("posix", "/bin/zsh", "echo 'export MPDATA_API_KEY=\"ваш ключ\"' >> ~/.zshrc"),
        ("posix", "/bin/bash", "echo 'export MPDATA_API_KEY=\"ваш ключ\"' >> ~/.bashrc"),
    ],
)
def test_the_key_is_kept_for_the_next_day(monkeypatch, system, shell, command):
    readme = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    assert command in readme
    with monkeypatch.context() as patch:
        patch.setenv("SHELL", shell)
        patch.setattr(collect.os, "name", system)
        text = collect.how_to_get_key("ozon-parser", "Нужен")
    assert command in text


def test_help_has_no_english_words():
    text = CliRunner().invoke(app, ["--help"], prog_name="ozon-parser").output
    text = re.sub(r"https?://\S+|echo .*|setx .*|--?[a-zA-Z]+|\S+\.xlsx|ozon-parser", " ", text)
    assert set(re.findall(r"[A-Za-z]\w+", text)) == {"Ozon", "Excel", "MPData"}
    assert "ЧТО" in text and "ФАЙЛ" in text and "ЧИСЛО" in text


@pytest.mark.parametrize(
    ("args", "text"),
    [
        (["чай", "--limt", "5"], "Нет параметра --limt. Может быть, --limit?"),
        (["чай", "--limit", "много"], "Не подходит значение --limit"),
        (["чай", "--limit"], "После --limit нужно значение"),
    ],
)
def test_a_mistake_in_the_options_is_explained_in_russian(monkeypatch, capsys, args, text):
    monkeypatch.setattr(sys, "argv", ["ozon-parser", *args])
    monkeypatch.setattr(run_module, "_utf8_when_piped", lambda: None)
    with pytest.raises(SystemExit) as stop:
        run_module.start(app, "ozon-parser")
    assert stop.value.code == 2
    assert text in capsys.readouterr().err


def pictures(name, sheet="Товары"):
    return openpyxl.load_workbook(name)[sheet]._images


@pytest.fixture
def photo_host(monkeypatch):
    """Stands in for the servers with photos: gives WebP by the address, None fails."""
    out = BytesIO()
    Image.new("RGB", (200, 267), "red").save(out, "WEBP")
    answers = {}

    def urlopen(address, timeout):
        body = answers.get(address, out.getvalue())
        if body is None:
            raise TimeoutError
        return BytesIO(body)

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return answers


def photo(number):
    return {
        "image_urls": [f"https://ir.ozone.ru/s3/multimedia-1-a/{number}.jpg", "https://x/2.jpg"]
    }


def test_photos_stand_in_their_rows(api, photo_host):
    photo_host["https://ir.ozone.ru/s3/multimedia-1-a/wc200/22222.jpg"] = None
    photo_host["https://ir.ozone.ru/s3/multimedia-1-a/wc200/33333.jpg"] = b"not a picture"
    goods = [product(n, **photo(n)) for n in (11111, 22222, 33333, 44444)]
    api.will_answer(listing(*goods, product(55555)))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 0, result.output
    assert [one.anchor._from.row for one in pictures("ozon.xlsx")] == [1, 4]
    assert [one["Артикул"] for one in rows("ozon.xlsx")] == [11111, 22222, 33333, 44444, 55555]
    assert "Не загрузились фото: 2" in result.output


def test_without_a_single_photo_the_table_is_whole(api, photo_host, monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: BytesIO(b""))
    api.will_answer(listing(product(11111, **photo(11111))))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert result.exit_code == 0, result.output
    assert "Фото" not in rows("ozon.xlsx")[0]


def test_the_sheet_of_changes_has_photos_too(api, photo_host):
    api.will_answer(listing(product(11111, 1000, **photo(11111)), product(22222, **photo(22222))))
    run("термокружка", "-o", "ozon.xlsx")
    api.will_answer(listing(product(11111, 800, **photo(11111))))
    result = run("термокружка", "-o", "ozon.xlsx")
    assert "подешевели: 1, пропали: 1" in result.output
    assert [one.anchor._from.row for one in pictures("ozon.xlsx", "Изменения")] == [1]


def test_photos_of_a_hundred_products_take_little_room(api, photo_host):
    noise = Image.effect_noise((200, 267), 60).convert("RGB")
    out = BytesIO()
    noise.save(out, "WEBP")
    numbers = range(10_000, 10_100)
    for n in numbers:
        photo_host[f"https://ir.ozone.ru/s3/multimedia-1-a/wc200/{n}.jpg"] = out.getvalue()
    api.will_answer(listing(*[product(n, **photo(n)) for n in numbers]))
    run("термокружка", "-o", "ozon.xlsx")
    assert len(pictures("ozon.xlsx")) == 100
    assert os.path.getsize("ozon.xlsx") < 1_500_000


@pytest.mark.parametrize(
    "count, args, cost",
    [(1, [], ""), (150, [], ", до 112 кредитов"), (30, ["--full"], ", до 324 кредитов")],
)
def test_the_hint_about_more_names_only_a_large_cost(api, count, args, cost):
    products = [product(number) for number in range(10001, 10001 + count)]
    found = listing(*products, reason="limit_reached", cursor="next")
    api.will_answer(found, cards(*[one | {"price": 1100} for one in products]))
    result = run("термокружка", "--limit", str(count), "-o", "ozon.xlsx", *args)
    assert result.exit_code == 0, result.output
    text = " ".join(result.output.split())
    assert f"Больше: --limit {count * 5}{cost}" in text
    assert ("кредит" in text) == bool(cost or args)


@pytest.mark.parametrize(
    "answer, spent",
    [
        (listing(), "1 кредит, осталось 900"),
        (problem(402, "insufficient_credits", credits_required=1), "0 кредитов"),
    ],
)
def test_a_large_run_without_products_still_says_what_it_cost(api, answer, spent):
    api.will_answer(answer)
    result = run("термокружка", "--full", "--yes", "-o", "ozon.xlsx")
    assert result.exit_code == 1, result.output
    assert f"Потрачено: {spent}" in result.output


def test_peek_reads_only_the_first_of_the_products(api):
    api.will_answer(cards(product(10001) | {"price": 1100}))
    result = run(*[str(number) for number in range(10001, 10102)], "--peek")
    assert result.exit_code == 0, result.output
    [(path, params)] = api.asked
    assert "10001" in f"{path} {params}" and "10002" not in f"{path} {params}"
