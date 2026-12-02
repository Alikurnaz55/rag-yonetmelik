<script>
  import { fly } from 'svelte/transition'
  import { quintOut } from 'svelte/easing'
  import { tick } from 'svelte'
  import SoruFormu from './lib/SoruFormu.svelte'
  import Konusma from './lib/Konusma.svelte'
  import YonetmelikRehberi from './lib/YonetmelikRehberi.svelte'
  import OgrenciAraclari from './lib/OgrenciAraclari.svelte'
  import { yerelCevapBul } from './lib/yerelCevap.js'

  // API adresi
  const API = 'http://localhost:8000'

  let soru = $state('')
  let yukleniyor = $state(false)
  let aktifSekme = $state('sohbet') // 'sohbet' | 'rehber' | 'araclar'

  // Sorulan her soru ve cevabı kronolojik sırayla birikiyor (en yeni en altta).
  let mesajlar = $state([])
  let sayac = 0

  let sohbetKutusu = $state()

  // --- Karanlık mod ---
  let karanlik = $state(false)

  $effect(() => {
    const kayitli = localStorage.getItem('tema')
    karanlik = kayitli
      ? kayitli === 'karanlik'
      : window.matchMedia('(prefers-color-scheme: dark)').matches
  })

  $effect(() => {
    document.documentElement.classList.toggle('dark', karanlik)
    localStorage.setItem('tema', karanlik ? 'karanlik' : 'aydinlik')
  })

  // Yeni mesaj eklendiğinde veya cevap geldiğinde otomatik aşağı kaydır
  $effect(() => {
    if (aktifSekme === 'sohbet' && mesajlar.length && sohbetKutusu) {
      const _ = JSON.stringify(mesajlar)
      tick().then(() => {
        sohbetKutusu.scrollTo({
          top: sohbetKutusu.scrollHeight,
          behavior: 'smooth',
        })
      })
    }
  })

  function sohbetiTemizle() {
    mesajlar = []
    soru = ''
  }

  async function soruSor() {
    const temiz = soru.trim()
    if (!temiz || yukleniyor) return

    soru = ''

    const hazir = yerelCevapBul(temiz)

    const yeniKayit = {
      id: ++sayac,
      soru: temiz,
      yukleniyor: !hazir,
      cevap: hazir ?? null,
      kaynaklar: [],
      sure: null,
      hata: '',
      yerel: Boolean(hazir),
    }

    mesajlar = [...mesajlar, yeniKayit]

    if (hazir) return

    // Diziye ekledikten sonra elemanı diziden geri okuyoruz. mesajlar bir
    // $state dizisi olduğu için Svelte içine konan objeyi kendi proxy'siyle
    // sarmalıyor; yukarıdaki yeniKayit değişkeni hâlâ sarmalanmamış eski
    // objeyi gösteriyor. yeniKayit üzerinde değişiklik yapmak ekrana hiç
    // yansımıyordu, bu yüzden "Yönetmelik taranıyor" sonsuza kadar takılı
    // kalıyordu. Doğrusu diziden geri okumak.
    const kayit = mesajlar[mesajlar.length - 1]
    yukleniyor = true

    try {
      const yanit = await fetch(`${API}/api/soru`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ soru: temiz, kaynak_goster: true }),
      })

      if (!yanit.ok) {
        let detay = `Sunucu ${yanit.status} kodu döndürdü.`
        try {
          const govde = await yanit.json()
          if (govde.detail) detay = govde.detail
        } catch { /* gövde JSON değilse varsayılan mesaj kalsın */ }
        throw new Error(detay)
      }

      const veri = await yanit.json()
      kayit.cevap = veri.cevap
      kayit.kaynaklar = veri.kaynaklar ?? []
      kayit.sure = veri.istek_suresi_ms ?? null
    } catch (e) {
      // Burada uydurma bir cevap göstermiyoruz. Sistemin bütün amacı emin
      // olmadığında susmak; sunucudan cevap alamayınca sahte bir cevap
      // üretmek tam olarak önlemeye çalıştığımız hatanın kendisi olurdu.
      kayit.hata =
        e instanceof TypeError
          ? 'Sunucuya ulaşılamıyor. Adres: ' + API
          : e.message
    } finally {
      kayit.yukleniyor = false
      yukleniyor = false
    }
  }
</script>

<!-- ═══════════════════════════════════════════════════════════════
     ANA LAYOUT — Geleneksel Chatbot + Çoklu Sekme Sistemi
     ═══════════════════════════════════════════════════════════════ -->
<div class="arkaplan relative flex h-screen w-full flex-col overflow-hidden transition-colors duration-700">

  <!-- Arka plandaki yüzen pastel ışık lekeleri -->
  <div class="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
    <div class="leke absolute -top-24 -left-20 size-[28rem] rounded-full
                bg-marka-200/40 blur-3xl dark:bg-[#5a4a3a]/20"></div>
    <div class="leke absolute top-1/3 -right-28 size-[26rem] rounded-full
                bg-mint-200/35 blur-3xl dark:bg-[#4a5a3a]/15"
         style="animation-delay: -8s"></div>
    <div class="leke absolute bottom-0 left-1/4 size-[22rem] rounded-full
                bg-sicak-200/30 blur-3xl dark:bg-[#6a5040]/12"
         style="animation-delay: -15s"></div>
  </div>

  <!-- ── ÜST BAR / HEADER (SABİT & SEKMELİ) ──────────────────── -->
  <header class="relative z-10 shrink-0 border-b border-black/[0.04] px-5 py-3 dark:border-white/[0.05]">
    <div class="mx-auto flex max-w-4xl items-center justify-between gap-4">
      <!-- Sol Logo/Başlık -->
      <div class="flex items-center gap-3">
        <h1 class="text-base font-bold tracking-tight text-slate-800 sm:text-lg dark:text-[#f0e4d4]">
          Yönetmelik Asistanı
        </h1>
        <div class="hidden items-center gap-1.5 rounded-full border border-mint-200/60 bg-mint-50/50 px-2.5 py-0.5 text-[11px] font-medium text-mint-600 sm:inline-flex dark:border-[#6a5a40]/40 dark:bg-[#4a3e30]/40 dark:text-[#c4b090]">
          <span class="relative flex size-1.5">
            <span class="absolute inline-flex size-full animate-ping rounded-full bg-mint-400 opacity-40"></span>
            <span class="relative inline-flex size-1.5 rounded-full bg-mint-500"></span>
          </span>
          Yerel
        </div>
      </div>

      <!-- Orta Sekme Seçici -->
      <nav class="flex items-center rounded-xl bg-black/5 p-1 dark:bg-white/5">
        <button
          type="button"
          onclick={() => (aktifSekme = 'sohbet')}
          class="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200
                 {aktifSekme === 'sohbet'
                   ? 'bg-white text-slate-800 shadow-sm dark:bg-[#4a3e30] dark:text-[#f5ead8]'
                   : 'text-slate-500 hover:text-slate-800 dark:text-[#a09480] dark:hover:text-[#e0d4c4]'}"
        >
          💬 <span class="hidden sm:inline">Sohbet</span>
        </button>
        <button
          type="button"
          onclick={() => (aktifSekme = 'rehber')}
          class="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200
                 {aktifSekme === 'rehber'
                   ? 'bg-white text-slate-800 shadow-sm dark:bg-[#4a3e30] dark:text-[#f5ead8]'
                   : 'text-slate-500 hover:text-slate-800 dark:text-[#a09480] dark:hover:text-[#e0d4c4]'}"
        >
          📖 <span class="hidden sm:inline">Rehber &</span> Maddeler
        </button>
        <button
          type="button"
          onclick={() => (aktifSekme = 'araclar')}
          class="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all duration-200
                 {aktifSekme === 'araclar'
                   ? 'bg-white text-slate-800 shadow-sm dark:bg-[#4a3e30] dark:text-[#f5ead8]'
                   : 'text-slate-500 hover:text-slate-800 dark:text-[#a09480] dark:hover:text-[#e0d4c4]'}"
        >
          🧮 Araç Kutusu
        </button>
      </nav>

      <!-- Sağ Düğmeler -->
      <div class="flex items-center gap-2">
        {#if aktifSekme === 'sohbet' && mesajlar.length > 0}
          <button
            type="button"
            onclick={sohbetiTemizle}
            title="Sohbeti temizle"
            class="group rounded-xl p-2 text-xs font-medium transition-all duration-300 glass
                   text-slate-500 hover:text-slate-800 active:scale-95
                   dark:text-[#b0a090] dark:hover:text-[#d8ccb8]"
          >
            <span class="inline-flex items-center gap-1.5">
              <svg class="size-4 transition-transform duration-300 group-hover:rotate-180" viewBox="0 0 20 20" fill="currentColor">
                <path fill-rule="evenodd" clip-rule="evenodd"
                  d="M15.312 11.424a5.5 5.5 0 0 1-9.379 2.341l-1.06 1.06a7 7 0 0 0 11.712-3.014.75.75 0 0 0-1.273-.387Zm-10.624-2.85a5.5 5.5 0 0 1 9.38-2.34l1.06-1.06A7 7 0 0 0 3.415 8.187a.75.75 0 0 0 1.273.387Z" />
              </svg>
              <span class="hidden md:inline">Temizle</span>
            </span>
          </button>
        {/if}

        <button
          type="button"
          onclick={() => (karanlik = !karanlik)}
          aria-label={karanlik ? 'Aydınlık moda geç' : 'Karanlık moda geç'}
          class="shrink-0 rounded-xl p-2 transition-all duration-300 glass hover:scale-105 active:scale-90"
        >
          <div class="relative size-4 overflow-hidden">
            <svg class="absolute inset-0 size-4 text-amber-500/80 transition-all duration-500
                        {karanlik ? 'rotate-0 scale-100 opacity-100' : '-rotate-90 scale-0 opacity-0'}"
                 viewBox="0 0 20 20" fill="currentColor">
              <path d="M10 2a.75.75 0 0 1 .75.75v1a.75.75 0 0 1-1.5 0v-1A.75.75 0 0 1 10 2ZM10 15a.75.75 0 0 1 .75.75v1a.75.75 0 0 1-1.5 0v-1A.75.75 0 0 1 10 15ZM10 6a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM15.657 5.404a.75.75 0 1 0-1.06-1.06l-.708.706a.75.75 0 1 0 1.061 1.06l.707-.706ZM6.11 14.899a.75.75 0 1 0-1.061-1.06l-.707.706a.75.75 0 0 0 1.06 1.06l.708-.706ZM18 10a.75.75 0 0 1-.75.75h-1a.75.75 0 0 1 0-1.5h1A.75.75 0 0 1 18 10ZM5 10a.75.75 0 0 1-.75.75h-1a.75.75 0 0 1 0-1.5h1A.75.75 0 0 1 5 10ZM14.596 15.657a.75.75 0 0 0 1.06-1.06l-.706-.708a.75.75 0 1 0-1.06 1.061l.706.707ZM5.101 6.11a.75.75 0 0 0 1.06-1.06l-.706-.708a.75.75 0 1 0-1.061 1.06l.707.708Z" />
            </svg>
            <svg class="absolute inset-0 size-4 text-marka-400 transition-all duration-500
                        {karanlik ? 'rotate-90 scale-0 opacity-0' : 'rotate-0 scale-100 opacity-100'}"
                 viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" clip-rule="evenodd"
                d="M7.455 2.004a.75.75 0 0 1 .26.77 7 7 0 0 0 9.958 7.967.75.75 0 0 1 1.067.853A8.5 8.5 0 1 1 6.647 1.921a.75.75 0 0 1 .808.083Z" />
            </svg>
          </div>
        </button>
      </div>
    </div>
  </header>

  <!-- ── ORTA SÜTUN / İÇERİK AKIŞI ───────────────────────────── -->
  <main bind:this={sohbetKutusu} class="relative z-10 flex-1 overflow-y-auto px-5 py-6 scroll-smooth">
    {#if aktifSekme === 'sohbet'}
      <div class="mx-auto flex min-h-full max-w-3xl flex-col justify-end">
        {#if mesajlar.length === 0}
          <div in:fly={{ y: 20, duration: 500, easing: quintOut }} class="my-auto py-8 text-center">
            <div class="mx-auto mb-4 flex size-14 items-center justify-center rounded-2xl glass shadow-sm">
              <svg class="size-7 text-marka-600 dark:text-[#c4a882]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 6.042A8.967 8.967 0 006 3.75c-1.052 0-2.062.18-3 .512v14.25A8.987 8.987 0 016 18c2.305 0 4.408.867 6 2.292m0-14.25a8.966 8.966 0 016-2.292c1.052 0 2.062.18 3 .512v14.25A8.987 8.987 0 0018 18a8.967 8.967 0 00-6 2.292m0-14.25v14.25" />
              </svg>
            </div>
            <h2 class="text-2xl font-bold tracking-tight text-slate-800 dark:text-[#f0e4d4]">
              Nasıl yardımcı olabilirim?
            </h2>
            <p class="mt-2 text-sm text-slate-500 dark:text-[#a09480]">
              Önlisans ve Lisans Eğitim Öğretim Yönetmeliği hakkında aklınıza takılanları sorun.
            </p>
          </div>
        {:else}
          <Konusma {mesajlar} />
        {/if}
      </div>
    {:else if aktifSekme === 'rehber'}
      <div in:fly={{ y: 14, duration: 300, easing: quintOut }}>
        <YonetmelikRehberi />
      </div>
    {:else if aktifSekme === 'araclar'}
      <div in:fly={{ y: 14, duration: 300, easing: quintOut }}>
        <OgrenciAraclari />
      </div>
    {/if}
  </main>

  <!-- ── ALT SÜTUN / FORM (SADECE SOHBET SEKMESİNDE) ─────────── -->
  {#if aktifSekme === 'sohbet'}
    <footer class="relative z-10 shrink-0 px-5 pb-5 pt-2">
      <div class="mx-auto max-w-3xl">
        <SoruFormu
          bind:soru
          {yukleniyor}
          onGonder={soruSor}
          ornekGoster={mesajlar.length === 0}
        />
        <p class="mt-2.5 text-center text-[11px] text-slate-600 dark:text-[#a09480]">
          Bu asistan bir öğrenci projesidir. Cevaplar otomatik olarak yönetmelik metninden çıkarılır.
        </p>
      </div>
    </footer>
  {/if}
</div>
