import { useEffect, useState } from "react";

type IconName = "percent" | "family" | "key" | "home" | "building";

type Promotion = {
  id: string;
  kicker: string;
  title: string;
  accent: string;
  description: string;
  icon: IconName;
  details: { value: string; label: string }[];
  note?: string;
  theme: "red" | "graphite" | "warm" | "soft" | "berry";
};

const promotions: Promotion[] = [
  {
    id: "market",
    kicker: "Выгодная ставка",
    title: "Рыночная ипотека",
    accent: "от 12,99%",
    description: "Ставка ниже среднерыночной, прозрачные условия и быстрое одобрение.",
    icon: "percent",
    details: [
      { value: "12,99%", label: "ставка от" },
      { value: "быстро", label: "решение банка" },
      { value: "0 ₽", label: "скрытых комиссий" },
    ],
    note: "Партнёр программы — АО «Альфа-Банк». Условия актуальны с 01.12.2026.",
    theme: "red",
  },
  {
    id: "family",
    kicker: "Для семей с детьми",
    title: "Семейная ипотека",
    accent: "от 2%",
    description: "Понятная программа с комфортным платежом и сроком кредита до 30 лет.",
    icon: "family",
    details: [
      { value: "2%", label: "ставка от" },
      { value: "20,1%", label: "первый взнос" },
      { value: "24 000 ₽", label: "платёж от" },
    ],
    note: "Партнёр программы — АО «Альфа-Банк». Условия актуальны на март 2026 года.",
    theme: "graphite",
  },
  {
    id: "lot",
    kicker: "Лот месяца",
    title: "INFINITY и «Атом»",
    accent: "от 4,5 млн ₽",
    description: "Готовые жилые комплексы с привлекательными стартовыми ценами.",
    icon: "key",
    details: [
      { value: "4,5 млн ₽", label: "стоимость от" },
      { value: "2", label: "готовых квартала" },
      { value: "индивидуально", label: "условия покупки" },
    ],
    theme: "warm",
  },
  {
    id: "discount",
    kicker: "Выгода на старте",
    title: "Скидки на квартиры по ДДУ",
    accent: "до 15%",
    description: "Выберите планировку в «Приозерном», «Династии» или INFINITY.",
    icon: "home",
    details: [
      { value: "15%", label: "максимальная скидка" },
      { value: "1–4", label: "комнатные квартиры" },
      { value: "3", label: "жилых квартала" },
    ],
    note: "Акция действует до продажи последнего объекта по данному предложению.",
    theme: "soft",
  },
  {
    id: "special",
    kicker: "Ограниченное предложение",
    title: "Специальные цены",
    accent: "дома № 713 и № 905",
    description: "30 квартир по специальной цене при условии 100% оплаты.",
    icon: "building",
    details: [
      { value: "5,135 млн ₽", label: "стоимость от" },
      { value: "30", label: "квартир в акции" },
      { value: "100%", label: "оплата квартиры" },
    ],
    note: "Предложение действует при полной оплате до 15 декабря 2026 года включительно.",
    theme: "berry",
  },
];

function Icon({ name }: { name: IconName }) {
  const common = {
    width: 24,
    height: 24,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };

  if (name === "percent")
    return (
      <svg {...common}>
        <circle cx="7" cy="7" r="2.2" />
        <circle cx="17" cy="17" r="2.2" />
        <path d="M6 18 18 6" />
      </svg>
    );
  if (name === "family")
    return (
      <svg {...common}>
        <circle cx="9" cy="8" r="3" />
        <circle cx="17" cy="10" r="2" />
        <path d="M3.5 19c.7-3.2 2.5-5 5.5-5s4.8 1.8 5.5 5M14 15c3.3-.8 5.5.6 6.3 3" />
      </svg>
    );
  if (name === "key")
    return (
      <svg {...common}>
        <circle cx="8" cy="15" r="4" />
        <path d="m11 12 8-8M16 7l2 2M14 9l2 2" />
      </svg>
    );
  if (name === "home")
    return (
      <svg {...common}>
        <path d="m3 11 9-7 9 7M5 10v10h14V10M9 20v-6h6v6" />
      </svg>
    );
  return (
    <svg {...common}>
      <path d="M5 21V5l7-2v18M12 8h7v13M8 8h1M8 12h1M8 16h1M15 12h1M15 16h1M3 21h18" />
    </svg>
  );
}

function Arrow({ left = false }: { left?: boolean }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      aria-hidden="true"
      style={left ? { transform: "rotate(180deg)" } : undefined}
    >
      <path d="M4 10h12M11 5l5 5-5 5" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function Header() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <div className={open ? "mnav is-open" : "mnav"}>
        <div className="mnav-head">
          <a href="/" className="mnav-logo">
            <img src="/assets/logo.svg" alt="Энергомонтаж" />
          </a>
          <button className="mnav-close" onClick={() => setOpen(false)} aria-label="Закрыть меню" />
        </div>
        <nav className="mnav-nav">
          <a href="/projects/" className="mnav-main-btn">
            Выбрать недвижимость
          </a>
          <a href="/catalog">Квартиры</a>
          <a href="/parking/">Парковки</a>
          <a href="/sposob">Способы покупки</a>
          <a href="/actions">Акции</a>
          <a href="/remont">Квартиры со стилем</a>
          <a href="/contact">Офисы продаж</a>
          <span>О компании</span>
          <a href="/about">История</a>
          <a href="/mission">Миссия</a>
          <a href="/doc">Документы</a>
        </nav>
        <div className="mnav-bottom">
          <a href="tel:+73833474700">+7 (383) 347-47-00</a>
        </div>
      </div>
      <header className="h-header">
        <div className="h-header-top">
          <div className="container container-xl">
            <div className="h-header-top-inner">
              <button className="h-header-burger" onClick={() => setOpen(true)}>
                Меню
              </button>
              <div className="h-header-top-nav">
                <ul className="h-header-top-menu">
                  <li>
                    <a href="/about">О компании</a>
                  </li>
                  <li>
                    <a href="/mission">Миссия</a>
                  </li>
                  <li>
                    <a href="/media">Пресс-центр</a>
                  </li>
                  <li>
                    <a href="/contact">Контакты</a>
                  </li>
                  <li>
                    <a href="/map">Карта проектов</a>
                  </li>
                </ul>
                <a href="/sign_up_key/" className="h-header-top-nav__btn">
                  Новосёлам
                </a>
              </div>
              <div className="h-header-top-btns">
                <a href="/feedback.php" className="h-header-top__btn h-header-top__btn_green">
                  Служба клиентского сервиса
                </a>
                <a
                  href="https://em.m2profi.pro/sahmatka/user.php"
                  className="h-header-top__btn h-header-top__btn_red"
                >
                  Агентствам
                </a>
              </div>
              <a href="tel:+73833474700" className="h-header__phone h-header__phone_mob">
                + 7 (383) 347-47-00
              </a>
              <div className="h-header-social h-header-social_mob">
                <a href="https://t.me/+79132679200" className="h-header-social__item">
                  <img src="https://em-nsk.ru/images/icons/tg.svg" alt="Telegram" />
                </a>
                <a
                  href="https://max.ru/u/f9LHodD0cOLt4Wmw4kICkJra993QCbOhidJG1q49Mu8lMLkKI33obmY4vIg"
                  className="h-header-social__item"
                >
                  <img src="https://em-nsk.ru/images/icons/mlogo.png" alt="Max" />
                </a>
              </div>
            </div>
          </div>
        </div>
        <div className="container container-xl">
          <div className="h-header-main">
            <a href="/" className="h-header__logo">
              <img src="/assets/logo.svg" alt="Энергомонтаж" />
            </a>
            <div className="h-header-nav">
              <a href="/projects/" className="h-header-nav__btn">
                Выбрать недвижимость
              </a>
              <ul className="h-header-menu">
                <li>
                  <a href="/catalog">Квартиры</a>
                </li>
                <li>
                  <a href="/parking/">Парковки</a>
                </li>
                <li>
                  <a href="/sposob">Способы покупки</a>
                </li>
                <li>
                  <a href="/actions">Акции</a>
                </li>
                <li>
                  <a href="/remont">Квартиры со стилем</a>
                </li>
              </ul>
            </div>
            <div className="h-header-contact">
              <a href="tel:+73833474700" className="h-header__phone">
                + 7 (383) 347-47-00
              </a>
              <div className="h-header-social">
                <a href="https://t.me/+79132679200" className="h-header-social__item">
                  <img src="https://em-nsk.ru/images/icons/tg.svg" alt="Telegram" />
                </a>
                <a
                  href="https://max.ru/u/f9LHodD0cOLt4Wmw4kICkJra993QCbOhidJG1q49Mu8lMLkKI33obmY4vIg"
                  className="h-header-social__item"
                >
                  <img src="https://em-nsk.ru/images/icons/mlogo.png" alt="Max" />
                </a>
              </div>
            </div>
          </div>
        </div>
      </header>
    </>
  );
}

function Footer() {
  return (
    <footer className="h-footer">
      <div className="container container-md">
        <div className="h-footer-top">
          <div className="h-footer-top-main">
            <ul className="h-footer-menu">
              <li>
                <a href="/projects/">Проекты</a>
                <ul>
                  <li>
                    <a href="/projects/atom">Атом</a>
                  </li>
                  <li>
                    <a href="/projects/dynasty/">Династия</a>
                  </li>
                  <li>
                    <a href="/projects/priozerny/">Приозерный</a>
                  </li>
                  <li>
                    <a href="/projects/infinity/">Infinity</a>
                  </li>
                </ul>
              </li>
            </ul>
            <ul className="h-footer-menu">
              <li>
                <a href="/catalog/">Выбрать недвижимость</a>
                <ul>
                  <li>
                    <a href="/catalog/">Квартиры</a>
                  </li>
                  <li>
                    <a href="/parking/">Парковки</a>
                  </li>
                  <li>
                    <a href="/commerce/">Коммерческие помещения</a>
                  </li>
                </ul>
              </li>
            </ul>
            <ul className="h-footer-menu">
              <li>
                <a href="/contact/">Офисы продаж</a>
              </li>
              <li>
                <a href="/sposob">Способы покупки</a>
              </li>
              <li>
                <a href="/actions/">АКЦИИ</a>
              </li>
            </ul>
          </div>
          <div className="h-footer-top-side">
            <ul className="h-footer-menu">
              <li>
                <a href="/about">О компании</a>
                <ul>
                  <li>
                    <a href="/contact/">Контакты</a>
                  </li>
                  <li>
                    <a href="/portfolio/">Сданные объекты</a>
                  </li>
                  <li>
                    <a href="/reg">Партнерская программа</a>
                  </li>
                  <li>
                    <a href="/about">История</a>
                  </li>
                  <li>
                    <a href="/mission">Миссия</a>
                  </li>
                  <li>
                    <a href="/symbol">Знак компании</a>
                  </li>
                  <li>
                    <a href="/ads">Вакансии</a>
                  </li>
                  <li>
                    <a href="/doc">Документы</a>
                  </li>
                  <li>
                    <a href="/feedback.php">Служба клиентского сервиса</a>
                  </li>
                </ul>
              </li>
            </ul>
            <div className="h-footer-top-group">
              <ul className="h-footer-menu">
                <li>
                  <a href="/media/">Пресс-Центр</a>
                  <ul>
                    <li>
                      <a href="/media/#foto">Фотоальбом</a>
                    </li>
                    <li>
                      <a href="/media/#video">Видео</a>
                    </li>
                    <li>
                      <a href="/media/#rodnik">Газета «Калининский родник»</a>
                    </li>
                  </ul>
                </li>
              </ul>
              <div className="h-footer-scl">
                <a href="https://vk.com/emnsk" className="h-footer-scl__item">
                  <img src="https://em-nsk.ru/images/icons/vk.svg" alt="ВКонтакте" />
                </a>
                <a href="https://t.me/energomontazh_nsk" className="h-footer-scl__item">
                  <img src="https://em-nsk.ru/images/icons/tg-2.svg" alt="Telegram" />
                </a>
                <a href="https://ok.ru/group/52030414454992" className="h-footer-scl__item">
                  <img src="https://em-nsk.ru/images/icons/ok.svg" alt="Одноклассники" />
                </a>
                <a href="https://max.ru/id2225191580_biz" className="h-footer-scl__item">
                  <img src="https://em-nsk.ru/images/icons/max.svg" alt="Max" />
                </a>
              </div>
            </div>
          </div>
          <div className="h-footer-top-pnl">
            <a href="/" className="h-footer__logo">
              <img src="/assets/logo.svg" alt="Энергомонтаж" />
            </a>
            <div className="h-footer__copyright">© Группа компаний «Энергомонтаж»</div>
          </div>
        </div>
        <div className="h-footer-bottom">
          <div className="h-footer-bottom-main">
            <div>
              <a href="/content/sitedoc/agreement.docx" className="h-footer__policy">
                Согласие на обработку персональных данных
              </a>
              <br />
              <a href="/content/sitedoc/politic.docx" className="h-footer__policy">
                Политика обработки персональных данных
              </a>
            </div>
            <div className="h-footer__desc">
              Любая информация, представленная на данном сайте, носит исключительно информационный
              характер и ни при каких условиях не является публичной офертой, определяемой
              положениями статьи 437 ГК РФ.
            </div>
          </div>
          <div className="h-footer-dev">
            <p>Разработка и поддержка сайта:</p>
            <a href="https://m2profi.pro" target="_blank" rel="noreferrer">
              <i /> ООО «М2».
              <br />
              Разработка и внедрение IT-продуктов.
            </a>
            <a href="https://stalker.group" target="_blank" rel="noreferrer">
              <i /> ООО «Сталкер».
              <br />
              Проводник в маркетинговых коммуникациях.
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default function App() {
  const [current, setCurrent] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return;
    const timer = window.setInterval(
      () => setCurrent((value) => (value + 1) % promotions.length),
      6500,
    );
    return () => window.clearInterval(timer);
  }, [paused]);

  const active = promotions[current];
  const move = (direction: number) =>
    setCurrent((current + direction + promotions.length) % promotions.length);

  return (
    <>
      <Header />
      <main id="actions-app">
        <div className="container">
          <div className="breadcrumbs">
            <a href="#">Главная</a>
            <span>/</span>
            <span>Акции</span>
          </div>
          <div className="page-heading">
            <div>
              <p className="eyebrow">Актуальные предложения</p>
              <h1>
                Акции и выгода<span>.</span>
              </h1>
            </div>
            <p>
              Все специальные условия на одной странице. Выберите предложение, которое подходит
              именно вам.
            </p>
          </div>

          <section
            className={`promo-slider theme-${active.theme}`}
            onMouseEnter={() => setPaused(true)}
            onMouseLeave={() => setPaused(false)}
            aria-roledescription="карусель"
            aria-label="Актуальные акции"
          >
            <div className="slide-copy" key={active.id}>
              <div className="slide-meta">
                <span>0{current + 1}</span>
                <i />
                <span>0{promotions.length}</span>
                <span className="slide-kicker">{active.kicker}</span>
              </div>
              <h2>
                {active.title}
                <strong>{active.accent}</strong>
              </h2>
              <p>{active.description}</p>
              <a href={`#${active.id}`} className="slide-button">
                Подробнее <Arrow />
              </a>
            </div>
            <div className="slide-art" aria-hidden="true">
              <div className="art-orbit orbit-one" />
              <div className="art-orbit orbit-two" />
              <div className="art-card">
                <Icon name={active.icon} />
                <span>{active.kicker}</span>
                <strong>{active.accent}</strong>
              </div>
            </div>
            <div className="slider-controls">
              <button onClick={() => move(-1)} aria-label="Предыдущая акция">
                <Arrow left />
              </button>
              <button onClick={() => move(1)} aria-label="Следующая акция">
                <Arrow />
              </button>
            </div>
            <div className="slider-progress">
              {promotions.map((promotion, index) => (
                <button
                  key={promotion.id}
                  className={index === current ? "active" : ""}
                  onClick={() => setCurrent(index)}
                  aria-label={`Показать акцию ${index + 1}`}
                >
                  <span />
                </button>
              ))}
            </div>
          </section>

          <div className="announcements" aria-label="Все акции">
            {promotions.map((promotion, index) => (
              <button
                key={promotion.id}
                className={index === current ? "announcement active" : "announcement"}
                onClick={() => setCurrent(index)}
              >
                <span className="announcement-icon">
                  <Icon name={promotion.icon} />
                </span>
                <span>
                  <small>0{index + 1}</small>
                  {promotion.title}
                  <strong>{promotion.accent}</strong>
                </span>
              </button>
            ))}
          </div>
        </div>

        <section className="details-section">
          <div className="container">
            <div className="section-heading">
              <p className="eyebrow">Подробные условия</p>
              <h2>
                Выберите свою выгоду<span>.</span>
              </h2>
            </div>
            <div className="promotion-grid">
              {promotions.map((promotion, index) => (
                <article
                  id={promotion.id}
                  className={`promotion-card card-${promotion.theme}`}
                  key={promotion.id}
                >
                  <div className="card-top">
                    <span className="card-icon">
                      <Icon name={promotion.icon} />
                    </span>
                    <span className="card-number">0{index + 1}</span>
                  </div>
                  <p className="card-kicker">{promotion.kicker}</p>
                  <h3>
                    {promotion.title}
                    <span>{promotion.accent}</span>
                  </h3>
                  <p className="card-description">{promotion.description}</p>
                  <div className="card-stats">
                    {promotion.details.map((detail) => (
                      <div key={detail.label}>
                        <strong>{detail.value}</strong>
                        <span>{detail.label}</span>
                      </div>
                    ))}
                  </div>
                  {promotion.id === "market" && (
                    <ul className="benefits">
                      <li>Упрощённый процесс рассмотрения заявки</li>
                      <li>Гибкие параметры под ваш бюджет</li>
                      <li>Сопровождение до получения ключей</li>
                    </ul>
                  )}
                  {promotion.note && <p className="card-note">* {promotion.note}</p>}
                  <a href="tel:+73833474700" className="card-link">
                    Получить консультацию <Arrow />
                  </a>
                </article>
              ))}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
