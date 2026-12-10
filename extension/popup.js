const VARSAYILAN_API = "http://127.0.0.1:8000";
const $ = (id) => document.getElementById(id);
let okunan = null;

async function apiAdresi() {
  const { api } = await chrome.storage.local.get("api");
  return (api || VARSAYILAN_API).replace(/\/$/, "");
}

function goster(id, metin, sinif = "") {
  const el = $(id);
  el.textContent = metin;
  el.className = `satir ${sinif}`;
}

function detaySayfasi(url) {
  const yol = new URL(url).pathname;
  return yol.startsWith("/ilan/");
}

function aciklamaOzeti(a) {
  const p = [];
  if (a.tramer_tutari) p.push(`tramer ${Number(a.tramer_tutari).toLocaleString("tr-TR")} TL`);
  else if (a.hasar_kaydi === false) p.push("hasar kaydı yok");
  else if (a.hasar_kaydi) p.push("hasar kaydı var");
  if (a.agir_hasar) p.push("AĞIR HASAR");
  if (a.degisen_parcalar && a.degisen_parcalar.length) p.push(`değişen: ${a.degisen_parcalar.join(", ")}`);
  const boya = [...(a.boyali_parcalar || []), ...(a.lokal_boyali_parcalar || [])];
  if (boya.length) p.push(`boyalı: ${boya.join(", ")}`);
  else if (a.boyali_parcalar && a.degisen_parcalar && !a.degisen_parcalar.length) p.push("boyasız, değişensiz");
  return p.length ? p.join(" · ") : "Açıklamada hasar bilgisi bulunamadı";
}

async function aciklamaModu(sekme, kaynak) {
  $("arama").style.display = "none";
  document.querySelector("label[for=arama]").style.display = "none";
  $("kaydet").textContent = "Açıklamayı analiz et";
  const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: sekme.id }, func: aciklamaOku });
  if (!result || result.hata) {
    goster("ozet", result ? result.hata : "Sayfa okunamadı.", "hata");
    return;
  }
  goster("ozet", result.ozet, "soluk");
  okunan = { mod: "aciklama", govde: { kaynak, sayfa_url: sekme.url, metin: result.metin, hasar_html: result.hasar_html } };
  $("kaydet").disabled = false;
}

async function aciklamaGonder(api) {
  goster("sonuc", "Analiz ediliyor… (ilk seferde 1-2 dakika sürebilir)");
  const r = await fetch(`${api}/api/aciklamalar`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(okunan.govde),
  });
  const s = await r.json();
  if (!r.ok) throw new Error(typeof s.detail === "string" ? s.detail : JSON.stringify(s.detail));
  if (s.durum === "hasar") {
    goster("sonuc", "Boya/değişen bölümü kaydedildi.", "tamam");
    return;
  }
  const not = s.durum === "tamam" ? "" : " (yerel model çalışmadı, yalnızca kural sonucu; tekrar deneyebilirsiniz)";
  goster("sonuc", aciklamaOzeti(s.alanlar) + not, s.durum === "tamam" ? "tamam" : "hata");
}

function siteBul(url) {
  const host = new URL(url).hostname;
  if (host.endsWith("arabam.com")) return "arabam";
  if (host.endsWith("sahibinden.com")) return "sahibinden";
  return null;
}

async function aramalariYukle(api, url) {
  const [aramalar, eslesen] = await Promise.all([
    fetch(`${api}/api/aramalar`).then((r) => r.json()),
    fetch(`${api}/api/aramalar/eslesen?url=${encodeURIComponent(url)}`).then((r) => r.json()),
  ]);
  const sec = $("arama");
  sec.innerHTML = "";
  for (const a of aramalar.filter((x) => x.aktif)) {
    const o = document.createElement("option");
    o.value = a.id;
    o.textContent = a.ad;
    sec.appendChild(o);
  }
  if (eslesen.arama_id) sec.value = String(eslesen.arama_id);
  sec.disabled = sec.options.length === 0;
  return sec.options.length;
}

async function baslat() {
  const api = await apiAdresi();
  $("api").value = api;
  const [sekme] = await chrome.tabs.query({ active: true, currentWindow: true });
  const kaynak = sekme && sekme.url ? siteBul(sekme.url) : null;
  if (!kaynak) {
    goster("site", "Bu sayfa desteklenmiyor. arabam.com ya da sahibinden.com arama sonuç sayfası açın.", "hata");
    return;
  }
  goster("site", kaynak === "arabam" ? "arabam.com" : "sahibinden.com");
  if (detaySayfasi(sekme.url)) {
    await aciklamaModu(sekme, kaynak);
    return;
  }

  const [{ result }] = await chrome.scripting.executeScript({
    target: { tabId: sekme.id },
    world: kaynak === "arabam" ? "MAIN" : "ISOLATED",
    func: kaynak === "arabam" ? arabamOku : sahibindenOku,
  });
  if (!result || result.hata) {
    goster("ozet", result ? result.hata : "Sayfa okunamadı.", "hata");
    return;
  }
  goster("ozet", result.ozet, "soluk");

  let aramaSayisi;
  try {
    aramaSayisi = await aramalariYukle(api, sekme.url);
  } catch (e) {
    goster("sonuc", `Sistem çalışmıyor (${api}). Bilgisayarda "docker compose up -d" çalıştırın.`, "hata");
    return;
  }
  if (!aramaSayisi) {
    goster("sonuc", "Önce arayüzden (http://127.0.0.1:3000/aramalar) bir arama tanımlayın.", "hata");
    return;
  }
  okunan = { kaynak, sayfa_url: sekme.url, veri: result.veri };
  $("kaydet").disabled = false;
}

async function kaydet() {
  const api = await apiAdresi();
  $("kaydet").disabled = true;
  if (okunan.mod === "aciklama") {
    try {
      await aciklamaGonder(api);
    } catch (e) {
      goster("sonuc", `Hata: ${e.message}`, "hata");
      $("kaydet").disabled = false;
    }
    return;
  }
  goster("sonuc", "Kaydediliyor…");
  try {
    const r = await fetch(`${api}/api/yakalamalar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...okunan, arama_id: Number($("arama").value) }),
    });
    const s = await r.json();
    if (!r.ok) throw new Error(s.detail ? JSON.stringify(s.detail) : r.statusText);
    if (s.durum !== "tamam") {
      goster("sonuc", `Kaydedilemedi: ${s.hata_mesaji}`, "hata");
      return;
    }
    const parcalar = [`${s.okunan} ilan okundu`, `${s.yeni} yeni`, `${s.dusen} fiyat düştü`];
    if (s.filtre_disi) parcalar.push(`${s.filtre_disi} filtre dışı`);
    if (s.atlanan) parcalar.push(`${s.atlanan} atlandı (TL değil)`);
    goster("sonuc", parcalar.join(" · "), "tamam");
  } catch (e) {
    goster("sonuc", `Hata: ${e.message}`, "hata");
    $("kaydet").disabled = false;
  }
}

$("kaydet").addEventListener("click", kaydet);
$("apiKaydet").addEventListener("click", async () => {
  await chrome.storage.local.set({ api: $("api").value.trim() });
  goster("sonuc", "Adres kaydedildi. Pencereyi kapatıp yeniden açın.", "tamam");
});
baslat().catch((e) => goster("sonuc", `Hata: ${e.message}`, "hata"));
