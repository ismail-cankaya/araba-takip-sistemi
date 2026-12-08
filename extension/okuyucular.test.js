// Elle çalıştırılan kontrol: node extension/okuyucular.test.js <model.json>
// arabamOku'nun kişisel alanları ayıkladığını ve API'nin beklediği biçimi ürettiğini doğrular.
const fs = require("fs");
const assert = require("assert");
const vm = require("vm");

const model = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const sandbox = {
  window: {
    model,
    facets: [{ Items: [{ SubCategories: [
      { Name: "Fiat", IsBrand: true, AbsoluteUrl: "otomobil/fiat", Count: 9 },
      { Name: "Diğer", IsBrand: false, AbsoluteUrl: "otomobil/diger" },
    ] }] }],
  },
  location: { pathname: "/ikinci-el/otomobil" },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(__dirname + "/okuyucular.js", "utf8") + "\nsonuc = arabamOku();", sandbox);
const { veri, ozet, hata } = sandbox.sonuc;
assert.strictEqual(hata, undefined);
assert.match(ozet, /^Sayfa 2 \/ 164 · 2 ilan · toplam 8\.186$/);
const metin = JSON.stringify(veri);
for (const yasak of ["Title", "Firm", "MemberId", "Plate", "ORNEK GALERI", "12511329"]) {
  assert.ok(!metin.includes(yasak), `${yasak} gönderilmemeli`);
}
assert.strictEqual(JSON.stringify(veri.facets[0].Items[0].SubCategories), JSON.stringify([{ Name: "Fiat", IsBrand: true, AbsoluteUrl: "otomobil/fiat" }]));
assert.ok(veri.Documents[0].DetailedProperties.every((p) => ["Yakıt tipi", "Vites tipi", "İlan Sahibi"].includes(p.Key)));

sandbox.window.model = undefined;
vm.runInContext("sonuc = arabamOku();", sandbox);
assert.ok(sandbox.sonuc.hata);
fs.writeFileSync(process.argv[3], JSON.stringify(veri));
console.log("okuyucular: tamam");

// aciklamaOku: bilinen seçici, yoksa kullanıcının seçtiği metin, o da yoksa hata.
function aciklamaCalistir(elemanlar, secim) {
  const kutu = {
    document: { querySelector: (s) => elemanlar[s] || null },
    window: { getSelection: () => ({ toString: () => secim }) },
  };
  vm.createContext(kutu);
  vm.runInContext(fs.readFileSync(__dirname + "/okuyucular.js", "utf8") + "\nsonuc = aciklamaOku();", kutu);
  return kutu.sonuc;
}
const UZUN = "Aracım hatasız boyasız, tramer kaydı yoktur. Bakımları yetkili serviste yapıldı.";
let a = aciklamaCalistir({ "#classifiedDescription": { innerText: "  " + UZUN + "  " } }, "");
assert.strictEqual(a.metin, UZUN);
a = aciklamaCalistir({}, UZUN);
assert.strictEqual(a.metin, UZUN);
assert.match(a.ozet, /Seçili metin/);
a = aciklamaCalistir({ "#classifiedDescription": { innerText: "kısa" } }, "");
assert.ok(a.hata && /seçip/.test(a.hata));
console.log("aciklamaOku: tamam");
