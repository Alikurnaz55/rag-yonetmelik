<!--
  Daktilo.svelte — ChatGPT/Gemini benzeri typewriter (daktilo) efekti.
  Metin harf harf ekrana yazılır, sonunda yanıp sönen bir imleç gösterir.
  Metin uzunluğuna göre hız otomatik ayarlanır, toplam animasyon
  süresi kabaca 1–2 saniye arasında kalır.
-->
<script>
  let { metin = '' } = $props()

  let gosterilen = $state('')
  let tamamlandi = $state(false)

  $effect(() => {
    const hedef = metin
    if (!hedef) {
      gosterilen = ''
      tamamlandi = true
      return
    }

    gosterilen = ''
    tamamlandi = false
    let i = 0

    // Metin uzunluğuna göre her adımda kaç karakter yazacağımızı
    // ayarlıyoruz. Böylece kısa da olsa uzun da olsa animasyon
    // kabaca 1-2 saniye sürüyor.
    const adimBoyutu = Math.max(1, Math.ceil(hedef.length / 100))
    const gecikme = 16 // ~60fps hissiyatı

    const zamanlayici = setInterval(() => {
      if (i < hedef.length) {
        i = Math.min(i + adimBoyutu, hedef.length)
        gosterilen = hedef.slice(0, i)
      } else {
        tamamlandi = true
        clearInterval(zamanlayici)
      }
    }, gecikme)

    return () => clearInterval(zamanlayici)
  })
</script>

<span class="whitespace-pre-line">{gosterilen}{#if !tamamlandi}<span class="imlec">▍</span>{/if}</span>
