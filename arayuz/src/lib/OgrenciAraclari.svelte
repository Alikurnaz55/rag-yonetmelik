<script>
  import { fly } from 'svelte/transition'
  import { quintOut } from 'svelte/easing'

  // ── 1. OBS NOT & HARF HESAPLAYICI STATE ────────────────────────
  let vizeNotu = $state(60)

  const HARF_SKALASI = [
    { harf: 'AA', min: 90, max: 100, katsayi: 4.0, durum: 'Doğrudan Geçer' },
    { harf: 'BA', min: 80, max: 89, katsayi: 3.5, durum: 'Doğrudan Geçer' },
    { harf: 'BB', min: 70, max: 79, katsayi: 3.0, durum: 'Doğrudan Geçer' },
    { harf: 'CB', min: 65, max: 69, katsayi: 2.5, durum: 'Doğrudan Geçer' },
    { harf: 'CC', min: 60, max: 64, katsayi: 2.0, durum: 'Doğrudan Geçer' },
    { harf: 'DC', min: 55, max: 59, katsayi: 1.5, durum: 'Koşullu Geçer' },
    { harf: 'DD', min: 50, max: 54, katsayi: 1.0, durum: 'Koşullu Geçer' },
    { harf: 'FD', min: 35, max: 49, katsayi: 0.5, durum: 'Başarısız' },
    { harf: 'FF', min: 0, max: 34, katsayi: 0.0, durum: 'Başarısız' },
  ]

  function finalGereksinimiHesapla(minPuan) {
    const vizeKatsayi = vizeNotu * 0.4
    const gereken = Math.ceil((minPuan - vizeKatsayi) / 0.6)
    return Math.max(50, gereken)
  }

  // ── 2. YNO 2.00 ARİTMETİK ORTALAMA BARAJI STATE ─────────────────
  let yno1 = $state(1.85)
  let yno2 = $state(1.95)

  let ynoOrtalama = $derived(
    Number((((Number(yno1) || 0) + (Number(yno2) || 0)) / 2).toFixed(2))
  )
  let ynoGectiMi = $derived(ynoOrtalama >= 2.00)

  // ── 3. DEVAMSIZLIK HESAPLAYICI STATE ───────────────────────────
  let dersTuru = $state('teorik')
  let haftalikSaat = $state(3)
  let toplamHafta = $state(14)
  let yapilanDevamsizlik = $state(6)

  let toplamDersSaati = $derived(haftalikSaat * toplamHafta)
  let maxDevamsizlikSaati = $derived(
    Math.floor(toplamDersSaati * (dersTuru === 'teorik' ? 0.3 : 0.2))
  )
  let kalanDevamsizlikSaati = $derived(maxDevamsizlikSaati - yapilanDevamsizlik)
  let devamsizlikYuzdesi = $derived(
    toplamDersSaati > 0
      ? Number(((yapilanDevamsizlik / toplamDersSaati) * 100).toFixed(1))
      : 0
  )

  // ── 4. CANLI GERİ SAYIM SAYACI STATE ───────────────────────────
  let simdi = $state(new Date())

  $effect(() => {
    const interval = setInterval(() => {
      simdi = new Date()
    }, 1000)
    return () => clearInterval(interval)
  })

  let seciliEtkinlikId = $state('vize-guz')

  const AKADEMIK_ETKINLIKLER = [
    { id: 'vize-guz', baslik: 'Güz Ara Sınavları (Vize)', tarihStr: '2026-11-16T09:00:00', donem: 'Güz Yarıyılı', ikon: '📝' },
    { id: 'final-guz', baslik: 'Güz Yarıyıl Sonu (Final)', tarihStr: '2027-01-11T09:00:00', donem: 'Güz Yarıyılı', ikon: '🎓' },
    { id: 'but-guz', baslik: 'Güz Bütünleme Sınavları', tarihStr: '2027-02-01T09:00:00', donem: 'Güz Yarıyılı', ikon: '🔄' },
    { id: 'tekders-guz', baslik: 'Güz Tek Ders Sınavı', tarihStr: '2027-02-15T10:00:00', donem: 'Güz Yarıyılı', ikon: '⚡' },
    { id: 'vize-bahar', baslik: 'Bahar Ara Sınavları (Vize)', tarihStr: '2027-04-19T09:00:00', donem: 'Bahar Yarıyılı', ikon: '🌸' },
    { id: 'final-bahar', baslik: 'Bahar Yarıyıl Sonu (Final)', tarihStr: '2027-06-14T09:00:00', donem: 'Bahar Yarıyılı', ikon: '🎯' },
  ]

  let seciliEtkinlik = $derived(
    AKADEMIK_ETKINLIKLER.find((e) => e.id === seciliEtkinlikId) || AKADEMIK_ETKINLIKLER[0]
  )

  let geriSayim = $derived.by(() => {
    const hedef = new Date(seciliEtkinlik.tarihStr).getTime()
    const fark = hedef - simdi.getTime()

    if (fark <= 0) {
      return { gun: 0, saat: 0, dakika: 0, saniye: 0, tamamlandi: true }
    }

    const gun = Math.floor(fark / (1000 * 60 * 60 * 24))
    const saat = Math.floor((fark % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60))
    const dakika = Math.floor((fark % (1000 * 60 * 60)) / (1000 * 60))
    const saniye = Math.floor((fark % (1000 * 60)) / 1000)

    return { gun, saat, dakika, saniye, tamamlandi: false }
  })

  // Akademik Takvim Tam Çizelgesi (Gaziantep İslam Bilim ve Teknoloji Üniversitesi)
  const TAKVIM_LİSTESI = [
    { faaliyet: 'Ders Kayıtları ve Danışman Onayları', guz: '22 Eylül - 26 Eylül 2026', bahar: '22 Şubat - 26 Şubat 2027' },
    { faaliyet: 'Derslerin Başlangıcı', guz: '28 Eylül 2026', bahar: '01 Mart 2027' },
    { faaliyet: 'Mazeretli Ders Kayıtları', guz: '05 Ekim - 09 Ekim 2026', bahar: '08 Mart - 12 Mart 2027' },
    { faaliyet: 'Ara Sınavlar (Vize)', guz: '16 Kasım - 22 Kasım 2026', bahar: '19 Nisan - 25 Nisan 2027' },
    { faaliyet: 'Ara Sınav Not Girişi Son Günü', guz: '29 Kasım 2026', bahar: '02 Mayıs 2027' },
    { faaliyet: 'Derslerin Bitişi', guz: '08 Ocak 2027', bahar: '11 Haziran 2027' },
    { faaliyet: 'Yarıyıl Sonu Sınavları (Final)', guz: '11 Ocak - 24 Ocak 2027', bahar: '14 Haziran - 27 Haziran 2027' },
    { faaliyet: 'Final Not Girişi Son Günü', guz: '27 Ocak 2027', bahar: '30 Haziran 2027' },
    { faaliyet: 'Bütünleme Sınavları', guz: '01 Şubat - 07 Şubat 2027', bahar: '05 Temmuz - 11 Temmuz 2027' },
    { faaliyet: 'Bütünleme Not Girişi Son Günü', guz: '10 Şubat 2027', bahar: '14 Temmuz 2027' },
    { faaliyet: 'Tek Ders Sınavı', guz: '15 Şubat 2027', bahar: '19 Temmuz 2027' },
  ]
</script>

<div class="mx-auto max-w-4xl space-y-8 pb-12">
  <!-- ── 1. CANLI GERİ SAYIM SAYAÇ WİDGET'I ──────────────────────── -->
  <div class="glass overflow-hidden rounded-2xl p-6 shadow-sm">
    <div class="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-black/[0.04] pb-4 dark:border-white/[0.06]">
      <div>
        <div class="flex items-center gap-2">
          <span class="text-2xl">{seciliEtkinlik.ikon}</span>
          <h2 class="text-lg font-bold text-slate-800 dark:text-[#f0e4d4]">
            Canlı Sınav & Takvim Geri Sayımı
          </h2>
        </div>
        <p class="mt-0.5 text-xs text-slate-500 dark:text-[#a09480]">
          Sınavlara kalan gün, saat, dakika ve saniyeyi canlı takip edin.
        </p>
      </div>

      <!-- Etkinlik Seçici -->
      <select
        bind:value={seciliEtkinlikId}
        class="rounded-xl bg-white/70 px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-sm focus:outline-none dark:bg-[#3c3026]/70 dark:text-[#f0e4d4]"
      >
        {#each AKADEMIK_ETKINLIKLER as item}
          <option value={item.id}>{item.ikon} {item.baslik}</option>
        {/each}
      </select>
    </div>

    <!-- Dijital Saat / Geri Sayım Kutuları -->
    <div class="my-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div class="flex flex-col items-center justify-center rounded-2xl bg-white/60 p-4 shadow-sm dark:bg-[#382d23]/60">
        <span class="font-mono text-3xl font-black text-marka-700 dark:text-[#c4a882]">
          {String(geriSayim.gun).padStart(2, '0')}
        </span>
        <span class="mt-1 text-[11px] font-semibold tracking-wider text-slate-400 uppercase dark:text-[#8a7e6e]">
          Gün
        </span>
      </div>

      <div class="flex flex-col items-center justify-center rounded-2xl bg-white/60 p-4 shadow-sm dark:bg-[#382d23]/60">
        <span class="font-mono text-3xl font-black text-marka-700 dark:text-[#c4a882]">
          {String(geriSayim.saat).padStart(2, '0')}
        </span>
        <span class="mt-1 text-[11px] font-semibold tracking-wider text-slate-400 uppercase dark:text-[#8a7e6e]">
          Saat
        </span>
      </div>

      <div class="flex flex-col items-center justify-center rounded-2xl bg-white/60 p-4 shadow-sm dark:bg-[#382d23]/60">
        <span class="font-mono text-3xl font-black text-marka-700 dark:text-[#c4a882]">
          {String(geriSayim.dakika).padStart(2, '0')}
        </span>
        <span class="mt-1 text-[11px] font-semibold tracking-wider text-slate-400 uppercase dark:text-[#8a7e6e]">
          Dakika
        </span>
      </div>

      <div class="flex flex-col items-center justify-center rounded-2xl bg-white/60 p-4 shadow-sm dark:bg-[#382d23]/60">
        <span class="font-mono text-3xl font-black text-marka-700 dark:text-[#c4a882]">
          {String(geriSayim.saniye).padStart(2, '0')}
        </span>
        <span class="mt-1 text-[11px] font-semibold tracking-wider text-slate-400 uppercase dark:text-[#8a7e6e]">
          Saniye
        </span>
      </div>
    </div>

    <!-- Seçili Hedef Bilgi Çubuğu -->
    <div class="flex items-center justify-between rounded-xl bg-marka-100/50 px-4 py-2.5 text-xs text-marka-800 dark:bg-[#4a3e30]/40 dark:text-[#dcc8a8]">
      <span>Target: <strong>{seciliEtkinlik.baslik}</strong> ({seciliEtkinlik.donem})</span>
      <span class="font-mono">{seciliEtkinlik.tarihStr.replace('T', ' ')}</span>
    </div>
  </div>

  <!-- ── 2. BÖLÜM: YNO ARİTMETİK ORTALAMA BARAJI SIMÜLATÖRÜ ──────── -->
  <div class="glass overflow-hidden rounded-2xl p-6 shadow-sm">
    <div class="mb-4 flex items-center justify-between border-b border-black/[0.04] pb-3 dark:border-white/[0.06]">
      <div>
        <h2 class="text-lg font-bold text-slate-800 dark:text-[#f0e4d4]">
          ⚖️ Dönemlik YNO Barajı & Koşullu Geçme Simülatörü
        </h2>
        <p class="mt-0.5 text-xs text-slate-500 dark:text-[#a09480]">
          1. ve 2. Dönem YNO aritmetik ortalamanız 2.00 altında kalırsa 60 altı koşullu dersleriniz (DC, DD) kalır!
        </p>
      </div>
      <span class="rounded-lg bg-amber-500/10 px-2.5 py-1 text-xs font-semibold text-amber-600 dark:bg-amber-400/10 dark:text-amber-300">
        Okul Kuralı
      </span>
    </div>

    <div class="grid grid-cols-1 gap-6 md:grid-cols-2">
      <!-- Girdi Alanları -->
      <div class="space-y-4">
        <div>
          <label for="yno1-input" class="block text-xs font-semibold text-slate-700 dark:text-[#dcc8a8]">
            1. Dönem YNO: <span class="font-bold text-marka-600 dark:text-[#c4a882]">{yno1}</span>
          </label>
          <input
            id="yno1-input"
            type="range"
            min="0.00"
            max="4.00"
            step="0.05"
            bind:value={yno1}
            class="mt-2 w-full accent-marka-600 dark:accent-[#c4a882]"
          />
        </div>

        <div>
          <label for="yno2-input" class="block text-xs font-semibold text-slate-700 dark:text-[#dcc8a8]">
            2. Dönem YNO: <span class="font-bold text-marka-600 dark:text-[#c4a882]">{yno2}</span>
          </label>
          <input
            id="yno2-input"
            type="range"
            min="0.00"
            max="4.00"
            step="0.05"
            bind:value={yno2}
            class="mt-2 w-full accent-marka-600 dark:accent-[#c4a882]"
          />
        </div>

        <div class="rounded-xl border border-black/[0.04] bg-white/40 p-3 text-xs dark:border-white/[0.06] dark:bg-[#382d23]/40">
          <div class="flex justify-between text-slate-600 dark:text-[#c4b4a0]">
            <span>Formül:</span>
            <span class="font-mono">(YNO1 + YNO2) / 2</span>
          </div>
          <div class="mt-1 flex justify-between font-bold text-slate-800 dark:text-[#f0e4d4]">
            <span>Ortalama YNO:</span>
            <span class="text-sm">{ynoOrtalama.toFixed(2)}</span>
          </div>
        </div>
      </div>

      <!-- Durum Sonuç Kartı -->
      <div
        class="flex flex-col justify-between rounded-2xl p-5 transition-all
               {ynoGectiMi
                 ? 'border border-emerald-500/20 bg-emerald-500/10 text-emerald-950 dark:border-emerald-500/30 dark:bg-emerald-950/20 dark:text-emerald-200'
                 : 'border border-rose-500/30 bg-rose-500/10 text-rose-950 dark:border-rose-500/30 dark:bg-rose-950/20 dark:text-rose-200'}"
      >
        <div>
          <div class="flex items-center gap-2">
            <span class="text-xl">{ynoGectiMi ? '✅' : '🚨'}</span>
            <h3 class="font-bold text-sm">
              {ynoGectiMi ? 'Koşullu Derslerden Geçtiniz!' : 'YNO Barajının Altındasınız!'}
            </h3>
          </div>

          <p class="mt-3 text-xs leading-relaxed opacity-90">
            {#if ynoGectiMi}
              Ortalamanız <strong>{ynoOrtalama.toFixed(2)} &ge; 2.00</strong> olduğu için DC (55-59) ve DD (50-54) notlu tüm koşullu derslerinizden <strong>BAŞARILI</strong> sayılırsınız.
            {:else}
              Ortalamanız <strong>{ynoOrtalama.toFixed(2)} &lt; 2.00</strong> kaldığı için başarı notu 60'ın altında olan (DC: 55-59 ve DD: 50-54) <strong>tüm koşullu dersleriniz KALIR!</strong>
            {/if}
          </p>
        </div>

        <div class="mt-4 border-t border-black/5 pt-3 text-[11px] opacity-75 dark:border-white/10">
          {ynoGectiMi ? 'Tebrikler, ek bütünleme sınavına girmeniz gerekmez.' : 'Bütünleme sınavları ile DC/DD derslerinizi 60 (CC) üzerine çıkarmalısınız.'}
        </div>
      </div>
    </div>
  </div>

  <!-- ── 3. BÖLÜM: OBS VİZE / FİNAL & HARF SKALASI HESAPLAYICI ───── -->
  <div class="glass overflow-hidden rounded-2xl p-6 shadow-sm">
    <div class="mb-4 flex items-center justify-between border-b border-black/[0.04] pb-3 dark:border-white/[0.06]">
      <div>
        <h2 class="text-lg font-bold text-slate-800 dark:text-[#f0e4d4]">
          📊 OBS Not & Harf Geçme Notu Hesaplayıcı
        </h2>
        <p class="mt-0.5 text-xs text-slate-500 dark:text-[#a09480]">
          Vize oranı: %40 | Final oranı: %60 | Final Barajı: 50 Puan
        </p>
      </div>
    </div>

    <!-- Vize Notu Slider -->
    <div class="mb-6 rounded-xl bg-white/50 p-4 dark:bg-[#382e24]/50">
      <div class="flex items-center justify-between">
        <label for="vize-slider-input" class="text-xs font-semibold text-slate-700 dark:text-[#dcc8a8]">
          Vize Notunuz:
        </label>
        <span class="rounded-lg bg-marka-700 px-3 py-1 text-sm font-bold text-white dark:bg-[#6a5540]">
          {vizeNotu}
        </span>
      </div>
      <input
        id="vize-slider-input"
        type="range"
        min="0"
        max="100"
        bind:value={vizeNotu}
        class="mt-3 w-full accent-marka-600 dark:accent-[#c4a882]"
      />
    </div>

    <!-- Harf Notu Tablosu -->
    <div class="overflow-x-auto">
      <table class="w-full text-left text-xs">
        <thead>
          <tr class="border-b border-black/[0.06] text-slate-400 dark:border-white/[0.06] dark:text-[#8a7e6e]">
            <th class="pb-2 font-medium">Harf</th>
            <th class="pb-2 font-medium">Min Puan</th>
            <th class="pb-2 font-medium">Katsayı</th>
            <th class="pb-2 font-medium">Durum</th>
            <th class="pb-2 text-right font-medium">Gereken Final Notu</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-black/[0.03] dark:divide-white/[0.04]">
          {#each HARF_SKALASI as item}
            {@const gereken = finalGereksinimiHesapla(item.min)}
            <tr class="transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.02]">
              <td class="py-2.5 font-bold text-slate-800 dark:text-[#f0e4d4]">{item.harf}</td>
              <td class="py-2.5 text-slate-600 dark:text-[#c4b4a0]">{item.min} - {item.max}</td>
              <td class="py-2.5 text-slate-600 dark:text-[#c4b4a0]">{item.katsayi.toFixed(2)}</td>
              <td class="py-2.5">
                <span
                  class="rounded px-1.5 py-0.5 text-[10px] font-medium
                         {item.durum === 'Doğrudan Geçer'
                           ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                           : item.durum === 'Koşullu Geçer'
                             ? 'bg-amber-500/10 text-amber-700 dark:text-amber-300'
                             : 'bg-rose-500/10 text-rose-700 dark:text-rose-300'}"
                >
                  {item.durum}
                </span>
              </td>
              <td class="py-2.5 text-right font-semibold">
                {#if gereken > 100}
                  <span class="text-rose-500">İmkansız (&gt;100)</span>
                {:else if gereken <= 50}
                  <span class="text-emerald-600 dark:text-emerald-400">50 (Final Barajı)</span>
                {:else}
                  <span class="text-slate-800 dark:text-[#f0e4d4]">{gereken}</span>
                {/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </div>

  <!-- ── 4. BÖLÜM: RESMİ AKADEMİK TAKVİM ÇİZELGESİ TABLOSU ────────── -->
  <div class="glass overflow-hidden rounded-2xl p-6 shadow-sm">
    <div class="mb-4 border-b border-black/[0.04] pb-3 dark:border-white/[0.06]">
      <h2 class="text-lg font-bold text-slate-800 dark:text-[#f0e4d4]">
        📅 Akademik Takvim Çizelgesi
      </h2>
      <p class="mt-0.5 text-xs text-slate-500 dark:text-[#a09480]">
        Gaziantep İslam Bilim ve Teknoloji Üniversitesi Önlisans ve Lisans Akademik Takvimi
      </p>
    </div>

    <div class="overflow-x-auto">
      <table class="w-full text-left text-xs">
        <thead>
          <tr class="border-b border-black/[0.06] text-slate-400 dark:border-white/[0.06] dark:text-[#8a7e6e]">
            <th class="pb-2.5 font-bold text-slate-700 dark:text-[#dcc8a8]">Akademik Faaliyet</th>
            <th class="pb-2.5 font-bold text-slate-700 dark:text-[#dcc8a8]">Güz Yarıyılı Tarihleri</th>
            <th class="pb-2.5 font-bold text-slate-700 dark:text-[#dcc8a8]">Bahar Yarıyılı Tarihleri</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-black/[0.03] dark:divide-white/[0.04]">
          {#each TAKVIM_LİSTESI as t}
            <tr class="transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.02]">
              <td class="py-3 font-semibold text-slate-800 dark:text-[#f0e4d4]">{t.faaliyet}</td>
              <td class="py-3 font-mono text-slate-600 dark:text-[#c4b4a0]">{t.guz}</td>
              <td class="py-3 font-mono text-slate-600 dark:text-[#c4b4a0]">{t.bahar}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </div>
</div>
