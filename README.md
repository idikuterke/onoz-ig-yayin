# ONOZ Atlas — Instagram yayın kuyruğu

Bu depo, ONOZ Atlas karosellerinin Instagram'a zamanında yayınlanması için kullanılır.
`takvim.json` yayın sırasını, `gorsel/` slaytları tutar. GitHub Actions her akşam 19:20–21:50
(Türkiye) arasında 10 dakikada bir `ig_yayinla.py`'yi çalıştırır; vakti gelen gönderiyi yayınlar,
ilk yorumu atar ve `takvim.json`'daki durumu `yayinlandi` yapar.

Görseller ve metinler ONOZ Medya'ya aittir; kaynak gösterimleri her gönderinin açıklamasındadır.
