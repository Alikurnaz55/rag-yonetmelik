<script>
  import { slide } from 'svelte/transition'
  import { quintOut } from 'svelte/easing'

  let { kaynak } = $props()

  let acik = $state(false)

  const KISA_UZUNLUK = 150
  let uzunMu = $derived(kaynak.metin.length > KISA_UZUNLUK)
  let gosterilen = $derived(
    acik || !uzunMu ? kaynak.metin : kaynak.metin.slice(0, KISA_UZUNLUK) + '...'
  )
</script>

<div
  class="group glass rounded-xl transition-all duration-300
         hover:-translate-y-px hover:shadow-sm"
>
  <button
    type="button"
    onclick={() => (acik = !acik)}
    class="flex w-full items-center gap-3 px-4 py-2.5 text-left"
    aria-expanded={acik}
  >
    <!-- Madde badge'i — mat tonlarda -->
    <span
      class="shrink-0 rounded-md px-2 py-0.5 text-xs font-medium
             bg-marka-100/60 text-marka-600
             dark:bg-[#4a3e30]/60
             dark:text-[#dcc8a8]"
    >
      {kaynak.madde}
    </span>

    <span class="min-w-0 flex-1 truncate text-xs text-slate-400 dark:text-[#a09480]">
      Sayfa {kaynak.sayfa}
    </span>

    {#if uzunMu}
      <svg
        class="size-3.5 shrink-0 text-slate-300 transition-transform duration-300
               group-hover:text-marka-400
               dark:text-[#6a5a48] dark:group-hover:text-[#b09878]
               {acik ? 'rotate-180' : ''}"
        viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"
      >
        <path fill-rule="evenodd" clip-rule="evenodd"
          d="M5.22 8.22a.75.75 0 0 1 1.06 0L10 11.94l3.72-3.72a.75.75 0 1 1 1.06 1.06l-4.25 4.25a.75.75 0 0 1-1.06 0L5.22 9.28a.75.75 0 0 1 0-1.06Z" />
      </svg>
    {/if}
  </button>

  <div class="px-4 pb-3">
    <p class="text-xs leading-relaxed whitespace-pre-line text-slate-500
              dark:text-[#c4b4a0]">
      {gosterilen}
    </p>

    {#if acik}
      <p
        transition:slide={{ duration: 250, easing: quintOut }}
        class="mt-2 flex items-center gap-1.5 border-t border-black/[0.03]
               pt-2 text-xs text-slate-300
               dark:border-[#c4a882]/[0.06] dark:text-[#7a6a58]"
      >
        <svg class="size-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path d="M3 3.5A1.5 1.5 0 0 1 4.5 2h6.879a1.5 1.5 0 0 1 1.06.44l4.122 4.12A1.5 1.5 0 0 1 17 7.622V16.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 3 16.5v-13Z" />
        </svg>
        {kaynak.dosya}
      </p>
    {/if}
  </div>
</div>
