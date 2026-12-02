# Yönetmelik Asistanı Arayüzü

RAG tabanlı yönetmelik soru cevap sisteminin web arayüzü.
Svelte 5 ve Tailwind CSS 4 ile yazıldı, Vite ile derleniyor.

## Kurulum

Node.js 20 veya üstü gerekiyor. Kontrol etmek için:

```
node -v
```

Bu klasörde bir kere şunu çalıştır:

```
npm install
```

## Çalıştırma

İki şeyin aynı anda açık olması gerekiyor.

Birinci terminal, proje ana klasöründe API sunucusu:

```
python run_api.py
```

İkinci terminal, bu klasörde arayüz:

```
npm run dev
```

Sonra tarayıcıdan `http://localhost:5173` adresini aç.

API adresi `src/App.svelte` dosyasının başındaki `API` sabitinde tutuluyor.
Sunucuyu farklı bir portta çalıştırırsan orayı değiştirmen yeterli.

## Yayına hazırlama

```
npm run build
```

Çıktı `dist` klasörüne yazılır. Bu klasör statik dosyalardan oluşur,
herhangi bir web sunucusuyla yayınlanabilir.

## API sunucusu olmadan denemek

Arayüzü tek başına görmek istersen sahte bir sunucu ekledim:

```
python sahte_api.py
```

Bu, gerçek sistemi çalıştırmadan 8000 portunda örnek cevaplar döndürür.
Tasarımda değişiklik yaparken modeli beklememek için kullanışlı.

## Dosya düzeni

| Dosya | İşi |
| --- | --- |
| `src/App.svelte` | Ana sayfa, API isteği, sohbet listesi ve karanlık mod |
| `src/lib/SoruFormu.svelte` | Soru kutusu ve örnek soru butonları |
| `src/lib/Konusma.svelte` | Soru cevap listesi, yükleniyor ve hata durumları |
| `src/lib/KaynakKarti.svelte` | Açılıp kapanan kaynak madde kartı |
| `src/lib/yerelCevap.js` | Selamlaşma kalıpları, API'ye gitmeden cevaplanır |
| `src/app.css` | Tailwind ayarı, marka renkleri, animasyonlar |

## Notlar

Sistem cevabı bulamadığında "Bu konuda yönetmelikte bilgi bulunmamaktadır."
döndürüyor. Arayüz bu cevabı normal cevaptan ayırıp sarı renkle gösteriyor,
böylece öğrenci sistemin tahmin yürütmediğini anlıyor.

Sorular ve cevaplar sayfada birikiyor, en yeni en üstte duruyor. Her soru
API'ye tek başına gidiyor, model önceki soruları görmüyor. Bu bilinçli bir
tercih, ölçtüğümüz doğruluk oranını bozmamak için böyle bırakıldı.

Merhaba, nasılsın, teşekkürler gibi kalıplar `src/lib/yerelCevap.js` içinde
karşılanıyor ve API'ye hiç gitmiyor. Yeni kalıp eklemek istersen o dosyadaki
listeye eklemen yeterli.

Karanlık mod tercihi tarayıcıda saklanıyor. İlk açılışta işletim sisteminin
tercihi kullanılıyor.

Animasyonlar `prefers-reduced-motion` ayarına saygı gösteriyor, hareket
azaltma açıksa kapanıyorlar.
