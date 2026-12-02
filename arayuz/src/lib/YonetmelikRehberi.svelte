<script>
  import { fly, slide } from 'svelte/transition'
  import { quintOut } from 'svelte/easing'
  import { YONETMELIK_MADDELERI } from './yonetmelikVerisi.js'

  let arama = $state('')
  let seciliKategori = $state('Hepsi')
  let acikMaddeler = $state({})
  let kopyalandiId = $state(null)

  const KATEGORILER = ['Hepsi', 'Sınavlar', 'Devam & Kayıt', 'Genel İlkeler', 'Mezuniyet']

  let filtrelenmis = $derived(
    YONETMELIK_MADDELERI.filter((item) => {
      const katUygun = seciliKategori === 'Hepsi' || item.kategori === seciliKategori
      const metinUygun =
        !arama.trim() ||
        item.madde.toLowerCase().includes(arama.toLowerCase()) ||
        item.baslik.toLowerCase().includes(arama.toLowerCase()) ||
        item.ozet.toLowerCase().includes(arama.toLowerCase()) ||
        item.metin.toLowerCase().includes(arama.toLowerCase())
      return katUygun && metinUygun
    })
  )

  function maddeAcKapa(id) {
    acikMaddeler[id] = !acikMaddeler[id]
  }

  async function metniKopyala(id, metin) {
    try {
      await navigator.clipboard.writeText(metin)
      kopyalandiId = id
      setTimeout(() => (kopyalandiId = null), 2000)
    } catch { /* panoya erişilemedi */ }
  }
</script>

<div class="mx-auto max-w-4xl space-y-6">
  <!-- ── BAŞLIK & ARAMA BAR- ────────────────────────────────────── -->
  <div class="glass rounded-2xl p-6 shadow-sm">
    <div class="mb-4">
      <h2 class="text-xl font-bold tracking-tight text-slate-800 dark:text-[#f0e4d4]">
        Yönetmelik Rehberi & Madde Kütüphanesi
      </h2>
      <p class="mt-1 text-xs text-slate-500 dark:text-[#a09480]">
        Lisans ve Önlisans Eğitim-Öğretim Yönetmeliğinin tüm maddelerini arayın, inceleyin.
      </p>
    </div>

    <!-- Arama Girdisi -->
    <div class="relative">
      <svg
        class="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-slate-400 dark:text-[#8a7e6e]"
        viewBox="0 0 20 20"
        fill="currentColor"
      >
        <path
          fill-rule="evenodd"
          clip-rule="evenodd"
          d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.452 4.391l3.328 3.329a.75.75 0 1 1-1.06 1.06l-3.329-3.328A7 7 0 0 1 2 9Z"
        />
      </svg>
      <input
        type="text"
        bind:value={arama}
        placeholder="Madde ara (örn: Madde 27, Bütünleme, Devam, Kopya)..."
        class="w-full rounded-xl bg-white/70 py-2.5 pl-10 pr-4 text-sm text-slate-800
               placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-marka-400/40
               dark:bg-[#3c3026]/70 dark:text-[#f0e4d4] dark:placeholder:text-[#8a7a68] dark:focus:ring-[#c4a882]/40"
      />
      {#if arama}
        <button
          onclick={() => (arama = '')}
          class="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-slate-400 hover:text-slate-600 dark:text-[#8a7a68] dark:hover:text-[#c4a882]"
        >
          Temizle
        </button>
      {/if}
    </div>

    <!-- Kategori Filtre Butonları -->
    <div class="mt-4 flex flex-wrap gap-2 pt-1">
      {#each KATEGORILER as kat}
        <button
          type="button"
          onclick={() => (seciliKategori = kat)}
          class="rounded-lg px-3 py-1.5 text-xs font-medium transition-all duration-200
                 {seciliKategori === kat
                   ? 'bg-marka-700 text-white shadow-sm dark:bg-[#6a5540] dark:text-[#f5ead8]'
                   : 'glass text-slate-600 hover:text-slate-800 dark:text-[#b0a090] dark:hover:text-[#e0d4c4]'}"
        >
          {kat}
        </button>
      {/each}
    </div>
  </div>

  <!-- ── MADDE LİSTESİ ─────────────────────────────────────────── -->
  <div class="space-y-3">
    {#if filtrelenmis.length === 0}
      <div class="glass rounded-2xl p-8 text-center">
        <p class="text-sm text-slate-500 dark:text-[#a09480]">
          "{arama}" ile eşleşen bir yönetmelik maddesi bulunamadı.
        </p>
      </div>
    {:else}
      {#each filtrelenmis as item, i (item.id)}
        <div
          in:fly={{ y: 12, duration: 300, delay: i * 40, easing: quintOut }}
          class="glass overflow-hidden rounded-2xl transition-all hover:border-marka-300/40 dark:hover:border-[#c4a882]/20"
        >
          <div class="flex items-start justify-between gap-4 p-5">
            <div class="space-y-1.5">
              <div class="flex items-center gap-2.5">
                <span
                  class="rounded-md bg-marka-100/80 px-2.5 py-0.5 text-xs font-bold text-marka-700
                         dark:bg-[#4a3e30]/80 dark:text-[#dcc8a8]"
                >
                  {item.madde}
                </span>
                <span
                  class="rounded-md border border-black/[0.04] bg-white/40 px-2 py-0.5 text-[11px] text-slate-500
                         dark:border-white/[0.06] dark:bg-[#3a3028]/40 dark:text-[#a09080]"
                >
                  {item.kategori}
                </span>
                <span class="text-[11px] text-slate-400 dark:text-[#8a7a68]">
                  Sayfa {item.sayfa}
                </span>
              </div>

              <h3 class="text-base font-semibold text-slate-800 dark:text-[#f0e4d4]">
                {item.baslik}
              </h3>
              <p class="text-xs leading-relaxed text-slate-600 dark:text-[#c4b4a0]">
                {item.ozet}
              </p>
            </div>

            <div class="flex items-center gap-2">
              <button
                type="button"
                onclick={() => metniKopyala(item.id, item.metin)}
                title="Metni kopyala"
                class="rounded-lg p-2 text-slate-400 transition-colors hover:bg-black/5 hover:text-slate-700
                       dark:text-[#8a7a68] dark:hover:bg-white/5 dark:hover:text-[#dcc8a8]"
              >
                {#if kopyalandiId === item.id}
                  <svg class="size-4 text-emerald-600 dark:text-emerald-400" viewBox="0 0 20 20" fill="currentColor">
                    <path fill-rule="evenodd" clip-rule="evenodd" d="M16.704 4.153a.75.75 0 0 1 .143 1.052l-8 10.5a.75.75 0 0 1-1.127.075l-4.5-4.5a.75.75 0 0 1 1.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 0 1 1.05-.143Z" />
                  </svg>
                {:else}
                  <svg class="size-4" viewBox="0 0 20 20" fill="currentColor">
                    <path d="M7 3.5A1.5 1.5 0 0 1 8.5 2h5A1.5 1.5 0 0 1 15 3.5v1A1.5 1.5 0 0 1 13.5 6h-5A1.5 1.5 0 0 1 7 4.5v-1ZM6 5a2.5 2.5 0 0 1 2.5-2.5h5A2.5 2.5 0 0 1 16 5v1a2.5 2.5 0 0 1-2.5 2.5h-5A2.5 2.5 0 0 1 6 6V5Z" />
                    <path d="M4.5 7A1.5 1.5 0 0 0 3 8.5v8A1.5 1.5 0 0 0 4.5 18h7a1.5 1.5 0 0 0 1.5-1.5v-8A1.5 1.5 0 0 0 11.5 7h-7Z" />
                  </svg>
                {/if}
              </button>

              <button
                type="button"
                onclick={() => maddeAcKapa(item.id)}
                class="inline-flex items-center gap-1 rounded-xl px-3 py-1.5 text-xs font-medium transition-all
                       bg-black/5 hover:bg-black/10 text-slate-700
                       dark:bg-white/5 dark:hover:bg-white/10 dark:text-[#dcc8a8]"
              >
                {acikMaddeler[item.id] ? 'Daralt' : 'Tam Metin'}
                <svg
                  class="size-3.5 transition-transform duration-200 {acikMaddeler[item.id] ? 'rotate-180' : ''}"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path fill-rule="evenodd" clip-rule="evenodd" d="M5.22 8.22a.75.75 0 0 1 1.06 0L10 11.94l3.72-3.72a.75.75 0 1 1 1.06 1.06l-4.25 4.25a.75.75 0 0 1-1.06 0L5.22 9.28a.75.75 0 0 1 0-1.06Z" />
                </svg>
              </button>
            </div>
          </div>

          <!-- Genişletilebilir Tam Metin -->
          {#if acikMaddeler[item.id]}
            <div
              transition:slide={{ duration: 250, easing: quintOut }}
              class="border-t border-black/[0.04] bg-white/40 px-5 py-4 dark:border-white/[0.06] dark:bg-[#352b22]/40"
            >
              <pre class="whitespace-pre-line font-sans text-xs leading-relaxed text-slate-700 dark:text-[#e0d4c4]">
                {item.metin}
              </pre>
            </div>
          {/if}
        </div>
      {/each}
    {/if}
  </div>
</div>
