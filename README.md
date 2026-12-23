<a id="top"></a>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/invoice-maker/"><picture><source media="(max-width: 576px) and (prefers-color-scheme: light)" srcset="docs/look/compact-light.svg"><source media="(max-width: 576px)" srcset="docs/look/compact.svg"><source media="(prefers-color-scheme: light)" srcset="docs/look/cover-light.svg"><img src="docs/look/cover.svg" alt="Счета и акты. Документы из таблицы в PDF" width="100%"></picture></a>
</p>

<p align="center">
  <a href="#start"><img src="docs/look/open.svg" alt="Установка" height="42"></a> &nbsp;
  <a href="#usage"><img src="docs/look/start.svg" alt="Примеры" height="42"></a> &nbsp;
  <a href="#more"><img src="docs/look/all.svg" alt="Другие скрипты" height="42"></a>
</p>

<p align="center">
  <strong>Превращает таблицу заказов в готовые счета и акты в PDF.</strong>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/invoice-maker/actions/workflows/tests.yml"><img src="https://github.com/rnsnwk-afk/invoice-maker/actions/workflows/tests.yml/badge.svg" alt="Тесты"></a>
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&amp;logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/ReportLab-bd3951" alt="ReportLab">
  <img src="https://img.shields.io/badge/openpyxl-168457" alt="openpyxl">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT"></a>
</p>

<p align="center">
  <picture><source media="(prefers-color-scheme: light)" srcset="docs/look/flow-light.svg"><img src="docs/look/flow.svg" alt="Заполни таблицу · Укажи реквизиты · Получи PDF" width="100%"></picture>
</p>

<a id="demo"></a>

<p align="center">
  <img width="100%" src="docs/screen.webp" alt="Счёт на оплату и акт выполненных работ">
</p>

## <a><img src="docs/look/star.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Что умеет

- **Таблица CSV или Excel.** Строки с одним номером собираются в один документ.
- **Сумма прописью** в тенге, рублях или долларах, расчёт без ошибок округления.
- **Реквизиты один раз:** БИН/ИИН или ИНН, счёт, БИК, Кбе, КНП, логотип и подпись.
- **НДС** выделяется из суммы по вашей ставке или пишется «Без НДС».
- **Проверка до создания.** Ошибки в таблице показываются все сразу, с номерами строк.
- **Казахские буквы** и знак ₸ печатаются правильно, шрифт уже внутри.

<a id="start"></a>

## <a><img src="docs/look/terminal.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Установка

<p align="center">
  <picture><source media="(prefers-color-scheme: light)" srcset="docs/look/terminal-light.svg"><img src="docs/look/terminal.svg" alt="Как склонировать репозиторий" width="100%"></picture>
</p>

Нужен Python 3.12 или новее.

```bash
git clone https://github.com/rnsnwk-afk/invoice-maker
cd invoice-maker
pip install -r requirements.txt
```

<a id="usage"></a>

## <a><img src="docs/look/keys.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Как пользоваться

Скопируйте `seller.example.toml` в `seller.toml`, впишите реквизиты.

```bash
python invoice.py заказы.xlsx                     # счета
python invoice.py заказы.xlsx --kind both         # счета и акты
python invoice.py заказы.xlsx --only 2026-104 --force
```

Обязательные колонки: Номер, Клиент, Услуга, Количество, Цена. Можно добавить Дата, БИН, Адрес, Ед., Оплатить до. Пример лежит в `example/orders.csv`.

Акт сделан в простой форме. Если вашему бухгалтеру нужна утверждённая форма (в Казахстане Р-1), этот документ её не заменит.

## <a><img src="docs/look/check.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Тесты

```bash
python -m unittest discover -s tests
```

Шрифт [Onest](https://github.com/googlefonts/onest) распространяется по лицензии OFL, её текст в `fonts/OFL.txt`.

Лицензия MIT.

<p align="center">
  <img src="docs/look/line.svg" alt="" width="100%">
</p>

<details>

<summary><strong>Статистика проекта</strong></summary>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/invoice-maker/commits/main"><img src="https://img.shields.io/github/last-commit/rnsnwk-afk/invoice-maker?style=flat&amp;color=8961ed" alt="Последний коммит"></a>
  <a href="https://github.com/rnsnwk-afk/invoice-maker/stargazers"><img src="https://img.shields.io/github/stars/rnsnwk-afk/invoice-maker?style=flat&amp;color=8961ed" alt="Звёзды"></a>
  <a href="https://github.com/rnsnwk-afk/invoice-maker/forks"><img src="https://img.shields.io/github/forks/rnsnwk-afk/invoice-maker?style=flat&amp;color=8961ed" alt="Форки"></a>
  <a href="https://github.com/rnsnwk-afk/invoice-maker/issues"><img src="https://img.shields.io/github/issues/rnsnwk-afk/invoice-maker?style=flat&amp;color=8961ed" alt="Открытые задачи"></a>
  <a href="https://github.com/rnsnwk-afk/invoice-maker/"><img src="https://img.shields.io/github/repo-size/rnsnwk-afk/invoice-maker?style=flat&amp;color=8961ed" alt="Размер репозитория"></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/invoice-maker/graphs/contributors"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/chart-light.svg"><img src="docs/showcase/chart.svg" alt="Языки и коммиты проекта" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/invoice-maker/commits/main/"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/events-light.svg"><img src="docs/showcase/events.svg" alt="Коммиты за 30 дней" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/invoice-maker/commits/main/"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/grid-light.svg"><img src="docs/showcase/grid.svg" alt="Календарь коммитов" width="100%"></picture></a>
</p>

<p align="center">
  <sub>Графики на 23.12.2026 · <a href="docs/showcase/">Галерея оформления</a></sub>
</p>

</details>

<a id="more"></a>

<h3 align="center">Другие скрипты</h3>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/bank-report"><img src="docs/look/tile-bank-report.svg" alt="Отчёт по выписке" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/table-cleaner"><img src="docs/look/tile-table-cleaner.svg" alt="Чистые таблицы" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/photo-batch"><img src="docs/look/tile-photo-batch.svg" alt="Фото пачкой" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/backup-keeper"><img src="docs/look/tile-backup-keeper.svg" alt="Резервные копии" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/site-checker"><img src="docs/look/tile-site-checker.svg" alt="Проверка сайта" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/price-watch"><img src="docs/look/tile-price-watch.svg" alt="Слежение за ценами" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/file-tidy"><img src="docs/look/tile-file-tidy.svg" alt="Порядок в папке" width="114"></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/invoice-maker/">Страница проекта</a> &nbsp;·&nbsp; <a href="https://rnsnwk-afk.github.io/rnsnwk-afk/?category=scripts#catalog">Скрипты</a> &nbsp;·&nbsp; <a href="https://github.com/rnsnwk-afk/invoice-maker/discussions">Обсуждения</a> &nbsp;·&nbsp; <a href="https://github.com/rnsnwk-afk/invoice-maker/releases/tag/showcase-2026.12">Скачать оформление</a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk">Все проекты</a> · <a href="https://github.com/rnsnwk-afk/invoice-maker/issues">Сообщить об ошибке</a> · <a href="LICENSE">MIT</a>
</p>

<p align="center">
  <a href="#top"><picture><source media="(prefers-color-scheme: light)" srcset="docs/look/footer-light.svg"><img src="docs/look/footer.svg" alt="Наверх" width="100%"></picture></a>
</p>
