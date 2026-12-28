<p><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/cover-phone-dark.png">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="docs/cover-phone-light.png">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/cover-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/cover-light.png">
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/cover-phone-dark.webp">
  <source media="(max-width: 600px)" srcset="docs/cover-phone-light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.webp">
  <img src="docs/cover-light.webp" width="100%" alt="Команда uvx ozon-parser «термокружка» раскрывается в таблицу: фото, название, цена по карте, зачёркнутая цена, остаток и рейтинг">
</picture></p>

<h1 align="center">Парсер Ozon в Excel</h1>

<p align="center">Одна команда собирает товары конкурентов с Ozon в таблицу, а завтра показывает, что у них изменилось.</p>

<p align="center">
<a href="#ustanovka"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/b-ustanovit-dark.png"><img src="docs/b-ustanovit-light.png" width="342" alt="Поставить за три шага"></picture></a>
<a href="examples/ozon-primer.xlsx"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/b-primer-dark.png"><img src="docs/b-primer-light.png" width="342" alt="Скачать пример таблицы"></picture></a>
</p>

<p><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/gde-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/gde-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/gde-dark.png">
  <img src="docs/gde-light.png" width="100%" alt="Работает на Windows, macOS и Linux. Файл открывается в Excel, Google Таблицах и LibreOffice">
</picture></p>

**Одной командой можно:**

- собрать 100 товаров из поиска, без браузера и прокси;
- выгрузить категорию, магазин или бренд по ссылке;
- сравнить со вчерашним днём: что подешевело, что закончилось;
- узнать цену без карты и продавца каждого товара.

```text
$ uvx ozon-parser "термокружка" -o ozon.xlsx

Ozon: поиск «термокружка»
  …
Готово: 100 товаров. Файл: C:\Users\anna\ozon.xlsx
```

Команду вводят в PowerShell на Windows или в «Терминале» на Mac.

<a name="izmeneniya"></a>
## <img src="docs/z-izm.png" width="30" align="absmiddle" alt=""> Что изменилось за день

Повторите команду завтра, и в файле появится лист «Изменения»:

<p><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/izmeneniya-phone-dark.png">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="docs/izmeneniya-phone-light.png">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/izmeneniya-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/izmeneniya-light.png">
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/izmeneniya-phone-dark.webp">
  <source media="(max-width: 600px)" srcset="docs/izmeneniya-phone-light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="docs/izmeneniya-dark.webp">
  <img src="docs/izmeneniya-light.webp" width="100%" alt="Что изменилось с 27 на 28 декабря: термокружка с крышкой подешевела на 15%, с 2 139 до 1 819 ₽, красная подорожала на 10%, одна закончилась, одна снова в наличии, одна новая в списке">
</picture></p>

<sub>Учебный пример: товары и цены выдуманы. <a href="examples/ozon-primer.xlsx">Скачать этот файл</a></sub>

<details>
<summary>Чтобы не запускать руками, поставьте команду в расписание</summary>

<br>

В восемь утра компьютер должен быть включён и не спать, а файл закрыт. За месяц уйдёт около 420 кредитов.

**Windows.** Откройте «Планировщик заданий», нажмите «Создать простую задачу», выберите «Ежедневно», 8:00, «Запустить программу» и заполните три поля:

| Поле | Что вписать |
|---|---|
| Программа или сценарий | `%USERPROFILE%\.local\bin\uvx.exe` |
| Добавить аргументы | `ozon-parser "термокружка" -o ozon.xlsx` |
| Рабочая папка | `%USERPROFILE%` |

Нажмите на задачу правой кнопкой и выберите «Выполнить». Файл `ozon.xlsx` появится в вашей папке пользователя. Если файла нет, перезагрузите компьютер и повторите.

**macOS и Linux.** Вставьте в терминал одну команду, сохранённый ключ она подставит сама:

```bash
(crontab -l 2>/dev/null; echo "0 8 * * * cd ~ && MPDATA_API_KEY=$MPDATA_API_KEY ~/.local/bin/uvx ozon-parser 'термокружка' -o ozon.xlsx") | crontab -
```

Файл будет в домашней папке. Чтобы отменить запуск, удалите эту строку в `crontab -e`.

</details>

<a name="ustanovka"></a>
## <img src="docs/z-ust.png" width="30" align="absmiddle" alt=""> Первая таблица за три шага

<p><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/shagi-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/shagi-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/shagi-dark.png">
  <img src="docs/shagi-light.png" width="100%" alt="Первая таблица за три шага: поставьте uv, сохраните ключ, соберите таблицу">
</picture></p>

Для второго шага нужен ключ. Данные даёт наш сервис mpdata. Бесплатно 1 000 кредитов в месяц, карта не нужна. Этого хватает примерно на 70 таблиц по 100 товаров.

### Windows

1. Откройте PowerShell и поставьте `uv`:

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

2. [Создайте ключ](https://app.mpdata.dev/keys?new=1&utm_source=github&utm_medium=readme&utm_content=ozon-parser) и сохраните его насовсем:

   ```powershell
   setx MPDATA_API_KEY "ваш ключ"
   ```

3. Откройте новое окно и соберите первую таблицу:

   ```powershell
   uvx ozon-parser "термокружка" -o ozon.xlsx
   ```

### macOS и Linux

1. Откройте «Терминал» и поставьте `uv`:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. [Создайте ключ](https://app.mpdata.dev/keys?new=1&utm_source=github&utm_medium=readme&utm_content=ozon-parser) и сохраните его насовсем. На macOS:

   ```bash
   echo 'export MPDATA_API_KEY="ваш ключ"' >> ~/.zshrc
   ```

   На Linux:

   ```bash
   echo 'export MPDATA_API_KEY="ваш ключ"' >> ~/.bashrc
   ```

3. Откройте новое окно и соберите первую таблицу:

   ```bash
   uvx ozon-parser "термокружка" -o ozon.xlsx
   ```

## <img src="docs/z-sob.png" width="30" align="absmiddle" alt=""> Что можно собрать

Дайте парсеру слова для поиска или ссылку:

<p><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/sobrat-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/sobrat-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/sobrat-dark.png">
  <img src="docs/sobrat-light.png" width="100%" alt="Парсеру можно дать слова для поиска, ссылку на категорию, магазин или бренд либо свой список артикулов">
</picture></p>

<details>
<summary>Команды, чтобы скопировать</summary>

<br>

| Что | Команда |
|---|---|
| Поиск | `uvx ozon-parser "термокружка 500 мл"` |
| Категория | `uvx ozon-parser https://www.ozon.ru/category/smartfony-15502/` |
| Магазин | `uvx ozon-parser https://www.ozon.ru/seller/tasty-coffee-50771/` |
| Бренд | `uvx ozon-parser https://www.ozon.ru/brand/pix-coffee-102064954/` |
| Свой список | `uvx ozon-parser 6216642010 1173395288` |

</details>

Ссылку копируйте из адресной строки браузера. По ней собирается обычный список, без фильтров, выбранных на сайте.

## <img src="docs/z-tab.png" width="30" align="absmiddle" alt=""> Что в таблице

<p><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/stroka-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/stroka-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/stroka-dark.png">
  <img src="docs/stroka-light.png" width="100%" alt="Одна строка таблицы: место 1, фото, термокружка автомобильная 400 мл, красная, цена по карте 789 ₽, зачёркнутая цена 1 698 ₽, остаток 66, примерно, рейтинг 4,1, 3 626 отзывов, доставка 30.12.2026. Параметр --full добавит цену без карты, бренд и продавца">
</picture></p>

| Столбец | Что в нём |
|---|---|
| Цена по карте | Крупная цена на Ozon, обычно она действует с картой Ozon Банка или банка-партнёра |
| Остаток | Примерное число, как его показывает Ozon |
| Не по запросу | Отметка у товаров, которые Ozon сам добавил в конец короткого списка |

Параметр `--full` добавит цену без карты, а ещё бренд и продавца:

```bash
uvx ozon-parser "термокружка" --limit 30 --full -o polnaya.xlsx
```

Цены, остатки и день доставки показаны для Москвы.

## <img src="docs/z-par.png" width="30" align="absmiddle" alt=""> Параметры

| Параметр | Что делает |
|---|---|
| `-o`, `--output` | Имя файла `.xlsx`. Без него составится из запроса |
| `-n`, `--limit` | Сколько товаров собрать, обычно 100 |
| `--full` | Добавить цену без карты, бренд и продавца |
| `--peek` | Показать один товар на экране, файл не писать |
| `-y`, `--yes` | Не спрашивать согласия на расход больше 100 кредитов |

Все параметры покажет `uvx ozon-parser --help`.

Файл с вашими листами или столбцами парсер не тронет и попросит другое имя.

## <img src="docs/z-cen.png" width="30" align="absmiddle" alt=""> Сколько уходит кредитов

До запуска программа скажет, сколько кредитов может уйти самое большее. Если больше 100, спросит согласия.

| Задача | Кредиты |
|---|---:|
| 100 товаров из поиска, категории, магазина или бренда, с фото | около 14, не больше 17 |
| То же с `--full` | около 314, не больше 317 |
| Один товар по ссылке | 3 |

Кредиты обновляются раз в месяц, дата видна в кабинете на странице «Оплата». Если нужно больше, есть [тарифы](https://mpdata.dev/pricing?utm_source=github&utm_medium=readme&utm_content=ozon-parser).

## <img src="docs/z-osh.png" width="30" align="absmiddle" alt=""> Если не получилось

Сначала обновите программу и повторите команду:

```bash
uvx ozon-parser@latest --version
```

Не помогло? Найдите в таблице то, что написано на экране.

| Что на экране | Что делать |
|---|---|
| «Чтобы их получить, нужен ключ mpdata» | Сохраните ключ, как в шаге 2, и откройте новое окно |
| «Ключ не подошёл» | Скопируйте его целиком или создайте новый |
| «Не хватило кредитов» | Уменьшите `--limit` или дождитесь новых |
| «Собрано не всё» | Причина написана ниже на экране. Прочитанное сохранено, повторите команду |
| «Не загрузились фото» | Цены и остатки на месте. За фото повторите команду позже |
| «Слишком много запросов» | Подождите, сколько написано. За отказ кредиты не списываются |
| «Файл открыт в Excel» | Закройте его и повторите |
| `uvx` не найден | Откройте новое окно терминала после установки `uv` |

Что-то не собралось? Напишите нам [на GitHub](https://github.com/mpdata-dev/ozon-parser/issues) или на [support@mpdata.dev](mailto:support@mpdata.dev). Ключ не присылайте.

<p><a href="https://github.com/mpdata-dev/ozon-wb-price-watch"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/dalshe-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/dalshe-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/dalshe-dark.png">
  <img src="docs/dalshe-light.png" width="100%" alt="Ещё один наш инструмент: цены в Telegram. Бот следит сам и напишет, когда товар подешевел или закончился">
</picture></a></p>

Лицензия [MIT](LICENSE). Чей код мы взяли, написано в [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>Ozon scraper: search results, categories, sellers and brands to Excel with photos, one command, no browser or proxies.</sub>
