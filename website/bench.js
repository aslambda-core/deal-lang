/* Historical measurements from five runs on Xeon E5-2690 v2. */
(function () {
  "use strict";

  /* Машинный код, три задачи, 20M элементов */
  var NATIV_20M = [
    { zadacha: {ru: "накопление (сумма, 20M)", en: "accumulation (sum, 20M)", cn: "累加（求和，2000万）"},
      deal: 28.64, python: 4346.79, rust: 35.14 },
    { zadacha: {ru: "умножение (20M)", en: "multiply (20M)", cn: "乘法（2000万）"},
      deal: 39.88, python: 3957.74, rust: 16.24 },
    { zadacha: {ru: "fib(32) рекурсивно", en: "fib(32) recursive", cn: "fib(32) 递归"},
      deal: 68.73, python: 589.64, rust: 8.87 }
  ];
  /* Машинный код, 81.92M элементов (R = 20000 × 4096), 19.11 */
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
  /* Интерпретатор DEAL и Python */
  var INTERP = [
    { zadacha: {ru: "арифметика в цикле (20000 итераций)", en: "arithmetic in a loop (20k iterations)", cn: "循环内算术（2万次迭代）"},
      deal: 25.8, python: 1.36, rust: null },
    { zadacha: {ru: "вызовы функции деления (20000)", en: "division calls (20k)", cn: "批量除法调用（2万）"},
      deal: 146.4, python: 17.5, rust: null },
    { zadacha: {ru: "300 пар записи и чтения файла", en: "300 file write/read pairs", cn: "300 次文件写入与读取"},
      deal: 273.3, python: 203.8, rust: null }
  ];

  var NABORY = [
    { id: "nativ20", nazvanie: {ru: "DEAL, Python и Rust (20M)",
                                en: "DEAL native vs Python and Rust (20M)",
                                cn: "DEAL 原生 vs Python 与 Rust（2000万）"},
      ryady: NATIV_20M },
    { id: "nativ82", nazvanie: {ru: "Машинный код DEAL и Rust (81.92M, 19.11)",
                                en: "DEAL native vs Rust (81.92M, 19.11 medians)",
                                cn: "DEAL 原生 vs Rust（8192万，11月19日中位数）"},
      ryady: NATIV_82M },
    { id: "interp", nazvanie: {ru: "Интерпретатор DEAL и Python",
                               en: "AST interpreter vs Python (stage 1)",
                               cn: "AST 解释器 vs Python（第 1 阶段）"},
      ryady: INTERP }
  ];

  var YA = document.documentElement.lang || "ru";
  if (YA.startsWith("zh")) YA = "cn";
  var unit = {ru: " мс", en: " ms", cn: " 毫秒"}[YA];
  var SLOVA = {
    ru: { zadacha: "Задача", deal: "DEAL (мс)", python: "Python (мс)", rust: "Rust (мс)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "быстрее Rust", medlennee: "медленнее Rust",
          net: "—" },
    en: { zadacha: "Task", deal: "DEAL (ms)", python: "Python (ms)", rust: "Rust (ms)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "faster than Rust", medlennee: "slower than Rust",
          net: "—" },
    cn: { zadacha: "任务", deal: "DEAL (毫秒)", python: "Python (毫秒)", rust: "Rust (毫秒)",
          kn: "DEAL / Python", kr: "DEAL / Rust", bystree: "快于 Rust", medlennee: "慢于 Rust",
          net: "—" }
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
      var kn = (r.python && r.deal) ? "×" + (r.deal / r.python).toFixed(3) : T.net;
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
        var shir = (p[1] / maks * 100).toFixed(3);
        html += '<div class="de-bar-zalivka de-bar-' + p[0] + '" style="width:' + shir +
                '%;opacity:' + (1 - i * 0.28) + '"></div>';
      });
      html += '</div><div class="de-bar-znach">' + znacheniya.map(function(p){ return ({python:"Python",rust:"Rust",deal:"DEAL"})[p[0]] + " " + p[1] + unit; }).join("<br>") + "</div></div>";
    });
    html += "</div>";
    koren.innerHTML = html;
  }

  var knopki = document.querySelectorAll("#de-bench-pereklyuchatel button");
  knopki.forEach(function(b) {
    b.addEventListener("click", function() {
      knopki.forEach(function(x){ x.classList.remove("de-aktivnyy"); });
      b.classList.add("de-aktivnyy");
      knopki.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      var nabor = NABORY.filter(function(n){ return n.id === b.dataset.nabor; })[0];
      risuj(nabor);
    });
  });
  if (knopki.length) knopki[0].click();
})();
