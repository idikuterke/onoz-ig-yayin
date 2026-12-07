# TikTok geliştirici başvurusu

Amaç: karoseller Instagram'la aynı anda TikTok'a da fotoğraf gönderisi olarak otomatik gitsin.

## 0. Ön koşul (Claude hazırlar, senin onayınla açılır)
- GitHub Pages bu depoda `docs/` klasöründen açılır. Adresler:
  - Gizlilik: `https://idikuterke.github.io/onoz-ig-yayin/gizlilik.html`
  - Koşullar: `https://idikuterke.github.io/onoz-ig-yayin/kosullar.html`
- Görseller de buradan sunulur; TikTok yalnızca **doğrulanmış alan adından** görsel çeker (raw.githubusercontent doğrulanamaz).

## 1. Hesap (sen yaparsın)
1. https://developers.tiktok.com → **Log in** → TikTok hesabınla gir (onozlabs).
2. Geliştirici kaydını tamamla (ad, e-posta doğrulaması senin).

## 2. Uygulama oluştur
**Manage apps → Connect an app**
| Alan | Değer |
|---|---|
| App name | ONOZ Yayın |
| Category | Lifestyle / Education |
| Description | Personal tool that publishes ONOZ Labs' own photo carousels to its own TikTok account on a schedule. |
| Terms of Service URL | yukarıdaki koşullar adresi |
| Privacy Policy URL | yukarıdaki gizlilik adresi |
| Platforms | **Web** → Website URL: `https://idikuterke.github.io/onoz-ig-yayin/` |

## 3. Ürünler ve izinler
- **Add products:** Login Kit, Content Posting API
- Content Posting API içinde **Direct Post**'u aç.
- **Scopes:** `user.info.basic`, `video.publish`, `video.upload`
- Login Kit **Redirect URI:** `https://idikuterke.github.io/onoz-ig-yayin/geri.html`

## 4. Alan adı doğrulama
Content Posting API → **URL properties → Verify** → türü **URL prefix**, değer:
`https://idikuterke.github.io/onoz-ig-yayin/`
TikTok bir doğrulama dosyası verir → dosyayı Claude'a ver, `docs/` içine koyup yayınlar → **Verify**.

## 5. İncelemeye gönder
- **Demo video** ister: aracın bir gönderiyi atışının ekran kaydı. Onaydan önce gönderiler yalnız **gizli (SELF_ONLY)** atılabilir; Claude bu modda bir deneme yapar, sen ekranı kaydedersin.
- Açıklama alanına: "Single-user internal tool. Posts only our own original educational carousels to our own account."
- **Submit for review.** Süre genelde birkaç gün – birkaç hafta.

## 6. Onaydan sonra (Claude yapar)
- Client key/secret'ı sen `gh secret set TIKTOK_CLIENT_KEY` / `TIKTOK_CLIENT_SECRET` ile girersin (Claude görmez).
- Bir kerelik giriş → yenileme anahtarı `TIKTOK_REFRESH` olarak saklanır.
- `ig_yayinla.py` Instagram'dan hemen sonra aynı karoseli TikTok'a atar, durumu `takvim.json`'a yazar.
