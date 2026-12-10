// Kontrol: node extension/hasar.test.js
// aciklamaOku'nun boya/değişen bölümünü (yalnızca o bölümü) hasar_html olarak döndürdüğünü doğrular.
const fs = require("fs");
const assert = require("assert");
const vm = require("vm");

function calistir(tekil, coklu = {}, secim = "") {
  const kutu = {
    document: {
      querySelector: (s) => tekil[s] || null,
      querySelectorAll: (s) => coklu[s] || [],
    },
    window: { getSelection: () => ({ toString: () => secim }) },
  };
  vm.createContext(kutu);
  vm.runInContext(fs.readFileSync(__dirname + "/okuyucular.js", "utf8") + "\nsonuc = aciklamaOku();", kutu);
  return kutu.sonuc;
}

const UZUN = "Aracım hatasız boyasız, tramer kaydı yoktur. Bakımları yetkili serviste yapıldı.";
const SAH_HASAR = '<div class="damage-area"><div class="car-parts"><div class="roof original-new"></div></div></div>';
const AGIR = { innerText: "Ağır Hasar Kayıtlı\nHayır", outerHTML: "<li><strong>Ağır Hasar Kayıtlı</strong><span>Hayır</span></li>" };
const KM = { innerText: "Km\n148.000", outerHTML: "<li><strong>Km</strong><span>148.000</span></li>" };

// sahibinden: açıklama + hasar bölümü + yalnızca ağır hasar satırı
let a = calistir(
  { "#classifiedDescription": { innerText: UZUN }, ".damage-area": { outerHTML: SAH_HASAR } },
  { ".classifiedInfo li": [KM, AGIR] });
assert.strictEqual(a.metin, UZUN);
assert.ok(a.hasar_html.includes(SAH_HASAR));
assert.ok(a.hasar_html.includes('<div class="classifiedInfo"><ul><li><strong>Ağır Hasar Kayıtlı'));
assert.ok(!a.hasar_html.includes("148.000"), "diğer ilan bilgileri gönderilmemeli");
assert.match(a.ozet, /boya\/değişen/);

// arabam: açıklama yok ama hasar bölümü var → hata değil
const ARB = '<div id="tab-damage-information"><script>window.damage = [];</script></div>';
a = calistir({ "#tab-damage-information": { outerHTML: ARB } });
assert.strictEqual(a.hata, undefined);
assert.strictEqual(a.metin, undefined);
assert.strictEqual(a.hasar_html, ARB);

// ikisi de yok → hata
a = calistir({});
assert.ok(a.hata && /seçip/.test(a.hata));
assert.strictEqual(a.hasar_html, undefined);

// hasar bölümü yoksa alan hiç yok
a = calistir({ "#classifiedDescription": { innerText: UZUN } });
assert.strictEqual(a.hasar_html, undefined);
console.log("hasar: tamam");
