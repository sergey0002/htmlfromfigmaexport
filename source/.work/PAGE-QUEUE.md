# Очередь страниц

<!-- QUEUE:BEGIN v1 -->
## meta
| key | value |
| --- | --- |
| schema_version | 1 |
| source_snapshot | a40623e4c0fbf2a9dbc65572542ae7ca82439b289772fe84245a859f3ad49bd0 |
| source_policy | source-v2 |
| discovery_status | confirmed |
| confirmation_reason | Прямое исследование source/index.html, source/src/main.tsx, source/src/App.tsx и source/src/index.css подтвердило единственную страницу Акции и выгода без клиентского роутера |
| check_policy | standard-v1 |
| legacy_review | not_applicable |
| legacy_review_reason |  |

## pages
| id | title | reference_route | output | confirmation | required | work_status | evidence | optional_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| actions | Акции и выгода — Энергомонтаж | / | index.html | confirmed | true | built | source/index.html + source/src/main.tsx + source/src/App.tsx |  |

## aliases
| page_id | reference_route | purpose | evidence |
| --- | --- | --- | --- |

## states
| page_id | state_id | required | viewports | scenario |
| --- | --- | --- | --- | --- |
| actions | menu-open | true | 390x844,768x1024 | scenarios/actions.json |
| actions | menu-close | true | 390x844,768x1024 | scenarios/actions.json |
| actions | slide-2-next | true | 390x844,768x1024,1440x900 | scenarios/actions.json |
| actions | slide-3-dot | true | 390x844,768x1024,1440x900 | scenarios/actions.json |
| actions | slide-4-announcement | true | 390x844,768x1024,1440x900 | scenarios/actions.json |
| actions | slide-5-prev | true | 390x844,768x1024,1440x900 | scenarios/actions.json |
| actions | slide-cta-anchor | true | 390x844,768x1024,1440x900 | scenarios/actions.json |

## resources
| id | scope | location | required | status | evidence |
| --- | --- | --- | --- | --- | --- |
| logo-svg | global | assets/images/logo.svg | true | available | source/public/assets/logo.svg |
| favicon-png | global | assets/images/favicon.png | true | available | source/.figma/image/favicon.png |
| fonts-css | global | assets/css/fonts.css | true | available | Локальные WOFF2 Exo 2 из пакета @fontsource/exo-2@5.2.5 вместо внешнего Google Fonts import в source/src/index.css:1 |
| style-css | global | assets/css/style.css | true | available | Стили макета из source/src/index.css и базовый слой Tailwind v4 |
| app-js | global | assets/js/app.js | true | available | Ванильная реализация мобильного меню и промо-слайдера из source/src/App.tsx |
| robots-txt | global | robots.txt | true | available | Правило Disallow / из source/index.html meta robots noindex, nofollow и source/.figma/make/site.json |
| icon-tg-header | global | https://em-nsk.ru/images/icons/tg.svg | false | unknown | source/src/App.tsx:249 и 277 внешняя иконка соцсети вне локального экспорта |
| icon-max-header | global | https://em-nsk.ru/images/icons/mlogo.png | false | unknown | source/src/App.tsx:252 и 280 внешняя иконка соцсети вне локального экспорта |
| icon-vk-footer | global | https://em-nsk.ru/images/icons/vk.svg | false | unknown | source/src/App.tsx:332 внешняя иконка соцсети вне локального экспорта |
| icon-tg-footer | global | https://em-nsk.ru/images/icons/tg-2.svg | false | unknown | source/src/App.tsx:335 внешняя иконка соцсети вне локального экспорта |
| icon-ok-footer | global | https://em-nsk.ru/images/icons/ok.svg | false | unknown | source/src/App.tsx:338 внешняя иконка соцсети вне локального экспорта |
| icon-max-footer | global | https://em-nsk.ru/images/icons/max.svg | false | unknown | source/src/App.tsx:341 внешняя иконка соцсети вне локального экспорта |

## issues
| id | context | kind | status | resolution | reason |
| --- | --- | --- | --- | --- | --- |
| ext-social-icons | source/src/App.tsx | limitation | open |  | Шесть иконок соцсетей в шапке и подвале указывают на внешний домен https://em-nsk.ru/images/icons/* и отсутствуют в локальном экспорте source/ |
| ext-portal-links | source/src/App.tsx | info | resolved | external-portal-urls | Корневые пути шапки и подвала ведут на разделы основного портала https://em-nsk.ru/ за пределами одностраничного экспорта Акции; ссылки /actions и /actions/ переведены на локальный index.html |
| ext-php-endpoints | source/src/App.tsx | limitation | open |  | В шапке и подвале сохранены подлинные внешние ссылки портала https://em-nsk.ru/feedback.php и https://em.m2profi.pro/sahmatka/user.php, которые консервативно отмечаются проверкой check_manifest как ссылки на .php |
| breadcrumb-root-stub | source/src/App.tsx:391 | info | resolved | preserved-from-source | Хлебная крошка Главная в исходном экспорте использует заглушку # |

<!-- QUEUE:END -->

## Заметки агента

- В `source/` экспортирована единственная страница «Акции и выгода — Энергомонтаж» (`source/src/App.tsx`). Клиентского роутинга (`react-router`, `history.pushState`, `hashchange`) в проекте нет.
- Шрифт `Exo 2` локализован в `assets/fonts/` (`woff2`, начертания `400`, `500`, `600`, `700` с кириллицей и латиницей, лицензия `OFL.txt`) и подключён через `assets/css/fonts.css`.
- Адаптивная сетка `.container` сохраняет точный каскад `@layer utilities` Tailwind v4 (`max-width: 40rem / 48rem / 64rem / 80rem / 96rem`) совместно с правилами `source/src/index.css`.
