import os
import telebot
from telebot import types
import requests
from yt_dlp import YoutubeDL
from ytmusicapi import YTMusic
import imageio_ffmpeg

TOKEN = "8067687926:AAFKQfU34CPU6xSfzpyFOzqrP3DgiOzkBS4"
bot = telebot.TeleBot(TOKEN)

AUDD_API_KEY = "test" 
yt_search = YTMusic()

# Kullanıcıların dil tercihlerini hafızada tutmak için bir sözlük (Dictionary)
# Veritabanı olmadığı için bot kapanınca sıfırlanır ama test için şu an en temizi bro
kullanici_dilleri = {}

# DİL METİNLERİ (Sözlük yapısı ile tüm mesajları iki dile ayırdık)
mesajlar = {
    'tr': {
        'welcome': "Selam Reis Hoşgedin. 🔥\n\n🎵 *Müzik mi bulcan?:* Link fırlat, şarkıyı şak diye bulup direkt MP3 olarak atayım.\n\n🎤 *Şarkı/Sanatçı mı arıcan?:* Direkt ismini yaz, seçenekleri önüne sereyim!",
        'downloading': "📥 Tamamdır kk, şarkıyı internetten çekiyorum, MP3'e çeviriyorum... Bekle azıcık.",
        'uploading': "📤 MP3 hazır! Şimdi Telegram'a yüklüyorum, geliyor...",
        'success': "🎵 Al bakalım kk, şarkın hazır: *{sarki}*",
        'error_convert': "❌ Kusura bakma kk, MP3'e dönüştürürken bir sorun çıktı ya.",
        'error_download': "❌ İndirirken bir şeyler ters gitti kk, tekrar denesene.",
        'analyzing': "⏳ Videoyu kaptım kk, hemen sesi analiz edip ne olduğunu buluyorum...",
        'found_searching': "🔍 Şarkıyı buldum kk! *{sanatci} - {sarki}*\nŞimdi MP3 halini ayarlıyorum...",
        'no_yt': "❌ Şarkı adını buldum ama YouTube'da tam klibini yakalayamadım be.",
        'not_found': "❌ Valla videodaki müziği ne yaptıysam tanıtamadım kk, ses çok mu derinden geliyor?",
        'error_video': "❌ Videoyu inceelerken bir hata koptu kk. Link gizli mi acaba?",
        'searching_songs': "🔍 Tamamdır kk, '{text}' için en popüler şeyleri listeliyorum...",
        'no_results': "❌ Arattığın şeyi bulamadım be kk, doğru yazdığına emin misin?",
        'choose': "👇 Hangisini indireyim kk? Seç birini alttan:",
        'error_search': "❌ Arama motoru çöktü galiba kk, bir şeyler ters gitti.",
        'lang_saved': "✅ Dil Türkçe olarak seçildi kk! Artık link veya sanatçı ismi gönderebilirsin."
    },
    'en': {
        'welcome': "Hello! Your bot is fully ready. 🔥\n\n🎵 *Find Music:* Send a link from Instagram, TikTok, or YouTube, and I'll find it and send it as an MP3.\n\n🎤 *Search Artist/Song:* Just type the name, and I'll list the best options for you!",
        'downloading': "📥 Got it bro, downloading the song and converting it to MP3... Wait a moment.",
        'uploading': "📤 MP3 is ready! Uploading to Telegram now, here it comes...",
        'success': "🎵 Here you go bro, your song is ready: *{sarki}*",
        'error_convert': "❌ Sorry bro, an error occurred during MP3 conversion.",
        'error_download': "❌ Something went wrong while downloading bro, please try again.",
        'analyzing': "⏳ Got the video bro, analyzing the audio to find the track...",
        'found_searching': "🔍 Song found! *{sanatci} - {sarki}*\nGetting the MP3 ready...",
        'no_yt': "❌ Found the song title, but couldn't fetch the video from YouTube.",
        'not_found': "❌ I couldn't recognize the music in this video bro, is the audio too low?",
        'error_video': "❌ An error occurred while analyzing the video. Is it private?",
        'searching_songs': "🔍 Alright bro, listing the most popular tracks for '{text}'...",
        'no_results': "❌ I couldn't find what you searched for, are you sure it's spelled correctly?",
        'choose': "👇 Which one do you want to download bro? Choose below:",
        'error_search': "❌ Search engine error, something went wrong.",
        'lang_saved': "✅ Language set to English bro! Now you can send a link or an artist name."
    }
}

# Kullanıcının dilini dönen yardımcı fonksiyon (Seçmediyse varsayılan 'tr' yapar)
def get_lang(chat_id):
    return kullanici_dilleri.get(chat_id, 'tr')

print("🚀 Dil Destekli Bot Aktif, Dil Seçimlerini Bekliyor bro!")

# /start Komutu - Dil Seçim Butonlarını Gösterir
@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton(text="Türkçe 🇹🇷", callback_data="setlang_tr"),
        types.InlineKeyboardButton(text="English 🇬🇧", callback_data="setlang_en")
    )
    bot.reply_to(message, "Lütfen bir dil seçin / Please choose a language: 🎧", reply_markup=markup)

# Dil Seçim Butonlarına Basılınca Çalışacak Kısım
@bot.callback_query_handler(func=lambda call: call.data.startswith("setlang_"))
def set_language(call):
    dil = call.data.replace("setlang_", "")
    kullanici_dilleri[call.message.chat.id] = dil
    
    # Seçilen dile göre hoş geldin mesajını gönderiyoruz
    bot.delete_message(call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, mesajlar[dil]['lang_saved'])
    bot.send_message(call.message.chat.id, mesajlar[dil]['welcome'], parse_mode="Markdown")

# MP3 İndirme ve Gönderme Fonksiyonu
def mp3_indir_ve_gonder(chat_id, video_id, bilgi_id):
    dil = get_lang(chat_id)
    try:
        bot.edit_message_text(mesajlar[dil]['downloading'], chat_id, bilgi_id)
        
        youtube_link = f"https://www.youtube.com/watch?v={video_id}"
        ffmpeg_yolu = imageio_ffmpeg.get_ffmpeg_exe()
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': 'indirilen_ses.%(ext)s',
            'quiet': True,
            'ffmpeg_location': ffmpeg_yolu,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_link, download=True)
            sarki_adi = info.get('title', 'Ses Dosyası')
            
        eski_dosya = "indirilen_ses.mp3"
        temiz_sarki_adi = "".join([c for c in sarki_adi if c.isalpha() or c.isdigit() or c in ' ']).rstrip()
        yeni_dosya = f"{temiz_sarki_adi}.mp3"
        
        if os.path.exists(eski_dosya):
            os.rename(eski_dosya, yeni_dosya)
            bot.edit_message_text(mesajlar[dil]['uploading'], chat_id, bilgi_id)
            with open(yeni_dosya, 'rb') as audio:
                bot.send_audio(chat_id, audio, caption=mesajlar[dil]['success'].format(sarki=sarki_adi), parse_mode="Markdown")
            bot.delete_message(chat_id, bilgi_id)
            os.remove(yeni_dosya)
        else:
            bot.edit_message_text(mesajlar[dil]['error_convert'], chat_id, bilgi_id)
            
    except Exception as e:
        bot.edit_message_text(mesajlar[dil]['error_download'], chat_id, bilgi_id)
        print("İndirme Hatası:", e)
        if os.path.exists("indirilen_ses.mp3"): os.remove("indirilen_ses.mp3")

# Şarkı Seçim Butonlarına Basılınca Çalışacak Kısım
@bot.callback_query_handler(func=lambda call: call.data.startswith("vid_"))
def callback_inline(call):
    video_id = call.data.replace("vid_", "")
    # Dil tercihine göre geçici bir bildirim atılabilir, burası arka plan işlemi
    bilgi_mesaji = bot.send_message(call.message.chat.id, "⏳ ...")
    mp3_indir_ve_gonder(call.message.chat.id, video_id, bilgi_mesaji.message_id)

# Ana Mesaj Yakalayıcı
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    text = message.text
    chat_id = message.chat.id
    dil = get_lang(chat_id)
    
    # LİNK ATILDIYSA
    if "instagram.com" in text or "tiktok.com" in text or "youtube.com" in text or "youtu.be" in text:
        bilgi_mesaji = bot.reply_to(message, mesajlar[dil]['analyzing'])
        
        try:
            ffmpeg_yolu = imageio_ffmpeg.get_ffmpeg_exe()
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': 'gecici_ses.%(ext)s',
                'quiet': True,
                'ffmpeg_location': ffmpeg_yolu,
                'postprocessor_args': ['-ss', '00:00:00', '-to', '00:00:15']
            }
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(text, download=True)
                dosya_adi = ydl.prepare_filename(info)
            
            with open(dosya_adi, 'rb') as f:
                response = requests.post('https://api.audd.io/', data={'api_token': AUDD_API_KEY}, files={'file': f}).json()

            if os.path.exists(dosya_adi): os.remove(dosya_adi)

            if response.get('status') == 'success' and response.get('result'):
                result = response['result']
                sarki_adi = result['title']
                sanatci = result['artist']
                
                bot.edit_message_text(mesajlar[dil]['found_searching'].format(sanatci=sanatci, sarki=sarki_adi), chat_id, bilgi_mesaji.message_id, parse_mode="Markdown")
                
                search_results = yt_search.search(f"{sanatci} {sarki_adi}", filter="videos")
                if search_results:
                    mp3_indir_ve_gonder(chat_id, search_results[0]['videoId'], bilgi_mesaji.message_id)
                else:
                    bot.edit_message_text(mesajlar[dil]['no_yt'], chat_id, bilgi_mesaji.message_id)
            else:
                bot.edit_message_text(mesajlar[dil]['not_found'], chat_id, bilgi_mesaji.message_id)

        except Exception as e:
            bot.edit_message_text(mesajlar[dil]['error_video'], chat_id, bilgi_mesaji.message_id)
            print("Hata:", e)

    # SANATÇI / ŞARKI ADI YAZILDIYSA
    else:
        bilgi_mesaji = bot.reply_to(message, mesajlar[dil]['searching_songs'].format(text=text))
        try:
            arama_sonuclari = yt_search.search(text, filter="videos", limit=5)
            
            if not arama_sonuclari:
                bot.edit_message_text(mesajlar[dil]['no_results'], chat_id, bilgi_mesaji.message_id)
                return
                
            markup = types.InlineKeyboardMarkup()
            for sarki in arama_sonuclari:
                baslik = sarki['title']
                if len(baslik) > 60: baslik = baslik[:57] + "..."
                
                callback_data = f"vid_{sarki['videoId']}"
                markup.add(types.InlineKeyboardButton(text=baslik, callback_data=callback_data))
                
            bot.edit_message_text(mesajlar[dil]['choose'], chat_id, bilgi_mesaji.message_id, reply_markup=markup)
            
        except Exception as e:
            bot.edit_message_text(mesajlar[dil]['error_search'], chat_id, bilgi_mesaji.message_id)
            print("Arama Hatası:", e)

bot.infinity_polling()
