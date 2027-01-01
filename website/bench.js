/* bench.js — интерактивная таблица бенчмарков: Python / Rust / DEAL.
 * Данные — медианы 5 прогонов из живого пилота (REPORT.md, верифицировано
 * симуляцией; шум ±10%; машина: Xeon E5-2690 v2, SSE2 без AVX2; Rust —
 * LLVM -O, обе стороны векторные там, где применимо). */
(function () {
  "use strict";

  /* Натив (ступень 4): три независимых ядра, 20M элементов */
  var NATIV_20M = [
    { zadacha: {ru: "накопление (сумма, 20M)", en: "accumulation (sum, 20M)", cn: "累加（求和，2000万）"},
      deal: 28.64, python: 4346.79, rust: 35.14 },
    { zadacha: {ru: "умножение (20M)", en: "multiply (20M)", cn: "乘法（2000万）"},
      deal: 39.88, python: 3957.74, rust: 16.24 },
    { zadacha: {ru: "fib(32) рекурсивно", en: "fib(32) recursive", cn: "fib(32) 递归"},
      deal: 68.73, python: 589.64, rust: 8.87 }
  ];
  /* Натив, 81.92M элементов (R = 20000 × 4096), свод 19.11 */
  var NATIV_82M = [
    { zadacha: {ru: "накопление (81.92M)", en: "accumulation (81.92M)", cn: "累加（8192万）"},
      deal: 29.78, python: null, rust: 35.68 },
    { zadacha: {ru: "умножение (81.92M)", en: "multiply (81.92M)", cn: "乘法（8192万）"},
      deal: 37.99, python: null, rust: 16.15 },
    { zadacha: {ru: "fib(32)", en: "fib(32)", cn: "fib(32)"},
      deal: 21.96, python: null, rust: 8.89 },
    { zadacha: {ru: "поэлементная (81.92M)", en: "elementwise (81.92M)", cn: "逐元素（8192万）"},
      deal: 86.70, python: null, rust: 49.24 },
    { zadacha: {ru: "чистая редукция (SSE2-рутина, 81.92M)", en: "pure reduction (SSE2 routine, 81.92M)", cn: "纯归约（SSE2 例程，8192万）"},
      deal: 14.08, python: null, rust: 9.07 }
  ];
  /* Интерпретатор AST против питона (ступень 1, «дровосек») */
  var INTERP = [
    { zadacha: {ru: "арифметика в цикле (20000 итераций)", en: "arithmetic in a loop (20k iterations)", cn: "循环内算术（2万次迭代）"},
      deal: 25.8, python: 1.36, rust: null },
    { zadacha: {ru: "массовый зов деления (20000)", en: "mass division calls (20k)", cn: "批量除法调用（2万）"},
      deal: 146.4, python: 17.5, rust: null },
    { zadacha: {ru: "полка: 300 чтений-записей", en: "shelf: 300 reads/writes", cn: "架子：300 次读/写"},
      deal: 273.3, python: 203.8, rust: null }
  ];

  var NABORY = [
    { id: "nativ20", nazvanie: {ru: "Натив DEAL vs Python и Rust (20M)",
                                en: "DEAL native vs Python and Rust (20M)",
                                cn: "DEAL 原生 vs Python 与 Rust（2000万）"},
      ryady: NATIV_20M },
    { id: "nativ82", nazvanie: {ru: "Натив DEAL vs Rust (81.92M, свод 19.11)",
                                en: "DEAL native vs Rust (81.92M, 19.11 medians)",
                                cn: "DEAL 原生 vs Rust（8192万，11月19日中位数）"},
      ryady: NATIV_82M },
    { id: "interp", nazvanie: {ru: "Интерпретатор AST vs Python (ступень 1)",
                               en: "AST interpreter vs Python (stage 1)",
                               cn: "AST 解释器 vs Python（第 1 阶段）"},
      ryady: INTERP }
  ];

  var YA = document.documentElement.lang || "ru";
  var SLOVA = {
    ru: { zadacha: "Задача", deal: "DEAL (мс)", python: "Python (мс)", rust: "Rust (мс)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "быстрее раста", medlennee: "медленнее раста",
          net: "—", primechanie: "Медианы 5 прогонов, шум ±10%. Машина: Xeon E5-2690 v2 (SSE2, без AVX2); Rust собран LLVM -O, обе стороны векторные там, где применимо; числа верифицированы симуляцией. Методика честно: питон-базлайн — чистый цикл, не NumPy (NumPy на редукции дал бы ≈×1); цель «×2 от раста» на векторной задаче ещё не взята — два ядра из трёх DEAL-натив медленнее раста. Натив-бэкенд и методика замеров не опубликованы — цифры из REPORT.md живого пилота; в пакете v0.1.1 воспроизводим интерпретатор AST. Интерпретатор медлен на вычислениях по построению (×8–19) и почти на равных на вводе-выводе — сознательная цена ступени 1, натив её снимает." },
    en: { zadacha: "Task", deal: "DEAL (ms)", python: "Python (ms)", rust: "Rust (ms)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "faster than Rust", medlennee: "slower than Rust",
          net: "—", primechanie: "Medians of 5 runs, ±10% noise. Machine: Xeon E5-2690 v2 (SSE2, no AVX2); Rust built with LLVM -O, both sides vectorized where applicable; numbers verified by simulation. Methodology, stated honestly: the Python baseline is a plain loop, not NumPy (NumPy would score ≈×1 on the reduction); the “×2 over Rust” goal on vector tasks is not yet reached — DEAL-native is slower than Rust on two of three kernels. The native backend and the measurement harness are not published — figures come from the live pilot’s REPORT; the package v0.1.1 reproduces the AST interpreter. The interpreter is deliberately slow on computation (×8–19) and near parity on I/O — a conscious stage-1 price; the native backend removes it." },
    cn: { zadacha: "任务", deal: "DEAL (毫秒)", python: "Python (毫秒)", rust: "Rust (毫秒)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "快于 Rust", medlennee: "慢于 Rust",
          net: "—", primechanie: "5 次运行的中位数，±10% 噪声。机器：Xeon E5-2690 v2（SSE2，无 AVX2）；Rust 由 LLVM -O 编译，适用处双方均已向量化；数值经仿真验证。向量任务上“快 Rust 两倍”的目标尚未达成——试点中如实记录。AST 解释器在计算上刻意较慢（×8–19），I/O 接近持平——这是第 1 阶段的有意代价，原生后端将其消除。" }
  };
  var T = SLOVA[YA] || SLOVA.ru;

  function znach(z) { return (z === null || z === undefined) ? T.net : z.toLocaleString(); }

  function risuj(nabor) {
    var koren = document.getElementById("de-bench-oblast");
    if (!koren) return;
    var html = '<h3>' + nabor.nazvanie[YA] + '</h3>';
    html += '<table class="de-tablica-vyvod"><thead><tr><th>' + T.zadacha + '</th><th>' + T.deal +
            '</th><th>' + T.python + '</th><th>' + T.rust + '</th><th>' + T.kn + '</th><th>' + T.kr +
            '</th></tr></thead><tbody>';
    nabor.ryady.forEach(function(r) {
      var kn = (r.python && r.deal) ? "×" + (r.python / r.deal).toFixed(1) : T.net;
      var krOtn = (r.rust && r.deal) ? (r.deal / r.rust) : null;
      var kr = krOtn === null ? T.net : "×" + krOtn.toFixed(2);
      var krOkaska = krOtn === null ? "" :
        (krOtn < 1 ? '<span class="de-zelenyy"> (' + T.bystree + ")</span>" : "");
      html += "<tr><td>" + r.zadacha[YA] + "</td><td>" + znach(r.deal) + "</td><td>" +
              znach(r.python) + "</td><td>" + znach(r.rust) + "</td><td>" + kn + "</td><td>" + kr + krOkaska + "</td></tr>";
    });
    html += '</tbody></table>';
    /* бары: доля времени относительно худшей стороны ряда (меньше = лучше) */
    html += '<div class="de-bench-tablica">';
    nabor.ryady.forEach(function(r) {
      var znacheniya = [["python", r.python], ["rust", r.rust], ["deal", r.deal]].filter(function(p){ return p[1]; });
      var maks = Math.max.apply(null, znacheniya.map(function(p){ return p[1]; }));
      html += '<div class="de-bar-ryad"><div class="de-bar-imya">' + r.zadacha[YA] + '</div>' +
              '<div class="de-bar-polosa">';
      znacheniya.forEach(function(p, i) {
        var shir = Math.max(2, Math.round(p[1] / maks * 100));
        html += '<div class="de-bar-zalivka de-bar-' + p[0] + '" style="width:' + shir +
                '%;opacity:' + (1 - i * 0.28) + '"></div>';
      });
      html += '</div><div class="de-bar-znach">' + znacheniya.map(function(p){ return p[1] + " мс"; }).join(" / ") + "</div></div>";
    });
    html += "</div>";
    koren.innerHTML = html;
  }

  var knopki = document.querySelectorAll("#de-bench-pereklyuchatel button");
  knopki.forEach(function(b) {
    b.addEventListener("click", function() {
      knopki.forEach(function(x){ x.classList.remove("de-aktivnyy"); });
      b.classList.add("de-aktivnyy");
      var nabor = NABORY.filter(function(n){ return n.id === b.dataset.nabor; })[0];
      risuj(nabor);
    });
  });
  var primechanie = document.getElementById("de-bench-primechanie");
  if (primechanie) primechanie.textContent = T.primechanie;
  if (knopki.length) knopki[0].click();
})();
