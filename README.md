# KPSS ilan takibi

Kariyer Kapısı'ndaki aktif devlet iş ilanlarını her sabah tarar; Ankara ve Düzce'deki kadrolardan
Uluslararası İlişkiler mezunu için uygun görünenleri bir web sayfasında listeler.

- **Site:** `docs/` klasörü GitHub Pages ile yayınlanır.
- **Tarama:** `.github/workflows/tara.yml` her gün 09:00'da (Türkiye saati) `tarayici.py`'yi çalıştırır,
  `docs/data.json` ve `goruldu.json` dosyalarını günceller.
- **KPSS puanları** koda yazılmaz; `KPSS_PROFIL` adlı repo secret'ında durur:
  `{"P1": 00.0, "P2": 00.0, "P3": 00.0}`. Yerelde aynı biçimde `profil.json` dosyası kullanılır (git'e girmez).

Her ilan için kadronun statüsü (memur, 4/B sözleşmeli, işçi, ajans personeli), il, kontenjan, son başvuru
tarihi ve bölüm/KPSS uygunluğu gösterilir. Uygunluk ilan metninden otomatik çıkarılır ve hatalı olabilir;
başvurmadan önce ilan metnini okuyun. Başvurular e-Devlet üzerinden kişinin kendisi tarafından yapılır.

Elle çalıştırmak için: Actions → "Günlük ilan taraması" → Run workflow.
