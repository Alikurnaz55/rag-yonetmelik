// Selamlaşma, teşekkür ve genel kayıt/başvuru sorularını hızlıca yerel yanıtlıyoruz.

const KALIPLAR = [
  {
    desen: /^(selam|selamlar|merhaba|meraba|sa|selamunaleykum|selamun aleykum|gunaydin|iyi gunler|iyi aksamlar|iyi geceler|hey|alo)/,
    cevap:
      'Merhaba! Gaziantep İslam Bilim ve Teknoloji Üniversitesi (GİBTÜ) Yönetmelik Asistanına hoş geldiniz. ' +
      'Okula kayıt işlemleri, devam zorunluluğu, sınavlar, mazeretler veya not ortalaması hakkında soru sorabilirsiniz.',
  },
  {
    desen: /^(nasilsin|naber|ne haber|nasil gidiyor|iyi misin)/,
    cevap:
      'İyiyim, teşekkür ederim! GİBTÜ Önlisans ve Lisans Yönetmeliği ile ilgili sorularınızı cevaplamaya hazırım.',
  },
  {
    desen: /^(tesekkur|tesekkurler|sagol|sag ol|sagolun|eyvallah|tsk|eyw|saol)/,
    cevap: 'Rica ederim! Başka bir sorunuz olursa memnuniyetle yardımcı olurum.',
  },
  {
    desen: /^(kimsin|sen kimsin|nesin|sen nesin|adin ne|ne yapiyorsun|ne ise yariyorsun|ne yapabilirsin|yardim|nasil kullanilir)/,
    cevap:
      'GİBTÜ Önlisans ve Lisans Eğitim-Öğretim ve Sınav Yönetmeliğini temel alarak öğrenci ve aday öğrencilere rehberlik eden yapay zeka asistanıyım. ' +
      'Kayıt kabul, devamsızlık, vize/final, mazeret ve geçme notu kurallarını bana sorabilirsiniz.',
  },
  {
    desen: /(kayit nasil yapilir|kayit icin ne gerekli|posta ile kayit|online kayit|kesin kayit)/,
    cevap:
      'GİBTÜ Yönetmeliği Madde 5 uyarınca kesin kayıtlar e-Devlet üzerinden veya istenen belgelerle Öğrenci İşleri Daire Başkanlığına şahsen/vekaletle yapılır. Posta yoluyla kesin kayıt yapılmaz!',
  },
  {
    desen: /(yabanci dil muafiyet|hazirlik muafiyet|muafiyet sinavi)/,
    cevap:
      'Madde 8 uyarınca, eğitim-öğretimin ilk 2 haftası içinde yapılan Yabancı Dil Muafiyet Sınavında 70 ve üzeri puan alan öğrenciler zorunlu yabancı dil derslerinden muaf sayılırlar.',
  },
  {
    desen: /(mazeret sinavi|mazeret basvurusu|saglik raporu)/,
    cevap:
      'Madde 27 uyarınca mazereti nedeniyle ara sınava katılamayan öğrenciler, mazeretlerinin bitiminden itibaren 7 gün içinde dilekçe ile başvurmalıdır. Mazeret sınavı sadece ara sınavlar (vize) için geçerlidir; final ve bütünleme için mazeret sınavı açılmaz!',
  },
  {
    desen: /(devam zorunlulugu|devamsizlik siniri|kac derse gitmeliyim)/,
    cevap:
      'Madde 19 uyarınca teorik derslerin en az %70’ine, uygulamalı derslerin ise en az %80’ine devam zorunludur. Sağlık raporları devamsızlığı kaldırmaz.',
  },
  {
    desen: /(final baraji|gecme notu|finalden kac almaliyim)/,
    cevap:
      'Madde 25 ve 29 uyarınca genel başarı notunda vize %40, final %60 etkilidir. Ancak dersten geçebilmek için final veya bütünleme sınavından 100 üzerinden en az 50 puan alma barajı vardır.',
  },
  {
    desen: /(onur ogrencisi|yuksek onur|onur belgesi)/,
    cevap:
      'Madde 34 uyarınca, dönemin tüm derslerini başarmak şartıyla YNO’su 3.00 - 3.49 arası olanlar Onur Öğrencisi, 3.50 - 4.00 arası olanlar Yüksek Onur Öğrencisi sayılır.',
  },
  {
    desen: /^(gorusuruz|hosca kal|bay bay|kendine iyi bak)/,
    cevap: 'Görüşmek üzere, derslerinizde ve akademik hayatınızda başarılar dilerim!',
  },
]

function sadelestir(metin) {
  return metin
    .toLocaleLowerCase('tr')
    .replace(/ı/g, 'i')
    .replace(/ş/g, 's')
    .replace(/ğ/g, 'g')
    .replace(/ü/g, 'u')
    .replace(/ö/g, 'o')
    .replace(/ç/g, 'c')
    .replace(/[.,!?:;"']/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

export function yerelCevapBul(metin) {
  const sade = sadelestir(metin)

  for (const kalip of KALIPLAR) {
    if (kalip.desen.test(sade)) return kalip.cevap
  }
  return null
}
