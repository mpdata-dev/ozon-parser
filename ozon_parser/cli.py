"""The command ``ozon-parser``."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from .core.collect import collect, how_to_get_key
from .core.help import RussianCommand
from .core.run import Command, run, start
from .ozon import Ozon

_OZON = Ozon()
_EPILOG = f"""\b
Примеры:
  ozon-parser "термокружка" -o ozon.xlsx
  ozon-parser https://www.ozon.ru/seller/название-50771/ --limit 300
  ozon-parser "термокружка" --limit 30 --full

\b
Код выхода: 0 всё собрано, 1 собрано не всё или ничего, 2 ошибка в команде.

\b
{how_to_get_key(_OZON.command, "Чтобы получить данные, нужен")}
"""

app = typer.Typer(add_completion=False, rich_markup_mode=None, pretty_exceptions_enable=False)


def _show_version(is_asked: bool) -> None:
    if is_asked:
        typer.echo(version(_OZON.command))
        raise typer.Exit


@app.command(cls=RussianCommand, no_args_is_help=True, epilog=_EPILOG)
def main(
    what: Annotated[
        list[str],
        typer.Argument(
            metavar="ЧТО",
            show_default=False,
            help="Слова для поиска, ссылка на категорию, магазин или бренд Ozon. Либо одна или "
            "несколько ссылок на товары.",
        ),
    ],
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            metavar="ФАЙЛ",
            help="Куда записать. Без него имя составится из запроса. Если файл уже есть от такой "
            "же команды, в нём появится лист «Изменения».",
        ),
    ] = None,
    limit: Annotated[
        int | None,
        typer.Option(
            "--limit",
            "-n",
            min=1,
            metavar="ЧИСЛО",
            help="Сколько товаров собрать, по умолчанию 100. 100 товаров обойдутся примерно в "
            "14 кредитов.",
        ),
    ] = None,
    full: Annotated[
        bool,
        typer.Option(
            "--full",
            help="Открыть карточку каждого товара: цена для всех, бренд, продавец. "
            "3 кредита за товар.",
        ),
    ] = False,
    peek: Annotated[
        bool,
        typer.Option("--peek", help="Показать один товар на экране и ничего не записывать."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Не спрашивать согласия на расход больше 100 кредитов."),
    ] = False,
    _version: Annotated[
        bool,
        typer.Option(
            "--version", "-V", callback=_show_version, is_eager=True, help="Показать версию."
        ),
    ] = False,
) -> None:
    """Товары Ozon в Excel: цены, остатки, рейтинг и ссылки."""
    run(_OZON, Command(what, output, limit, peek, yes, full), collect)


def cli() -> NoReturn:
    """The entry point of the package."""
    start(app, _OZON.command)
