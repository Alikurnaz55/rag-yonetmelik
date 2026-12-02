<script>
  import { fly } from 'svelte/transition'

  let { soru = $bindable(''), yukleniyor = false, onGonder, ornekGoster = true } = $props()

  const ORNEKLER = [
    { metin: 'Derslere devam zorunluluğu yüzde kaçtır?',
      ikon: 'M6 3a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3h12a3 3 0 0 0 3-3V6a3 3 0 0 0-3-3H6Zm1.5 1.5a.75.75 0 0 0-.75.75v.75c0 .414.336.75.75.75h9a.75.75 0 0 0 .75-.75V5.25a.75.75 0 0 0-.75-.75h-9ZM6 10.5a.75.75 0 0 1 .75-.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H6.75a.75.75 0 0 1-.75-.75V10.5Zm3.75-.75a.75.75 0 0 0 0 1.5h6.008a.75.75 0 0 0 0-1.5H9.75Zm-3 3.75A.75.75 0 0 1 7.5 12.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H7.5a.75.75 0 0 1-.75-.75V13.5Zm3-.75a.75.75 0 0 0 0 1.5h6.008a.75.75 0 0 0 0-1.5H9.75Zm-3 3.75a.75.75 0 0 1 .75-.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H7.5a.75.75 0 0 1-.75-.75V16.5Zm3-.75a.75.75 0 0 0 0 1.5h6.008a.75.75 0 0 0 0-1.5H9.75Z' },
    { metin: 'Mazeret sınavı için kaç gün içinde başvurmalıyım?',
      ikon: 'M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16Zm.75-13a.75.75 0 0 0-1.5 0v5c0 .414.336.75.75.75h4a.75.75 0 0 0 0-1.5h-3.25V5Z' },
    { metin: 'Sınavda kopya çekersem ne olur?',
      ikon: 'M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495ZM10 5a.75.75 0 0 1 .75.75v3.5a.75.75 0 0 1-1.5 0v-3.5A.75.75 0 0 1 10 5Zm0 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z' },
    { metin: 'Kayıt dondurma başvurusu ne zaman yapılır?',
      ikon: 'M5.25 12a6.75 6.75 0 0 1 13.5 0 6.75 6.75 0 0 1-13.5 0ZM12 7.5a.75.75 0 0 1 .75.75v3.69l2.03 2.03a.75.75 0 1 1-1.06 1.06l-2.25-2.25a.75.75 0 0 1-.22-.53V8.25A.75.75 0 0 1 12 7.5ZM7.5 3.375a1.875 1.875 0 0 0-3.75 0v.175c0 .344.116.678.33.947l1.12 1.4A.75.75 0 0 0 6.37 6h3.26a.75.75 0 0 0 .585-.28l.96-1.2a1.5 1.5 0 0 0 .31-.936V3.375a1.875 1.875 0 1 0-3.75 0' },
  ]

  function tusaBasildi(olay) {
    if (olay.key === 'Enter' && !olay.shiftKey) {
      olay.preventDefault()
      onGonder()
    }
  }

  function ornekSec(metin) {
    soru = metin
    onGonder()
  }
</script>

<form
  onsubmit={(e) => { e.preventDefault(); onGonder() }}
  class="glass rounded-2xl p-2 shadow-sm transition-all duration-300
         focus-within:shadow-md focus-within:shadow-marka-200/20
         dark:focus-within:shadow-marka-900/20"
>
  <textarea
    bind:value={soru}
    onkeydown={tusaBasildi}
    rows="2"
    placeholder="Yönetmelikle ilgili sorunuzu yazın..."
    disabled={yukleniyor}
    class="w-full resize-none rounded-xl bg-transparent px-4 py-3 text-sm
           text-slate-800 placeholder:text-slate-500 focus:outline-none
           disabled:opacity-60 dark:text-[#f0e4d4] dark:placeholder:text-[#a09480]"
  ></textarea>

  <div class="flex items-center justify-between gap-3 px-2 pb-1">
    <span class="hidden text-xs text-slate-500 sm:block dark:text-[#a09480]">
      Shift + Enter yeni satır
    </span>

    <button
      type="submit"
      disabled={yukleniyor || !soru.trim()}
      class="ml-auto flex cursor-pointer select-none items-center gap-2 rounded-xl px-5 py-2.5
             text-sm font-semibold text-white transition-all duration-300
             bg-marka-700 hover:bg-marka-600
             hover:shadow-md hover:shadow-marka-500/20
             active:scale-95
             disabled:cursor-not-allowed disabled:bg-slate-400 disabled:text-slate-200
             dark:bg-[#6a5540] dark:hover:bg-[#7a6348]
             dark:disabled:bg-[#4a4038] dark:disabled:text-[#8a7a68]"
    >
      {#if yukleniyor}
        <svg class="size-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" />
          <path class="opacity-75" fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
        Aranıyor
      {:else}
        Sor
        <svg class="size-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path fill-rule="evenodd" clip-rule="evenodd"
            d="M3.105 2.288a.75.75 0 0 0-.826.95l1.414 4.926A1.5 1.5 0 0 0 5.135 9.25h6.115a.75.75 0 0 1 0 1.5H5.135a1.5 1.5 0 0 0-1.442 1.086l-1.414 4.926a.75.75 0 0 0 .826.95 28.9 28.9 0 0 0 15.293-7.155.75.75 0 0 0 0-1.114A28.9 28.9 0 0 0 3.105 2.288Z" />
        </svg>
      {/if}
    </button>
  </div>
</form>

<!-- ═══════════════════════════════════════════════════════════════
     ÖRNEK SORULAR — Temiz SVG ikonlu, mat renk kartlar
     ═══════════════════════════════════════════════════════════════ -->
{#if ornekGoster}
  <div class="mt-5 grid grid-cols-1 gap-2 sm:grid-cols-2">
    {#each ORNEKLER as ornek, i}
      <button
        type="button"
        onclick={() => ornekSec(ornek.metin)}
        disabled={yukleniyor}
        in:fly={{ y: 10, duration: 300, delay: 400 + i * 80 }}
        class="group flex cursor-pointer select-none items-start gap-3 rounded-xl p-3 text-left
               transition-all duration-300 glass
               hover:-translate-y-0.5 hover:shadow-sm active:scale-[0.98]
               disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:translate-y-0"
      >
        <svg class="mt-0.5 size-4 shrink-0 text-marka-400/70 transition-colors
                    group-hover:text-marka-500
                    dark:text-marka-500/50 dark:group-hover:text-marka-400"
             viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path fill-rule="evenodd" clip-rule="evenodd" d={ornek.ikon} />
        </svg>
        <span class="text-sm leading-snug text-slate-600
                     group-hover:text-slate-800
                     dark:text-[#b8a898] dark:group-hover:text-[#e0d4c4]">
          {ornek.metin}
        </span>
      </button>
    {/each}
  </div>
{/if}
