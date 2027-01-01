/* play.js — площадка веб-интерпретатора: примеры, исполнение, свод свидетелей.
 * Примеры — живые компоненты пилота (verифицированы и питон-компилятором, и этой ВМ). */
(function () {
  "use strict";

  var PRIMERY = window.DEAL_PRIMERY || {};
  var YA = document.documentElement.lang || "ru";
  var NAZVANIYA = {
    ru: { pusk: "Исполнить", sbros: "Сбросить", primer: "Пример",
          svod: "Свод свидетелей", oshibka: "Отказ исполнения",
          zelenaya: "зелёная", krasnaya: "КРАСНАЯ",
          kasey: "кейс", ozhidali: "ожидали", poluchili: "получили", itog: "итог",
          daet: "«даёт»", prinyato: "принято",
          zamechanie: "Полка в браузере — память вкладки (не файлы); исполняются самодостаточные файлы (ввозы по хешу — в полном компиляторе)." },
    en: { pusk: "Run", sbros: "Reset", primer: "Example",
          svod: "Witness report", oshibka: "Execution refusal",
          zelenaya: "green", krasnaya: "RED",
          kasey: "case", ozhidali: "expected", poluchili: "got", itog: "verdict",
          daet: "“ensures”", prinyato: "passed",
          zamechanie: "The shelf in the browser is tab memory (not files); self-contained files are executed (hash imports live in the full compiler)." },
    cn: { pusk: "运行", sbros: "重置", primer: "示例",
          svod: "见证报告", oshibka: "执行拒绝",
          zelenaya: "通过", krasnaya: "未通过",
          kasey: "用例", ozhidali: "期望", poluchili: "得到", itog: "结论",
          daet: "“ensures”", prinyato: "通过",
          zamechanie: "浏览器中的“架子”是标签页内存（非文件）；仅执行自足文件（跨文件哈希导入请用完整编译器）。" }
  };
  var T = NAZVANIYA[YA] || NAZVANIYA.ru;

  var vybor = document.getElementById("de-vybor-primera");
  var tekst = document.getElementById("de-ast-tekst");
  var pusk = document.getElementById("de-pusk");
  var sbros = document.getElementById("de-sbros");
  var svod = document.getElementById("de-svod");
  if (!vybor || !tekst || !pusk || !svod) return;

  function napolnitVybor() {
    Object.keys(PRIMERY).forEach(function(imya) {
      var o = document.createElement("option");
      o.value = imya;
      o.textContent = (PRIMERY[imya].nazvanie && PRIMERY[imya].nazvanie[YA]) || imya;
      vybor.appendChild(o);
    });
  }

  function pokazatPrimer(imya) {
    var p = PRIMERY[imya];
    tekst.value = JSON.stringify(p.ast, null, 1);
    svod.innerHTML = "";
  }

  function ekranZnach(z) {
    if (z === null || z === undefined) return "—";
    if (typeof z === "string") return '"' + z + '"';
    return JSON.stringify(z);
  }

  function pokazatSvod(svody) {
    var html = '<div class="de-svod">';
    svody.forEach(function(s) {
      var priznak = s["зелёная"]
        ? '<span class="de-zelenyy">' + T.zelenaya + '</span>'
        : '<span class="de-krasnyy">' + T.krasnaya + '</span>';
      html += '<div class="sdelka-zagolovok">' + s["сделка"] + " — " + priznak + " (" +
              s["кейсы"].length + " " + T.kasey + ")</div>";
      html += '<table><thead><tr><th>#</th><th>' + T.ozhidali + "</th><th>" + T.poluchili +
              "</th><th>" + T.itog + "</th><th>" + T.daet + "</th></tr></thead><tbody>";
      s["кейсы"].forEach(function(k) {
        html += "<tr><td>" + k["кейс"] + "</td><td>" + ekranZnach(k["ожидали"]) + "</td><td>" +
                ekranZnach(k["получили"]) + "</td><td>" +
                (k["сошлось"] ? '<span class="de-zelenyy">' + T.prinyato + "</span>"
                              : '<span class="de-krasnyy">✗</span>') + "</td><td>" +
                (k["даёт"] === undefined ? "—" : (k["даёт"] ? '<span class="de-zelenyy">✓</span>' : '<span class="de-krasnyy">✗</span>')) +
                "</td></tr>";
      });
      html += "</tbody></table>";
    });
    html += "</div>";
    svod.innerHTML = html;
  }

  vybor.addEventListener("change", function() { pokazatPrimer(vybor.value); });
  pusk.addEventListener("click", function() {
    svod.innerHTML = "";
    var ast;
    try { ast = JSON.parse(tekst.value); }
    catch (e) {
      svod.innerHTML = '<div class="de-oshibka">JSON: ' + e.message + "</div>";
      return;
    }
    try {
      var svody = gonitFajl(ast);
      pokazatSvod(svody);
    } catch (e) {
      if (e.imya) {
        svod.innerHTML = '<div class="de-oshibka">' + T.oshibka + ": «" + e.imya + "»" +
          (e.prichina ? " — " + e.prichina : "") + "</div>";
      } else {
        svod.innerHTML = '<div class="de-oshibka">' + (e.message || e) + "</div>";
      }
    }
  });
  if (sbros) sbros.addEventListener("click", function() { pokazatPrimer(vybor.value); });

  napolnitVybor();
  if (Object.keys(PRIMERY).length) pokazatPrimer(Object.keys(PRIMERY)[0]);
  var zametka = document.getElementById("de-ploshadka-zamechanie");
  if (zametka) zametka.textContent = T.zamechanie;
})();
