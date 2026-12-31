"""takvim.json'da vakti gelen Instagram karoselini ya da reelini yayınlar ve ilk yorumu atar.

Gönderi türleri: "karosel" (slaytlar: GORSEL_TABAN altında) ve
"reel" (video + kapak: docs/ altında, GitHub Pages'ten VIDEO_TABAN ile sunulur).

Instagram API (Instagram ile giriş) kullanır: graph.instagram.com
Gerekli ortam değişkenleri:
  IG_TOKEN       uzun ömürlü erişim anahtarı (60 gün)
  GORSEL_TABAN   görsellerin herkese açık kök adresi, ör.
                 https://raw.githubusercontent.com/<kullanici>/<depo>/main/
                 (GitHub Actions içinde boşsa otomatik bulunur)
İsteğe bağlı:
  IG_USER_ID     boşsa /me üzerinden bulunur
  IG_API_SURUM   varsayılan v23.0
  GECIKME_SAAT   bu kadar saatten eski kaçmış gönderi otomatik atılmaz (varsayılan 6)

Kullanım:
  python ig_yayinla.py              # vakti gelen ilk gönderiyi yayınla
  python ig_yayinla.py --kuru       # hiçbir şey göndermeden ne yapacağını yazdır
  python ig_yayinla.py --kontrol    # anahtarı ve hesabı doğrula, görsel adreslerini dene
  python ig_yayinla.py --zorla KOD  # zamanını beklemeden belirli gönderiyi yayınla (test)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

import requests

KOK = os.path.dirname(os.path.abspath(__file__))
TAKVIM = os.path.join(KOK, "takvim.json")
SURUM = os.environ.get("IG_API_SURUM", "v23.0")
API = f"https://graph.instagram.com/{SURUM}"
FB_API = f"https://graph.facebook.com/{SURUM}"
VARSAYILAN_IG_ID = "17841412335837612"  # onozlabs


class IGHata(Exception):
    pass


def istek(yontem: str, yol: str, token: str, **params) -> dict:
    params["access_token"] = token
    r = requests.request(yontem, f"{API}/{yol}", params=params if yontem == "GET" else None,
                         data=params if yontem != "GET" else None, timeout=60)
    try:
        veri = r.json()
    except ValueError:
        raise IGHata(f"{yol}: HTTP {r.status_code} {r.text[:300]}")
    if r.status_code >= 400 or "error" in veri:
        hata = veri.get("error", {})
        raise IGHata(f"{yol}: {hata.get('message', veri)} (kod {hata.get('code')}, "
                     f"alt kod {hata.get('error_subcode')})")
    return veri


def taban_adres() -> str:
    taban = os.environ.get("GORSEL_TABAN", "").strip()
    if not taban and os.environ.get("GITHUB_REPOSITORY"):
        dal = os.environ.get("GITHUB_REF_NAME", "main")
        taban = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{dal}/"
    if not taban:
        raise SystemExit("GORSEL_TABAN tanımlı değil.")
    return taban if taban.endswith("/") else taban + "/"


def kullanici(token: str) -> tuple[str, str]:
    """Instagram girişi anahtarı mı, Facebook (işletme) girişi anahtarı mı, kendisi anlar."""
    global API
    try:
        me = istek("GET", "me", token, fields="user_id,username")
        return os.environ.get("IG_USER_ID") or me.get("user_id") or me["id"], me.get("username", "?")
    except IGHata as e:
        print(f"  Instagram girişi anahtarı değil ({e}); Facebook API deneniyor.")
    API = FB_API
    uid = os.environ.get("IG_USER_ID") or VARSAYILAN_IG_ID
    hesap = istek("GET", uid, token, fields="username")
    return uid, hesap.get("username", "?")


def hazir_bekle(kap_id: str, token: str, sure: int = 120) -> None:
    bitis = time.time() + sure
    while time.time() < bitis:
        durum = istek("GET", kap_id, token, fields="status_code,status").get("status_code")
        if durum == "FINISHED":
            return
        if durum in ("ERROR", "EXPIRED"):
            raise IGHata(f"kapsayıcı {kap_id} durumu {durum}")
        time.sleep(4)
    raise IGHata(f"kapsayıcı {kap_id} {sure} sn içinde hazır olmadı")


def karosel_yayinla(g: dict, uid: str, token: str, taban: str) -> dict:
    cocuklar = []
    for i, slayt in enumerate(g["slaytlar"]):
        p = {"image_url": taban + slayt, "is_carousel_item": "true"}
        if i == 0 and g.get("alt_metin"):
            try:
                cocuklar.append(istek("POST", f"{uid}/media", token, alt_text=g["alt_metin"], **p)["id"])
                continue
            except IGHata as e:
                print(f"  alt metin kabul edilmedi, alt metinsiz deneniyor: {e}")
        cocuklar.append(istek("POST", f"{uid}/media", token, **p)["id"])
        print(f"  slayt {i + 1}/{len(g['slaytlar'])} yüklendi")
    for c in cocuklar:
        hazir_bekle(c, token)

    kap = istek("POST", f"{uid}/media", token, media_type="CAROUSEL",
                children=",".join(cocuklar), caption=g["aciklama"])["id"]
    hazir_bekle(kap, token)
    medya = istek("POST", f"{uid}/media_publish", token, creation_id=kap)["id"]
    link = istek("GET", medya, token, fields="permalink").get("permalink", "")
    return {"medya_id": medya, "link": link}


def video_taban() -> str:
    """Reel videoları GitHub Pages'ten (docs/) sunulur: doğru video/mp4 türüyle gelir."""
    taban = os.environ.get("VIDEO_TABAN", "").strip()
    if not taban and os.environ.get("GITHUB_REPOSITORY"):
        sahip, depo = os.environ["GITHUB_REPOSITORY"].split("/", 1)
        taban = f"https://{sahip}.github.io/{depo}/"
    if not taban:
        taban = "https://idikuterke.github.io/onoz-ig-yayin/"
    return taban if taban.endswith("/") else taban + "/"


def reel_yayinla(g: dict, uid: str, token: str) -> dict:
    taban = video_taban()
    p = {"media_type": "REELS", "video_url": taban + g["video"], "caption": g["aciklama"],
         "share_to_feed": "true"}
    if g.get("kapak"):
        p["cover_url"] = taban + g["kapak"]
    if g.get("ortaklar"):  # ortak gönderi daveti; karşı hesap uygulamadan kabul eder
        p["collaborators"] = json.dumps(g["ortaklar"])
    kap = istek("POST", f"{uid}/media", token, **p)["id"]
    print(f"  video yüklendi, işleniyor: {g['video']}")
    hazir_bekle(kap, token, sure=900)
    medya = istek("POST", f"{uid}/media_publish", token, creation_id=kap)["id"]
    link = istek("GET", medya, token, fields="permalink").get("permalink", "")
    return {"medya_id": medya, "link": link}


def ilk_dosya(g: dict) -> str:
    return g["video"] if g.get("tur") == "reel" else g["slaytlar"][0]


def kaydet(takvim: dict) -> None:
    with open(TAKVIM, "w", encoding="utf-8") as f:
        json.dump(takvim, f, ensure_ascii=False, indent=2)
        f.write("\n")


METRIKLER = ["reach", "views", "likes", "comments", "saved", "shares", "total_interactions"]


def metrik_topla(takvim: dict, simdi: dt.datetime) -> int:
    """Yayından 7 gün geçmiş, ölçülmemiş gönderilerin istatistiklerini takvime yazar."""
    token = os.environ.get("IG_TOKEN", "").strip()
    bekleyen = [g for g in takvim["gonderiler"]
                if g.get("durum") == "yayinlandi" and g.get("medya_id") and "metrik_7g" not in g
                and g.get("yayin_zamani")
                and simdi - dt.datetime.fromisoformat(g["yayin_zamani"]) >= dt.timedelta(days=7)]
    if not bekleyen or not token:
        return 0
    kullanici(token)  # doğru API kökünü seçer
    for g in bekleyen:
        olcum = {"zaman": simdi.isoformat(timespec="seconds")}
        for m in METRIKLER:  # tek tek: desteklenmeyen biri ötekileri bozmasın
            try:
                veri = istek("GET", f"{g['medya_id']}/insights", token, metric=m)["data"]
                olcum[m] = veri[0]["values"][0]["value"] if veri else None
            except (IGHata, KeyError, IndexError) as e:
                olcum[m] = None
                print(f"  {g['kod']} {m} alınamadı: {e}")
        g["metrik_7g"] = olcum
        print(f"7. gün metriği: {g['kod']} {olcum}")
    kaydet(takvim)
    return len(bekleyen)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--kontrol", action="store_true")
    ap.add_argument("--zorla", metavar="KOD")
    ap.add_argument("--metrik", action="store_true", help="yalnız 7. gün metriklerini topla")
    a = ap.parse_args()

    with open(TAKVIM, encoding="utf-8") as f:
        takvim = json.load(f)
    simdi = dt.datetime.now(dt.timezone.utc)
    gecikme = dt.timedelta(hours=float(os.environ.get("GECIKME_SAAT", "6")))

    if a.metrik:
        metrik_topla(takvim, simdi)
        return 0

    if a.kontrol:
        token = os.environ.get("IG_TOKEN", "").strip()
        if not token:
            print("IG_TOKEN tanımlı değil.")
            return 1
        uid, ad = kullanici(token)
        print(f"Hesap: @{ad} (kimlik {uid})")
        taban = taban_adres()
        siradaki = next((g for g in takvim["gonderiler"] if g["durum"] == "bekliyor"), None)
        if siradaki:
            url = (video_taban() if siradaki.get("tur") == "reel" else taban) + ilk_dosya(siradaki)
            r = requests.head(url, timeout=30)
            print(f"Görsel adresi {r.status_code} {r.headers.get('content-type')}: {url}")
            print(f"Sıradaki: {siradaki['kod']} @ {siradaki['zaman']}")
        return 0

    if a.zorla:
        adaylar = [g for g in takvim["gonderiler"] if g["kod"] == a.zorla and g["durum"] == "bekliyor"]
    else:
        adaylar = []
        for g in takvim["gonderiler"]:
            if g["durum"] != "bekliyor":
                continue
            zaman = dt.datetime.fromisoformat(g["zaman"])
            if zaman > simdi:
                continue
            if simdi - zaman > gecikme:
                if a.kuru:
                    print(f"[kuru] KAÇTI olarak işaretlenecekti: {g['kod']}")
                    continue
                # Gece yarısı yayın yapmak yerine ertesi akşam aynı saate kaydır; kuyrukta kalsın.
                yeni = zaman
                while yeni + gecikme < simdi:
                    yeni += dt.timedelta(days=1)
                g.setdefault("kaydirmalar", []).append(f"{g['zaman']} -> {yeni.isoformat()}")
                g["zaman"] = yeni.isoformat()
                print(f"KAÇTI: {g['kod']} — {g['zaman']} saatine kaydırıldı.")
                kaydet(takvim)
                if yeni > simdi:
                    continue
            adaylar.append(g)

    if not adaylar:
        siradaki = next((g for g in takvim["gonderiler"] if g["durum"] == "bekliyor"), None)
        print("Vakti gelen gönderi yok." + (f" Sıradaki: {siradaki['kod']} @ {siradaki['zaman']}" if siradaki else ""))
        return 1 if any(g["durum"] == "kacti" for g in takvim["gonderiler"]) else 0

    g = adaylar[0]  # her çalışmada en fazla bir gönderi
    reel = g.get("tur") == "reel"
    icerik = f"reel {g['video']}" if reel else f"{len(g['slaytlar'])} slayt"
    print(f"Yayınlanacak: {g['kod']} — {g['baslik']} ({icerik})")
    if a.kuru:
        kok = video_taban() if reel else os.environ.get('GORSEL_TABAN', '(Actions içinde bulunur)')
        print(f"[kuru] dosya kökü: {kok}")
        print(f"[kuru] açıklama {len(g['aciklama'])} karakter; ilk yorum: {g['ilk_yorum']}")
        return 0

    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("IG_TOKEN henüz tanımlı değil; yayın atlandı, gönderi bekliyor.")
        return 0
    uid, ad = kullanici(token)
    try:
        sonuc = reel_yayinla(g, uid, token) if reel else karosel_yayinla(g, uid, token, taban_adres())
    except IGHata as e:
        g.setdefault("hatalar", []).append(f"{simdi:%Y-%m-%d %H:%M} UTC: {e}")
        kaydet(takvim)
        print(f"HATA: {e}", file=sys.stderr)
        return 1

    # Önce kaydet: yorum adımı çökse bile gönderi ikinci kez atılmasın.
    g.update(durum="yayinlandi", yayin_zamani=simdi.isoformat(timespec="seconds"), **sonuc)
    kaydet(takvim)
    print(f"Yayınlandı (@{ad}): {sonuc['link']}")

    try:
        yorum = istek("POST", f"{sonuc['medya_id']}/comments", token, message=g["ilk_yorum"])
        g["yorum_id"] = yorum["id"]
        kaydet(takvim)
        print("İlk yorum atıldı. Sabitlemeyi telefondan yap (API sabitleyemiyor).")
    except IGHata as e:
        g["yorum_hatasi"] = str(e)
        kaydet(takvim)
        print(f"Gönderi yayında ama ilk yorum atılamadı: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
