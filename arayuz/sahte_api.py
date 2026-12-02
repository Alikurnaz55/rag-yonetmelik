import json, time
from http.server import BaseHTTPRequestHandler, HTTPServer

CEVAP = {
    "cevap": "Öğrenci, mazeretinin bitiminden itibaren yedi gün içerisinde mazeret belgesi ile ilgili dekanlığa/müdürlüğe yazılı başvuruda bulunur.",
    "kaynaklar": [
        {"madde": "MADDE 26-27", "metin": "Bütünleme sınavları\nMADDE 26 – (1) Bütünleme sınavı akademik takvimde belirtilen tarihlerde yapılır.\nMazeret sınavları\nMADDE 27 – (1) Rektörlükçe görevlendirilen veya haklı ve geçerli bir mazereti nedeniyle ara sınava katılamayan öğrenciler için mazeret sınavı açılır. Öğrenci, mazeretinin bitiminden itibaren yedi gün içerisinde mazeret belgesi ile ilgili dekanlığa/müdürlüğe yazılı başvuruda bulunur.", "sayfa": 9, "dosya": "lisans_yonetmeligi.pdf"},
        {"madde": "MADDE 25-26", "metin": "(2) Yarıyıl/yıl sonu sınavları derslerin bitiminde, akademik takvimde belirtilen tarihlerde ilgili birimler tarafından hazırlanan ve ilk sınav gününden en az iki hafta önce ilân edilen programda belirtilen gün, saat ve yerde yapılır.", "sayfa": 9, "dosya": "lisans_yonetmeligi.pdf"},
        {"madde": "MADDE 24", "metin": "Ara sınavlar\nMADDE 24 – (1) Her ders için her yarıyılda en az bir ara sınav yapılır.", "sayfa": 8, "dosya": "lisans_yonetmeligi.pdf"},
        {"madde": "MADDE 28-29", "metin": "Mezuniyet aşamasına gelmiş olan öğrenciler başarısız oldukları tek dersin sınavına girebilmek için, ilgili dekanlığa/müdürlüğe başvurmak zorundadır.", "sayfa": 9, "dosya": "lisans_yonetmeligi.pdf"},
    ],
    "istek_suresi_ms": 2140.5,
    "zaman": "2026-08-18T16:00:00",
}
BULUNAMADI = {"cevap": "Bu konuda yönetmelikte bilgi bulunmamaktadır.", "kaynaklar": [], "istek_suresi_ms": 1120.0, "zaman": "2026-08-18T16:00:00"}

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "*")
    def do_OPTIONS(self):
        self.send_response(200); self._cors(); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        time.sleep(0.6)
        veri = BULUNAMADI if "yemek" in body.get("soru","").lower() else CEVAP
        out = json.dumps(veri).encode()
        self.send_response(200); self._cors()
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(out)))
        self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass

HTTPServer(("127.0.0.1", 8000), H).serve_forever()
