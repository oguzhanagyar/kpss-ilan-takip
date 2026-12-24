#!/usr/bin/env python3
"""Kariyer Kapısı'ndaki aktif kamu iş ilanlarını tarar; Ankara, Düzce, Bolu ve Eskişehir kadrolarından
Uluslararası İlişkiler mezunu ve verilen KPSS puanlarına uygun görünenleri seçer.

KPSS puanları koda yazılmaz:
  - GitHub Actions'ta KPSS_PROFIL adlı secret'tan okunur, örn. {"P1": 61.1, "P2": 61.4, "P3": 61.7}
  - Yerelde aynı biçimdeki profil.json dosyasından okunur (git'e girmez).

Çıktılar: docs/data.json (site verisi), goruldu.json (daha önce görülen ilanlar)
"""
import json, os, re, sys, datetime, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

KLASOR = Path(__file__).resolve().parent
API = "https://api.kariyerkapisi.gov.tr/api"
SITE = "https://kariyerkapisi.gov.tr"

IL_ADLARI = {"ANKARA": "Ankara", "DÜZCE": "Düzce", "BOLU": "Bolu", "ESKİŞEHİR": "Eskişehir",
             "BAKANLIK MERKEZ TEŞKİLATI": "Ankara (merkez)"}
ILLER = set(IL_ADLARI)
BOLUM_ANAHTARLARI = ["uluslararası ilişkiler", "siyaset bilimi ve uluslararası"]
GENEL_LISANS = ["herhangi bir lisans", "lisans programlarının herhangi", "herhangi bir fakülte",
                "herhangi bir bölüm", "dört yıllık", "4 yıllık", "her hangi bir lisans",
                "lisans mezunu olmak", "en az lisans", "herhangi bir yükseköğretim"]
YAKIN_FAKULTE = ["iktisadi ve idari bilimler", "siyasal bilgiler", "sosyal bilimler fakültesi"]
TEKNIK_KADRO = ["bilişim", "yazılım", "mühendis", "yapay zek", "devops", "sistem uzmanı", "test uzmanı",
                "sızma testi", "avukat", "diyetisyen", "restoratör", "hemşire", "tekniker", "teknisyen", "aşçı"]
# Devlet iş ilanı olmayan türler (burs, terfi, askeri alım, akademik kadro vb.)
HARIC_TURLER = ["yurt dışı eğitim", "görevde yükselme", "belge başvurusu", "yeterlik sınavı",
                "askeri personel", "hakim ve savcı", "öğretim üyesi", "öğretim görevlisi", "araştırma görevlisi"]


def profil_oku():
    ham = os.environ.get("KPSS_PROFIL") or (KLASOR / "profil.json").read_text()
    p = json.loads(ham)
    return {k.upper(): float(v) for k, v in p.items()}


PUANLAR = profil_oku()


def post(yol, veri):
    req = urllib.request.Request(API + yol, data=json.dumps(veri).encode(),
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0 (kpss-ilan-takip)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        govde = r.read()
        return json.loads(govde) if govde else None


def kucult(s):
    s = re.sub(r"\[/?[a-z]+(=[^\]]*)?\]", " ", s or "")
    return s.replace("I", "ı").replace("İ", "i").lower()


def statu_bul(ilan_turu, kurum, baslik, metin):
    """Kadronun hukuki statüsü: (kod, etiket, açıklama)"""
    t, k, b = kucult(ilan_turu), kucult(kurum), kucult(baslik)
    if "kalkınma ajansı" in k:
        return "ajans", "Ajans personeli", "Kalkınma ajansı çalışanı; İş Kanunu'na tabidir, memur değildir."
    if "işçi" in t or "işçi" in b:
        return "isci", "Kamu işçisi", "Devlette işçi kadrosu; İş Kanunu'na tabidir, memur değildir."
    if "a grubu" in t:
        return "memur", "Memur (kariyer meslek)", "Kadrolu devlet memuru; uzman/müfettiş yardımcılığı gibi kariyer meslek."
    if "b grubu" in t:
        return "memur", "Memur (kadrolu)", "Kadrolu devlet memuru (657 sayılı Kanun)."
    if "sözleşmeli" in t or "sözleşmeli" in b or "4/b" in metin or "4-b" in b:
        if "proje bazlı" in b:
            return "sozlesmeli", "Sözleşmeli (proje bazlı)", "Belirli süreli sözleşmeli personel; kadroya geçiş hakkı yoktur."
        if re.search(r"a\.ş\.|anonim şirketi|işletmesi", k):
            return "sozlesmeli", "Sözleşmeli (kamu şirketi)", "Kamu iktisadi teşebbüsünde sözleşmeli personel."
        return "sozlesmeli", "Sözleşmeli memur (4/B)", "657/4-B sözleşmeli personel; şartlar oluşunca kadroya geçiş hakkı vardır."
    return "memur", "Memur (kadrolu)", "Kadrolu devlet memuru (657 sayılı Kanun)."


def kpss_degerlendir(metin):
    """(durum, açıklama). durum: 'yok' | 'yeterli' | 'yetersiz' | 'belirsiz'. Açıklamada kişinin puanı yazmaz."""
    if re.search(r"kpss[^.]{0,60}(aranmayacak|aranmaz|şartı aranma)", metin):
        return "yok", "KPSS şartı yok"
    if "kpss" not in metin:
        return "belirsiz", "KPSS bilgisi ilanda bulunamadı"
    esikler = []
    for m in re.finditer(r"kpss", metin):
        pencere = metin[m.start(): m.start() + 300]
        tur = re.search(r"kpss\s*-?\s*(p\s*\d{1,3})", pencere)
        for n in re.finditer(r"(?:en az\s*)?(?<![p\d])(\d{2})(?:[.,]\d+)?\s*(?:\([^)]{0,25}\)\s*)?"
                             r"(?:ve üzeri\w*|ve üstü\w*)?\s*(?:bir\s*)?puan", pencere):
            deger = int(n.group(1))
            if 40 <= deger <= 100:
                esikler.append((deger, tur.group(1).replace(" ", "").upper() if tur else "?"))
    if not esikler:
        return "belirsiz", "KPSS isteniyor; taban puan ilanda tabloda ya da sıralamayla belirleniyor"
    turler = {t for _, t in esikler if t != "?"}
    if turler and not turler & set(PUANLAR):
        return "yetersiz", f"KPSS {'/'.join(sorted(turler))} isteniyor; bu puan türü sizde yok"
    taban, tur = max((d, t) for d, t in esikler if t in PUANLAR or t == "?")
    tur_ad = tur if tur != "?" else "P3"
    if taban > PUANLAR.get(tur_ad, 0):
        return "yetersiz", f"KPSS {tur_ad} en az {taban} isteniyor; puanınız yetmiyor"
    return "yeterli", f"KPSS {tur_ad} en az {taban}; puanınız yeterli"


def bolum_degerlendir(metin):
    if any(k in metin for k in BOLUM_ANAHTARLARI):
        return "evet", "Uluslararası İlişkiler bölümü kabul ediliyor"
    gecici = metin.replace("ön lisans", "").replace("önlisans", "")
    if "lisans" not in gecici and ("ön lisans" in metin or "ortaöğretim" in metin or "lise" in metin):
        return "hayir", "Lise / ön lisans mezunları için"
    if any(k in metin for k in GENEL_LISANS):
        return "muhtemel", "Herhangi bir lisans bölümü kabul ediliyor gibi"
    if any(k in metin for k in YAKIN_FAKULTE):
        return "muhtemel", "İİBF / Siyasal Bilgiler mezunları sayılmış; bölümünüzü kontrol edin"
    return "hayir", "Uluslararası İlişkiler bölümü kabul edilmiyor"


def deneyim_var(metin):
    return bool(re.search(r"(\d+|bir|iki|üç|dört|beş)\s*\(?[^)]{0,10}\)?\s*yıl[^.]{0,80}(tecrübe|deneyim)", metin))


def main():
    simdi = datetime.datetime.now(ZoneInfo("Europe/Istanbul"))
    bugun = simdi.strftime("%Y-%m-%d")
    goruldu_dosya = KLASOR / "goruldu.json"
    goruldu = json.loads(goruldu_dosya.read_text()) if goruldu_dosya.exists() else {}

    ilanlar = post("/ilan/SearchIlanPublic", {"krM_ID": 0, "searchText": "", "il": "0", "ilanTuru": "0"}) or []
    if not ilanlar:
        sys.exit("Kariyer Kapısı boş liste döndürdü; veri güncellenmedi.")
    kayitlar = []

    for ilan in ilanlar:
        guid = ilan["guid"]
        tur = ilan.get("ilanTuru", "").strip(" ,")
        if any(h in kucult(tur) for h in HARIC_TURLER):
            continue
        baslik = ilan["ilanBaslik"].strip()
        kurum = ilan.get("kurumAdi", "").strip()
        ilan_adi = baslik.split(" - ", 1)[1].strip() if " - " in baslik else baslik
        bitis = (ilan.get("bitTarih") or "")[:10]
        goruldu.setdefault(guid, bugun)
        # basTarih / bitTarih Türkiye saatiyle gelir, ör. "2026-12-21T14:00:00"
        ortak = dict(kurum=kurum, ilan=ilan_adi, bitis=bitis, ilk=goruldu[guid],
                     baslangic=(ilan.get("basTarih") or "")[:16], bitisSaat=(ilan.get("bitTarih") or "")[11:16])

        if ilan.get("ilanTipi") != 1:  # başvurusu başka sitede olan ilanlar
            if "merkezi yerleştirme" in kucult(tur + " " + baslik):
                kod, etiket, acik = statu_bul(tur, kurum, baslik, "")
                kayitlar.append(dict(ortak, id=guid, grup="osym", statu=kod, statuAd=etiket, statuAciklama=acik,
                                     kadro="ÖSYM ile tercih (KPSS puanıyla yerleştirme)", il="Kılavuza bakın",
                                     link=ilan.get("basvuruLinki", "").strip() or "https://ais.osym.gov.tr",
                                     notlar=["Tercih kılavuzunda Ankara, Düzce, Bolu ve Eskişehir için Uluslararası İlişkiler kodlu kadroları arayın"]))
            continue

        try:
            detay = post("/ilan/GetIlanPreviewPublic", {"IlanGuid": guid}) or {}
            altlar = post("/altilan/GetAltIlanInfoByIlanIdPublic", {"IlanGuid": guid}) or []
        except Exception as e:  # tek ilan hatası taramayı durdurmasın
            print(f"Uyarı: {baslik[:60]} okunamadı: {e}", file=sys.stderr)
            continue
        ana = kucult(detay.get("ilanMetni"))
        kod, etiket, acik = statu_bul(tur, kurum, baslik, ana)
        if not altlar:
            altlar = [{"ilanBaslik": "", "ilanMetni": "", "kontenjanList": [{"il": "?", "kontenjan": detay.get("kontenjan")}]}]
        for sira, alt in enumerate(altlar):
            kont_list = alt.get("kontenjanList") or []
            il_ad = lambda k: k.get("il", "").split("/")[0].strip().upper()
            iller = {il_ad(k) for k in kont_list}
            hedef = iller & ILLER
            if not hedef and "?" not in iller:
                continue
            altm = kucult(alt.get("ilanMetni"))
            kpss_d, kpss_a = kpss_degerlendir(altm + " " + ana)
            bol_d, bol_a = bolum_degerlendir(altm or ana)
            kadro_adi = (alt.get("ilanBaslik") or alt.get("unvan") or "").strip()
            if bol_d != "evet" and any(k in kucult(kadro_adi + " " + (alt.get("unvan") or "") + " " + baslik) for k in TEKNIK_KADRO):
                bol_d, bol_a = "hayir", "Teknik / meslek kadrosu, bölümünüze uygun değil"
            notlar = [bol_a, kpss_a] + (["Mesleki deneyim şartı var"] if deneyim_var(altm) else [])
            if bol_d == "hayir" or kpss_d == "yetersiz":
                grup = "elenen"
            elif bol_d == "evet" and kpss_d in ("yok", "yeterli"):
                grup = "uygun"
            else:
                grup = "kontrol"
            il_goster = ", ".join(sorted(IL_ADLARI.get(i, i) for i in (hedef or iller)))
            kayitlar.append(dict(ortak, id=f"{guid}-{sira}", grup=grup, statu=kod, statuAd=etiket, statuAciklama=acik,
                                 kadro=kadro_adi or ilan_adi, il=il_goster,
                                 kontenjan=sum((k.get("kontenjan") or 0) for k in kont_list if il_ad(k) in ILLER) or None,
                                 link=f"{SITE}/IlanDetay?i={guid}", notlar=notlar))

    aktif = {i["guid"] for i in ilanlar}
    goruldu = {g: t for g, t in goruldu.items() if g in aktif}  # kapanan ilanları unut
    goruldu_dosya.write_text(json.dumps(goruldu, ensure_ascii=False, indent=1) + "\n")

    veri = {"guncelleme": simdi.isoformat(timespec="minutes"), "taranan": len(ilanlar),
            "profil": {"bolum": "Uluslararası İlişkiler (lisans)", "iller": ["Ankara", "Düzce", "Bolu", "Eskişehir"]},
            "ilanlar": sorted(kayitlar, key=lambda x: (x["bitis"], x["kurum"]))}
    (KLASOR / "docs" / "data.json").write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    from collections import Counter
    sayac = Counter(k["grup"] for k in kayitlar)
    print(f"{len(ilanlar)} ilan tarandı · uygun {sayac['uygun']} · kontrol {sayac['kontrol']} · "
          f"ÖSYM {sayac['osym']} · elenen {sayac['elenen']}")
    for k in kayitlar:
        if k["grup"] in ("uygun", "kontrol") and k["ilk"] == bugun:
            print(f"YENİ [{k['grup']}] {k['statuAd']} · {k['kurum']} · {k['kadro']} · son gün {k['bitis']} · {k['link']}")


if __name__ == "__main__":
    main()
