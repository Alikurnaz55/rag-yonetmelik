<script>
  import { fly, fade, slide } from 'svelte/transition'
  import { quintOut } from 'svelte/easing'
  import KaynakKarti from './KaynakKarti.svelte'
  import Daktilo from './Daktilo.svelte'

  let { mesajlar } = $props()

  // Kaynaklar kutusu her mesaj için varsayılan kapalı dursun
  let acikKaynaklar = $state({})

  function kaynakKutusuAcKapa(id) {
    acikKaynaklar[id] = !acikKaynaklar[id]
  }

  // Arama her soruda 4 parça getiriyor ve bunlar alaka sırasına göre geliyor,
  // en üstteki en yakın olan. Alttakiler çoğu zaman cevaba katkı sağlamıyor,
  // sadece aramanın aday listesinde yer alıyor. Hepsini birden göstermek
  // kullanıcıda "bunların hepsi cevabın kaynağı" izlenimi bırakıyordu.
  // O yüzden ilk ikisini gösterip kalanını isteğe bağlı bıraktık.
  // Modele giden bağlam değişmiyor, bu tamamen görsel bir düzenleme.
  const ILK_GOSTERILEN = 2

  let tumKaynaklarAcik = $state({})

  function tumKaynaklariAcKapa(id) {
    tumKaynaklarAcik[id] = !tumKaynaklarAcik[id]
  }

  function gosterilecekKaynaklar(tur) {
    return tumKaynaklarAcik[tur.id]
      ? tur.kaynaklar
      : tur.kaynaklar.slice(0, ILK_GOSTERILEN)
  }

  const BULUNAMADI = 'Bu konuda yönetmelikte bilgi bulunmamaktadır.'

  function bulunamadiMi(tur) {
    return tur.cevap?.trim() === BULUNAMADI
  }
</script>

<div class="space-y-6 pb-4">
  {#each mesajlar as tur (tur.id)}
    <div in:fly={{ y: 14, duration: 400, easing: quintOut }}>

      <!-- ── KULLANICININ SORUSU ────────────────────────────── -->
      <div class="mb-3 flex justify-end">
        <p class="max-w-[85%] rounded-2xl rounded-br-md px-4 py-2.5
                  text-sm leading-relaxed text-white shadow-sm
                  bg-marka-400 dark:bg-[#6a5540] dark:text-[#f5ead8]">
          {tur.soru}
        </p>
      </div>

      <!-- ── YÜKLENIYOR ─────────────────────────────────────── -->
      {#if tur.yukleniyor}
        <div in:fade={{ duration: 200 }}
             class="glass rounded-2xl px-5 py-4">
          <div class="mb-3 space-y-2">
            <div class="shimmer h-2.5 w-4/5 rounded-full"></div>
            <div class="shimmer h-2.5 w-3/5 rounded-full"
                 style="animation-delay: 0.3s"></div>
            <div class="shimmer h-2.5 w-2/5 rounded-full"
                 style="animation-delay: 0.6s"></div>
          </div>
          <div class="flex items-center gap-3">
            <div class="flex gap-1.5">
              {#each [0, 1, 2] as n}
                <span class="nokta size-2 rounded-full bg-marka-500 dark:bg-[#b09878]"
                      style="animation-delay: {n * 0.15}s"></span>
              {/each}
            </div>
            <span class="text-sm text-slate-600 dark:text-[#c4b4a0]">
              Yönetmelik taranıyor
            </span>
          </div>
        </div>

      <!-- ── HATA ───────────────────────────────────────────── -->
      {:else if tur.hata}
        <div in:fly={{ y: 10, duration: 300, easing: quintOut }}
             class="rounded-2xl border border-sicak-200/50 bg-sicak-50/40
                    p-5 dark:border-[#5a4838]/40 dark:bg-[#3a3028]/40">
          <p class="flex items-center gap-2 text-sm font-medium text-sicak-600
                    dark:text-[#c4a080]">
            <svg class="size-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path fill-rule="evenodd" clip-rule="evenodd"
                d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-8-5a.75.75 0 0 1 .75.75v4.5a.75.75 0 0 1-1.5 0v-4.5A.75.75 0 0 1 10 5Zm0 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z" />
            </svg>
            Bağlantı kurulamadı
          </p>
          <p class="mt-1 text-sm text-sicak-500/80 dark:text-[#b09070]">{tur.hata}</p>
          <p class="mt-3 text-xs text-sicak-400/60 dark:text-[#8a7a68]">
            API sunucusunun çalıştığından emin olun.
            <code class="rounded bg-sicak-100/50 px-1.5 py-0.5 font-mono
                         dark:bg-[#4a3e30]">python run_api.py</code>
          </p>
        </div>

      <!-- ── YEREL CEVAP ────────────────────────────────────── -->
      {:else if tur.yerel}
        <div class="glass rounded-2xl px-5 py-4 text-sm leading-relaxed
                    text-slate-600 dark:text-[#ddd0be]">
          <Daktilo metin={tur.cevap} />
        </div>

      <!-- ── ASIL CEVAP ─────────────────────────────────────── -->
      {:else}
        <div
          class="overflow-hidden rounded-2xl shadow-sm transition-all
                 {bulunamadiMi(tur)
                   ? 'border border-sicak-200/40 bg-sicak-50/30 dark:border-[#5a4838]/30 dark:bg-[#3a3028]/25'
                   : 'glass accent-bar'}"
        >
          <!-- Üst bar -->
          <div class="flex items-center gap-2 border-b px-5 py-2.5
                      {bulunamadiMi(tur)
                        ? 'border-sicak-200/30 dark:border-[#5a4838]/20'
                        : 'border-black/[0.03] dark:border-[#c4a882]/[0.06]'}">
            {#if bulunamadiMi(tur)}
              <svg class="size-3.5 text-sicak-400" viewBox="0 0 20 20" fill="currentColor">
                <path fill-rule="evenodd" clip-rule="evenodd"
                  d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-8-5a.75.75 0 0 1 .75.75v4.5a.75.75 0 0 1-1.5 0v-4.5A.75.75 0 0 1 10 5Zm0 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z" />
              </svg>
              <span class="text-xs font-medium text-sicak-500 dark:text-[#ddc0a0]">
                Bilgi bulunamadı
              </span>
            {:else}
              <svg class="size-3.5 text-mint-500 dark:text-[#a8b89a]" viewBox="0 0 20 20" fill="currentColor">
                <path fill-rule="evenodd" clip-rule="evenodd"
                  d="M16.704 4.153a.75.75 0 0 1 .143 1.052l-8 10.5a.75.75 0 0 1-1.127.075l-4.5-4.5a.75.75 0 0 1 1.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 0 1 1.05-.143Z" />
              </svg>
              <span class="text-xs font-medium text-slate-500 dark:text-[#c8b8a4]">
                Cevap
              </span>
            {/if}

            {#if tur.sure}
              <span class="ml-auto text-xs text-slate-300 dark:text-[#7a6a58]">
                {(tur.sure / 1000).toFixed(1)} sn
              </span>
            {/if}
          </div>

          <!-- Cevap metni -->
          <div class="px-5 py-4 text-sm leading-relaxed
                      {bulunamadiMi(tur)
                        ? 'text-sicak-700 dark:text-[#e4c8a8]'
                        : 'text-slate-700 dark:text-[#e8dccb]'}">
            {#if bulunamadiMi(tur)}
              {tur.cevap}
            {:else}
              <Daktilo metin={tur.cevap} />
            {/if}
          </div>

          {#if bulunamadiMi(tur)}
            <p class="px-5 pb-4 text-xs text-sicak-400/70 dark:text-[#b0a088]">
              Sorunuzu farklı kelimelerle tekrar deneyebilirsiniz.
            </p>
          {/if}
        </div>

        <!-- ── KAYNAKLAR AKORDİYONU (AÇILIR KAPANIR KUTU) ─────────── -->
        {#if tur.kaynaklar?.length}
          <div in:fade={{ duration: 300, delay: 150 }} class="mt-2.5">
            <button
              type="button"
              onclick={() => kaynakKutusuAcKapa(tur.id)}
              class="group flex w-full cursor-pointer select-none items-center justify-between
                     rounded-xl border border-black/[0.04] bg-white/40 px-4 py-2.5 text-xs transition-all
                     hover:bg-white/70 dark:border-white/[0.06] dark:bg-[#382d23]/40 dark:hover:bg-[#382d23]/70"
            >
              <div class="flex items-center gap-2 font-medium text-slate-600 dark:text-[#c4b4a0]">
                <svg class="size-4 text-marka-600 dark:text-[#c4a882]" viewBox="0 0 20 20" fill="currentColor">
                  <path d="M10.75 16.82A7.462 7.462 0 0 1 15 15.5c.71 0 1.396.098 2.046.282A.75.75 0 0 1 18 15.06V4.31a.75.75 0 0 0-.546-.721A9.006 9.006 0 0 0 15 3.25a9.006 9.006 0 0 0-4.25 1.065v12.505ZM9.25 4.315A9.006 9.006 0 0 0 5 3.25a9.006 9.006 0 0 0-2.454.339A.75.75 0 0 0 2 4.31v10.749a.75.75 0 0 0 .954.721A7.506 7.506 0 0 1 5 15.5a7.462 7.462 0 0 1 4.25 1.32V4.315Z" />
                </svg>
                <span>Dayandığı Yönetmelik Maddeleri</span>
                <!-- Burada sayı yazmıyoruz. Rozette 4 yazarken listede 2 madde
                     görünmesi çelişkili duruyordu. "2 Kaynak" yazmak da doğru
                     olmazdı, çünkü modele gerçekten 4 parça gidiyor. -->
                <span class="rounded-full bg-marka-100 px-2 py-0.5 text-[11px] font-semibold text-marka-700 dark:bg-[#4a3e30] dark:text-[#dcc8a8]">
                  Kaynaklar
                </span>
              </div>

              <div class="flex items-center gap-1 text-[11px] text-slate-400 group-hover:text-slate-600 dark:text-[#8a7e6e] dark:group-hover:text-[#c4a882]">
                <span>{acikKaynaklar[tur.id] ? 'Daralt' : 'Göster'}</span>
                <svg
                  class="size-3.5 transition-transform duration-200 {acikKaynaklar[tur.id] ? 'rotate-180' : ''}"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path fill-rule="evenodd" clip-rule="evenodd" d="M5.22 8.22a.75.75 0 0 1 1.06 0L10 11.94l3.72-3.72a.75.75 0 1 1 1.06 1.06l-4.25 4.25a.75.75 0 0 1-1.06 0L5.22 9.28a.75.75 0 0 1 0-1.06Z" />
                </svg>
              </div>
            </button>

            {#if acikKaynaklar[tur.id]}
              <div transition:slide={{ duration: 250, easing: quintOut }} class="mt-2 space-y-2 pl-2">
                {#each gosterilecekKaynaklar(tur) as kaynak, i (i)}
                  <KaynakKarti {kaynak} />
                {/each}

                {#if tur.kaynaklar.length > ILK_GOSTERILEN}
                  <button
                    type="button"
                    onclick={() => tumKaynaklariAcKapa(tur.id)}
                    class="w-full rounded-xl border border-dashed border-black/[0.08] py-2 text-[11px]
                           text-slate-500 transition-all hover:border-black/20 hover:text-slate-700
                           active:scale-[0.99]
                           dark:border-white/[0.08] dark:text-[#8a7e6e]
                           dark:hover:border-white/20 dark:hover:text-[#c4a882]"
                  >
                    {tumKaynaklarAcik[tur.id]
                      ? 'Daha az göster'
                      : `Aramada bulunan ${tur.kaynaklar.length - ILK_GOSTERILEN} maddeyi daha göster`}
                  </button>
                {/if}
              </div>
            {/if}
          </div>
        {/if}
      {/if}
    </div>
  {/each}
</div>
