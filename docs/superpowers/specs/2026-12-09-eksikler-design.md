# Kalan eksikler — tasarım

## 1. Serbest metinle arama
"2018 sonrası, boyasız, dizel Passat, 1,5 milyon altı" gibi bir cümle arama formunun filtrelerine çevrilir;
kullanıcı formu görüp kaydeder (doğrudan kaydedilmez).
- Önce kural tabanlı ayrıştırıcı (`app/serbest.py`): yıl (2018 sonrası/öncesi/2015-2019), km (150 bin km altı),
  fiyat (1,5 milyon altı / 800 bin üstü / 500-700 bin arası), yakıt, vites, kasa, renk, il, satıcı tipi,
  marka/model (bilinen marka/model listesinden).
- Model (bulut, yoksa Ollama) yalnızca kuralın bulamadığı alanları doldurur; yanıt izinli değerlere göre
  doğrulanır, uydurma marka/il atılır.
- Filtreye karşılığı olmayan istekler (boyasız, hasarsız, tramersiz) "filtreye çevrilemedi" diye listelenir.
- `POST /api/aramalar/serbest` → `{filtreler, cevrilemeyen, kaynak}`. Arama formunda "Cümleyle anlat" alanı.

## 2. Kararlardan öğrenme
- "İlgilenmiyorum" derken isteğe bağlı neden: pahalı, km yüksek, hasarlı, renk, konum, satıcı tipi,
  satılmış, diğer (`ilanlar.ilgilenmeme_nedeni`). "Satılmış" ayrıca ilanı satıldı olarak işaretler
  (`ilanlar.satildi`); satıcı modu bunu "kalktı"dan daha güvenilir sayar.
- Öğrenilen kurallar (`app/tercih.py`): aynı nedenle en az 2 kez reddedilen renk/il/satıcı tipi; "km yüksek"
  denen en düşük km; "pahalı" denen en düşük piyasa sapması; "hasarlı" → hasar/tramer kaydı olanlar.
- Kişisel puan: takip edilen ve reddedilen ilanlardan (her biri en az 3) yakın komşu oyu, 0-100.
- Kullanım: ilan listesinde "Bana uygun" sıralaması ve "tercihinize uymuyor: renk" etiketi; kayıt bildiriminde
  kurala uymayan yeni ilanlar satır olarak gösterilmez, sayıları verilir; "Tercihler" sayfası kuralları
  gösterir ve sıfırlanabilir.

## 3. Küçük düzeltmeler
- Model çağrıları (açıklama, rapor, özet) sırasında veritabanı bağlantısı açık tutulmaz.
- Başarısız rapor analizi aynı metin için yinelenen satır bırakmaz (aynı metin özeti güncellenir).
- Kayıt özetlerinin push ile gönderilmesi ayarla kapatılabilir (`KAYIT_PUSH=false`), Telegram etkilenmez.
- Fiyat eğilimi: haftalık ham medyan yerine yıl/km/vitese göre düzeltilmiş fiyat endeksi (bileşim yanlılığı).
- Günlük özet sayı denetimi: yüzde ve TL ile yazılan sayılar küçük olsa da girdide olmalı.

## Kullanıcıya kalanlar
Gerçek push teslimi, sahibinden ayrıştırıcısı, arabam açıklama seçicisi, yakıt/sigorta değerleri,
Kapı 2 ölçümü, mevsimsellik (bir yıllık veri), ek siteler.
