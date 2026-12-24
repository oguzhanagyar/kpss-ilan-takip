# KPSS ilan takibi

Kariyer Kapısı'ndaki aktif devlet iş ilanlarını her sabah tarar; Ankara, Düzce, Bolu ve Eskişehir'deki kadrolardan
Uluslararası İlişkiler mezunu için uygun görünenleri bir web sayfasında listeler.

- **Site:** `docs/` klasörü GitHub Pages ile yayınlanır.
- **Tarama:** `tarayici.py` her sabah Türkiye'deki bir bilgisayarda çalışır (Kariyer Kapısı yurt dışı
  sunuculara, dolayısıyla GitHub Actions'a cevap vermiyor), `docs/data.json` ve `goruldu.json` dosyalarını
  güncelleyip bu repoya gönderir.
- **KPSS puanları** koda yazılmaz; taramayı yapan bilgisayardaki `profil.json` dosyasında durur
  (`{"P1": 00.0, "P2": 00.0, "P3": 00.0}` biçiminde, git'e girmez) ya da `KPSS_PROFIL` ortam değişkeninden okunur.

Her ilan için kadronun statüsü (memur, 4/B sözleşmeli, işçi, ajans personeli), il, kontenjan, son başvuru
tarihi ve bölüm/KPSS uygunluğu gösterilir. Uygunluk ilan metninden otomatik çıkarılır ve hatalı olabilir;
başvurmadan önce ilan metnini okuyun. Başvurular e-Devlet üzerinden kişinin kendisi tarafından yapılır.

Elle çalıştırmak için: `python3 tarayici.py && git add docs/data.json goruldu.json && git commit -m "İlan verisi" && git push`
