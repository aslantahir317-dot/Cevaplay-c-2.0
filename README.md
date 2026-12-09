# Cevaplayıcı 2.0

Telefonunda model dosyası tutmadan, uzaktaki bir Qwen uyumlu GPU sunucusuna bağlanan hafif API geçidi.

## Önemli gerçek

Bu depo GPU kiralamaz veya kendiliğinden ücretsiz GPU sağlamaz. Hugging Face Bucket model dosyalarını saklar; tek başına model çalıştırmaz. Modelin çalışması için ayrıca erişilebilir bir GPU inference sunucusu gerekir. 114 GB civarındaki BF16 model, sıradan ücretsiz GPU oturumlarına sığmayabilir. Bu nedenle uygulama birincil ve yedek sunucu adreslerini sen sağladığında bunlar arasında geçiş yapar.

## Özellikler

- Telefon için küçük HTTP API; model ağırlıkları telefona indirilmez.
- Birincil GPU adresi başarısız olursa yedek adrese geçiş.
- Türkiye saatiyle varsayılan çalışma aralığı 10:00–00:00.
- `/health` sağlık kontrolü ve `/v1/chat/completions` sohbet uç noktası.
- API anahtarları yalnızca ortam değişkenlerinde tutulur.

## Kurulum

Python 3.11 veya üstü gerekir.

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Ortam değişkenleri

`.env.example` dosyasındaki değişkenleri sunucu paneline ekle:

- `GPU_PRIMARY_URL`: Birincil sunucunun OpenAI uyumlu tam sohbet URL'si.
- `GPU_PRIMARY_API_KEY`: Birincil sunucu anahtarı (gerekmiyorsa boş).
- `GPU_BACKUP_URL`: Yedek sunucunun tam sohbet URL'si.
- `GPU_BACKUP_API_KEY`: Yedek sunucu anahtarı.
- `APP_API_KEY`: Bu geçidi kullanacak istemcilerin anahtarı.
- `MODEL_NAME`: İstemciye gösterilecek model adı.
- `SCHEDULE_ENABLED`: Zaman kısıtını aç/kapat (varsayılan `true`).
- `TIMEZONE`: Varsayılan `Europe/Istanbul`.

GPU sağlayıcısında OpenAI uyumlu bir sohbet API'si açılmalıdır. Gerçek GPU adreslerini ve anahtarlarını GitHub'a yükleme; yalnızca sunucu ortam değişkenlerine gir.

## API örneği

```http
POST /v1/chat/completions
Authorization: Bearer UYGULAMA_ANAHTARIN
Content-Type: application/json

{
  "model": "qwen",
  "messages": [{"role": "user", "content": "Merhaba"}]
}
```

## Zamanlama

Varsayılan olarak Türkiye saatiyle 10:00 dahil, 00:00 hariç çalışır. Bu yalnızca API'ye erişimi sınırlar; GPU sağlayıcısını açıp kapatmaz. GPU oturumunu zamanlamak için sağlayıcının kendi zamanlama/otomasyon özelliği ayrıca gerekir.

## Dağıtım

Render gibi bir Python web servisine dağıtılabilir. Ücretsiz web servisleri uykuya geçebilir ve sürekli çalışma garantisi vermez; GPU kapasitesi veya 14 saatlik ücretsiz çalışma garantisi değildir.
