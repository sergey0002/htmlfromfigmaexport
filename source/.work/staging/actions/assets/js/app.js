(function () {
  "use strict";

  var promotions = [
    {
      id: "market",
      kicker: "Выгодная ставка",
      title: "Рыночная ипотека",
      accent: "от 12,99%",
      description:
        "Ставка ниже среднерыночной, прозрачные условия и быстрое одобрение.",
      icon: "percent",
      theme: "red",
    },
    {
      id: "family",
      kicker: "Для семей с детьми",
      title: "Семейная ипотека",
      accent: "от 2%",
      description:
        "Понятная программа с комфортным платежом и сроком кредита до 30 лет.",
      icon: "family",
      theme: "graphite",
    },
    {
      id: "lot",
      kicker: "Лот месяца",
      title: "INFINITY и «Атом»",
      accent: "от 4,5 млн ₽",
      description:
        "Готовые жилые комплексы с привлекательными стартовыми ценами.",
      icon: "key",
      theme: "warm",
    },
    {
      id: "discount",
      kicker: "Выгода на старте",
      title: "Скидки на квартиры по ДДУ",
      accent: "до 15%",
      description:
        "Выберите планировку в «Приозерном», «Династии» или INFINITY.",
      icon: "home",
      theme: "soft",
    },
    {
      id: "special",
      kicker: "Ограниченное предложение",
      title: "Специальные цены",
      accent: "дома № 713 и № 905",
      description: "30 квартир по специальной цене при условии 100% оплаты.",
      icon: "building",
      theme: "berry",
    },
  ];

  var SVG_NS = "http://www.w3.org/2000/svg";

  function createIconSvg(name) {
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("width", "24");
    svg.setAttribute("height", "24");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.8");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");

    function addCircle(cx, cy, r) {
      var c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("cx", String(cx));
      c.setAttribute("cy", String(cy));
      c.setAttribute("r", String(r));
      svg.appendChild(c);
    }

    function addPath(d) {
      var p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    }

    if (name === "percent") {
      addCircle(7, 7, 2.2);
      addCircle(17, 17, 2.2);
      addPath("M6 18 18 6");
    } else if (name === "family") {
      addCircle(9, 8, 3);
      addCircle(17, 10, 2);
      addPath("M3.5 19c.7-3.2 2.5-5 5.5-5s4.8 1.8 5.5 5M14 15c3.3-.8 5.5.6 6.3 3");
    } else if (name === "key") {
      addCircle(8, 15, 4);
      addPath("m11 12 8-8M16 7l2 2M14 9l2 2");
    } else if (name === "home") {
      addPath("m3 11 9-7 9 7M5 10v10h14V10M9 20v-6h6v6");
    } else {
      addPath(
        "M5 21V5l7-2v18M12 8h7v13M8 8h1M8 12h1M8 16h1M15 12h1M15 16h1M3 21h18"
      );
    }

    return svg;
  }

  // Mobile navigation
  var mnav = document.querySelector(".mnav");
  var burgerBtn = document.querySelector(".h-header-burger");
  var closeBtn = document.querySelector(".mnav-close");

  if (mnav && burgerBtn && closeBtn) {
    burgerBtn.addEventListener("click", function () {
      mnav.classList.add("is-open");
    });

    closeBtn.addEventListener("click", function () {
      mnav.classList.remove("is-open");
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && mnav.classList.contains("is-open")) {
        mnav.classList.remove("is-open");
        if (burgerBtn.offsetParent !== null) {
          burgerBtn.focus();
        }
      }
    });
  }

  // Promotions banner slider
  var slider = document.querySelector(".promo-slider");
  if (!slider) return;

  var slideCopy = slider.querySelector(".slide-copy");
  var slideIndexSpan = slider.querySelector(".slide-meta > span:first-child");
  var slideKicker = slider.querySelector(".slide-kicker");
  var slideHeading = slider.querySelector(".slide-copy h2");
  var slideDesc = slider.querySelector(".slide-copy > p");
  var slideButton = slider.querySelector(".slide-button");
  var artCard = slider.querySelector(".art-card");
  var artKicker = artCard ? artCard.querySelector("span") : null;
  var artAccent = artCard ? artCard.querySelector("strong") : null;
  var prevBtn = slider.querySelector(
    '.slider-controls button[aria-label="Предыдущая акция"]'
  );
  var nextBtn = slider.querySelector(
    '.slider-controls button[aria-label="Следующая акция"]'
  );
  var progressButtons = Array.prototype.slice.call(
    slider.querySelectorAll(".slider-progress button")
  );
  var announcementButtons = Array.prototype.slice.call(
    document.querySelectorAll(".announcements .announcement")
  );

  var current = 0;
  var paused = false;
  var timerId = null;

  function renderSlide(index) {
    var nextIndex =
      ((index % promotions.length) + promotions.length) % promotions.length;
    var changed = nextIndex !== current;
    current = nextIndex;
    var active = promotions[current];

    slider.className = "promo-slider theme-" + active.theme;

    if (slideIndexSpan) {
      slideIndexSpan.textContent = "0" + (current + 1);
    }
    if (slideKicker) {
      slideKicker.textContent = active.kicker;
    }
    if (slideHeading) {
      while (slideHeading.firstChild) {
        slideHeading.removeChild(slideHeading.firstChild);
      }
      slideHeading.appendChild(document.createTextNode(active.title));
      var strong = document.createElement("strong");
      strong.textContent = active.accent;
      slideHeading.appendChild(strong);
    }
    if (slideDesc) {
      slideDesc.textContent = active.description;
    }
    if (slideButton) {
      slideButton.setAttribute("href", "#" + active.id);
    }
    if (changed && slideCopy) {
      slideCopy.style.animation = "none";
      void slideCopy.offsetWidth;
      slideCopy.removeAttribute("style");
    }

    if (artCard) {
      var oldSvg = artCard.querySelector("svg");
      var newSvg = createIconSvg(active.icon);
      if (oldSvg) {
        artCard.replaceChild(newSvg, oldSvg);
      } else {
        artCard.insertBefore(newSvg, artCard.firstChild);
      }
    }
    if (artKicker) {
      artKicker.textContent = active.kicker;
    }
    if (artAccent) {
      artAccent.textContent = active.accent;
    }

    progressButtons.forEach(function (btn, idx) {
      btn.className = idx === current ? "active" : "";
    });

    announcementButtons.forEach(function (btn, idx) {
      btn.className = idx === current ? "announcement active" : "announcement";
    });
  }

  function startTimer() {
    stopTimer();
    if (paused) return;
    timerId = window.setInterval(function () {
      renderSlide(current + 1);
    }, 6500);
  }

  function stopTimer() {
    if (timerId !== null) {
      window.clearInterval(timerId);
      timerId = null;
    }
  }

  if (prevBtn) {
    prevBtn.addEventListener("click", function () {
      renderSlide(current - 1);
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      renderSlide(current + 1);
    });
  }

  progressButtons.forEach(function (btn, idx) {
    btn.addEventListener("click", function () {
      renderSlide(idx);
    });
  });

  announcementButtons.forEach(function (btn, idx) {
    btn.addEventListener("click", function () {
      renderSlide(idx);
    });
  });

  slider.addEventListener("mouseenter", function () {
    paused = true;
    stopTimer();
  });

  slider.addEventListener("mouseleave", function () {
    paused = false;
    startTimer();
  });

  startTimer();
})();
