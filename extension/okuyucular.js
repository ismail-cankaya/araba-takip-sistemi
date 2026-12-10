// Bu iki fonksiyon chrome.scripting.executeScript ile SEKMEDE çalışır; bu yüzden kendi
// içlerinde bağımsız olmalılar (dışarıdaki değişkenlere erişemezler).
// Yalnızca kullanıcının açtığı sayfayı okurlar: sayfa açmaz, tıklamaz, istek atmazlar.

/** arabam.com: sayfanın kendi `window.model` verisinden yalnızca izin verilen alanlar. */
function arabamOku() {
  const m = window.model;
  if (!m || !Array.isArray(m.Documents)) {
    return { hata: "Bu sayfada ilan listesi yok. Bir arama sonuç sayfası açın (doğrulama ekranındaysanız sayfanın açılmasını bekleyin)." };
  }
  const ALANLAR = ["Id", "Url", "ModelName", "Year", "Km", "FormattedPrice", "City", "Town",
    "LightDetailProperties", "Properties", "PhotoPath", "StartedAtString"];
  const IZINLI_OZELLIK = ["Yakıt tipi", "Vites tipi", "İlan Sahibi"];
  const dokumanlar = m.Documents.map((d) => {
    const o = {};
    for (const k of ALANLAR) if (k in d) o[k] = d[k];
    o.Categories = (d.Categories || []).map((c) => ({ Name: c.Name, IsBrand: c.IsBrand }));
    o.DetailedProperties = (d.DetailedProperties || []).filter((p) => IZINLI_OZELLIK.includes(p.Key));
    o.PropertyListWithKey = (d.PropertyListWithKey || []).filter((p) => p.Name === "Renk");
    return o;
  });
  const veri = { Total: m.Total, TotalPages: m.TotalPages, Page: m.Page, Documents: dokumanlar };
  try {
    const alt = window.facets[0].Items[0].SubCategories;
    veri.facets = [{ Items: [{ SubCategories: alt.filter((k) => k.IsBrand)
      .map((k) => ({ Name: k.Name, IsBrand: true, AbsoluteUrl: k.AbsoluteUrl })) }] }];
  } catch (e) { /* marka listesi bu sayfada yok */ }
  return {
    veri,
    ozet: `Sayfa ${m.Page} / ${m.TotalPages} · ${dokumanlar.length} ilan · toplam ${Number(m.Total).toLocaleString("tr-TR")}`,
  };
}

/** sahibinden.com: sonuç tablosunun HTML'i; ilan başlıkları (satıcı adı içerebilir) silinerek. */
function sahibindenOku() {
  const metin = (document.body && document.body.innerText || "").slice(0, 1000);
  if (location.pathname.startsWith("/cs/") || /Tarayıcınızı kontrol ediyoruz/i.test(metin)) {
    return { hata: "Doğrulama ekranındasınız. Sayfa açıldıktan sonra tekrar deneyin." };
  }
  const tablo = document.querySelector("#searchResultsTable");
  if (!tablo) {
    return { hata: "Bu sayfada ilan tablosu yok. Bir arama sonuç sayfası açın." };
  }
  const kopya = tablo.cloneNode(true);
  kopya.querySelectorAll(".searchResultsTitleValue a, a.classifiedTitle").forEach((a) => { a.textContent = ""; });
  kopya.querySelectorAll(".searchResultsTitleValue").forEach((td) => {
    td.querySelectorAll(":scope > :not(a)").forEach((n) => n.remove());
  });
  const satir = kopya.querySelectorAll("tr.searchResultsItem[data-id]").length;
  const toplamEl = document.querySelector(".result-text, .searchResultsRowClass .result-text");
  return {
    veri: { html: kopya.outerHTML, toplam_metni: toplamEl ? toplamEl.innerText : null },
    ozet: `${satir} ilan`,
  };
}

/** İlan detay sayfası: açıklama metni ve boya/değişen bölümü (satıcı adı, telefon, başlık alınmaz).
 *  Bilinen bir açıklama kutusu bulunamazsa kullanıcının fareyle seçtiği metin kullanılır.
 *  Eklenti yalnızca bu fonksiyonu sayfaya enjekte eder: yardımcılar içeride kalmalı. */
function aciklamaOku() {
  const sec = (s) => { try { return document.querySelector(s); } catch (e) { return null; } };

  // Boya/değişen bölümü: arabam.com sekmesi ya da sahibinden.com şeması + yalnızca "Ağır Hasar" satırı.
  let hasarHtml = "";
  const arabam = sec("#tab-damage-information");
  if (arabam) hasarHtml = arabam.outerHTML;
  const sahibinden = sec(".damage-area");
  if (sahibinden) {
    hasarHtml = sahibinden.outerHTML;
    let satirlar = [];
    try { satirlar = Array.from(document.querySelectorAll(".classifiedInfo li")); } catch (e) { /* yok */ }
    const agir = satirlar.find((li) => /ağır hasar/i.test(String(li.innerText || li.textContent || "")));
    if (agir) hasarHtml += `<div class="classifiedInfo"><ul>${agir.outerHTML}</ul></div>`;
  }
  const ek = hasarHtml ? { hasar_html: hasarHtml.slice(0, 200000) } : {};
  const hasarNotu = hasarHtml ? " + boya/değişen bölümü" : "";

  const SECICILER = ["#classifiedDescription", "#tab-description", ".tab-description",
    ".description-content", ".classified-description", "[data-testid='description']"];
  for (const s of SECICILER) {
    const el = sec(s);
    const t = el ? String(el.innerText || el.textContent || "").trim() : "";
    if (t.length >= 20) return { metin: t.slice(0, 20000), ozet: `Açıklama bulundu (${t.length} karakter)${hasarNotu}`, ...ek };
  }
  const secim = String(window.getSelection ? window.getSelection() : "").trim();
  if (secim.length >= 20) return { metin: secim.slice(0, 20000), ozet: `Seçili metin (${secim.length} karakter)${hasarNotu}`, ...ek };
  if (hasarHtml) return { ozet: "Açıklama bulunamadı; yalnızca boya/değişen bölümü gönderilecek", ...ek };
  return { hata: "Açıklama bulunamadı. Açıklama metnini fareyle seçip eklentiyi yeniden açın." };
}
