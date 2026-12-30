"""
Zzzapp - sayaç tarzı zamanlı kapatma / uyku gadget'ı   (Windows)
Gereksinim: pip install PySide6 qrcode pycaw comtypes   (Zzzapp.bat ilk açılışta kendisi kurar)

  - Tamburları fare tekerleği ya da sürükleyerek çevir (tık sesi + silindir animasyonu)
  - ▶ başlat / ■ iptal.  Sol alttaki hap: eylem (kapat, uyku, hazırda beklet, yeniden başlat, kilitle, oturumu kapat)
    Sağ alttaki hap: Süre <-> Saat modu
  - Telefon ikonu: QR kod -> aynı ağdaki telefondan kur / izle / uzat / iptal et
  - Dişli: ayarlar (ses kısma, ekranı kapatma, dil, Windows ile başlat, telefon bağlantısı onarımı)
"""
import sys
import os
import re
import math
import time
import wave
import json
import random
import socket
import struct
import ctypes
import secrets
import tempfile
import threading
import subprocess
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PySide6.QtCore import (Qt, QObject, QTimer, QRectF, QPointF, QUrl, QBuffer, QByteArray,
                            QIODevice, QLocale, QVariantAnimation, QEasingCurve, QSettings, Signal)
from PySide6.QtGui import (QDesktopServices, QPainter, QColor, QFont, QPen, QLinearGradient, QPainterPath, QIcon,
                           QPixmap, QImage, QAction, QPolygonF)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QApplication, QWidget, QDialog, QHBoxLayout, QVBoxLayout,
                               QFormLayout, QLabel, QPushButton, QComboBox, QSpinBox, QCheckBox,
                               QSystemTrayIcon, QMenu, QStackedWidget, QGridLayout, QLineEdit,
                               QListWidget, QListWidgetItem)

try:
    from PySide6.QtMultimedia import QSoundEffect
except Exception:
    QSoundEffect = None

APP = "Zzzapp"
VERSION = "1.4.1"
# Güncelleme denetimi için latest.json adresi (https). Boşsa özellik kapalı kalır.
# Örnek: "https://raw.githubusercontent.com/KULLANICI/zzzapp/main/latest.json"
UPDATE_URL = "https://raw.githubusercontent.com/uneysasik/zzzapp/main/latest.json"
HUB_URL = "https://unys-software-hub.pages.dev/"
# Buy Me a Coffee herkese açık sayfa adresi (https://buymeacoffee.com/KULLANICIADI). Boşsa kahve simgesi gizlenir.
COFFEE_URL = "https://buymeacoffee.com/uneys_asik"
FROZEN = bool(getattr(sys, "frozen", False))
IS_WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if IS_WIN else 0
SERVER_NAME = "Zzzapp_single_instance"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUNONCE_KEY = r"Software\Microsoft\Windows\CurrentVersion\RunOnce"
ACTIONS = ["shutdown", "sleep", "hibernate", "restart", "lock", "logoff"]
KEYBOARD_KEYS = {"enter", "tab", "escape", "backspace", "delete", "left", "right", "up", "down",
                 "home", "end", "pageup", "pagedown", "insert", "space",
                 *(f"f{i}" for i in range(1, 13))}
FADE_ACTIONS = {"shutdown", "sleep", "hibernate", "restart", "logoff"}
AMBER = QColor("#ffb43c")
PANEL = QColor("#14171c")
BORDER = QColor("#2c323c")

# ---------------------------------------------------------------- diller
STR = {
    "en": {
        "act_shutdown": "Shut down", "act_sleep": "Sleep", "act_hibernate": "Hibernate",
        "act_restart": "Restart", "act_lock": "Lock", "act_logoff": "Sign out",
        "mode_dur": "Timer", "mode_clk": "Clock",
        "m_show": "Show / Hide", "m_phone": "Connect phone (QR)", "m_plus": "+15 min",
        "m_cancel": "Cancel", "m_settings": "Settings", "m_quit": "Quit",
        "tip_run": "{action} in {time}", "warn_1min": "{action} in 1 minute.",
        "set_title": "Zzzapp settings", "set_action": "When time is up",
        "set_fade": "Fade volume during last", "set_screen": "Turn screen off during last",
        "set_force": "Force-close apps (shutdown / restart)", "set_autostart": "Start with Windows",
        "set_lang": "Language", "set_langnote": "Language changes apply after restart.",
        "set_qr": "Show QR code", "off": "Off", "min_suffix": " min",
        "fix_btn": "Fix phone connection", "fix_ok": "Phone connection is ready.",
        "fix_missing": "Windows Firewall may block your phone.", "fix_wait": "Waiting for permission...",
        "novol": "Volume control unavailable (pycaw not installed).",
        "qr_title": "Connect phone", "qr_scan": "Scan with your phone camera",
        "qr_note": "Phone and PC must share a network. A phone hotspot works too.\nAdd the page to your home screen for one-tap access.",
        "qr_noqr": "Install the qrcode package\nto show the code.",
        "ends_at": "Ends at", "p_unreach": "Cannot reach the computer",
        "p_maybeoff": "The computer may have shut down",
    },
    "tr": {
        "act_shutdown": "Kapat", "act_sleep": "Uyku", "act_hibernate": "Hazırda beklet",
        "act_restart": "Yeniden başlat", "act_lock": "Kilitle", "act_logoff": "Oturumu kapat",
        "mode_dur": "Süre", "mode_clk": "Saat",
        "m_show": "Göster / Gizle", "m_phone": "Telefonla bağlan (QR)", "m_plus": "+15 dk uzat",
        "m_cancel": "İptal et", "m_settings": "Ayarlar", "m_quit": "Çık",
        "tip_run": "{action}: {time} sonra", "warn_1min": "{action} için 1 dakika kaldı.",
        "set_title": "Zzzapp ayarları", "set_action": "Süre dolunca",
        "set_fade": "Sesi son bölümde kıs", "set_screen": "Ekranı son bölümde kapat",
        "set_force": "Uygulamaları zorla kapat (kapat / yeniden başlat)", "set_autostart": "Windows ile başlat",
        "set_lang": "Dil", "set_langnote": "Dil değişikliği yeniden başlatınca uygulanır.",
        "set_qr": "QR kodu göster", "off": "Kapalı", "min_suffix": " dk",
        "fix_btn": "Telefon bağlantısını onar", "fix_ok": "Telefon bağlantısı hazır.",
        "fix_missing": "Windows Güvenlik Duvarı telefonu engelliyor olabilir.", "fix_wait": "İzin bekleniyor...",
        "novol": "Ses kontrolü kullanılamıyor (pycaw kurulu değil).",
        "qr_title": "Telefonla bağlan", "qr_scan": "Telefon kamerasıyla okut",
        "qr_note": "Telefon ve bilgisayar aynı ağda olmalı. Telefon hotspot'u da olur.\nSayfayı ana ekrana ekleyerek tek dokunuşla aç.",
        "qr_noqr": "Kodu göstermek için\nqrcode paketini kur.",
        "ends_at": "Bitiş", "p_unreach": "Bilgisayara ulaşılamıyor",
        "p_maybeoff": "Bilgisayar kapanmış olabilir",
    },
}

STR["en"].update({"wake_screen": "Wake screen", "screen_off_now": "Screen off",
                  "upd_avail": "Update available: {v}", "set_updates": "Check for updates"})
STR["tr"].update({"wake_screen": "Ekranı aç", "screen_off_now": "Ekranı kapat",
                  "upd_avail": "Güncelleme var: {v}", "set_updates": "Güncellemeleri denetle"})
STR["nl"] = {
    "act_shutdown": "Afsluiten", "act_sleep": "Slaapstand", "act_hibernate": "Sluimerstand",
    "act_restart": "Herstarten", "act_lock": "Vergrendelen", "act_logoff": "Afmelden",
    "mode_dur": "Timer", "mode_clk": "Klok",
    "m_show": "Tonen / Verbergen", "m_phone": "Telefoon koppelen (QR)", "m_plus": "+15 min",
    "m_cancel": "Annuleren", "m_settings": "Instellingen", "m_quit": "Stoppen",
    "tip_run": "{action} over {time}", "warn_1min": "{action} over 1 minuut.",
    "set_title": "Zzzapp-instellingen", "set_action": "Als de tijd om is",
    "set_fade": "Volume laten wegsterven in laatste", "set_screen": "Scherm uitschakelen in laatste",
    "set_force": "Apps geforceerd sluiten (afsluiten / herstarten)", "set_autostart": "Starten met Windows",
    "set_lang": "Taal", "set_langnote": "Taalwijziging geldt na herstart.",
    "set_qr": "QR-code tonen", "off": "Uit", "min_suffix": " min",
    "fix_btn": "Telefoonverbinding herstellen", "fix_ok": "Telefoonverbinding is klaar.",
    "fix_missing": "Windows Firewall blokkeert mogelijk je telefoon.", "fix_wait": "Wachten op toestemming...",
    "novol": "Volumebeheer niet beschikbaar (pycaw niet geïnstalleerd).",
    "qr_title": "Telefoon koppelen", "qr_scan": "Scan met je telefooncamera",
    "qr_note": "Telefoon en pc moeten op hetzelfde netwerk zitten. Een hotspot werkt ook.\nZet de pagina op je startscherm voor toegang met één tik.",
    "qr_noqr": "Installeer het pakket qrcode\nom de code te tonen.",
    "ends_at": "Einde om", "p_unreach": "Computer niet bereikbaar",
    "p_maybeoff": "De computer is mogelijk uitgeschakeld",
    "wake_screen": "Scherm aan", "screen_off_now": "Scherm uit",
    "upd_avail": "Update beschikbaar: {v}", "set_updates": "Controleren op updates",
}
STR["fr"] = {
    "act_shutdown": "Éteindre", "act_sleep": "Veille", "act_hibernate": "Hibernation",
    "act_restart": "Redémarrer", "act_lock": "Verrouiller", "act_logoff": "Déconnexion",
    "mode_dur": "Minuteur", "mode_clk": "Heure",
    "m_show": "Afficher / Masquer", "m_phone": "Connecter le téléphone (QR)", "m_plus": "+15 min",
    "m_cancel": "Annuler", "m_settings": "Paramètres", "m_quit": "Quitter",
    "tip_run": "{action} dans {time}", "warn_1min": "{action} dans 1 minute.",
    "set_title": "Paramètres Zzzapp", "set_action": "À la fin du temps",
    "set_fade": "Baisser le volume pendant les", "set_screen": "Éteindre l’écran pendant les",
    "set_force": "Forcer la fermeture des applis (arrêt / redémarrage)", "set_autostart": "Démarrer avec Windows",
    "set_lang": "Langue", "set_langnote": "Le changement de langue s’applique après redémarrage.",
    "set_qr": "Afficher le QR code", "off": "Désactivé", "min_suffix": " min",
    "fix_btn": "Réparer la connexion du téléphone", "fix_ok": "Connexion du téléphone prête.",
    "fix_missing": "Le pare-feu Windows bloque peut-être votre téléphone.", "fix_wait": "En attente d’autorisation...",
    "novol": "Contrôle du volume indisponible (pycaw non installé).",
    "qr_title": "Connecter le téléphone", "qr_scan": "Scannez avec l’appareil photo du téléphone",
    "qr_note": "Le téléphone et le PC doivent être sur le même réseau. Un point d’accès mobile convient.\nAjoutez la page à l’écran d’accueil pour un accès en un geste.",
    "qr_noqr": "Installez le paquet qrcode\npour afficher le code.",
    "ends_at": "Fin à", "p_unreach": "Impossible de joindre l’ordinateur",
    "p_maybeoff": "L’ordinateur s’est peut-être éteint",
    "wake_screen": "Allumer l’écran", "screen_off_now": "Éteindre l’écran",
    "upd_avail": "Mise à jour disponible : {v}", "set_updates": "Rechercher les mises à jour",
}


# Yeni 1.2 arayüz metinleri
STR["en"].update({
    "tab_timer": "Timer", "tab_touch": "Touchpad",
    "pad_hint": "Move · Tap: click · Double-tap: open · Hold and drag: select/move",
    "pad_surface": "Touch area", "scroll_hint": "Scroll",
    "mouse_left": "Left click", "mouse_right": "Right click",
    "quick_set": "QUICK TIMER", "quick_add": "ADD TIME",
    "tab_keyboard": "Keyboard", "keyboard_hint": "Tap here and type to send text to your PC",
    "keyboard_placeholder": "Type here…", "keyboard_note": "Text is sent to the active Windows window.",
    "keyboard_mod_hint": "Modifier keys stay active until tapped again.",
})
STR["tr"].update({
    "tab_timer": "Zamanlayıcı", "tab_touch": "Touchpad",
    "pad_hint": "Hareket: işaretçi · Dokun: tık · Çift dokun: aç · Basılı tutup sürükle: seç/taşı",
    "pad_surface": "Dokunmatik alan", "scroll_hint": "Kaydır",
    "mouse_left": "Sol tık", "mouse_right": "Sağ tık",
    "quick_set": "HIZLI SÜRELER", "quick_add": "SÜRE EKLE",
    "tab_keyboard": "Klavye", "keyboard_hint": "Buraya dokun ve yaz; metin bilgisayara gönderilir",
    "keyboard_placeholder": "Buraya yaz…", "keyboard_note": "Metin, Windows'ta etkin pencereye gönderilir.",
    "keyboard_mod_hint": "Ctrl, Alt, Shift ve Win tekrar dokunana kadar etkin kalır.",
})
STR["nl"].update({
    "tab_timer": "Timer", "tab_touch": "Touchpad",
    "pad_hint": "Beweeg aanwijzer · Tik: klik · Dubbeltik: openen · Houd vast en sleep: selecteren/verplaatsen",
    "pad_surface": "Aanraakvlak", "scroll_hint": "Scrollen",
    "mouse_left": "Linkermuisknop", "mouse_right": "Rechtermuisknop",
    "quick_set": "SNELLE TIMER", "quick_add": "TIJD TOEVOEGEN",
    "tab_keyboard": "Toetsenbord", "keyboard_hint": "Tik hier en typ om tekst naar je pc te sturen",
    "keyboard_placeholder": "Typ hier…", "keyboard_note": "Tekst wordt naar het actieve Windows-venster gestuurd.",
    "keyboard_mod_hint": "Modificatietoetsen blijven actief tot je er opnieuw op tikt.",
})
STR["fr"].update({
    "tab_timer": "Minuteur", "tab_touch": "Pavé tactile",
    "pad_hint": "Déplacer · Toucher : cliquer · Double toucher : ouvrir · Maintenir puis glisser : sélectionner/déplacer",
    "pad_surface": "Zone tactile", "scroll_hint": "Défilement",
    "mouse_left": "Clic gauche", "mouse_right": "Clic droit",
    "quick_set": "MINUTEUR RAPIDE", "quick_add": "AJOUTER DU TEMPS",
    "tab_keyboard": "Clavier", "keyboard_hint": "Touchez ici et saisissez du texte pour l'envoyer au PC",
    "keyboard_placeholder": "Saisissez ici…", "keyboard_note": "Le texte est envoyé à la fenêtre Windows active.",
    "keyboard_mod_hint": "Les touches de modification restent actives jusqu’à un nouveau toucher.",
})

# Alarm / reminder copy.
STR["en"].update({
    "page_alarm": "ALARM / REMINDER", "alarm_title_label": "Reminder",
    "alarm_placeholder": "What should you remember? (optional)",
    "alarm_idle": "Set a countdown", "alarm_running": "Alarm in {time}",
    "alarm_paused": "Paused · {time}", "alarm_ringing": "TIME'S UP",
    "alarm_start": "Start", "alarm_pause": "Pause", "alarm_resume": "Resume",
    "alarm_stop": "Stop", "alarm_snooze": "Snooze 5m", "alarm_dismiss": "Dismiss",
    "alarm_seconds": "Choose at least one second."
})
STR["tr"].update({
    "page_alarm": "ALARM / HATIRLATICI", "alarm_title_label": "Hatırlatıcı",
    "alarm_placeholder": "Ne hatırlatılacak? (isteğe bağlı)",
    "alarm_idle": "Geri sayım ayarla", "alarm_running": "{time} sonra alarm",
    "alarm_paused": "Duraklatıldı · {time}", "alarm_ringing": "SÜRE DOLDU",
    "alarm_start": "Başlat", "alarm_pause": "Duraklat", "alarm_resume": "Devam et",
    "alarm_stop": "Durdur", "alarm_snooze": "5 dk ertele", "alarm_dismiss": "Kapat",
    "alarm_seconds": "En az 1 saniye seçmelisin."
})
STR["nl"].update({
    "page_alarm": "ALARM / HERINNERING", "alarm_title_label": "Herinnering",
    "alarm_placeholder": "Wat moet je onthouden? (optioneel)",
    "alarm_idle": "Stel een aftelling in", "alarm_running": "Alarm over {time}",
    "alarm_paused": "Gepauzeerd · {time}", "alarm_ringing": "TIJD IS OM",
    "alarm_start": "Start", "alarm_pause": "Pauze", "alarm_resume": "Hervatten",
    "alarm_stop": "Stop", "alarm_snooze": "5 min uitstellen", "alarm_dismiss": "Sluiten",
    "alarm_seconds": "Kies minimaal één seconde."
})
STR["fr"].update({
    "page_alarm": "ALARME / RAPPEL", "alarm_title_label": "Rappel",
    "alarm_placeholder": "Que faut-il rappeler ? (facultatif)",
    "alarm_idle": "Définir un compte à rebours", "alarm_running": "Alarme dans {time}",
    "alarm_paused": "En pause · {time}", "alarm_ringing": "LE TEMPS EST ÉCOULÉ",
    "alarm_start": "Démarrer", "alarm_pause": "Pause", "alarm_resume": "Reprendre",
    "alarm_stop": "Arrêter", "alarm_snooze": "Reporter de 5 min", "alarm_dismiss": "Fermer",
    "alarm_seconds": "Choisissez au moins une seconde."
})

STR["en"].update({
    "tab_alarm": "Alarm", "alarm_page_title": "Alarm / reminder",
    "alarm_start_phone": "Start alarm", "alarm_pause_phone": "Pause",
    "alarm_resume_phone": "Resume", "alarm_dismiss_phone": "Dismiss",
    "alarm_stop_phone": "Stop alarm", "alarm_snooze_phone": "Snooze 5m",
    "alarm_idle_phone": "Choose a countdown", "alarm_run_phone": "Alarm countdown",
    "install_available": "Install Zzzapp from your browser menu.",
    "install_done": "Zzzapp was added to your home screen."
})
STR["tr"].update({
    "tab_alarm": "Alarm", "alarm_page_title": "Alarm / hatırlatıcı",
    "alarm_start_phone": "Alarmı başlat", "alarm_pause_phone": "Duraklat",
    "alarm_resume_phone": "Devam et", "alarm_dismiss_phone": "Kapat",
    "alarm_stop_phone": "Alarmı durdur", "alarm_snooze_phone": "5 dk ertele",
    "alarm_idle_phone": "Geri sayım seç", "alarm_run_phone": "Alarm geri sayımı",
    "install_available": "Zzzapp'i tarayıcı menüsünden yükleyebilirsin.",
    "install_done": "Zzzapp ana ekrana eklendi."
})
STR["nl"].update({
    "tab_alarm": "Alarm", "alarm_page_title": "Alarm / herinnering",
    "alarm_start_phone": "Alarm starten", "alarm_pause_phone": "Pauze",
    "alarm_resume_phone": "Hervatten", "alarm_dismiss_phone": "Sluiten",
    "alarm_stop_phone": "Alarm stoppen", "alarm_snooze_phone": "5 min uitstellen",
    "alarm_idle_phone": "Kies een aftelling", "alarm_run_phone": "Alarm aftelling",
    "install_available": "Installeer Zzzapp via het browsermenu.",
    "install_done": "Zzzapp is toegevoegd aan je startscherm."
})
STR["fr"].update({
    "tab_alarm": "Alarme", "alarm_page_title": "Alarme / rappel",
    "alarm_start_phone": "Démarrer l’alarme", "alarm_pause_phone": "Pause",
    "alarm_resume_phone": "Reprendre", "alarm_dismiss_phone": "Fermer",
    "alarm_stop_phone": "Arrêter l’alarme", "alarm_snooze_phone": "Reporter de 5 min",
    "alarm_idle_phone": "Choisir un compte à rebours", "alarm_run_phone": "Compte à rebours",
    "install_available": "Installez Zzzapp depuis le menu du navigateur.",
    "install_done": "Zzzapp a été ajouté à votre écran d’accueil."
})

STR["en"].update({"alarm_paused_phone": "Paused"})
STR["tr"].update({"alarm_paused_phone": "Duraklatıldı"})
STR["nl"].update({"alarm_paused_phone": "Gepauzeerd"})
STR["fr"].update({"alarm_paused_phone": "En pause"})

STR["en"].update({
    "install_ios": "Safari: Share → Add to Home Screen.",
    "pwa_https_note": "Android PWA installation and offline cache require HTTPS. iPhone: use Safari Share → Add to Home Screen. Local controls still work in the browser."
})
STR["tr"].update({
    "install_ios": "Safari: Paylaş → Ana Ekrana Ekle.",
    "pwa_https_note": "Android PWA kurulumu ve çevrimdışı önbellek için HTTPS gerekir. iPhone: Safari'de Paylaş → Ana Ekrana Ekle. Yerel kontrol tarayıcıda çalışmaya devam eder."
})
STR["nl"].update({
    "install_ios": "Safari: Deel → Zet op beginscherm.",
    "pwa_https_note": "Android PWA-installatie en offline cache vereisen HTTPS. iPhone: Safari → Deel → Zet op beginscherm. Lokale bediening blijft in de browser werken."
})
STR["fr"].update({
    "install_ios": "Safari : Partager → Sur l’écran d’accueil.",
    "pwa_https_note": "L’installation PWA Android et le cache hors ligne nécessitent HTTPS. iPhone : Safari → Partager → Sur l’écran d’accueil. Le contrôle local reste disponible dans le navigateur."
})

STR["en"].update({
    "screen_off_failed": "No DDC/CI monitor accepted the power-off command.",
    "screen_wake_failed": "No DDC/CI monitor accepted the wake command.",
    "screen_off_sent": "Screen standby/off command sent to {count} monitor(s).",
    "screen_wake_sent": "Wake command sent to {count} monitor(s)."
})
STR["tr"].update({
    "screen_off_failed": "DDC/CI üzerinden ekran kapatma komutunu kabul eden monitör bulunamadı.",
    "screen_wake_failed": "DDC/CI üzerinden uyandırma komutunu kabul eden monitör bulunamadı.",
    "screen_off_sent": "{count} monitöre ekran bekleme/kapama komutu gönderildi.",
    "screen_wake_sent": "{count} monitöre uyandırma komutu gönderildi."
})
STR["nl"].update({
    "screen_off_failed": "Geen DDC/CI-monitor heeft het uitschakelcommando geaccepteerd.",
    "screen_wake_failed": "Geen DDC/CI-monitor heeft het wekcommando geaccepteerd.",
    "screen_off_sent": "Stand-by-/uitschakelcommando verzonden naar {count} monitor(en).",
    "screen_wake_sent": "Wekcommando verzonden naar {count} monitor(en)."
})
STR["fr"].update({
    "screen_off_failed": "Aucun écran DDC/CI n’a accepté la commande d’arrêt.",
    "screen_wake_failed": "Aucun écran DDC/CI n’a accepté la commande de réveil.",
    "screen_off_sent": "Commande de veille/d’arrêt envoyée à {count} écran(s).",
    "screen_wake_sent": "Commande de réveil envoyée à {count} écran(s)."
})

# QR ile açılan sayfa artık fare kontrolü de sunar; bağlantının güvenlik uyarısını açıkça göster.
STR["en"].update({
    "qr_note": "Phone and PC must share a network. A hotspot works too. Add the page to your home screen.\nThe QR code grants mouse and keyboard control. Use trusted private Wi-Fi only; the local connection is not encrypted.",
    "touch_note": "Use only on a trusted private network.",
})
STR["tr"].update({
    "qr_note": "Telefon ve bilgisayar aynı ağda olmalı; telefon hotspot'u da olur. Sayfayı ana ekrana ekleyebilirsin.\nQR kodu fare ve klavye kontrolü de sağlar. Yalnızca güvendiğin özel ağda kullan; yerel bağlantı şifrelenmez.",
    "touch_note": "Yalnızca güvendiğin özel ağda kullan.",
})
STR["nl"].update({
    "qr_note": "Telefoon en pc moeten op hetzelfde netwerk zitten; een hotspot werkt ook. Voeg de pagina toe aan je startscherm.\nDe QR-code geeft ook muis- en toetsenbordbediening. Gebruik alleen vertrouwde privéwifi; de lokale verbinding is niet versleuteld.",
    "touch_note": "Gebruik alleen op een vertrouwd privénetwerk.",
})
STR["fr"].update({
    "qr_note": "Le téléphone et le PC doivent être sur le même réseau ; un point d’accès mobile convient aussi. Ajoutez la page à l’écran d’accueil.\nLe QR code permet aussi de contrôler la souris et le clavier. Utilisez uniquement un réseau privé de confiance ; la connexion locale n’est pas chiffrée.",
    "touch_note": "À utiliser uniquement sur un réseau privé de confiance.",
})

STR["en"]["coffee_tip"] = "Buy me a coffee"
STR["tr"]["coffee_tip"] = "Bana bir kahve ısmarla"
STR["nl"]["coffee_tip"] = "Trakteer me op een koffie"
STR["fr"]["coffee_tip"] = "Offrez-moi un café"
# Multiple alarm / reminder list.
STR["en"].update({
    "alarm_add": "Add & start", "alarm_delete": "Delete", "alarm_ready": "Ready",
    "alarm_list_empty": "No reminders yet", "alarm_no_selection": "Choose a reminder",
    "alarm_name_default": "Reminder {number}", "alarm_status_running": "Running",
    "alarm_status_paused": "Paused", "alarm_status_ringing": "Ringing",
    "alarm_status_ready": "Ready", "alarm_new": "+ New reminder"
})
STR["tr"].update({
    "alarm_add": "Ekle ve başlat", "alarm_delete": "Sil", "alarm_ready": "Hazır",
    "alarm_list_empty": "Henüz hatırlatıcı yok", "alarm_no_selection": "Bir hatırlatıcı seç",
    "alarm_name_default": "Hatırlatıcı {number}", "alarm_status_running": "Çalışıyor",
    "alarm_status_paused": "Duraklatıldı", "alarm_status_ringing": "Çalıyor",
    "alarm_status_ready": "Hazır", "alarm_new": "+ Yeni hatırlatıcı"
})
STR["nl"].update({
    "alarm_add": "Toevoegen en starten", "alarm_delete": "Verwijderen", "alarm_ready": "Gereed",
    "alarm_list_empty": "Nog geen herinneringen", "alarm_no_selection": "Kies een herinnering",
    "alarm_name_default": "Herinnering {number}", "alarm_status_running": "Actief",
    "alarm_status_paused": "Gepauzeerd", "alarm_status_ringing": "Gaat af",
    "alarm_status_ready": "Gereed", "alarm_new": "+ Nieuwe herinnering"
})
STR["fr"].update({
    "alarm_add": "Ajouter et démarrer", "alarm_delete": "Supprimer", "alarm_ready": "Prête",
    "alarm_list_empty": "Aucun rappel pour le moment", "alarm_no_selection": "Choisir un rappel",
    "alarm_name_default": "Rappel {number}", "alarm_status_running": "En cours",
    "alarm_status_paused": "En pause", "alarm_status_ringing": "Sonne",
    "alarm_status_ready": "Prête", "alarm_new": "+ Nouveau rappel"
})

LANG = "en"


def t(key, **kw):
    s = STR.get(LANG, STR["en"]).get(key) or STR["en"].get(key, key)
    return s.format(**kw) if kw else s


# ---------------------------------------------------------------- yardımcılar
def run_cmd(args, wait=True):
    try:
        kw = {"creationflags": NO_WINDOW} if IS_WIN else {}
        if wait:
            return subprocess.run(args, capture_output=True, **kw)
        return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    except Exception:
        return None


def self_command(extra=""):
    if FROZEN:
        base = f'"{sys.executable}"'
    else:
        py = Path(sys.executable)
        pyw = py.with_name("pythonw.exe")
        base = f'"{pyw if pyw.exists() else py}" "{Path(__file__).resolve()}"'
    return f"{base} {extra}".strip()


def autostart_enabled():
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP)
            return True
    except OSError:
        return False


def autostart_set(on):
    if not IS_WIN:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, self_command("--hidden"))
        else:
            try:
                winreg.DeleteValue(k, APP)
            except OSError:
                pass


def runonce_set(vol):
    """Sonraki oturum açılışında sesi eski haline getir (kapat/yeniden başlat/oturum kapat için)."""
    if not IS_WIN:
        return
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUNONCE_KEY) as k:
            winreg.SetValueEx(k, APP + "RestoreVolume", 0, winreg.REG_SZ,
                              self_command(f"--restore-volume {vol:.3f}"))
    except OSError:
        pass


def runonce_clear():
    if not IS_WIN:
        return
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUNONCE_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, APP + "RestoreVolume")
    except OSError:
        pass


# ---- güvenlik duvarı
def fw_name(port):
    return APP if FROZEN else f"{APP} port {port}"


def fw_ok(port):
    if not IS_WIN or not port:
        return True
    r = run_cmd(["netsh", "advfirewall", "firewall", "show", "rule", f"name={fw_name(port)}"])
    return bool(r and r.returncode == 0)


def fw_fix(port):
    """UAC penceresiyle (bir kez) gelen bağlantıya yerel ağdan izin veren kural ekler."""
    if not IS_WIN:
        return False
    if FROZEN:
        args = (f'advfirewall firewall add rule name="{fw_name(port)}" dir=in action=allow '
                f'program="{sys.executable}" enable=yes profile=any remoteip=localsubnet')
    else:
        args = (f'advfirewall firewall add rule name="{fw_name(port)}" dir=in action=allow '
                f'protocol=TCP localport={port} profile=any remoteip=localsubnet')
    try:
        return ctypes.windll.shell32.ShellExecuteW(None, "runas", "netsh.exe", args, None, 0) > 32
    except Exception:
        return False


# Windows power management + direct physical-monitor control (DDC/CI).
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
_POWER_REQUEST_DISPLAY_REQUIRED = 0
_POWER_REQUEST_SYSTEM_REQUIRED = 1
_POWER_REQUEST_CONTEXT_SIMPLE_STRING = 0x00000001
_POWER_REQUEST_HANDLE = None
_POWER_REQUEST_ACTIVE = False
_ALARM_POWER_REQUEST_HANDLE = None
_ALARM_POWER_REQUEST_ACTIVE = False
_SCREEN_OFF_HOLD_ACTIVE = False
_SCREEN_OFF_LAST_INPUT = None
_SCREEN_LAST_DDC_MODE = None
_DDC_POWER_FEATURE = 0xD6
_DDC_POWER_ON = 0x01
_DDC_POWER_OFF = 0x04  # MCCS DPMS Off; avoid 0x05 (hard power-off).


class _REASON_CONTEXT_UNION(ctypes.Union):
    _fields_ = [("SimpleReasonString", ctypes.c_wchar_p)]


class _REASON_CONTEXT(ctypes.Structure):
    _anonymous_ = ("Reason",)
    _fields_ = [("Version", ctypes.c_uint), ("Flags", ctypes.c_uint),
                ("Reason", _REASON_CONTEXT_UNION)]


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class _PHYSICAL_MONITOR(ctypes.Structure):
    _fields_ = [("hPhysicalMonitor", wintypes.HANDLE),
                ("szPhysicalMonitorDescription", wintypes.WCHAR * 128)]


def _power_debug(message):
    try:
        root = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / APP
        root.mkdir(parents=True, exist_ok=True)
        with (root / "power-debug.log").open("a", encoding="utf-8") as log:
            log.write(f"{datetime.now().isoformat(timespec='seconds')} {message}\n")
    except Exception:
        pass


def _set_execution_state(flags):
    if not IS_WIN:
        return 0
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        fn = kernel32.SetThreadExecutionState
        fn.argtypes = [wintypes.DWORD]
        fn.restype = wintypes.DWORD
        result = int(fn(wintypes.DWORD(flags)))
        if not result:
            _power_debug(f"SetThreadExecutionState FAILED flags=0x{flags:08X} winerr={ctypes.get_last_error()}")
        return result
    except Exception as exc:
        _power_debug(f"SetThreadExecutionState EXCEPTION {exc!r}")
        return 0


def _start_power_request():
    global _POWER_REQUEST_HANDLE, _POWER_REQUEST_ACTIVE
    if not IS_WIN:
        return False
    if _POWER_REQUEST_HANDLE is not None and _POWER_REQUEST_ACTIVE:
        return True
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel32.PowerCreateRequest
        create.argtypes = [ctypes.POINTER(_REASON_CONTEXT)]
        create.restype = wintypes.HANDLE
        set_request = kernel32.PowerSetRequest
        set_request.argtypes = [wintypes.HANDLE, ctypes.c_int]
        set_request.restype = wintypes.BOOL
        context = _REASON_CONTEXT()
        context.Version = 0
        context.Flags = _POWER_REQUEST_CONTEXT_SIMPLE_STRING
        context.SimpleReasonString = "Zzzapp: keep Windows awake while an external display is off"
        handle = create(ctypes.byref(context))
        if not handle or handle == wintypes.HANDLE(-1).value:
            _power_debug(f"PowerCreateRequest FAILED winerr={ctypes.get_last_error()}")
            return False
        if not set_request(handle, _POWER_REQUEST_SYSTEM_REQUIRED):
            error = ctypes.get_last_error()
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL
            kernel32.CloseHandle(handle)
            _power_debug(f"PowerSetRequest(SystemRequired) FAILED winerr={error}")
            return False
        if not set_request(handle, _POWER_REQUEST_DISPLAY_REQUIRED):
            error = ctypes.get_last_error()
            clear = kernel32.PowerClearRequest
            clear.argtypes = [wintypes.HANDLE, ctypes.c_int]
            clear.restype = wintypes.BOOL
            clear(handle, _POWER_REQUEST_SYSTEM_REQUIRED)
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL
            kernel32.CloseHandle(handle)
            _power_debug(f"PowerSetRequest(DisplayRequired) FAILED winerr={error}")
            return False
        _POWER_REQUEST_HANDLE = handle
        _POWER_REQUEST_ACTIVE = True
        _power_debug("PowerSetRequest(SystemRequired + DisplayRequired) ACTIVE")
        return True
    except Exception as exc:
        _power_debug(f"Power request EXCEPTION {exc!r}")
        return False


def _clear_power_request():
    global _POWER_REQUEST_HANDLE, _POWER_REQUEST_ACTIVE
    handle = _POWER_REQUEST_HANDLE
    _POWER_REQUEST_HANDLE = None
    was_active = _POWER_REQUEST_ACTIVE
    _POWER_REQUEST_ACTIVE = False
    if not IS_WIN or not handle:
        return
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        clear = kernel32.PowerClearRequest
        clear.argtypes = [wintypes.HANDLE, ctypes.c_int]
        clear.restype = wintypes.BOOL
        close = kernel32.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL
        if was_active:
            for request_type, label in (
                (_POWER_REQUEST_SYSTEM_REQUIRED, "SystemRequired"),
                (_POWER_REQUEST_DISPLAY_REQUIRED, "DisplayRequired"),
            ):
                if not clear(handle, request_type):
                    _power_debug(f"PowerClearRequest({label}) FAILED winerr={ctypes.get_last_error()}")
        if not close(handle):
            _power_debug(f"CloseHandle(power request) FAILED winerr={ctypes.get_last_error()}")
        else:
            _power_debug("Power request cleared and handle closed")
    except Exception as exc:
        _power_debug(f"Power request cleanup EXCEPTION {exc!r}")


def start_alarm_awake_request():
    """Request that Windows keep the system awake while an alarm is pending/ringing."""
    global _ALARM_POWER_REQUEST_HANDLE, _ALARM_POWER_REQUEST_ACTIVE
    if not IS_WIN:
        return False
    if _ALARM_POWER_REQUEST_HANDLE is not None and _ALARM_POWER_REQUEST_ACTIVE:
        return True
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel32.PowerCreateRequest
        create.argtypes = [ctypes.POINTER(_REASON_CONTEXT)]
        create.restype = wintypes.HANDLE
        set_request = kernel32.PowerSetRequest
        set_request.argtypes = [wintypes.HANDLE, ctypes.c_int]
        set_request.restype = wintypes.BOOL
        context = _REASON_CONTEXT()
        context.Version = 0
        context.Flags = _POWER_REQUEST_CONTEXT_SIMPLE_STRING
        context.SimpleReasonString = "Zzzapp: keep Windows awake for an active alarm"
        handle = create(ctypes.byref(context))
        if not handle or handle == wintypes.HANDLE(-1).value:
            _power_debug(f"Alarm PowerCreateRequest FAILED winerr={ctypes.get_last_error()}")
            return False
        if not set_request(handle, _POWER_REQUEST_SYSTEM_REQUIRED):
            error = ctypes.get_last_error()
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL
            kernel32.CloseHandle(handle)
            _power_debug(f"Alarm PowerSetRequest(SystemRequired) FAILED winerr={error}")
            return False
        _ALARM_POWER_REQUEST_HANDLE = handle
        _ALARM_POWER_REQUEST_ACTIVE = True
        _power_debug("Alarm PowerSetRequest(SystemRequired) ACTIVE")
        return True
    except Exception as exc:
        _power_debug(f"Alarm PowerRequest EXCEPTION {exc!r}")
        return False


def release_alarm_awake_request():
    """Release the separate keep-awake request owned by the alarm."""
    global _ALARM_POWER_REQUEST_HANDLE, _ALARM_POWER_REQUEST_ACTIVE
    handle = _ALARM_POWER_REQUEST_HANDLE
    _ALARM_POWER_REQUEST_HANDLE = None
    was_active = _ALARM_POWER_REQUEST_ACTIVE
    _ALARM_POWER_REQUEST_ACTIVE = False
    if not IS_WIN or not handle:
        return
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        clear = kernel32.PowerClearRequest
        clear.argtypes = [wintypes.HANDLE, ctypes.c_int]
        clear.restype = wintypes.BOOL
        close = kernel32.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL
        if was_active and not clear(handle, _POWER_REQUEST_SYSTEM_REQUIRED):
            _power_debug(f"Alarm PowerClearRequest FAILED winerr={ctypes.get_last_error()}")
        if not close(handle):
            _power_debug(f"Alarm CloseHandle FAILED winerr={ctypes.get_last_error()}")
        else:
            _power_debug("Alarm power request cleared")
    except Exception as exc:
        _power_debug(f"Alarm PowerRequest cleanup EXCEPTION {exc!r}")


def _last_input_tick():
    if not IS_WIN:
        return None
    try:
        info = _LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(_LASTINPUTINFO)
        fn = ctypes.windll.user32.GetLastInputInfo
        fn.argtypes = [ctypes.POINTER(_LASTINPUTINFO)]
        fn.restype = wintypes.BOOL
        return int(info.dwTime) if fn(ctypes.byref(info)) else None
    except Exception as exc:
        _power_debug(f"GetLastInputInfo EXCEPTION {exc!r}")
        return None


def _ddc_set_power(value):
    """Send a safe MCCS D6 power command; capability strings are treated as hints."""
    global _SCREEN_LAST_DDC_MODE
    if not IS_WIN:
        return 0, 0
    dxva2 = None
    try:
        dxva2 = ctypes.WinDLL("Dxva2", use_last_error=True)
        get_count = dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR
        get_count.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        get_count.restype = wintypes.BOOL
        get_physical = dxva2.GetPhysicalMonitorsFromHMONITOR
        get_physical.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(_PHYSICAL_MONITOR)]
        get_physical.restype = wintypes.BOOL
        set_vcp = dxva2.SetVCPFeature
        set_vcp.argtypes = [wintypes.HANDLE, wintypes.BYTE, wintypes.DWORD]
        set_vcp.restype = wintypes.BOOL
        destroy = dxva2.DestroyPhysicalMonitors
        destroy.argtypes = [wintypes.DWORD, ctypes.POINTER(_PHYSICAL_MONITOR)]
        destroy.restype = wintypes.BOOL
        get_caps_len = dxva2.GetCapabilitiesStringLength
        get_caps_len.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        get_caps_len.restype = wintypes.BOOL
        get_caps = dxva2.CapabilitiesRequestAndCapabilitiesReply
        get_caps.argtypes = [wintypes.HANDLE, ctypes.c_char_p, wintypes.DWORD]
        get_caps.restype = wintypes.BOOL
    except Exception as exc:
        _power_debug(f"DDC/CI DLL/API load failed: {exc!r}")
        return 0, 0

    handles = []
    callback_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HANDLE, wintypes.HDC,
        ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
    )

    @callback_type
    def _collect(hmonitor, _hdc, _rect, _data):
        handles.append(hmonitor)
        return True

    try:
        enum = ctypes.windll.user32.EnumDisplayMonitors
        enum.argtypes = [wintypes.HDC, ctypes.POINTER(wintypes.RECT), callback_type, wintypes.LPARAM]
        enum.restype = wintypes.BOOL
        if not enum(None, None, _collect, 0):
            _power_debug(f"EnumDisplayMonitors failed winerr={ctypes.get_last_error()}")
            return 0, 0
    except Exception as exc:
        _power_debug(f"EnumDisplayMonitors exception: {exc!r}")
        return 0, 0

    attempted = succeeded = 0
    seen = set()
    for hmonitor in handles:
        key = int(hmonitor) if isinstance(hmonitor, int) else int(ctypes.cast(hmonitor, ctypes.c_void_p).value or 0)
        if key in seen:
            continue
        seen.add(key)
        count = wintypes.DWORD(0)
        try:
            if not get_count(hmonitor, ctypes.byref(count)) or not count.value:
                continue
            physical = (_PHYSICAL_MONITOR * count.value)()
            if not get_physical(hmonitor, count.value, physical):
                _power_debug(f"GetPhysicalMonitors failed winerr={ctypes.get_last_error()}")
                continue
            try:
                for monitor in physical:
                    description = str(monitor.szPhysicalMonitorDescription).strip()
                    caps_len = wintypes.DWORD(0)
                    advertised = None
                    if get_caps_len(monitor.hPhysicalMonitor, ctypes.byref(caps_len)) and caps_len.value:
                        caps_buffer = ctypes.create_string_buffer(caps_len.value + 1)
                        if get_caps(monitor.hPhysicalMonitor, caps_buffer, len(caps_buffer)):
                            caps_text = caps_buffer.value.decode("ascii", errors="ignore")
                            match = re.search(r"\bD6(?:\(([^)]*)\))?", caps_text, re.IGNORECASE)
                            if match and match.group(1) is not None:
                                advertised = {
                                    int(item, 16) for item in re.findall(r"[0-9A-Fa-f]{2}", match.group(1))
                                }
                    # MCCS capability strings are not always complete or reliable.
                    # Prefer an advertised standard DPMS mode, but probe the safe
                    # standards if none is listed. Never send 0x05: that is the
                    # monitor's hard power-button equivalent and may not wake remotely.
                    if value == _DDC_POWER_OFF:
                        standard_modes = (0x04, 0x03, 0x02)
                        advertised_modes = [
                            mode for mode in standard_modes
                            if advertised is not None and mode in advertised
                        ]
                        if advertised_modes:
                            candidates = advertised_modes + [
                                mode for mode in (0x02, 0x03, 0x04)
                                if mode not in advertised_modes
                            ]
                        else:
                            candidates = [0x02, 0x03, 0x04]
                            _power_debug(
                                f"DDC VCP D6 safe-mode fallback for {description!r}; "
                                f"capabilities={sorted(advertised) if advertised is not None else 'unavailable'}; "
                                f"probing 0x02/0x03/0x04 only"
                            )
                    else:
                        candidates = [value]

                    for candidate in candidates:
                        if candidate == 0x05:
                            continue
                        attempted += 1
                        ok = bool(set_vcp(monitor.hPhysicalMonitor, _DDC_POWER_FEATURE, candidate))
                        if ok:
                            succeeded += 1
                            if value == _DDC_POWER_OFF:
                                _SCREEN_LAST_DDC_MODE = candidate
                        _power_debug(
                            f"DDC VCP D6=0x{candidate:02X} monitor={description!r} "
                            f"success={ok} requested={value == _DDC_POWER_OFF} "
                            f"advertised={sorted(advertised) if advertised is not None else 'unspecified'} "
                            f"winerr={0 if ok else ctypes.get_last_error()}"
                        )
                        if ok or value != _DDC_POWER_OFF:
                            break
            finally:
                destroy(count.value, physical)
        except Exception as exc:
            _power_debug(f"DDC monitor enumeration exception: {exc!r}")
    return attempted, succeeded


def release_system_awake_request():
    global _SCREEN_OFF_HOLD_ACTIVE, _SCREEN_OFF_LAST_INPUT
    _clear_power_request()
    if IS_WIN:
        _set_execution_state(ES_CONTINUOUS)
    _SCREEN_OFF_HOLD_ACTIVE = False
    _SCREEN_OFF_LAST_INPUT = None


def monitor_off():
    """Put physical monitors into a wakeable DPMS state through DDC/CI."""
    global _SCREEN_OFF_HOLD_ACTIVE, _SCREEN_OFF_LAST_INPUT, _SCREEN_LAST_DDC_MODE
    if not IS_WIN:
        return 0
    _SCREEN_LAST_DDC_MODE = None
    power_request_ok = _start_power_request()
    # Keep Windows' logical display active while DDC/CI turns off the physical panel.
    # This avoids using WM_MONITORPOWER, which can start Modern Standby on this laptop.
    legacy_request_ok = _set_execution_state(
        ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    ) != 0
    _SCREEN_OFF_LAST_INPUT = _last_input_tick()
    _SCREEN_OFF_HOLD_ACTIVE = power_request_ok or legacy_request_ok
    attempted, succeeded = _ddc_set_power(_DDC_POWER_OFF)
    _power_debug(
        f"ScreenOff DDC result: monitors={attempted}, success={succeeded}, "
        f"mode={None if _SCREEN_LAST_DDC_MODE is None else hex(_SCREEN_LAST_DDC_MODE)}, "
        f"PowerRequest={power_request_ok}, SetThreadExecutionState={legacy_request_ok}"
    )
    if succeeded <= 0:
        release_system_awake_request()
    return succeeded


def monitor_on():
    """Restore physical monitors through DDC/CI and release the temporary sleep block."""
    if not IS_WIN:
        return 0
    attempted, succeeded = _ddc_set_power(_DDC_POWER_ON)
    _power_debug(f"WakeScreen DDC result: monitors={attempted}, success={succeeded}")
    release_system_awake_request()
    return succeeded


# ---------------------------------------------------------------- ses seviyesi (pycaw)
class Volume:
    def __init__(self):
        self._ep = None

    @staticmethod
    def available():
        if not IS_WIN:
            return False
        try:
            import importlib.util
            return importlib.util.find_spec("pycaw") is not None
        except Exception:
            return False

    def _endpoint(self):
        if self._ep is None:
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            dev = AudioUtilities.GetSpeakers()
            if hasattr(dev, "EndpointVolume"):
                self._ep = dev.EndpointVolume
            else:
                from comtypes import CLSCTX_ALL
                iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                self._ep = ctypes.cast(iface, ctypes.POINTER(IAudioEndpointVolume))
        return self._ep

    def get(self):
        try:
            return float(self._endpoint().GetMasterVolumeLevelScalar())
        except Exception:
            self._ep = None
            return None

    def set(self, v):
        try:
            self._endpoint().SetMasterVolumeLevelScalar(max(0.0, min(1.0, float(v))), None)
            return True
        except Exception:
            self._ep = None
            return False


VOL = Volume()


# ---------------------------------------------------------------- logo / ikon
def draw_logo(p, size):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100.0, size / 100.0)
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(3, 3, 94, 94), 22, 22)
    p.fillPath(tile, QColor("#14171c"))
    p.setPen(QPen(QColor("#2c323c"), 2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(tile)
    z = QPolygonF([QPointF(*q) for q in [(24, 24), (77, 24), (77, 35), (47, 64), (77, 64), (77, 77),
                                         (23, 77), (23, 66), (53, 36), (24, 36)]])
    p.translate(50, 50)
    p.shear(-0.16, 0)
    p.translate(-50, -50)
    g = QLinearGradient(0, 22, 0, 80)
    g.setColorAt(0, QColor("#ffd885"))
    g.setColorAt(1, QColor("#ff9418"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawPolygon(z)
    p.restore()


def make_logo_image(size):
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    draw_logo(p, size)
    p.end()
    return img


def make_icon():
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128):
        ic.addPixmap(QPixmap.fromImage(make_logo_image(s)))
    return ic


def png_bytes(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba)


ICON_PNG = b""
ICON_512_PNG = b""


# ---------------------------------------------------------------- ses efekti
class Tick:
    def __init__(self):
        self.pool, self.i = [], 0
        if QSoundEffect is None:
            return
        try:
            path = Path(tempfile.gettempdir()) / "zzzapp_tick.wav"
            self._make_wav(path)
            for _ in range(4):
                e = QSoundEffect()
                e.setSource(QUrl.fromLocalFile(str(path)))
                e.setVolume(0.55)
                self.pool.append(e)
        except Exception:
            self.pool = []

    @staticmethod
    def _make_wav(path):
        sr, dur = 44100, 0.035
        rnd = random.Random(7)
        frames = bytearray()
        for n in range(int(sr * dur)):
            tt = n / sr
            env = math.exp(-tt * 170)
            v = (math.sin(2 * math.pi * 2100 * tt) * 0.55
                 + math.sin(2 * math.pi * 320 * tt) * 0.5 * math.exp(-tt * 90)
                 + (rnd.random() * 2 - 1) * 0.5) * env
            frames += struct.pack("<h", int(max(-1, min(1, v)) * 30000))
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(bytes(frames))

    def play(self):
        if self.pool:
            e = self.pool[self.i]
            self.i = (self.i + 1) % len(self.pool)
            e.play()


TICK = None


# ---------------------------------------------------------------- telefon (yerel web sunucusu)
class Bridge(QObject):
    start_req = Signal(int, str)
    cancel_req = Signal()
    extend_req = Signal(int)
    wake_req = Signal()
    screenoff_req = Signal()
    alarm_start_req = Signal(int, str)
    alarm_select_req = Signal(str)
    alarm_toggle_req = Signal()
    alarm_stop_req = Signal()
    alarm_snooze_req = Signal()
    update_found = Signal(str, str)
    mouse_move = Signal(int, int)
    mouse_click = Signal(str)
    mouse_button = Signal(str, bool)
    mouse_scroll = Signal(int)
    keyboard_text = Signal(str, bool, bool, bool, bool)
    keyboard_key = Signal(str, int, bool, bool, bool, bool)


class Shared:
    def __init__(self):
        self.lock = threading.Lock()
        self.running = False
        self.end_epoch = 0.0
        self.action = "shutdown"
        self.alarms = []
        self.selected_alarm_id = None
        self.screen_status = {"action": "", "ok": False, "count": 0, "updated_at": 0.0}

    def set_screen_status(self, action, count):
        with self.lock:
            self.screen_status = {
                "action": str(action),
                "ok": int(count) > 0,
                "count": max(0, int(count)),
                "updated_at": time.time()
            }

    def set(self, running, end_epoch=0.0, action="shutdown"):
        with self.lock:
            self.running, self.end_epoch, self.action = running, end_epoch, action

    def set_alarms(self, alarms, selected_alarm_id):
        now = time.time()
        rows = []
        with self.lock:
            for alarm in alarms:
                state = str(alarm.get("state", "ready"))
                remaining = (max(0, math.ceil(float(alarm.get("end_epoch", 0) or 0) - now))
                             if state == "running"
                             else max(0, int(alarm.get("remaining", 0) or 0)))
                rows.append({
                    "id": str(alarm.get("id", "")),
                    "title": str(alarm.get("title", "")),
                    "state": state,
                    "remaining": remaining,
                    "duration": max(1, int(alarm.get("duration", 1) or 1)),
                    "end_epoch": float(alarm.get("end_epoch", 0) or 0)
                })
            self.alarms = rows
            self.selected_alarm_id = selected_alarm_id

    def snapshot(self):
        with self.lock:
            now = time.time()
            rem = max(0, math.ceil(self.end_epoch - now)) if self.running else 0
            alarms = []
            for item in self.alarms:
                row = dict(item)
                if row["state"] == "running":
                    row["remaining"] = max(0, math.ceil(row["end_epoch"] - now))
                alarms.append(row)
            selected = next((a for a in alarms if a["id"] == self.selected_alarm_id), None)
            if selected:
                state = selected["state"]
                alarm = {
                    "id": selected["id"],
                    "active": state == "running",
                    "paused": state == "paused",
                    "ringing": state == "ringing",
                    "state": state,
                    "remaining": selected["remaining"],
                    "end_epoch": selected["end_epoch"],
                    "duration": selected["duration"],
                    "title": selected["title"]
                }
            else:
                alarm = {
                    "id": None, "active": False, "paused": False, "ringing": False,
                    "state": "ready", "remaining": 0, "end_epoch": 0,
                    "duration": 0, "title": ""
                }
            return {
                "running": self.running, "remaining": rem, "action": self.action,
                "alarm": alarm, "alarms": alarms,
                "selected_alarm_id": self.selected_alarm_id,
                "screen_status": dict(self.screen_status)
            }

SHARED = Shared()

MANIFEST = json.dumps({
    "id": "./",
    "name": "Zzzapp — UNYS",
    "short_name": "Zzzapp",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "display_override": ["standalone", "minimal-ui"],
    "background_color": "#0b0d10",
    "theme_color": "#0b0d10",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}
    ]
})

SERVICE_WORKER_JS = r"""const CACHE = "zzzapp-shell-v1.4";
const SHELL = ["./", "./manifest.json", "./icon-192.png", "./icon-512.png"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(key => key !== CACHE).map(key => caches.delete(key))
  )).then(() => self.clients.claim()));
});
self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.pathname.endsWith("/state")) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).then(response => {
      if (response.ok) caches.open(CACHE).then(cache => cache.put("./", response.clone()));
      return response;
    }).catch(() => caches.match("./")));
    return;
  }
  if (url.pathname.endsWith("/manifest.json") || /icon-(192|512)\\.png$/.test(url.pathname)) {
    event.respondWith(caches.match(request).then(cached =>
      cached || fetch(request).then(response => {
        if (response.ok) caches.open(CACHE).then(cache => cache.put(request, response.clone()));
        return response;
      })
    ));
  }
});
"""

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<meta name="theme-color" content="#0b0d10">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Zzzapp">
<meta name="mobile-web-app-capable" content="yes">
<link rel="manifest" href="manifest.json">
<link rel="apple-touch-icon" sizes="192x192" href="icon-192.png">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<title>Zzzapp</title>
<style>
:root{--amber:#d9962b;--bg:#0b0d10;--line:#2c323c}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;min-height:100%;background:var(--bg);color:var(--amber);
 font-family:Consolas,"SF Mono",Menlo,monospace;overscroll-behavior:none;user-select:none;-webkit-user-select:none}
body{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;gap:14px;
 padding:calc(14px + env(safe-area-inset-top)) 16px calc(34px + env(safe-area-inset-bottom))}
.view{display:flex;flex-direction:column;align-items:center;gap:18px;width:100%}
.hidden{display:none!important}
.tabs{display:flex;border:1px solid var(--line);border-radius:999px;overflow:hidden}
.tab{background:transparent;color:#7d6a45;border:0;font:inherit;font-size:15px;padding:8px 22px}
.tab.on{background:#ffb43c22;color:var(--amber)}
.drums{display:flex;align-items:center;gap:4px}
.colon{font-size:34px;font-weight:bold;width:14px;text-align:center}
.drum{position:relative;width:86px;height:220px;border-radius:16px;overflow:hidden;background:#171b21;border:1px solid var(--line);touch-action:pan-y}
.list{height:100%;overflow-y:scroll;scroll-snap-type:y mandatory;padding:88px 0;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.list::-webkit-scrollbar{display:none}
.it{height:44px;line-height:44px;text-align:center;font-size:36px;font-weight:bold;scroll-snap-align:center;opacity:0}
.win{position:absolute;left:4px;right:4px;top:88px;height:44px;pointer-events:none;
 background:rgba(255,255,255,.06);border-top:1px solid rgba(255,180,60,.3);border-bottom:1px solid rgba(255,180,60,.3)}
.shade{position:absolute;inset:0;pointer-events:none;background:linear-gradient(#000c,#0000 30%,#0000 70%,#000c)}
.chips{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;max-width:360px}
.chip,.btn{background:transparent;color:var(--amber);border:1px solid var(--line);border-radius:999px;
 font:inherit;font-size:16px;padding:10px 18px}
.acts .chip{font-size:14px;padding:7px 13px}
#presets{flex-wrap:nowrap;gap:8px}#presets .chip{font-size:14px;padding:8px 13px}
.chip.on{background:#ffb43c22;border-color:var(--amber)}
.chip:active,.btn:active{background:#ffffff14}
.go{width:84px;height:84px;border-radius:50%;border:2px solid #3ddc84aa;background:#3ddc8414;
 display:flex;align-items:center;justify-content:center;padding:0}
.go svg{width:36px;height:36px;fill:#3ddc84;margin-left:5px}
#act{font-size:20px;opacity:.85}
#big{font-size:min(17vw,76px);font-weight:bold;letter-spacing:2px}
#eta{opacity:.7;font-size:18px}
.row{display:flex;gap:14px}
.btn.sm{font-size:13px;padding:7px 14px;opacity:.85}.tools{gap:10px}
.stop{border-color:#ff5c5caa;color:#ff7a7a}
.navtabs{margin:0 auto 2px;flex-shrink:0}.navtabs .tab{padding:8px 13px;font-size:13px}
.touch-view{width:min(100%,440px);gap:14px}
.keyboard-view{width:min(100%,440px);gap:12px;justify-content:flex-start}
.key-entry{display:flex;flex-direction:column;gap:8px;width:100%}
.key-entry label{font-size:12px;line-height:1.4;color:#c49a54;opacity:.9}
#keyInput{width:100%;min-height:54px;padding:13px 14px;border:1px solid #6b542f;border-radius:12px;outline:none;
 background:#171b21;color:#f2d5a0;font:17px Consolas,monospace;user-select:text;-webkit-user-select:text;touch-action:manipulation}
#keyInput:focus{border-color:var(--amber);box-shadow:0 0 0 2px #ffb43c18}
.key-row{display:flex;gap:7px;width:100%;flex-wrap:wrap;justify-content:center}
.key-row .btn{flex:1;min-width:48px;padding:10px 8px;font-size:13px;border-radius:10px;touch-action:manipulation}
.key-row .btn.mod.on{background:#ffb43c30;border-color:var(--amber);color:#ffd58c}
.key-row .btn.key-wide{flex:1.45}
.key-row .btn:active{background:#ffb43c30}
.padwrap{display:flex;align-items:stretch;width:100%;height:min(52vh,400px);min-height:230px;touch-action:none}
.pad{position:relative;display:flex;align-items:center;justify-content:center;flex:1;min-width:0;
 padding:0 40px 0 12px;border:1px solid var(--line);border-radius:18px;
 background:linear-gradient(145deg,#191e25,#11151b);color:#9b7a44;
 touch-action:none;user-select:none;-webkit-user-select:none;overflow:hidden}
.pad::after{content:"";position:absolute;inset:7px;border:1px solid #ffb43c18;border-radius:12px;pointer-events:none}
.pad strong{font-size:14px;font-weight:600;letter-spacing:.4px}
.pad small{font-size:11px;opacity:.65}
.pad.active{border-color:var(--amber);background:#ffb43c12}
.scroll-strip{position:absolute;z-index:2;right:9px;top:10px;bottom:10px;width:23px;
 display:flex;align-items:center;justify-content:center;border-left:1px solid #ffb43c55;
 border-radius:0 9px 9px 0;background:linear-gradient(90deg,#ffb43c0a,#ffb43c20);
 color:#d99a37;touch-action:none;user-select:none;-webkit-user-select:none}
.scroll-strip::before{content:"";position:absolute;left:5px;top:10px;bottom:10px;width:2px;
 border-radius:2px;background:#ffb43c55}
.scroll-strip span{font-size:17px;writing-mode:vertical-rl;letter-spacing:1px;opacity:.9}
.scroll-strip.active{background:#ffb43c35;border-left-color:#ffd27b}
.mousebuttons{display:flex;gap:12px;width:100%}
.mousebuttons .btn{flex:1;touch-action:none}
.touch-note{font-size:11px;opacity:.58;text-align:center;line-height:1.45}
.mousebuttons{display:flex;gap:12px;width:100%}
.mousebuttons .btn{flex:1}
.touch-note{font-size:11px;opacity:.58;text-align:center;line-height:1.45}
#status{position:fixed;bottom:calc(10px + env(safe-area-inset-bottom));left:0;right:0;text-align:center;font-size:14px;opacity:.7}
/* v1.4: fit every mobile viewport, including notches and browser toolbars. */
html,body{width:100%;height:100%;min-height:100%;overflow:hidden}
body{height:100vh;height:100dvh;min-height:100svh;min-height:100dvh;justify-content:flex-start;
 gap:8px;padding:calc(8px + env(safe-area-inset-top)) 10px calc(12px + env(safe-area-inset-bottom));}
.navtabs{width:min(100%,560px);display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px;flex-shrink:0;margin:0 auto}
.navtabs .tab{min-width:0;min-height:44px;padding:8px 4px;font-size:clamp(10px,2.8vw,13px);white-space:nowrap}
.view{flex:1;min-height:0;max-width:560px;margin:0 auto;overflow-y:auto;overscroll-behavior:contain;
 justify-content:flex-start;padding:clamp(6px,1.8vh,14px) 2px calc(24px + env(safe-area-inset-bottom))}
#setup,#run{width:100%;max-width:480px;gap:clamp(10px,2vh,16px)}
.drum{width:clamp(70px,24vw,86px);height:220px;flex:0 1 86px}
.win{top:88px}
.chips{max-width:100%;gap:7px}
.chip,.btn{min-height:42px}
.chips .chip{padding:8px 11px;font-size:clamp(12px,3vw,15px)}
#presets .chip{min-height:40px;padding:8px 10px}
.go{width:76px;height:76px;flex-shrink:0}
.touch-view,.keyboard-view{width:100%;max-width:480px;min-height:0}
.padwrap{width:100%;height:min(48dvh,420px);min-height:210px;max-height:58dvh;flex:1 1 auto}
.pad{width:100%}
.mousebuttons .btn{min-height:50px}
.install-hint{width:min(100%,560px);flex-shrink:0;text-align:center;color:#c49a54;font-size:10px;line-height:1.35;padding:0 6px}
.install-hint.hidden{display:none!important}
.alarm-view{width:100%;max-width:480px;justify-content:flex-start}
.alarm-card{display:flex;flex-direction:column;align-items:center;gap:clamp(8px,1.8vh,14px);width:100%;padding:12px;
 border:1px solid var(--line);border-radius:18px;background:linear-gradient(145deg,#191e25,#101318)}
.alarm-heading{font-size:12px;letter-spacing:1px;font-weight:bold;color:#ffb43c}
.alarm-drums{gap:5px}
.alarm-drums .drum{width:clamp(64px,21vw,78px);height:136px;flex:0 1 78px}
.alarm-drums .list{padding:46px 0}
.alarm-drums .win{top:46px}
.alarm-drums .colon{font-size:28px;width:10px}
.alarm-drums.locked .drum{opacity:.78;pointer-events:none}
.alarm-title{width:100%;min-height:48px;border:1px solid #343b46;border-radius:12px;background:#0e1218;color:#f2d5a0;
 padding:10px 12px;font:15px Consolas,monospace;user-select:text;-webkit-user-select:text}
.alarm-select{width:100%;min-height:42px;border:1px solid #343b46;border-radius:12px;
 background:#0e1218;color:#ffb43c;padding:8px 10px;font:14px Consolas,monospace}
.alarm-pickers{display:flex;align-items:center;justify-content:center;gap:8px;width:100%}
.alarm-pickers label{display:flex;flex-direction:column;gap:5px;flex:1;min-width:0;text-align:center;color:#9b7a44;font-size:10px}
.alarm-pickers input{width:100%;min-width:0;min-height:58px;text-align:center;border:1px solid #343b46;border-radius:12px;
 background:#0e1218;color:#ffb43c;font: bold 26px Consolas,monospace;padding:6px;appearance:textfield}
.alarm-pickers input::-webkit-inner-spin-button,.alarm-pickers input::-webkit-outer-spin-button{appearance:none;margin:0}
.alarm-pickers b{font-size:22px;padding-top:16px}
.alarm-status{font-size:12px;color:#aab1bb;text-align:center;min-height:18px}
.alarm-actions{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;width:100%}
.alarm-actions .btn{flex:1 1 30%;min-width:92px;font-size:12px;padding:8px 10px}
.alarm-primary{border-color:#b78029;background:#ffb43c18}
.key-entry{flex-shrink:0}
#keyInput{min-height:54px;font-size:16px}
.key-row .btn{min-height:44px}
#status{bottom:calc(4px + env(safe-area-inset-bottom));font-size:11px;padding:0 10px;pointer-events:none}
@media(max-height:690px){
 body{gap:5px;padding-top:calc(5px + env(safe-area-inset-top))}
 .view{padding-top:4px;gap:9px}
 .drum{height:180px}
 .win{top:68px}
 .alarm-drums .drum{height:128px}
 .alarm-drums .list{padding:42px 0}
 .alarm-drums .win{top:42px}
 .padwrap{height:40dvh;min-height:180px}
 .touch-note{font-size:10px}
}
@media(min-width:700px){
 body{padding-left:20px;padding-right:20px}
}
</style></head><body>
<div class="tabs navtabs"><button class="tab on" id="tabTimer">{{tab_timer}}</button><button class="tab" id="tabAlarm">{{tab_alarm}}</button><button class="tab" id="tabTouch">{{tab_touch}}</button><button class="tab" id="tabKeyboard">{{tab_keyboard}}</button></div>
<div id="installHint" class="install-hint hidden"></div>
<div id="setup" class="view">
 <div class="tabs"><button class="tab on" id="tdur">{{mode_dur}}</button><button class="tab" id="tclk">{{mode_clk}}</button></div>
 <div class="drums">
  <div class="drum" id="dh"><div class="win"></div><div class="shade"></div></div><div class="colon">:</div>
  <div class="drum" id="dm"><div class="win"></div><div class="shade"></div></div><div class="colon">:</div>
  <div class="drum" id="ds"><div class="win"></div><div class="shade"></div></div>
 </div>
 <div class="chips" id="presets">
  <button class="chip" data-m="15">15{{min_suffix}}</button><button class="chip" data-m="30">30{{min_suffix}}</button>
  <button class="chip" data-m="45">45{{min_suffix}}</button><button class="chip" data-m="60">60{{min_suffix}}</button>
 </div>
 <div class="chips acts" id="acts">
  <button class="chip" data-a="shutdown">{{act_shutdown}}</button><button class="chip" data-a="sleep">{{act_sleep}}</button>
  <button class="chip" data-a="hibernate">{{act_hibernate}}</button><button class="chip" data-a="restart">{{act_restart}}</button>
  <button class="chip" data-a="lock">{{act_lock}}</button><button class="chip" data-a="logoff">{{act_logoff}}</button>
 </div>
 <button class="go" id="go" aria-label="Start"><svg viewBox="0 0 24 24"><path d="M6 3l15 9-15 9z"/></svg></button>
 <div class="row tools"><button class="btn sm wake">{{wake_screen}}</button><button class="btn sm soff">{{screen_off_now}}</button></div>
</div>
<div id="run" class="view hidden">
 <div id="act"></div><div id="big">00:00:00</div><div id="eta"></div>
 <div class="row"><button class="btn" id="plus">{{m_plus}}</button><button class="btn stop" id="cancel">{{m_cancel}}</button></div>
 <div class="row tools"><button class="btn sm wake">{{wake_screen}}</button><button class="btn sm soff">{{screen_off_now}}</button></div>
</div>
<div id="touch" class="view touch-view hidden">
 <div class="padwrap">
  <div class="pad" id="mousePad">
   <div><strong>{{pad_surface}}</strong><br><small>{{pad_hint}}</small></div>
   <div class="scroll-strip" id="scrollPad" aria-label="{{scroll_hint}}" title="{{scroll_hint}}"><span>↕</span></div>
  </div>
 </div>
 <div class="mousebuttons"><button class="btn" id="leftClick">{{mouse_left}}</button><button class="btn" id="rightClick">{{mouse_right}}</button></div>
  <div class="touch-note">{{touch_note}}</div>
 </div>
 <div id="keyboard" class="view keyboard-view hidden">
  <div class="key-entry">
   <label for="keyInput">{{keyboard_hint}}</label>
   <input id="keyInput" type="text" maxlength="512" placeholder="{{keyboard_placeholder}}"
    enterkeyhint="enter" autocapitalize="off" autocomplete="off" autocorrect="on" spellcheck="true">
  </div>
  <div class="key-row" id="modifierKeys">
   <button class="btn mod" data-mod="ctrl" aria-pressed="false">Ctrl</button>
   <button class="btn mod" data-mod="alt" aria-pressed="false">Alt</button>
   <button class="btn mod" data-mod="shift" aria-pressed="false">Shift</button>
   <button class="btn mod" data-mod="win" aria-pressed="false">Win</button>
  </div>
  <div class="touch-note">{{keyboard_mod_hint}}</div>
  <div class="key-row">
   <button class="btn" data-key="escape">Esc</button>
   <button class="btn" data-key="tab">Tab</button>
   <button class="btn key-wide" data-key="enter">Enter</button>
   <button class="btn key-wide" data-key="backspace">⌫ Backspace</button>
  </div>
  <div class="key-row">
   <button class="btn" data-key="left">←</button><button class="btn" data-key="up">↑</button>
   <button class="btn" data-key="down">↓</button><button class="btn" data-key="right">→</button>
   <button class="btn" data-key="delete">Del</button>
  </div>
  <div class="key-row">
   <button class="btn" data-key="home">Home</button><button class="btn" data-key="end">End</button>
   <button class="btn" data-key="pageup">PgUp</button><button class="btn" data-key="pagedown">PgDn</button>
  </div>
  <div class="touch-note">{{keyboard_note}}<br>{{touch_note}}</div>
 </div>
 <div id="alarm" class="view alarm-view hidden">
  <div class="alarm-card">
   <div class="alarm-heading">{{alarm_page_title}}</div>
   <select id="phoneAlarmList" class="alarm-select" aria-label="{{alarm_page_title}}">
    <option value="">{{alarm_new}}</option>
   </select>
   <div class="drums alarm-drums" id="alarmDrums">
    <div class="drum" id="adh"><div class="win"></div><div class="shade"></div></div><div class="colon">:</div>
    <div class="drum" id="adm"><div class="win"></div><div class="shade"></div></div><div class="colon">:</div>
    <div class="drum" id="ads"><div class="win"></div><div class="shade"></div></div>
   </div>
   <input id="phoneAlarmTitle" class="alarm-title" type="text" maxlength="80"
    placeholder="{{alarm_placeholder}}" autocomplete="off">
   <div id="phoneAlarmStatus" class="alarm-status">{{alarm_idle_phone}}</div>
   <div class="alarm-actions">
    <button class="btn alarm-primary" id="phoneAlarmToggle">{{alarm_start_phone}}</button>
    <button class="btn hidden" id="phoneAlarmSnooze">{{alarm_snooze_phone}}</button>
    <button class="btn stop hidden" id="phoneAlarmStop">{{alarm_stop_phone}}</button>
   </div>
   <div class="touch-note">{{touch_note}}</div>
  </div>
 </div>
 <div id="status"></div>
<div id="bootError" class="hidden" role="alert" aria-live="assertive"></div>
<script>
(function(){
  function showError(message){
    const box=document.getElementById('bootError');
    if(!box)return;
    box.classList.remove('hidden');
    box.textContent='Zzzapp mobile script error: '+String(message||'Unknown JavaScript error');
  }
  window.addEventListener('error',event=>showError(event.message||'Script failed to load'));
  window.addEventListener('unhandledrejection',event=>{
    const reason=event.reason;
    showError(reason&&reason.message?reason.message:String(reason));
  });
})();
</script>
<script>
const $=s=>document.querySelector(s), ITEM=44;
const pad=n=>String(n).padStart(2,'0');
const A={shutdown:'{{act_shutdown}}',sleep:'{{act_sleep}}',hibernate:'{{act_hibernate}}',restart:'{{act_restart}}',lock:'{{act_lock}}',logoff:'{{act_logoff}}'};
let tickAudio=null;
function unlockTickAudio(){
 const AudioCtor=window.AudioContext||window.webkitAudioContext;
 if(!AudioCtor)return;
 try{if(!tickAudio)tickAudio=new AudioCtor();if(tickAudio.state==='suspended')tickAudio.resume().catch(()=>{})}catch(e){}
}
function playTick(){
 if(!tickAudio||tickAudio.state!=='running')return;
 try{
  const now=tickAudio.currentTime,osc=tickAudio.createOscillator(),gain=tickAudio.createGain();
  osc.type='sine';osc.frequency.setValueAtTime(1180,now);
  gain.gain.setValueAtTime(0.0001,now);gain.gain.exponentialRampToValueAtTime(0.055,now+0.002);
  gain.gain.exponentialRampToValueAtTime(0.0001,now+0.022);
  osc.connect(gain);gain.connect(tickAudio.destination);osc.start(now);osc.stop(now+0.024);
 }catch(e){}
}
document.addEventListener('pointerdown',unlockTickAudio,{capture:true,passive:true});
document.addEventListener('keydown',unlockTickAudio,{capture:true});
function mkDrum(el,max){
  const list=document.createElement('div');list.className='list';
  const items=[];el.maxv=max;
  for(let i=0;i<=max;i++){const d=document.createElement('div');d.className='it';d.textContent=pad(i);list.appendChild(d);items.push(d)}
  el.prepend(list);
  let last=-1;
  function paint(userDriven=false){
    const st=list.scrollTop/ITEM,c=Math.round(st);
    for(let i=Math.max(0,Math.floor(st)-3);i<=Math.min(el.maxv,Math.ceil(st)+3);i++){
      const a=(i-st)*0.6,sc=Math.cos(a),it=items[i];
      if(Math.abs(a)>=1.5){it.style.opacity=0;continue}
      it.style.opacity=Math.pow(Math.max(0,sc),1.5);
      it.style.transform='scaleY('+sc+') scaleX('+(0.88+0.12*sc)+')';
    }
    if(c!==last){
      if(last>=0&&userDriven){playTick();if(navigator.vibrate)navigator.vibrate(4)}
      last=c;
    }
  }
  list.addEventListener('scroll',e=>paint(e.isTrusted),{passive:true});
  el.get=()=>Math.max(0,Math.min(el.maxv,Math.round(list.scrollTop/ITEM)));
  el.set=v=>{const next=Math.max(0,Math.min(el.maxv,Math.round(v)));if(el.get()===next)return;list.scrollTop=next*ITEM;paint(false)};
  el.setMax=m=>{el.maxv=m;items.forEach((it,i)=>it.style.display=i>m?'none':'');if(el.get()>m)el.set(m);else paint()};
  return el;
}
const dh=mkDrum($('#dh'),99),dm=mkDrum($('#dm'),59),ds=mkDrum($('#ds'),59);
const adh=mkDrum($('#adh'),99),adm=mkDrum($('#adm'),59),ads=mkDrum($('#ads'),59);
function setAlarmDrums(total){const sec=Math.max(0,Math.floor(total||0));adh.set(Math.floor(sec/3600));adm.set(Math.floor(sec%3600/60));ads.set(sec%60)}
function alarmDrumSeconds(){return adh.get()*3600+adm.get()*60+ads.get()}
const store=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}, load=(k,d)=>{try{return localStorage.getItem(k)||d}catch(e){return d}};
function setDur(sec){dh.set(Math.floor(sec/3600));dm.set(Math.floor(sec%3600/60));ds.set(sec%60)}
let mode='dur',action=load('act','shutdown'),durSaved=parseInt(load('dur','1800'))||1800;
function setMode(m){
  if(m===mode&&m==='dur'&&dh.maxv===99)return;
  if(mode==='dur')durSaved=dh.get()*3600+dm.get()*60+ds.get();
  mode=m;
  $('#tdur').classList.toggle('on',m==='dur');$('#tclk').classList.toggle('on',m==='clk');
  $('#presets').classList.toggle('hidden',m!=='dur');
  dh.setMax(m==='dur'?99:23);
  if(m==='clk'){const n=new Date(Date.now()+1800000);dh.set(n.getHours());dm.set(n.getMinutes());ds.set(0)}
  else setDur(durSaved);
}
function seconds(){
  const h=dh.get(),m=dm.get(),s=ds.get();
  if(mode==='dur')return h*3600+m*60+s;
  const now=new Date(),t=new Date();t.setHours(h,m,s,0);
  if(t<=now)t.setDate(t.getDate()+1);
  return Math.max(1,Math.ceil((t-now)/1000));
}
function markAct(){document.querySelectorAll('#acts .chip').forEach(b=>b.classList.toggle('on',b.dataset.a===action))}
requestAnimationFrame(()=>requestAnimationFrame(()=>{setDur(durSaved);setAlarmDrums(60);markAct()}));
document.querySelectorAll('.chip[data-m]').forEach(b=>b.onclick=()=>setDur(parseInt(b.dataset.m)*60));
document.querySelectorAll('#acts .chip').forEach(b=>b.onclick=()=>{action=b.dataset.a;store('act',action);markAct()});
$('#tdur').onclick=()=>setMode('dur');$('#tclk').onclick=()=>setMode('clk');

let running=false,endLocal=0,online=true,curAct='shutdown',activeView='timer';
let phoneAlarm={active:false,paused:false,ringing:false,remaining:0,title:''},phoneAlarms=[],selectedAlarmId='',alarmEndLocal=0,pwaNotice='';
let screenStatusSeen=false,screenStatusStamp=0,screenNotice='',screenNoticeUntil=0;
const fmt=s=>pad(Math.floor(s/3600))+':'+pad(Math.floor(s%3600/60))+':'+pad(s%60);
async function poll(){
  try{const r=await fetch('state',{cache:'no-store'});const s=await r.json();
    online=true;running=s.running;curAct=s.action;endLocal=Date.now()+s.remaining*1000;
    const screenState=s.screen_status||{};
    const screenStamp=Number(screenState.updated_at||0);
    if(!screenStatusSeen){screenStatusSeen=true;screenStatusStamp=screenStamp}
    else if(screenStamp>screenStatusStamp){
      screenStatusStamp=screenStamp;
      screenNotice='{{screen_off_failed}}';
      if(screenState.action==='off'){
        screenNotice=screenState.ok?'{{screen_off_sent}}':'{{screen_off_failed}}';
      }else if(screenState.action==='wake'){
        screenNotice=screenState.ok?'{{screen_wake_sent}}':'{{screen_wake_failed}}';
      }
      screenNotice=screenNotice.replace('{count}',String(screenState.count||0));
      screenNoticeUntil=Date.now()+7000;
    }
    phoneAlarm=s.alarm||phoneAlarm;
    phoneAlarms=Array.isArray(s.alarms)?s.alarms:[];
    selectedAlarmId=s.selected_alarm_id||'';
    alarmEndLocal=phoneAlarm.active&&phoneAlarm.end_epoch
      ? phoneAlarm.end_epoch*1000 : Date.now()+(phoneAlarm.remaining||0)*1000}
  catch(e){online=false}
  render();
}
function refreshPhoneAlarmList(){
  const select=$('#phoneAlarmList');
  if(!select)return;
  const desired=[{id:'',title:'{{alarm_new}}',state:'ready',remaining:0},...phoneAlarms];
  const signature=desired.map(a=>[a.id,a.title].join('|')).join('\\n');
  if(select.dataset.signature!==signature){
    select.replaceChildren();
    desired.forEach(a=>{
      const option=document.createElement('option');
      option.value=a.id;
      select.appendChild(option);
    });
    select.dataset.signature=signature;
  }
  desired.forEach((a,index)=>{
    const option=select.options[index];
    const state=a.state==='running'?'{{alarm_status_running}}':
      a.state==='paused'?'{{alarm_status_paused}}':
      a.state==='ringing'?'{{alarm_status_ringing}}':'{{alarm_status_ready}}';
    option.textContent=a.id
      ? (a.title||'{{alarm_placeholder}}')+' · '+fmt(a.remaining)+' · '+state
      : a.title;
  });
  select.value=selectedAlarmId;
}
function render(){
  refreshPhoneAlarmList();
  const timerView=activeView==='timer';
  $('#setup').classList.toggle('hidden',!timerView||running);
  $('#run').classList.toggle('hidden',!timerView||!running);
  $('#touch').classList.toggle('hidden',activeView!=='touch');
  $('#keyboard').classList.toggle('hidden',activeView!=='keyboard');
  $('#alarm').classList.toggle('hidden',activeView!=='alarm');
  let msg='';
  const alarmRemaining=phoneAlarm.active?Math.max(0,Math.ceil((alarmEndLocal-Date.now())/1000)):(phoneAlarm.remaining||0);
  if(phoneAlarm.id){setAlarmDrums(alarmRemaining);$('#alarmDrums').classList.add('locked')}
  else $('#alarmDrums').classList.remove('locked');
  const alarmLabel=phoneAlarm.ringing?'{{alarm_ringing}}':
    phoneAlarm.active?'{{alarm_run_phone}}':phoneAlarm.paused?'{{alarm_paused_phone}}':'{{alarm_idle_phone}}';
  $('#phoneAlarmStatus').textContent=(phoneAlarm.title?phoneAlarm.title+' · ':'')+alarmLabel;
  $('#phoneAlarmToggle').textContent=phoneAlarm.ringing?'{{alarm_dismiss_phone}}':
    phoneAlarm.active?'{{alarm_pause_phone}}':phoneAlarm.paused?'{{alarm_resume_phone}}':'{{alarm_start_phone}}';
  $('#phoneAlarmSnooze').classList.toggle('hidden',!phoneAlarm.ringing);
  $('#phoneAlarmStop').classList.toggle('hidden',!phoneAlarm.active&&!phoneAlarm.paused&&!phoneAlarm.ringing);
  $('#phoneAlarmTitle').disabled=!!phoneAlarm.id;
  if(screenNotice&&Date.now()<screenNoticeUntil)msg=screenNotice;
  else if(pwaNotice)msg=pwaNotice;
  const rem=Math.max(0,Math.ceil((endLocal-Date.now())/1000));
  if(running){
    $('#act').textContent=A[curAct]||'';
    $('#big').textContent=fmt(rem);
    $('#eta').textContent='{{ends_at}} '+new Date(endLocal).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
    if(!online&&rem<=0)msg='{{p_maybeoff}}';
  }
  if(!online&&!msg)msg='{{p_unreach}}';
  $('#status').textContent=msg;
}
async function send(path,body){
  try{await fetch(path,{method:'POST',body:JSON.stringify(body||{})})}catch(e){}
  setTimeout(poll,350);
}
function setPhoneView(view){
  if(view!=='keyboard'){
    $('#keyInput').value='';previousPhoneText='';
    Object.keys(modifierState).forEach(k=>modifierState[k]=false);
    document.querySelectorAll('#modifierKeys [data-mod]').forEach(b=>{b.classList.remove('on');b.setAttribute('aria-pressed','false')});
  }
  activeView=view;
  $('#tabTimer').classList.toggle('on',view==='timer');
  $('#tabAlarm').classList.toggle('on',view==='alarm');
  $('#tabTouch').classList.toggle('on',view==='touch');
  $('#tabKeyboard').classList.toggle('on',view==='keyboard');
  render();
  if(view==='keyboard')$('#keyInput').focus({preventScroll:true});
}
$('#tabTimer').onclick=()=>setPhoneView('timer');
$('#tabAlarm').onclick=()=>setPhoneView('alarm');
$('#tabTouch').onclick=()=>setPhoneView('touch');
$('#tabKeyboard').onclick=()=>setPhoneView('keyboard');

// Touchpad commands are serialized so button release never overtakes pointer movement.
const mousePad=$('#mousePad'),scrollPad=$('#scrollPad'),leftClick=$('#leftClick');
let mouseQueue=Promise.resolve();
function postMouse(path,body){
  mouseQueue=mouseQueue.then(()=>fetch(path,{method:'POST',body:JSON.stringify(body||{})})).catch(()=>{});
  return mouseQueue;
}
let keyboardQueue=Promise.resolve();
function postKeyboard(path,body){
  keyboardQueue=keyboardQueue.then(()=>fetch(path,{method:'POST',body:JSON.stringify(body||{})})).catch(()=>{});
  return keyboardQueue;
}
const modifierState={ctrl:false,alt:false,shift:false,win:false};
function keyboardModifiers(){return {...modifierState}}
function sendPhoneKey(key,repeat=1){
  postKeyboard('keyboard/key',{key,repeat,...keyboardModifiers()});
}
const phoneInput=$('#keyInput');
let previousPhoneText='',phoneComposing=false;
function syncPhoneText(){
  if(phoneComposing)return;
  const oldChars=Array.from(previousPhoneText),newChars=Array.from(phoneInput.value);
  let prefix=0;while(prefix<oldChars.length&&prefix<newChars.length&&oldChars[prefix]===newChars[prefix])prefix++;
  const removed=oldChars.length-prefix,added=newChars.slice(prefix).join('');
  for(let left=removed;left>0;left-=30)postKeyboard('keyboard/key',{key:'backspace',repeat:Math.min(left,30),...keyboardModifiers()});
  if(added)postKeyboard('keyboard/text',{text:added,...keyboardModifiers()});
  previousPhoneText=phoneInput.value;
  if(newChars.length>=500){phoneInput.value='';previousPhoneText=''}
  try{phoneInput.setSelectionRange(phoneInput.value.length,phoneInput.value.length)}catch(e){}
}
phoneInput.addEventListener('compositionstart',()=>{phoneComposing=true});
phoneInput.addEventListener('compositionend',()=>{phoneComposing=false;syncPhoneText()});
phoneInput.addEventListener('input',syncPhoneText);
phoneInput.addEventListener('keydown',e=>{
  if(e.key==='Enter'){e.preventDefault();sendPhoneKey('enter');phoneInput.value='';previousPhoneText=''}
  else if(e.key==='Tab'){e.preventDefault();sendPhoneKey('tab');phoneInput.value='';previousPhoneText=''}
});
document.querySelectorAll('#modifierKeys [data-mod]').forEach(b=>{
  b.addEventListener('pointerdown',e=>e.preventDefault());
  b.onclick=()=>{const name=b.dataset.mod;modifierState[name]=!modifierState[name];
    b.classList.toggle('on',modifierState[name]);b.setAttribute('aria-pressed',String(modifierState[name]));phoneInput.focus({preventScroll:true});};
});
document.querySelectorAll('.keyboard-view [data-key]').forEach(b=>{
  b.addEventListener('pointerdown',e=>e.preventDefault());
  b.onclick=()=>{const key=b.dataset.key;sendPhoneKey(key);
    if(key==='enter'||key==='tab'){phoneInput.value='';previousPhoneText=''}
    phoneInput.focus({preventScroll:true});};
});
const heldButtons=new Set();
let holdHeartbeat=0;
function holdMouseButton(button,down){
  if(down)heldButtons.add(button);else heldButtons.delete(button);
  postMouse('mouse/button',{button,down});
  if(heldButtons.size&&!holdHeartbeat){
    holdHeartbeat=setInterval(()=>heldButtons.forEach(b=>postMouse('mouse/button',{button:b,down:true})),2000);
  }else if(!heldButtons.size&&holdHeartbeat){
    clearInterval(holdHeartbeat);holdHeartbeat=0;
  }
}
let padPointer=null,padGesture=null,scrollPointer=null,scrollLastY=0;
let moveDX=0,moveDY=0,moveTimer=0,scrollCarry=0;
let lastTapAt=0,lastTapPos=null;
const dragThreshold=8,doubleTapWindow=360;
function flushMouseMove(){
  const dx=Math.max(-700,Math.min(700,Math.round(moveDX)));
  const dy=Math.max(-700,Math.min(700,Math.round(moveDY)));
  moveDX=0;moveDY=0;moveTimer=0;
  if(dx||dy)postMouse('mouse/move',{dx,dy});
}
function queueMouseMove(dx,dy){
  moveDX+=dx*1.65;moveDY+=dy*1.65;
  if(!moveTimer)moveTimer=setTimeout(flushMouseMove,18);
}
mousePad.addEventListener('pointerdown',e=>{
  if(e.target.closest('#scrollPad')||padPointer!==null)return;
  const now=Date.now();
  const nearLast=lastTapPos&&Math.hypot(e.clientX-lastTapPos.x,e.clientY-lastTapPos.y)<34;
  const dragArmed=!!(lastTapAt&&now-lastTapAt<doubleTapWindow&&nearLast);
  padPointer=e.pointerId;
  padGesture={x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,dragArmed,dragging:false,longPressTimer:0};
  if(!dragArmed){
    const gesture=padGesture;
    gesture.longPressTimer=setTimeout(()=>{
      if(padPointer===e.pointerId&&padGesture===gesture&&!gesture.dragging)gesture.dragArmed=true;
    },420);
  }
  mousePad.setPointerCapture(e.pointerId);mousePad.classList.add('active');
  e.preventDefault();
});
mousePad.addEventListener('pointermove',e=>{
  if(e.pointerId!==padPointer||!padGesture)return;
  const g=padGesture,dx=e.clientX-g.lastX,dy=e.clientY-g.lastY;
  if(!g.dragging&&Math.hypot(e.clientX-g.x,e.clientY-g.y)>=dragThreshold){
    g.dragging=true;
    if(g.dragArmed)holdMouseButton('left',true);
  }
  if(g.dragging)queueMouseMove(dx,dy);
  g.lastX=e.clientX;g.lastY=e.clientY;e.preventDefault();
});
function endPadPointer(e){
  if(e.pointerId!==padPointer||!padGesture)return;
  const g=padGesture;
  if(g.longPressTimer)clearTimeout(g.longPressTimer);
  if(moveTimer){clearTimeout(moveTimer);flushMouseMove()}
  if(g.dragging){
    if(g.dragArmed)holdMouseButton('left',false);
    lastTapAt=0;lastTapPos=null;
  }else{
    postMouse('mouse/click',{button:'left'});
    lastTapAt=Date.now();lastTapPos={x:e.clientX,y:e.clientY};
  }
  padPointer=null;padGesture=null;mousePad.classList.remove('active');
}
mousePad.addEventListener('pointerup',endPadPointer);
mousePad.addEventListener('pointercancel',e=>{
  if(e.pointerId===padPointer&&padGesture){
    if(padGesture.longPressTimer)clearTimeout(padGesture.longPressTimer);
    if(moveTimer){clearTimeout(moveTimer);flushMouseMove()}
    if(padGesture.dragging&&padGesture.dragArmed)holdMouseButton('left',false);
    padPointer=null;padGesture=null;mousePad.classList.remove('active');
  }
});

// The slim strip is part of the touch surface but handles vertical scrolling independently.
scrollPad.addEventListener('pointerdown',e=>{
  if(scrollPointer!==null)return;
  scrollPointer=e.pointerId;scrollLastY=e.clientY;scrollCarry=0;
  scrollPad.setPointerCapture(e.pointerId);scrollPad.classList.add('active');
  e.stopPropagation();e.preventDefault();
});
scrollPad.addEventListener('pointermove',e=>{
  if(e.pointerId!==scrollPointer)return;
  scrollCarry+=(e.clientY-scrollLastY)*2.2;scrollLastY=e.clientY;
  const notches=Math.trunc(scrollCarry/55);
  if(notches){scrollCarry-=notches*55;postMouse('mouse/scroll',{delta:notches*120})}
  e.stopPropagation();e.preventDefault();
});
function endScrollPointer(e){
  if(e.pointerId===scrollPointer){scrollPointer=null;scrollPad.classList.remove('active')}
}
scrollPad.addEventListener('pointerup',endScrollPointer);
scrollPad.addEventListener('pointercancel',endScrollPointer);

// Hold the left button and move another finger on the touch surface to drag desktop items.
let leftPointer=null;
leftClick.addEventListener('pointerdown',e=>{
  if(leftPointer!==null)return;
  leftPointer=e.pointerId;leftClick.setPointerCapture(e.pointerId);
  holdMouseButton('left',true);e.preventDefault();
});
function releaseLeft(e){
  if(e.pointerId!==leftPointer)return;
  leftPointer=null;holdMouseButton('left',false);e.preventDefault();
}
leftClick.addEventListener('pointerup',releaseLeft);
leftClick.addEventListener('pointercancel',releaseLeft);
$('#rightClick').onclick=()=>postMouse('mouse/click',{button:'right'});

$('#go').onclick=()=>{const s=seconds();if(s<=0)return;if(mode==='dur')store('dur',s);send('start',{seconds:s,action:action})};
$('#plus').onclick=()=>send('extend',{seconds:900});
$('#cancel').onclick=()=>send('cancel');
$('#phoneAlarmToggle').onclick=()=>{
  if(phoneAlarm.ringing){send('alarm/stop');return}
  if(phoneAlarm.id){send('alarm/toggle');return}
  const seconds=alarmDrumSeconds();
  if(seconds>0)send('alarm/start',{seconds,title:$('#phoneAlarmTitle').value});
  else $('#phoneAlarmStatus').textContent='{{alarm_seconds}}';
};
$('#phoneAlarmSnooze').onclick=()=>send('alarm/snooze');
$('#phoneAlarmStop').onclick=()=>send('alarm/stop');
$('#phoneAlarmList').onchange=()=>{
  selectedAlarmId=$('#phoneAlarmList').value;
  send('alarm/select',{id:selectedAlarmId});
};
function flash(b){b.style.background='#ffb43c33';setTimeout(()=>b.style.background='',450)}
document.querySelectorAll('.wake').forEach(b=>b.onclick=()=>{send('wake');flash(b)});
document.querySelectorAll('.soff').forEach(b=>b.onclick=()=>{send('screenoff');flash(b)});

// Install support: Android's native install prompt appears only on a secure HTTPS origin.
// On iOS, use Safari's Share menu and choose "Add to Home Screen".
let installPrompt=null;
const installHint=$('#installHint');
const isIOS=/iphone|ipad|ipod/i.test(navigator.userAgent);
const isStandalone=window.matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
if(isIOS&&!isStandalone){
  installHint.textContent='{{install_ios}}';
  installHint.classList.remove('hidden');
}
window.addEventListener('beforeinstallprompt',event=>{
  event.preventDefault();installPrompt=event;
  installHint.textContent='{{install_available}}';
  installHint.classList.remove('hidden');
  installHint.style.cursor='pointer';
});
installHint.addEventListener('click',async()=>{
  if(installPrompt){await installPrompt.prompt();installPrompt=null;}
});
window.addEventListener('appinstalled',()=>{installPrompt=null;installHint.textContent='{{install_done}}'});
if('serviceWorker' in navigator && window.isSecureContext){
  navigator.serviceWorker.register('sw.js',{scope:'./'}).catch(()=>{});
}else if(location.protocol==='http:'&&!['localhost','127.0.0.1'].includes(location.hostname)){
  pwaNotice={{pwa_https_note}};
}
setInterval(render,250);setInterval(poll,2000);poll();
document.documentElement.dataset.zzzappMobileReady='true';
</script></body></html>"""


def render_page():
    # Render every inline script independently. The phone page has a small
    # diagnostic bootstrap script before the main application script.
    # Processing only the first <script> block would leave {{...}} tokens in
    # the main script and make the whole mobile UI appear frozen.
    def render_script(match):
        script = match.group(2)
        script = re.sub(
            r"""(['"])\{\{(\w+)\}\}\1""",
            lambda m: json.dumps(t(m.group(2)), ensure_ascii=False),
            script
        )
        script = re.sub(
            r"\{\{(\w+)\}\}",
            lambda m: json.dumps(t(m.group(1)), ensure_ascii=False),
            script
        )
        return match.group(1) + script + match.group(3)

    rendered = re.sub(r"(<script>)([\s\S]*?)(</script>)", render_script, PAGE)
    rendered = re.sub(r"\{\{(\w+)\}\}", lambda m: t(m.group(1)), rendered)
    return rendered.replace('lang="en"', f'lang="{LANG}"')

def make_handler(token, bridge, page):
    prefix = f"/{token}/"

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body=b"", ctype="application/json; charset=utf-8", loc=None):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if loc:
                self.send_header("Location", loc)
            self.end_headers()
            self.wfile.write(body)

        def _rest(self):
            path = self.path.split("?")[0]
            if path == prefix[:-1]:
                self._send(301, loc=prefix)
                return None
            if not path.startswith(prefix):
                self._send(404, "")
                return None
            return path[len(prefix):]

        def do_GET(self):
            rest = self._rest()
            if rest is None:
                return
            if rest == "":
                self._send(200, page, "text/html; charset=utf-8")
            elif rest == "state":
                self._send(200, json.dumps(SHARED.snapshot()))
            elif rest == "manifest.json":
                self._send(200, MANIFEST, "application/manifest+json")
            elif rest == "sw.js":
                self._send(200, SERVICE_WORKER_JS, "application/javascript; charset=utf-8")
            elif rest in ("icon.png", "icon-192.png"):
                self._send(200, ICON_PNG, "image/png")
            elif rest == "icon-512.png":
                self._send(200, ICON_512_PNG or ICON_PNG, "image/png")
            else:
                self._send(404, "")
        def do_POST(self):
            rest = self._rest()
            if rest is None:
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                limit = 8192 if rest in ("keyboard/text", "keyboard/key") else 1024
                if length < 0 or length > limit:
                    self._send(413, '{"ok":false}')
                    return
                data = json.loads(self.rfile.read(length) or b"{}")
                sec = int(data.get("seconds", 0))
                act = str(data.get("action", "shutdown"))
                alarm_id = str(data.get("id", ""))[:32]
            except Exception:
                self._send(400, '{"ok":false}')
                return
            if act not in ACTIONS:
                act = "shutdown"
            if rest == "start" and 1 <= sec <= 99 * 3600 + 59 * 60 + 59:
                bridge.start_req.emit(sec, act)
            elif rest == "extend" and 1 <= sec <= 86400:
                bridge.extend_req.emit(sec)
            elif rest == "cancel":
                bridge.cancel_req.emit()
            elif rest == "alarm/start":
                title = str(data.get("title", ""))[:80]
                if not 1 <= sec <= 99 * 3600 + 59 * 60 + 59:
                    self._send(400, '{"ok":false,"error":"seconds_out_of_range"}')
                    return
                bridge.alarm_start_req.emit(sec, title)
            elif rest == "alarm/select":
                bridge.alarm_select_req.emit(alarm_id)
            elif rest == "alarm/toggle":
                bridge.alarm_toggle_req.emit()
            elif rest == "alarm/stop":
                bridge.alarm_stop_req.emit()
            elif rest == "alarm/snooze":
                bridge.alarm_snooze_req.emit()
            elif rest == "wake":
                bridge.wake_req.emit()
            elif rest == "screenoff":
                bridge.screenoff_req.emit()
            elif rest == "mouse/move" and IS_WIN:
                try:
                    dx = max(-700, min(700, int(data.get("dx", 0))))
                    dy = max(-700, min(700, int(data.get("dy", 0))))
                except (TypeError, ValueError):
                    self._send(400, '{"ok":false}')
                    return
                if dx or dy:
                    bridge.mouse_move.emit(dx, dy)
            elif rest == "mouse/click" and IS_WIN:
                button = str(data.get("button", ""))
                if button not in ("left", "right"):
                    self._send(400, '{"ok":false}')
                    return
                bridge.mouse_click.emit(button)
            elif rest == "mouse/button" and IS_WIN:
                button = str(data.get("button", ""))
                down = data.get("down")
                if button not in ("left", "right") or not isinstance(down, bool):
                    self._send(400, '{"ok":false}')
                    return
                bridge.mouse_button.emit(button, down)
            elif rest == "mouse/scroll" and IS_WIN:
                try:
                    delta = max(-1200, min(1200, int(data.get("delta", 0))))
                except (TypeError, ValueError):
                    self._send(400, '{"ok":false}')
                    return
                if delta:
                    bridge.mouse_scroll.emit(delta)
            elif rest == "keyboard/text" and IS_WIN:
                text_value = data.get("text", "")
                mods = [data.get(k, False) for k in ("ctrl", "alt", "shift", "win")]
                if not isinstance(text_value, str) or not text_value or len(text_value) > 512 or any(type(v) is not bool for v in mods):
                    self._send(400, '{"ok":false}')
                    return
                bridge.keyboard_text.emit(text_value, *mods)
            elif rest == "keyboard/key" and IS_WIN:
                key = str(data.get("key", "")).lower()
                repeat = data.get("repeat", 1)
                mods = [data.get(k, False) for k in ("ctrl", "alt", "shift", "win")]
                if key not in KEYBOARD_KEYS or type(repeat) is not int or not 1 <= repeat <= 30 or any(type(v) is not bool for v in mods):
                    self._send(400, '{"ok":false}')
                    return
                bridge.keyboard_key.emit(key, repeat, *mods)
            else:
                self._send(400, '{"ok":false}')
                return
            self._send(200, '{"ok":true}')

    return H


def start_server(bridge, settings):
    token = settings.value("token") or secrets.token_urlsafe(9)
    settings.setValue("token", token)
    handler = make_handler(token, bridge, render_page())
    port = int(settings.value("port", 8765))
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), handler)
    except OSError:
        srv = ThreadingHTTPServer(("0.0.0.0", 0), handler)
        settings.setValue("port", srv.server_address[1])
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, token


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ---------------------------------------------------------------- QR penceresi
DLG_QSS = """
QDialog{background:#14171c;} QLabel{color:#c9ced6;font-size:12px;} QCheckBox{color:#c9ced6;}
QComboBox,QSpinBox{background:#1d222a;color:#ffb43c;border:1px solid #2c323c;border-radius:6px;padding:3px 6px;min-width:110px;}
QComboBox QAbstractItemView{background:#1d222a;color:#ffb43c;selection-background-color:#2c323c;}
QPushButton{background:#1d222a;color:#ffb43c;border:1px solid #2c323c;border-radius:8px;padding:6px 12px;}
QPushButton:hover{border-color:#ffb43c;}
"""


class QRCanvas(QWidget):
    def __init__(self, url):
        super().__init__()
        self.matrix = None
        try:
            import qrcode
            q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
            q.add_data(url)
            q.make(fit=True)
            self.matrix = q.get_matrix()
        except Exception:
            pass
        self.setFixedSize(236, 236)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white"))
        p.drawRoundedRect(self.rect(), 12, 12)
        if self.matrix:
            n = len(self.matrix)
            cell = (self.width() - 28) / n
            p.setBrush(QColor("#111"))
            for y, row in enumerate(self.matrix):
                for x, on in enumerate(row):
                    if on:
                        p.drawRect(QRectF(14 + x * cell, 14 + y * cell, cell + 0.6, cell + 0.6))
        else:
            p.setPen(QColor("#333"))
            p.drawText(self.rect(), Qt.AlignCenter, t("qr_noqr"))


class QRDialog(QDialog):
    def __init__(self, url, port, icon):
        super().__init__()
        self.port = port
        self.setWindowTitle(t("qr_title"))
        self.setWindowIcon(icon)
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(DLG_QSS)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(QRCanvas(url), 0, Qt.AlignHCenter)
        scan = QLabel(t("qr_scan"))
        scan.setStyleSheet("color:#ffb43c;font-weight:bold;font-size:13px;")
        scan.setAlignment(Qt.AlignCenter)
        scan.setContentsMargins(0, 8, 0, 0)
        note = QLabel(t("qr_note"))
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignCenter)
        urll = QLabel(url)
        urll.setStyleSheet("color:#6b7280;font-size:10px;")
        urll.setAlignment(Qt.AlignCenter)
        urll.setWordWrap(True)
        urll.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.fw_lbl = QLabel()
        self.fw_lbl.setAlignment(Qt.AlignCenter)
        self.fw_lbl.setWordWrap(True)
        self.fw_btn = QPushButton(t("fix_btn"))
        self.fw_btn.clicked.connect(self.fix)
        for w in (scan, note, urll, self.fw_lbl, self.fw_btn):
            lay.addWidget(w)
        self.setFixedWidth(300)
        self.refresh()

    def refresh(self):
        ok = fw_ok(self.port)
        self.fw_btn.setVisible(not ok)
        self.fw_lbl.setText(t("fix_ok") if ok else t("fix_missing"))
        self.fw_lbl.setStyleSheet("color:%s;font-size:11px;" % ("#3ddc84" if ok else "#ff9d4d"))
        self.adjustSize()

    def fix(self):
        if fw_fix(self.port):
            self.fw_lbl.setText(t("fix_wait"))
            QTimer.singleShot(3000, self.refresh)
            QTimer.singleShot(8000, self.refresh)


# ---------------------------------------------------------------- tambur
class Drum(QWidget):
    changed = Signal()
    ROW_H = 34
    STEP = 0.60
    R = ROW_H / STEP

    def __init__(self, max_value, parent=None):
        super().__init__(parent)
        self.max_value = max_value
        self.value = 0
        self.offset = 0.0
        self.locked = False
        self._last_y = None
        self._acc = 0.0
        self.setFixedSize(64, 116)
        self.setCursor(Qt.SizeVerCursor)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(170)
        self.anim.setEasingCurve(QEasingCurve.OutBack)
        self.anim.valueChanged.connect(self._on_anim)

    def _on_anim(self, v):
        self.offset = float(v)
        self.update()

    def _roll(self, d):
        self.anim.stop()
        self.anim.setStartValue(float(d))
        self.anim.setEndValue(0.0)
        self.anim.start()

    def set_max(self, m):
        self.max_value = m
        if self.value > m:
            self.value = m
        self.update()

    def step(self, d):
        if self.locked:
            return
        self.value = (self.value + d) % (self.max_value + 1)
        self._roll(d)
        if TICK:
            TICK.play()
        self.changed.emit()

    def set_value(self, v, animate=False):
        v = max(0, min(self.max_value, v))
        if animate and v != self.value:
            self.value = v
            self._roll(-1)
        else:
            self.anim.stop()
            self.offset = 0.0
            self.value = v
            self.update()

    def wheelEvent(self, e):
        if e.angleDelta().y() > 0:
            self.step(1)
        elif e.angleDelta().y() < 0:
            self.step(-1)
        e.accept()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._last_y = e.position().y()
            self._acc = 0.0
            e.accept()

    def mouseMoveEvent(self, e):
        if self._last_y is None:
            return
        y = e.position().y()
        self._acc += self._last_y - y
        self._last_y = y
        while self._acc >= 20:
            self._acc -= 20
            self.step(1)
        while self._acc <= -20:
            self._acc += 20
            self.step(-1)

    def mouseReleaseEvent(self, e):
        self._last_y = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        w, h = self.width(), self.height()
        cy = h / 2
        body = QPainterPath()
        body.addRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 8, 8)
        p.fillPath(body, QColor("#171b21"))
        p.setClipPath(body)
        band = QRectF(3, cy - self.ROW_H / 2, w - 6, self.ROW_H)
        p.fillRect(band, QColor(255, 255, 255, 16))
        p.setPen(QPen(QColor(255, 180, 60, 80), 1))
        p.drawLine(band.topLeft(), band.topRight())
        p.drawLine(band.bottomLeft(), band.bottomRight())
        n = self.max_value + 1
        f = QFont("Consolas")
        f.setPixelSize(30)
        f.setBold(True)
        p.setFont(f)
        for i in range(-3, 4):
            ang = (i + self.offset) * self.STEP
            if abs(ang) >= math.pi / 2 - 0.02:
                continue
            sc = math.cos(ang)
            y = cy + self.R * math.sin(ang)
            c = QColor(AMBER)
            c.setAlpha(int(255 * sc ** 1.6))
            p.setPen(c)
            p.save()
            p.translate(w / 2, y)
            p.scale(0.88 + 0.12 * sc, sc)
            p.drawText(QRectF(-w / 2, -self.ROW_H / 2, w, self.ROW_H),
                       Qt.AlignCenter, f"{(self.value + i) % n:02d}")
            p.restore()
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(0, 0, 0, 190))
        g.setColorAt(0.28, QColor(0, 0, 0, 0))
        g.setColorAt(0.72, QColor(0, 0, 0, 0))
        g.setColorAt(1.0, QColor(0, 0, 0, 190))
        p.fillRect(self.rect(), g)
        p.setClipping(False)
        p.setPen(QPen(BORDER, 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(body)


# ---------------------------------------------------------------- küçük bileşenler
class IconButton(QWidget):
    clicked = Signal()

    def __init__(self, mode, size=48, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.hover = False
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)

    def set_mode(self, m):
        self.mode = m
        self.update()

    def enterEvent(self, _):
        self.hover = True
        self.update()

    def leaveEvent(self, _):
        self.hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        small = QColor("#ffb43c" if self.hover else "#6b7280")
        if self.mode == "close":
            p.setPen(QPen(QColor("#ff6b6b" if self.hover else "#6b7280"), 2, Qt.SolidLine, Qt.RoundCap))
            d = w * 0.25
            p.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
            p.drawLine(QPointF(cx - d, cy + d), QPointF(cx + d, cy - d))
            return
        if self.mode == "phone":
            p.setPen(QPen(small, 1.8))
            pw, ph = w * 0.42, h * 0.66
            p.drawRoundedRect(QRectF(cx - pw / 2, cy - ph / 2, pw, ph), 3, 3)
            p.setPen(QPen(small, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawPoint(QPointF(cx, cy + ph / 2 - 3.5))
            return
        if self.mode == "coffee":
            c = QColor("#ffb43c" if self.hover else "#b08a55")
            p.setPen(QPen(c, 1.7, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            body = QPainterPath()
            body.addRoundedRect(QRectF(cx - 6.5, cy - 1.5, 11, 9), 2.5, 2.5)
            p.drawPath(body)
            p.drawArc(QRectF(cx + 3.2, cy, 6, 5.4), -90 * 16, 180 * 16)
            for dx in (-2.8, 1.2):
                st = QPainterPath()
                st.moveTo(cx + dx, cy - 3.5)
                st.cubicTo(cx + dx - 2, cy - 5.2, cx + dx + 2, cy - 6.4, cx + dx, cy - 8.2)
                p.drawPath(st)
            return
        if self.mode == "gear":
            p.setPen(QPen(small, 1.8, Qt.SolidLine, Qt.RoundCap))
            r1, r2 = w * 0.17, w * 0.30
            p.drawEllipse(QPointF(cx, cy), r1, r1)
            for k in range(8):
                a = k * math.pi / 4
                p.drawLine(QPointF(cx + math.cos(a) * (r1 + 1.5), cy + math.sin(a) * (r1 + 1.5)),
                           QPointF(cx + math.cos(a) * r2, cy + math.sin(a) * r2))
            return
        if self.mode in ("screen_off", "screen_on"):
            col = QColor("#3ddc84" if self.mode == "screen_on" else "#ff5c5c")
            col.setAlpha(255 if self.hover else 190)
            p.setPen(QPen(col, 1.7, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(cx - 7, cy - 6, 14, 10), 2, 2)
            p.drawLine(QPointF(cx, cy + 4), QPointF(cx, cy + 6))
            p.drawLine(QPointF(cx - 4, cy + 7), QPointF(cx + 4, cy + 7))
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx + 4, cy - 2), 1.3, 1.3)
            return
        if self.mode in ("next", "prev"):
            p.setPen(QPen(small, 2, Qt.SolidLine, Qt.RoundCap, Qt.MiterJoin))
            direction = 1 if self.mode == "next" else -1
            p.drawLine(QPointF(cx - 3 * direction, cy - 5), QPointF(cx + 2 * direction, cy))
            p.drawLine(QPointF(cx + 2 * direction, cy), QPointF(cx - 3 * direction, cy + 5))
            return
        col = QColor("#3ddc84") if self.mode == "play" else QColor("#ff5c5c")
        ring = QColor(col)
        ring.setAlpha(255 if self.hover else 170)
        p.setPen(QPen(ring, 2))
        fill = QColor(col)
        fill.setAlpha(45 if self.hover else 20)
        p.setBrush(fill)
        rad = min(w, h) / 2 - 2
        p.drawEllipse(QPointF(cx, cy), rad, rad)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        if self.mode == "play":
            s = rad * 0.5
            p.drawPolygon(QPolygonF([QPointF(cx - s * 0.6, cy - s), QPointF(cx - s * 0.6, cy + s),
                                     QPointF(cx + s * 1.0, cy)]))
        else:
            s = rad * 0.42
            p.drawRoundedRect(QRectF(cx - s, cy - s, 2 * s, 2 * s), 3, 3)


class Pill(QLabel):
    clicked = Signal()

    def __init__(self, text=""):
        super().__init__(text)
        self.on = True
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(98, 24)
        self.setCursor(Qt.PointingHandCursor)
        self._style()

    def set_on(self, on):
        self.on = on
        self.setCursor(Qt.PointingHandCursor if on else Qt.ArrowCursor)
        self._style()

    def _style(self):
        c = "#ffb43c" if self.on else "#5b616b"
        self.setStyleSheet(f"QLabel{{color:{c};border:1px solid #2c323c;border-radius:12px;"
                           f"font-size:11px;background:transparent;}}")

    def mouseReleaseEvent(self, e):
        if self.on and e.button() == Qt.LeftButton:
            self.clicked.emit()


# ---------------------------------------------------------------- ayarlar
class SettingsDialog(QDialog):
    def __init__(self, main):
        super().__init__()
        self.m = main
        self.setWindowTitle(t("set_title"))
        self.setWindowIcon(main.icon)
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(DLG_QSS)

        self.cb_action = QComboBox()
        for a in ACTIONS:
            self.cb_action.addItem(t("act_" + a), a)
        self.cb_action.setCurrentIndex(ACTIONS.index(main.action))
        self.cb_action.setEnabled(not main.running)

        self.sp_fade = QSpinBox()
        self.sp_fade.setRange(0, 30)
        self.sp_fade.setSpecialValueText(t("off"))
        self.sp_fade.setSuffix(t("min_suffix"))
        self.sp_fade.setValue(int(main.fade_min))
        self.sp_fade.setEnabled(Volume.available())

        self.sp_screen = QSpinBox()
        self.sp_screen.setRange(0, 10)
        self.sp_screen.setSpecialValueText(t("off"))
        self.sp_screen.setSuffix(t("min_suffix"))
        self.sp_screen.setValue(int(main.screen_min))

        self.ck_force = QCheckBox()
        self.ck_force.setChecked(main.force)
        self.ck_auto = QCheckBox()
        self.ck_auto.setChecked(autostart_enabled())
        self.ck_auto.setEnabled(IS_WIN)
        self.ck_upd = QCheckBox()
        self.ck_upd.setChecked(main.s.value("check_updates", True, type=bool))
        self.ck_upd.setEnabled(bool(UPDATE_URL))

        self.cb_lang = QComboBox()
        for code, name in (("auto", "Auto"), ("en", "English"), ("tr", "Türkçe"),
                           ("nl", "Nederlands"), ("fr", "Français")):
            self.cb_lang.addItem(name, code)
        self.cb_lang.setCurrentIndex(max(0, self.cb_lang.findData(main.s.value("lang", "auto"))))

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setSpacing(10)
        form.addRow(t("set_action"), self.cb_action)
        form.addRow(t("set_fade"), self.sp_fade)
        form.addRow(t("set_screen"), self.sp_screen)
        form.addRow(t("set_force"), self.ck_force)
        form.addRow(t("set_autostart"), self.ck_auto)
        form.addRow(t("set_updates"), self.ck_upd)
        form.addRow(t("set_lang"), self.cb_lang)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(10)
        lay.addLayout(form)
        if not Volume.available():
            nv = QLabel(t("novol"))
            nv.setStyleSheet("color:#8b6b3a;font-size:11px;")
            lay.addWidget(nv)
        note = QLabel(t("set_langnote"))
        note.setStyleSheet("color:#6b7280;font-size:11px;")
        lay.addWidget(note)
        ver = QLabel(f'{APP} v{VERSION} &nbsp;·&nbsp; <a style="color:#8b6b3a" href="{HUB_URL}">UNYS Software Hub</a>')
        ver.setOpenExternalLinks(True)
        ver.setStyleSheet("color:#4b525c;font-size:10px;")
        lay.addWidget(ver)

        self.fw_lbl = QLabel()
        self.fw_lbl.setWordWrap(True)
        self.fw_btn = QPushButton(t("fix_btn"))
        self.fw_btn.clicked.connect(self.fix)
        qr = QPushButton(t("set_qr"))
        qr.clicked.connect(main.show_qr)
        if main.port:
            lay.addWidget(self.fw_lbl)
            row = QHBoxLayout()
            row.addWidget(self.fw_btn)
            row.addWidget(qr)
            lay.addLayout(row)
            self.refresh_fw()

        for w in (self.cb_action, self.cb_lang):
            w.currentIndexChanged.connect(self.apply)
        for w in (self.sp_fade, self.sp_screen):
            w.valueChanged.connect(self.apply)
        for w in (self.ck_force, self.ck_auto, self.ck_upd):
            w.toggled.connect(self.apply)

    def refresh_fw(self):
        ok = fw_ok(self.m.port)
        self.fw_btn.setVisible(not ok)
        self.fw_lbl.setText(t("fix_ok") if ok else t("fix_missing"))
        self.fw_lbl.setStyleSheet("color:%s;font-size:11px;" % ("#3ddc84" if ok else "#ff9d4d"))

    def fix(self):
        if fw_fix(self.m.port):
            self.fw_lbl.setText(t("fix_wait"))
            QTimer.singleShot(3000, self.refresh_fw)
            QTimer.singleShot(8000, self.refresh_fw)

    def apply(self):
        m = self.m
        if not m.running:
            m.set_action(self.cb_action.currentData())
        m.fade_min = self.sp_fade.value()
        m.screen_min = self.sp_screen.value()
        m.force = self.ck_force.isChecked()
        m.s.setValue("fade_min", m.fade_min)
        m.s.setValue("screen_min", m.screen_min)
        m.s.setValue("force", m.force)
        m.s.setValue("lang", self.cb_lang.currentData())
        m.s.setValue("check_updates", self.ck_upd.isChecked())
        try:
            autostart_set(self.ck_auto.isChecked())
        except Exception:
            pass


# ---------------------------------------------------------------- Windows klavye girdisi
class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_int32), ("dy", ctypes.c_int32), ("mouseData", ctypes.c_uint32),
                ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]

class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]

class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_uint32), ("wParamL", ctypes.c_ushort), ("wParamH", ctypes.c_ushort)]

class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]

class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_uint32), ("u", _INPUTUNION)]


def send_windows_keyboard_events(events):
    """SendInput olayları: (virtual_key, scan_code, flags). Unicode metin UTF-16 olarak gönderilir."""
    if not IS_WIN or not events:
        return False
    try:
        batch = (_INPUT * len(events))()
        for i, (vk, scan, flags) in enumerate(events):
            batch[i].type = 1  # INPUT_KEYBOARD
            batch[i].u.ki.wVk = vk
            batch[i].u.ki.wScan = scan
            batch[i].u.ki.dwFlags = flags
            batch[i].u.ki.time = 0
            batch[i].u.ki.dwExtraInfo = 0
        send_input = ctypes.windll.user32.SendInput
        send_input.argtypes = (ctypes.c_uint, ctypes.POINTER(_INPUT), ctypes.c_int)
        send_input.restype = ctypes.c_uint
        sent = send_input(len(events), batch, ctypes.sizeof(_INPUT))
        return sent == len(events)
    except Exception:
        return False


# ---------------------------------------------------------------- ana pencere
class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.icon = make_icon()
        self.setWindowIcon(self.icon)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(APP)

        self.s = QSettings(APP, APP)
        a = self.s.value("action", "shutdown")
        self.action = a if a in ACTIONS else "shutdown"
        self.fade_min = self.s.value("fade_min", 3, type=int)
        self.screen_min = self.s.value("screen_min", 0, type=int)
        self.force = self.s.value("force", False, type=bool)
        self.mode = "dur"
        self.dur_saved = (0, 30, 0)
        self.running = False
        self.fired = False
        self.warned = False
        self.screen_done = False
        self.screen_is_off = False
        self.end_epoch = 0.0
        self.run_action = self.action
        self.fade_orig = None
        self.run_id = 0
        self.saved = (0, 30, 0)
        self.saved_mode = "dur"
        self.port = None
        self.url = None
        self.qr = None
        self.settings_dlg = None
        self._drag = None
        self._last_wd = time.time()
        self._mouse_button_times = {}
        self.alarms = []
        self.selected_alarm_id = None

        self.dh, self.dm, self.ds = Drum(99), Drum(59), Drum(59)
        self.dm.set_value(30)

        def colon():
            l = QLabel(":")
            l.setStyleSheet("color:#ffb43c; font:bold 26px Consolas; background:transparent;")
            l.setAlignment(Qt.AlignCenter)
            return l

        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(self.dh)
        row.addWidget(colon())
        row.addWidget(self.dm)
        row.addWidget(colon())
        row.addWidget(self.ds)

        self.phone_btn = IconButton("phone", 22)
        self.phone_btn.clicked.connect(self.show_qr)
        self.gear_btn = IconButton("gear", 22)
        self.gear_btn.clicked.connect(self.show_settings)
        self.screen_btn = IconButton("screen_off", 22)
        self.screen_btn.setToolTip(t("screen_off_now"))
        self.screen_btn.clicked.connect(self.toggle_screen)
        self.page_btn = IconButton("next", 18)
        self.page_btn.setToolTip("More / Back")
        self.page_btn.clicked.connect(self.toggle_page)
        self.coffee_btn = IconButton("coffee", 22)
        self.coffee_btn.setToolTip(t("coffee_tip"))
        self.coffee_btn.clicked.connect(self.open_coffee)
        self.coffee_btn.setVisible(COFFEE_URL.startswith("https://"))
        self.close_btn = IconButton("close", 22)
        self.close_btn.clicked.connect(self.hide)
        top = QHBoxLayout()
        top.addWidget(self.phone_btn)
        top.addWidget(self.gear_btn)
        top.addWidget(self.screen_btn)
        top.addWidget(self.page_btn)
        top.addStretch()
        top.addWidget(self.coffee_btn)
        top.addWidget(self.close_btn)

        self.btn = IconButton("play", 46)
        self.btn.clicked.connect(self.toggle)
        self.act_pill = Pill()
        self.act_pill.clicked.connect(self.pick_action)
        self.mode_pill = Pill()
        self.mode_pill.clicked.connect(self.toggle_mode)
        self.refresh_pills()
        bottom = QHBoxLayout()
        bottom.addWidget(self.act_pill)
        bottom.addStretch()
        bottom.addWidget(self.btn)
        bottom.addStretch()
        bottom.addWidget(self.mode_pill)

        # Page 1: main timer with compact quick presets. Page 2: independent alarm/reminder.
        self.page1 = QWidget()
        page1_layout = QVBoxLayout(self.page1)
        page1_layout.setContentsMargins(2, 2, 2, 2)
        page1_layout.setSpacing(5)
        page1_layout.addLayout(row)
        page1_layout.addLayout(bottom)

        self.quick_title = QLabel()
        self.quick_title.setAlignment(Qt.AlignCenter)
        self.quick_title.setStyleSheet("color:#818894;font-size:9px;font-weight:bold;letter-spacing:1px;")
        page1_layout.addWidget(self.quick_title)
        quick_grid = QGridLayout()
        quick_grid.setContentsMargins(0, 0, 0, 0)
        quick_grid.setHorizontalSpacing(7)
        quick_grid.setVerticalSpacing(5)
        self.quick_buttons = []
        for i in range(4):
            q = QPushButton()
            q.setFixedSize(108, 29)
            q.setCursor(Qt.PointingHandCursor)
            q.setStyleSheet("QPushButton{background:#1d222a;color:#ffb43c;border:1px solid #343b46;"
                            "border-radius:8px;font-size:11px;font-weight:bold;padding:2px 6px;}"
                            "QPushButton:hover{border-color:#ffb43c;background:#252b34;}"
                            "QPushButton:pressed{background:#ffb43c22;}")
            q.clicked.connect(lambda _=False, idx=i: self.quick_action(idx))
            self.quick_buttons.append(q)
            quick_grid.addWidget(q, i // 2, i % 2)
        page1_layout.addLayout(quick_grid)

        self.page2 = QWidget()
        page2_layout = QVBoxLayout(self.page2)
        # Keep the Alarm page inside the exact same fixed window as the main timer.
        page2_layout.setContentsMargins(3, 1, 3, 1)
        page2_layout.setSpacing(1)
        self.alarm_heading = QLabel(t("page_alarm"))
        self.alarm_heading.setAlignment(Qt.AlignCenter)
        self.alarm_heading.setStyleSheet("color:#ffb43c;font-size:9px;font-weight:bold;letter-spacing:1px;")
        page2_layout.addWidget(self.alarm_heading)

        self.alarm_selected_label = QLabel(t("alarm_no_selection"))
        self.alarm_selected_label.setAlignment(Qt.AlignCenter)
        self.alarm_selected_label.setStyleSheet("color:#b6bec9;font-size:9px;font-weight:bold;")
        page2_layout.addWidget(self.alarm_selected_label)

        self.alarm_list = QListWidget()
        self.alarm_list.setFixedHeight(72)
        self.alarm_list.setStyleSheet(
            "QListWidget{background:#101318;color:#d7dde6;border:1px solid #343b46;"
            "border-radius:8px;font-size:10px;padding:2px;}"
            "QListWidget::item{padding:3px 5px;border-radius:5px;}"
            "QListWidget::item:selected{background:#ffb43c25;color:#ffce7e;}")
        self.alarm_list.currentItemChanged.connect(self.on_alarm_list_selection_changed)
        page2_layout.addWidget(self.alarm_list)

        self.alarm_title_edit = QLineEdit()
        self.alarm_title_edit.setMaxLength(80)
        self.alarm_title_edit.setPlaceholderText(t("alarm_placeholder"))
        self.alarm_title_edit.setClearButtonEnabled(True)
        self.alarm_title_edit.setStyleSheet(
            "QLineEdit{background:#1d222a;color:#e7eaf0;border:1px solid #343b46;"
            "border-radius:8px;padding:5px 8px;font-size:10px;}"
            "QLineEdit:focus{border-color:#ffb43c;}")
        self.alarm_title_edit.setFixedHeight(24)
        page2_layout.addWidget(self.alarm_title_edit)

        # Reuse the same tactile rotary drums as the main shutdown timer.
        self.alarm_dh, self.alarm_dm, self.alarm_ds = Drum(99), Drum(59), Drum(59)
        self.alarm_dm.set_value(1)
        alarm_duration_row = QHBoxLayout()
        alarm_duration_row.setSpacing(4)
        alarm_duration_row.addStretch(1)
        for index, (drum, caption) in enumerate((
            (self.alarm_dh, "HH"),
            (self.alarm_dm, "MM"),
            (self.alarm_ds, "SS"),
        )):
            if index:
                alarm_duration_row.addWidget(colon(), 0, Qt.AlignVCenter)
            cell = QVBoxLayout()
            cell.setSpacing(1)
            label = QLabel(caption)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color:#818894;font-size:8px;font-weight:bold;letter-spacing:1px;")
            cell.addWidget(label)
            cell.addWidget(drum, 0, Qt.AlignCenter)
            alarm_duration_row.addLayout(cell)
        alarm_duration_row.addStretch(1)
        page2_layout.addLayout(alarm_duration_row)

        alarm_controls_top = QHBoxLayout()
        alarm_controls_top.setSpacing(5)
        self.alarm_add_btn = QPushButton(t("alarm_add"))
        self.alarm_start_btn = QPushButton(t("alarm_start"))
        self.alarm_snooze_btn = QPushButton(t("alarm_snooze"))
        self.alarm_stop_btn = QPushButton(t("alarm_stop"))
        self.alarm_delete_btn = QPushButton(t("alarm_delete"))
        for button in (self.alarm_add_btn, self.alarm_start_btn,
                       self.alarm_snooze_btn, self.alarm_stop_btn, self.alarm_delete_btn):
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(22)
            button.setStyleSheet(
                "QPushButton{background:#1d222a;color:#ffb43c;border:1px solid #343b46;"
                "border-radius:7px;padding:3px 6px;font-size:9px;font-weight:bold;}"
                "QPushButton:hover{border-color:#ffb43c;background:#252b34;}"
                "QPushButton:pressed{background:#ffb43c22;}"
                "QPushButton:disabled{color:#555d68;border-color:#262b33;}")
        alarm_controls_top.addWidget(self.alarm_add_btn, 1)
        alarm_controls_top.addWidget(self.alarm_start_btn, 1)
        page2_layout.addLayout(alarm_controls_top)

        alarm_controls_bottom = QHBoxLayout()
        alarm_controls_bottom.setSpacing(5)
        alarm_controls_bottom.addWidget(self.alarm_snooze_btn, 1)
        alarm_controls_bottom.addWidget(self.alarm_stop_btn, 1)
        alarm_controls_bottom.addWidget(self.alarm_delete_btn, 1)
        page2_layout.addLayout(alarm_controls_bottom)

        self.alarm_add_btn.clicked.connect(self.add_alarm_from_form)
        self.alarm_start_btn.clicked.connect(self.toggle_alarm)
        self.alarm_snooze_btn.clicked.connect(self.snooze_alarm)
        self.alarm_stop_btn.clicked.connect(self.stop_alarm)
        self.alarm_delete_btn.clicked.connect(self.delete_selected_alarm)
        self.alarm_snooze_btn.setVisible(False)
        self.alarm_stop_btn.setVisible(False)
        self.alarm_delete_btn.setEnabled(False)

        self.page_stack = QStackedWidget(self)
        self.page_stack.setFixedSize(292, 316)
        self.page1.setFixedSize(292, 316)
        self.page2.setFixedSize(292, 316)
        self.page_stack.addWidget(self.page1)
        self.page_stack.addWidget(self.page2)
        self.page_stack.setCurrentIndex(0)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 6, 14, 12)
        lay.setSpacing(6)
        lay.addLayout(top)
        lay.addWidget(self.page_stack)
        self.update_quick_page()
        self.adjustSize()

        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.tick)

        self.alarm_timer = QTimer(self)
        self.alarm_timer.setInterval(250)
        self.alarm_timer.timeout.connect(self.alarm_tick)
        self.alarm_ring_timer = QTimer(self)
        self.alarm_ring_timer.setInterval(1600)
        self.alarm_ring_timer.timeout.connect(self.play_alarm_beep)
        self.alarm_sound = self.create_alarm_sound()

        self.wd = QTimer(self)               # uyku/hazırda bekletmeden dönüşü yakalar
        self.wd.setInterval(2000)
        self.wd.timeout.connect(self.watchdog)
        self.wd.start()

        self.setup_tray()
        self.restore_alarm()

        pos = self.s.value("pos")
        if pos:
            self.move(pos)
        else:
            geo = QApplication.primaryScreen().availableGeometry()
            self.move(geo.right() - self.width() - 16, geo.bottom() - self.height() - 16)

    # ---- görünüm
    def refresh_pills(self):
        self.act_pill.setText(t("act_" + self.action) + " ▾")
        self.mode_pill.setText(t("mode_dur") if self.mode == "dur" else t("mode_clk"))

    def show_page(self, index):
        index = 1 if index else 0
        # Both pages share one fixed-size frame; switching never resizes the window.
        self.page_stack.setCurrentIndex(index)
        self.page_btn.set_mode("prev" if index else "next")

    def toggle_page(self):
        self.show_page(1 - self.page_stack.currentIndex())

    def update_quick_page(self):
        if not hasattr(self, "quick_buttons"):
            return
        running = self.running
        self.quick_title.setText(t("quick_add") if running else t("quick_set"))
        values = (5, 15, 30) if running else (15, 30, 45, 60)
        for i, button in enumerate(self.quick_buttons):
            visible = i < len(values)
            button.setVisible(visible)
            if visible:
                value = values[i]
                button.setText((f"+{value}" if running else str(value)) + t("min_suffix"))

    def quick_action(self, index):
        if self.running:
            values = (5, 15, 30)
            if 0 <= index < len(values):
                self.extend(values[index] * 60)
            return
        values = (15, 30, 45, 60)
        if not 0 <= index < len(values):
            return
        total = values[index] * 60
        if self.mode != "dur":
            self._apply_mode("dur")
        self.dh.set_value(total // 3600)
        self.dm.set_value((total % 3600) // 60)
        self.ds.set_value(0)
        self.dur_saved = (self.dh.value, self.dm.value, self.ds.value)
        self.show_page(0)

    def create_alarm_sound(self):
        self.alarm_wav_path = None
        try:
            root = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / APP
            root.mkdir(parents=True, exist_ok=True)
            path = root / "alarm.wav"
            self.alarm_wav_path = path
            if not path.exists():
                rate = 22050
                tones = [(880, 0.26), (0, 0.12), (660, 0.26), (0, 0.18),
                         (880, 0.26), (0, 0.12), (660, 0.26), (0, 0.42)]
                frames = bytearray()
                for freq, duration in tones:
                    count = int(rate * duration)
                    for n in range(count):
                        if freq:
                            edge = min(1.0, n / 220, (count - n) / 220)
                            sample = int(10500 * max(0.0, edge) * math.sin(2 * math.pi * freq * n / rate))
                        else:
                            sample = 0
                        frames.extend(struct.pack("<h", sample))
                with wave.open(str(path), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(rate)
                    wav.writeframes(frames)
            if QSoundEffect is None:
                return None
            sound = QSoundEffect(self)
            sound.setSource(QUrl.fromLocalFile(str(path)))
            sound.setLoopCount(QSoundEffect.Infinite)
            sound.setVolume(0.78)
            return sound
        except Exception as exc:
            _power_debug(f"Alarm sound creation failed: {exc!r}")
            return None

    def play_alarm_beep(self):
        if not any(a["state"] == "ringing" for a in self.alarms):
            self.alarm_ring_timer.stop()
            return
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            QApplication.beep()

    def start_alarm_sound(self):
        # winsound is part of Python on Windows and provides a dependable looping WAV path.
        try:
            import winsound
            if self.alarm_wav_path and self.alarm_wav_path.exists():
                winsound.PlaySound(
                    str(self.alarm_wav_path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP
                )
                self._alarm_sound_backend = "winsound"
                return
        except Exception as exc:
            _power_debug(f"winsound alarm playback failed: {exc!r}")
        if self.alarm_sound is not None:
            try:
                self.alarm_sound.play()
                self._alarm_sound_backend = "qt"
                return
            except Exception as exc:
                _power_debug(f"Qt alarm playback failed: {exc!r}")
        self._alarm_sound_backend = "beep"
        self.play_alarm_beep()
        self.alarm_ring_timer.start()

    def stop_alarm_sound(self):
        self.alarm_ring_timer.stop()
        if getattr(self, "_alarm_sound_backend", "") == "winsound":
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass
        if self.alarm_sound is not None:
            try:
                self.alarm_sound.stop()
            except Exception:
                pass
        self._alarm_sound_backend = ""

    def _selected_alarm(self):
        if not self.selected_alarm_id:
            return None
        return next((a for a in self.alarms if a["id"] == self.selected_alarm_id), None)

    @staticmethod
    def _alarm_remaining(alarm):
        if alarm["state"] == "running":
            return max(0, math.ceil(float(alarm.get("end_epoch", 0) or 0) - time.time()))
        return max(0, int(alarm.get("remaining", 0) or 0))

    def _sync_alarm_power_request(self):
        needs_awake = any(a["state"] in ("running", "ringing") for a in self.alarms)
        if needs_awake:
            start_alarm_awake_request()
        else:
            release_alarm_awake_request()

    def _sync_alarm_sound(self):
        any_ringing = any(a["state"] == "ringing" for a in self.alarms)
        if any_ringing:
            if getattr(self, "_alarm_sound_backend", "") == "":
                self.start_alarm_sound()
        else:
            self.stop_alarm_sound()

    def _sync_shared_alarms(self):
        SHARED.set_alarms(self.alarms, self.selected_alarm_id)

    def save_alarm_state(self):
        payload = []
        for alarm in self.alarms:
            payload.append({
                "id": alarm["id"],
                "title": alarm["title"],
                "duration": int(alarm["duration"]),
                "remaining": self._alarm_remaining(alarm),
                "end_epoch": float(alarm.get("end_epoch", 0) or 0),
                "state": alarm["state"]
            })
        self.s.setValue("alarms_json", json.dumps(payload, ensure_ascii=False))
        self.s.setValue("selected_alarm_id", self.selected_alarm_id or "")

        # Keep the original single-alarm keys in sync for backwards compatibility.
        selected = self._selected_alarm()
        if selected:
            self.s.setValue("alarm_active", selected["state"] == "running")
            self.s.setValue("alarm_paused", selected["state"] == "paused")
            self.s.setValue("alarm_ringing", selected["state"] == "ringing")
            self.s.setValue("alarm_end_epoch", selected.get("end_epoch", 0))
            self.s.setValue("alarm_remaining", self._alarm_remaining(selected))
            self.s.setValue("alarm_title", selected["title"])
        else:
            for key, value in (
                ("alarm_active", False), ("alarm_paused", False), ("alarm_ringing", False),
                ("alarm_end_epoch", 0), ("alarm_remaining", 0), ("alarm_title", "")
            ):
                self.s.setValue(key, value)
        self.s.sync()
        self._sync_shared_alarms()

    def _alarm_state_label(self, state):
        return {
            "running": t("alarm_status_running"),
            "paused": t("alarm_status_paused"),
            "ringing": t("alarm_status_ringing"),
            "ready": t("alarm_status_ready")
        }.get(state, t("alarm_status_ready"))

    def _refresh_alarm_list(self):
        if not hasattr(self, "alarm_list"):
            return
        new_id = "__new_reminder__"
        existing = {}
        for index in range(self.alarm_list.count()):
            item = self.alarm_list.item(index)
            existing[str(item.data(Qt.UserRole) or "")] = item
        wanted_ids = [new_id] + [a["id"] for a in self.alarms]
        if list(existing) != wanted_ids:
            self.alarm_list.blockSignals(True)
            self.alarm_list.clear()
            existing = {}
            new_item = QListWidgetItem(t("alarm_new"))
            new_item.setData(Qt.UserRole, new_id)
            self.alarm_list.addItem(new_item)
            existing[new_id] = new_item
            for alarm in self.alarms:
                item = QListWidgetItem()
                item.setData(Qt.UserRole, alarm["id"])
                self.alarm_list.addItem(item)
                existing[alarm["id"]] = item
            self.alarm_list.blockSignals(False)

        self.alarm_list.blockSignals(True)
        selected_item = existing.get(self.selected_alarm_id or new_id)
        for alarm in self.alarms:
            item = existing.get(alarm["id"])
            if item is None:
                continue
            remaining = self._alarm_remaining(alarm)
            clock = f"{remaining // 3600:02d}:{(remaining % 3600) // 60:02d}:{remaining % 60:02d}"
            title = alarm["title"] or t("alarm_placeholder")
            item.setText(
                f"{title}  ·  {clock}  ·  {self._alarm_state_label(alarm['state'])}"
            )
        if selected_item and self.alarm_list.currentItem() is not selected_item:
            self.alarm_list.setCurrentItem(selected_item)
        self.alarm_list.blockSignals(False)

    def select_alarm(self, alarm_id, load_form=True):
        if alarm_id and not any(a["id"] == alarm_id for a in self.alarms):
            return False
        self.selected_alarm_id = alarm_id or None
        alarm = self._selected_alarm()
        if load_form and alarm:
            self.alarm_title_edit.setText(alarm["title"])
            remaining = self._alarm_remaining(alarm)
            self.alarm_dh.set_value(min(99, remaining // 3600))
            self.alarm_dm.set_value((remaining % 3600) // 60)
            self.alarm_ds.set_value(remaining % 60)
        elif load_form and not alarm:
            self.alarm_title_edit.clear()
            self.alarm_dh.set_value(0)
            self.alarm_dm.set_value(1)
            self.alarm_ds.set_value(0)
        for drum in (self.alarm_dh, self.alarm_dm, self.alarm_ds):
            drum.locked = alarm is not None
        self.alarm_title_edit.setEnabled(alarm is None)
        self._refresh_alarm_list()
        self.update_alarm_ui()
        self.s.setValue("selected_alarm_id", self.selected_alarm_id or "")
        self._sync_shared_alarms()
        return True

    def on_alarm_list_selection_changed(self, current, _previous):
        if not current:
            return
        alarm_id = str(current.data(Qt.UserRole) or "")
        if alarm_id == "__new_reminder__":
            if self.selected_alarm_id is not None:
                self.select_alarm(None, load_form=True)
        elif alarm_id and alarm_id != self.selected_alarm_id:
            self.select_alarm(alarm_id, load_form=True)

    def alarm_total_from_drums(self):
        return (self.alarm_dh.value * 3600
                + self.alarm_dm.value * 60
                + self.alarm_ds.value)

    def add_alarm_from_form(self):
        total = self.alarm_total_from_drums()
        if total < 1:
            self.alarm_selected_label.setText(t("alarm_seconds"))
            return False
        title = self.alarm_title_edit.text().strip()[:80]
        if not title:
            title = t("alarm_name_default", number=len(self.alarms) + 1)
        return self.start_alarm(total, title)

    def restore_alarm(self):
        self.alarms = []
        raw = self.s.value("alarms_json", "")
        if raw:
            try:
                stored = json.loads(str(raw))
                if isinstance(stored, list):
                    for row in stored[:50]:
                        if not isinstance(row, dict):
                            continue
                        state = str(row.get("state", "ready"))
                        if state not in ("ready", "running", "paused", "ringing"):
                            state = "ready"
                        duration = max(1, min(359999, int(row.get("duration", 60) or 60)))
                        remaining = max(0, min(359999, int(row.get("remaining", duration) or 0)))
                        end_epoch = float(row.get("end_epoch", 0) or 0)
                        if state == "running" and end_epoch <= time.time():
                            state = "ringing"
                            remaining = 0
                        self.alarms.append({
                            "id": str(row.get("id") or secrets.token_hex(4))[:32],
                            "title": str(row.get("title", ""))[:80],
                            "duration": duration,
                            "remaining": remaining if state != "running" else max(0, math.ceil(end_epoch - time.time())),
                            "end_epoch": end_epoch if state == "running" else 0.0,
                            "state": state
                        })
            except Exception as exc:
                _power_debug(f"Alarm list restore failed: {exc!r}")
                self.alarms = []

        # One-time migration from the old single-alarm settings.
        if not self.alarms and self.s.contains("alarm_active"):
            try:
                active = self.s.value("alarm_active", False, type=bool)
                paused = self.s.value("alarm_paused", False, type=bool)
                ringing = self.s.value("alarm_ringing", False, type=bool)
                remaining = max(0, int(self.s.value("alarm_remaining", 60) or 0))
                end_epoch = float(self.s.value("alarm_end_epoch", 0) or 0)
                title = str(self.s.value("alarm_title", "") or "")[:80]
                if active or paused or ringing or title:
                    state = "ringing" if ringing else "paused" if paused else "running" if active else "ready"
                    duration = max(1, remaining or 60)
                    if state == "running" and end_epoch <= time.time():
                        state, remaining = "ringing", 0
                    self.alarms.append({
                        "id": "legacy-alarm", "title": title or t("alarm_name_default", number=1),
                        "duration": duration, "remaining": remaining,
                        "end_epoch": end_epoch if state == "running" else 0.0, "state": state
                    })
            except Exception as exc:
                _power_debug(f"Legacy alarm migration failed: {exc!r}")

        saved_id = str(self.s.value("selected_alarm_id", "") or "")
        self.selected_alarm_id = saved_id if any(a["id"] == saved_id for a in self.alarms) else (
            self.alarms[0]["id"] if self.alarms else None
        )
        self.select_alarm(self.selected_alarm_id, load_form=True)
        if any(a["state"] == "running" for a in self.alarms):
            self.alarm_timer.start()
        self._sync_alarm_power_request()
        self._sync_alarm_sound()
        self.update_alarm_ui()
        self.save_alarm_state()

    def update_alarm_ui(self):
        if not hasattr(self, "alarm_dh"):
            return
        alarm = self._selected_alarm()
        if not alarm:
            self.alarm_selected_label.setText(t("alarm_new"))
            self.alarm_start_btn.setText(t("alarm_start"))
            self.alarm_start_btn.setEnabled(False)
            self.alarm_add_btn.setEnabled(True)
            self.alarm_title_edit.setEnabled(True)
            for drum in (self.alarm_dh, self.alarm_dm, self.alarm_ds):
                drum.locked = False
            self.alarm_snooze_btn.setVisible(False)
            self.alarm_stop_btn.setVisible(False)
            self.alarm_delete_btn.setEnabled(False)
            self._refresh_alarm_list()
            self._sync_shared_alarms()
            return

        remaining = self._alarm_remaining(alarm)
        # The rotary drums themselves are the live countdown display.
        self.alarm_dh.set_value(min(99, remaining // 3600), animate=True)
        self.alarm_dm.set_value((remaining % 3600) // 60, animate=True)
        self.alarm_ds.set_value(remaining % 60, animate=True)
        for drum in (self.alarm_dh, self.alarm_dm, self.alarm_ds):
            drum.locked = True
        self.alarm_title_edit.setEnabled(False)
        self.alarm_add_btn.setEnabled(False)
        self.alarm_selected_label.setText(alarm["title"] or t("alarm_placeholder"))
        state = alarm["state"]
        if state == "ringing":
            self.alarm_start_btn.setText(t("alarm_dismiss"))
        elif state == "running":
            self.alarm_start_btn.setText(t("alarm_pause"))
        elif state == "paused":
            self.alarm_start_btn.setText(t("alarm_resume"))
        else:
            self.alarm_start_btn.setText(t("alarm_start"))
        self.alarm_start_btn.setEnabled(True)
        self.alarm_snooze_btn.setVisible(state == "ringing")
        self.alarm_stop_btn.setVisible(state in ("running", "paused", "ringing"))
        self.alarm_delete_btn.setEnabled(True)
        self._refresh_alarm_list()
        self._sync_shared_alarms()

    def toggle_alarm(self):
        alarm = self._selected_alarm()
        if not alarm:
            return
        state = alarm["state"]
        if state == "running":
            self.pause_alarm()
        elif state == "paused":
            self.resume_alarm()
        elif state == "ringing":
            self.stop_alarm()
        else:
            self._start_selected_alarm()

    def _start_selected_alarm(self):
        alarm = self._selected_alarm()
        if not alarm:
            return
        remaining = max(1, int(alarm.get("remaining", alarm["duration"]) or alarm["duration"]))
        alarm["remaining"] = remaining
        alarm["end_epoch"] = time.time() + remaining
        alarm["state"] = "running"
        self.alarm_timer.start()
        self._sync_alarm_power_request()
        self.save_alarm_state()
        self.update_alarm_ui()

    def start_alarm(self, total=None, title=None):
        total = self.alarm_total_from_drums() if total is None else int(total)
        if total < 1:
            self.alarm_selected_label.setText(t("alarm_seconds"))
            return False
        label = (self.alarm_title_edit.text() if title is None else str(title))[:80].strip()
        if not label:
            label = t("alarm_name_default", number=len(self.alarms) + 1)
        alarm = {
            "id": secrets.token_hex(6),
            "title": label,
            "duration": total,
            "remaining": total,
            "end_epoch": time.time() + total,
            "state": "running"
        }
        self.alarms.append(alarm)
        self.selected_alarm_id = alarm["id"]
        self.alarm_title_edit.setText(label)
        self.alarm_timer.start()
        self._sync_alarm_power_request()
        self._refresh_alarm_list()
        self.save_alarm_state()
        self.update_alarm_ui()
        return True

    def pause_alarm(self):
        alarm = self._selected_alarm()
        if not alarm or alarm["state"] != "running":
            return
        alarm["remaining"] = self._alarm_remaining(alarm)
        alarm["end_epoch"] = 0.0
        if alarm["remaining"] <= 0:
            self.trigger_alarm(alarm)
            self.save_alarm_state()
            self.update_alarm_ui()
            return
        alarm["state"] = "paused"
        if not any(a["state"] == "running" for a in self.alarms):
            self.alarm_timer.stop()
        self._sync_alarm_power_request()
        self.save_alarm_state()
        self.update_alarm_ui()

    def resume_alarm(self):
        alarm = self._selected_alarm()
        if not alarm or alarm["state"] != "paused":
            return
        remaining = max(1, int(alarm.get("remaining", 0) or 0))
        alarm["end_epoch"] = time.time() + remaining
        alarm["state"] = "running"
        self.alarm_timer.start()
        self._sync_alarm_power_request()
        self.save_alarm_state()
        self.update_alarm_ui()

    def stop_alarm(self):
        alarm = self._selected_alarm()
        if not alarm:
            return
        alarm["state"] = "ready"
        alarm["remaining"] = alarm["duration"]
        alarm["end_epoch"] = 0.0
        if not any(a["state"] == "running" for a in self.alarms):
            self.alarm_timer.stop()
        self._sync_alarm_power_request()
        self._sync_alarm_sound()
        self.save_alarm_state()
        self.update_alarm_ui()

    def snooze_alarm(self):
        alarm = self._selected_alarm()
        if not alarm or alarm["state"] != "ringing":
            return
        alarm["remaining"] = 5 * 60
        alarm["end_epoch"] = time.time() + alarm["remaining"]
        alarm["state"] = "running"
        self.alarm_timer.start()
        self._sync_alarm_power_request()
        self._sync_alarm_sound()
        self.save_alarm_state()
        self.update_alarm_ui()

    def delete_selected_alarm(self):
        alarm = self._selected_alarm()
        if not alarm:
            return
        self.alarms = [a for a in self.alarms if a["id"] != alarm["id"]]
        self.selected_alarm_id = self.alarms[-1]["id"] if self.alarms else None
        if not any(a["state"] == "running" for a in self.alarms):
            self.alarm_timer.stop()
        self._sync_alarm_power_request()
        self._sync_alarm_sound()
        self.select_alarm(self.selected_alarm_id, load_form=True)
        self.save_alarm_state()
        self.update_alarm_ui()

    def remote_alarm_select(self, alarm_id):
        self.select_alarm(alarm_id, load_form=True)

    def trigger_alarm(self, alarm):
        alarm["state"] = "ringing"
        alarm["remaining"] = 0
        alarm["end_epoch"] = 0.0
        self._sync_alarm_power_request()
        self._sync_alarm_sound()
        title = alarm["title"] or t("page_alarm")
        self.tray.showMessage(APP, f"{title} — {t('alarm_ringing')}",
                              QSystemTrayIcon.Critical, 10000)
        # Select the reminder that just expired so its zeroed rotary drums are shown,
        # even when another reminder was selected previously.
        self.select_alarm(alarm["id"], load_form=True)
        self.bring_front()
        self.show_page(1)

    def alarm_tick(self):
        changed = False
        now = time.time()
        for alarm in self.alarms:
            if alarm["state"] != "running":
                continue
            remaining = max(0, math.ceil(float(alarm["end_epoch"]) - now))
            alarm["remaining"] = remaining
            if remaining <= 0:
                self.trigger_alarm(alarm)
                changed = True
        if not any(a["state"] == "running" for a in self.alarms):
            self.alarm_timer.stop()
        if changed:
            self.save_alarm_state()
        else:
            self._sync_shared_alarms()
        self.update_alarm_ui()

    def stop_all_alarms(self):
        self.alarm_timer.stop()
        self.stop_alarm_sound()
        for alarm in self.alarms:
            alarm["state"] = "ready"
            alarm["remaining"] = alarm["duration"]
            alarm["end_epoch"] = 0.0
        self._sync_alarm_power_request()
        self.save_alarm_state()
        self.update_alarm_ui()

    def set_action(self, a):
        if a in ACTIONS:
            self.action = a
            self.s.setValue("action", a)
            self.refresh_pills()

    def pick_action(self):
        if self.running:
            return
        menu = QMenu(self)
        for a in ACTIONS:
            act = QAction(t("act_" + a), self)
            act.setCheckable(True)
            act.setChecked(a == self.action)
            act.triggered.connect(lambda _=False, x=a: self.set_action(x))
            menu.addAction(act)
        menu.exec(self.act_pill.mapToGlobal(self.act_pill.rect().bottomLeft()))

    def _apply_mode(self, mode):
        self.mode = mode
        self.dh.set_max(99 if mode == "dur" else 23)
        self.refresh_pills()

    def toggle_mode(self):
        if self.running:
            return
        if self.mode == "dur":
            self.dur_saved = (self.dh.value, self.dm.value, self.ds.value)
            self._apply_mode("clk")
            n = datetime.now() + timedelta(minutes=30)
            self.dh.set_value(n.hour)
            self.dm.set_value(n.minute)
            self.ds.set_value(0)
        else:
            self._apply_mode("dur")
            h, m, s = self.dur_saved
            self.dh.set_value(h)
            self.dm.set_value(m)
            self.ds.set_value(s)

    def lock_ui(self, on):
        for d in (self.dh, self.dm, self.ds):
            d.locked = on
        self.act_pill.set_on(not on)
        self.mode_pill.set_on(not on)
        self.btn.set_mode("stop" if on else "play")

    # ---- tepsi
    def setup_tray(self):
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip(APP)
        menu = QMenu()
        items = [(t("m_show"), self.toggle_visible), (t("m_phone"), self.show_qr),
                 (t("m_plus"), lambda: self.extend(900)), (t("m_cancel"), self.cancel),
                 (t("m_settings"), self.show_settings)]
        if COFFEE_URL.startswith("https://"):
            items.append((t("coffee_tip"), self.open_coffee))
        for i, (label, fn) in enumerate(items):
            act = QAction(label, self)
            act.triggered.connect(lambda _=False, f=fn: f())
            menu.addAction(act)
            if i == 1:
                menu.addSeparator()
        menu.addSeparator()
        q = QAction(t("m_quit"), self)
        q.triggered.connect(self.quit_app)
        menu.addAction(q)
        self._upd_url = ""
        self._upd_action = QAction("", self)
        self._upd_action.setVisible(False)
        self._upd_action.triggered.connect(
            lambda: QDesktopServices.openUrl(QUrl(self._upd_url)) if self._upd_url.startswith("https://") else None)
        menu.insertAction(menu.actions()[-1], self._upd_action)
        self._menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.toggle_visible() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def toggle_visible(self):
        self.hide() if self.isVisible() else self.bring_front()

    def bring_front(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def show_qr(self):
        if not self.url:
            return
        if self.qr is None:
            self.qr = QRDialog(self.url, self.port, self.icon)
        self.qr.refresh()
        self.qr.show()
        self.qr.raise_()
        self.qr.activateWindow()

    def show_settings(self):
        self.settings_dlg = SettingsDialog(self)
        self.settings_dlg.show()
        self.settings_dlg.raise_()
        self.settings_dlg.activateWindow()

    # ---- kahve + ekran + güncelleme
    def open_coffee(self):
        if COFFEE_URL.startswith("https://"):
            QDesktopServices.openUrl(QUrl(COFFEE_URL))

    def set_screen_button_state(self, is_off):
        self.screen_is_off = bool(is_off)
        self.screen_btn.set_mode("screen_on" if self.screen_is_off else "screen_off")
        self.screen_btn.setToolTip(t("wake_screen") if self.screen_is_off else t("screen_off_now"))

    def toggle_screen(self):
        if self.screen_is_off:
            self.wake_screen()
        else:
            self.screen_off_now()

    def wake_screen(self):
        count = monitor_on()
        SHARED.set_screen_status("wake", count)
        self.set_screen_button_state(False)
        if count <= 0:
            self.tray.showMessage(APP, t("screen_wake_failed"),
                                  QSystemTrayIcon.Warning, 5000)
        else:
            self.tray.showMessage(APP, t("screen_wake_sent", count=count),
                                  QSystemTrayIcon.Information, 3000)

    def screen_off_now(self):
        count = monitor_off()
        SHARED.set_screen_status("off", count)
        if count <= 0:
            self.set_screen_button_state(False)
            self.tray.showMessage(APP, t("screen_off_failed"),
                                  QSystemTrayIcon.Warning, 5000)
        else:
            self.set_screen_button_state(True)
            self.tray.showMessage(APP, t("screen_off_sent", count=count),
                                  QSystemTrayIcon.Information, 3000)

    def mouse_move(self, dx, dy):
        if not IS_WIN or (not dx and not dy):
            return
        try:
            ctypes.windll.user32.mouse_event(0x0001, dx, dy, 0, 0)
        except Exception:
            pass

    def mouse_click(self, button):
        if not IS_WIN:
            return
        flags = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010)}
        pair = flags.get(button)
        if pair:
            try:
                ctypes.windll.user32.mouse_event(pair[0], 0, 0, 0, 0)
                ctypes.windll.user32.mouse_event(pair[1], 0, 0, 0, 0)
            except Exception:
                pass

    def mouse_button(self, button, down):
        if not IS_WIN:
            return
        flags = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010)}
        pair = flags.get(button)
        if not pair:
            return
        if down:
            if button not in self._mouse_button_times:
                try:
                    ctypes.windll.user32.mouse_event(pair[0], 0, 0, 0, 0)
                except Exception:
                    return
            stamp = time.monotonic()
            self._mouse_button_times[button] = stamp
            QTimer.singleShot(7000, lambda b=button, ts=stamp: self._expire_mouse_button(b, ts))
        else:
            was_down = button in self._mouse_button_times
            self._mouse_button_times.pop(button, None)
            if was_down:
                try:
                    ctypes.windll.user32.mouse_event(pair[1], 0, 0, 0, 0)
                except Exception:
                    pass

    def _expire_mouse_button(self, button, stamp):
        last = self._mouse_button_times.get(button)
        if last == stamp and time.monotonic() - stamp >= 6.5:
            self.mouse_button(button, False)

    def mouse_scroll(self, delta):
        if not IS_WIN or not delta:
            return
        try:
            ctypes.windll.user32.mouse_event(0x0800, 0, 0, delta, 0)
        except Exception:
            pass

    @staticmethod
    def _keyboard_chord(vk, ctrl=False, alt=False, shift=False, win=False):
        modifiers = [(0x11, ctrl), (0x12, alt), (0x10, shift), (0x5B, win)]
        events = []
        active = [key for key, enabled in modifiers if enabled]
        events.extend((key, 0, 0) for key in active)
        events.extend(((vk, 0, 0), (vk, 0, 0x0002)))  # key down, key up
        events.extend((key, 0, 0x0002) for key in reversed(active))
        return events

    def keyboard_text(self, text, ctrl=False, alt=False, shift=False, win=False):
        if not IS_WIN or not text:            return
        events = []
        unicode_mode = not (ctrl or alt or shift or win)
        user32 = ctypes.windll.user32
        try:
            vk_scan = user32.VkKeyScanW
            vk_scan.argtypes = [ctypes.c_wchar]
            vk_scan.restype = ctypes.c_short
        except Exception:
            vk_scan = None
        for char in text[:512]:
            if unicode_mode:
                encoded = char.encode("utf-16-le", errors="surrogatepass")
                for i in range(0, len(encoded), 2):
                    unit = int.from_bytes(encoded[i:i + 2], "little")
                    events.extend(((0, unit, 0x0004), (0, unit, 0x0006)))  # KEYEVENTF_UNICODE down/up
                continue
            try:
                if ord(char) > 0xFFFF:
                    scan = -1
                else:
                    scan = int(vk_scan(char)) if vk_scan is not None else -1
            except Exception:
                scan = -1
            if scan == -1:
                encoded = char.encode("utf-16-le", errors="surrogatepass")
                for i in range(0, len(encoded), 2):
                    unit = int.from_bytes(encoded[i:i + 2], "little")
                    events.extend(((0, unit, 0x0004), (0, unit, 0x0006)))
                continue
            vk, state = scan & 0xFF, (scan >> 8) & 0xFF
            events.extend(self._keyboard_chord(vk, ctrl or bool(state & 0x02),
                                               alt or bool(state & 0x04), shift or bool(state & 0x01), win))
        send_windows_keyboard_events(events)

    def keyboard_key(self, key, repeat=1, ctrl=False, alt=False, shift=False, win=False):
        if not IS_WIN:
            return
        key_map = {
            "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "escape": 0x1B, "space": 0x20,
            "pageup": 0x21, "pagedown": 0x22, "end": 0x23, "home": 0x24,
            "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
            "insert": 0x2D, "delete": 0x2E,
        }
        key_map.update({f"f{i}": 0x70 + i - 1 for i in range(1, 13)})
        vk = key_map.get(key)
        if vk is None:
            return
        events = []
        for _ in range(max(1, min(30, int(repeat)))):
            events.extend(self._keyboard_chord(vk, ctrl, alt, shift, win))
        send_windows_keyboard_events(events)

    def on_update(self, ver, url):
        self._upd_url = url
        self._upd_action.setText(t("upd_avail", v=ver))
        self._upd_action.setVisible(True)
        self.tray.showMessage(APP, t("upd_avail", v=ver), QSystemTrayIcon.Information, 6000)

    # ---- telefon komutları
    def remote_start(self, total, action):
        if self.running:
            self.cancel()
        if self.mode != "dur":
            self._apply_mode("dur")
        self.set_action(action)
        self.dh.set_value(total // 3600)
        self.dm.set_value((total % 3600) // 60)
        self.ds.set_value(total % 60)
        self.begin(total)

    def remote_alarm_start(self, total, title):
        self.show_page(1)
        self.start_alarm(total, title)

    # ---- mantık
    def compute_total(self):
        h, m, s = self.dh.value, self.dm.value, self.ds.value
        if self.mode == "dur":
            return h * 3600 + m * 60 + s
        now = datetime.now()
        tgt = now.replace(hour=h, minute=m, second=s, microsecond=0)
        if tgt <= now:
            tgt += timedelta(days=1)
        return max(1, math.ceil((tgt - now).total_seconds()))

    def toggle(self):
        self.cancel() if self.running else self.start()

    def start(self):
        total = self.compute_total()
        if total > 0:
            self.begin(total)

    def arm_os_timer(self, rem):
        run_cmd(["shutdown", "/a"])
        if self.run_action in ("shutdown", "restart"):
            args = ["shutdown", "/s" if self.run_action == "shutdown" else "/r", "/t", str(max(1, int(rem)))]
            if self.force:
                args.append("/f")
            run_cmd(args)

    def begin(self, total):
        self.run_id += 1
        self.saved = (self.dh.value, self.dm.value, self.ds.value)
        self.saved_mode = self.mode
        self.run_action = self.action
        self.end_epoch = time.time() + total
        self.fired = self.warned = self.screen_done = False
        self.arm_os_timer(total)
        SHARED.set(True, self.end_epoch, self.run_action)
        self.running = True
        self.update_quick_page()
        self.lock_ui(True)
        self.timer.start()
        self.tick(first=True)

    def finish_ui(self):
        SHARED.set(False)
        self.running = False
        self.update_quick_page()
        if self.mode != self.saved_mode:
            self._apply_mode(self.saved_mode)
        for d, v in zip((self.dh, self.dm, self.ds), self.saved):
            d.set_value(v)
        self.lock_ui(False)
        self.tray.setToolTip(APP)

    def cancel(self):
        if not self.running:
            return
        run_cmd(["shutdown", "/a"])
        self.timer.stop()
        self.end_fade(True)
        if self.screen_done:
            monitor_on()
            self.set_screen_button_state(False)
        self.finish_ui()

    def extend(self, secs):
        if not self.running or self.fired:
            return
        self.end_epoch += secs
        self.arm_os_timer(self.end_epoch - time.time())
        SHARED.set(True, self.end_epoch, self.run_action)
        self.warned = False
        self.tick()

    # ---- ses kısma
    def end_fade(self, restore):
        if self.fade_orig is None:
            return
        if restore:
            VOL.set(self.fade_orig)
        self.fade_orig = None
        self.s.remove("pending_volume")
        runonce_clear()

    def apply_fade(self, remf):
        fs = self.fade_min * 60
        if fs <= 0 or not Volume.available() or self.run_action not in FADE_ACTIONS:
            return
        if remf > fs:
            if self.fade_orig is not None:
                self.end_fade(True)
            return
        if self.fade_orig is None:
            cur = VOL.get()
            if cur is None:
                return
            self.fade_orig = cur
            self.s.setValue("pending_volume", cur)
            if self.run_action in ("shutdown", "restart", "logoff"):
                runonce_set(cur)
        VOL.set(self.fade_orig * max(0.0, remf) / fs)

    def restore_pending(self):
        v = self.s.value("pending_volume")
        if v is not None and not self.running:
            try:
                VOL.set(float(v))
            except Exception:
                pass
            self.fade_orig = None
            self.s.remove("pending_volume")
            runonce_clear()

    def watchdog(self):
        now = time.time()
        gap = now - self._last_wd
        self._last_wd = now
        # Physical or phone mouse/keyboard input should release Screen Off's
        # temporary keep-awake request and restore normal Windows power policy.
        if _SCREEN_OFF_HOLD_ACTIVE and _SCREEN_OFF_LAST_INPUT is not None:
            current_input = _last_input_tick()
            if current_input is not None and current_input != _SCREEN_OFF_LAST_INPUT:
                monitor_on()
                self.set_screen_button_state(False)
        if gap > 15:                         # uyku / hazırda beklemeden döndük
            if self.screen_is_off:
                monitor_on()
                self.set_screen_button_state(False)
            if self.running and not self.fired:
                self.tick()
            elif self.fade_orig is not None:
                self.end_fade(True)

    def restore_if_awake(self):
        if not self.running or self.fired:
            if self.fade_orig is not None:
                self.end_fade(True)

    # ---- geri sayım
    def tick(self, first=False):
        remf = self.end_epoch - time.time()
        rem = max(0, math.ceil(remf))
        anim = not first
        self.dh.set_value(rem // 3600, anim)
        self.dm.set_value((rem % 3600) // 60, anim)
        self.ds.set_value(rem % 60, anim)
        tm = f"{rem // 3600:02d}:{(rem % 3600) // 60:02d}:{rem % 60:02d}"
        self.tray.setToolTip(t("tip_run", action=t("act_" + self.run_action), time=tm))
        if rem <= 60 and not self.warned:
            self.warned = True
            self.tray.showMessage(APP, t("warn_1min", action=t("act_" + self.run_action)),
                                  QSystemTrayIcon.Warning, 5000)
        self.apply_fade(remf)
        so = self.screen_min * 60
        if so > 0 and rem <= so and not self.screen_done and self.run_action != "lock":
            self.screen_done = True
            if monitor_off() > 0:
                self.set_screen_button_state(True)
            else:
                self.set_screen_button_state(False)
                self.tray.showMessage(APP, t("screen_off_failed"),
                                      QSystemTrayIcon.Warning, 5000)
        if rem <= 0 and not self.fired:
            self.fire()

    def fire(self):
        self.fired = True
        self.timer.stop()
        # The scheduled power action must run normally; the keep-awake request
        # only exists to protect the screen-off interval before the action.
        release_system_awake_request()
        a = self.run_action
        if a in ("shutdown", "restart"):
            return                           # işi Windows'un zamanlayıcısı yapıyor
        if a == "sleep":
            run_cmd(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], wait=False)
        elif a == "hibernate":
            run_cmd(["shutdown", "/h"], wait=False)
        elif a == "lock":
            run_cmd(["rundll32.exe", "user32.dll,LockWorkStation"], wait=False)
        elif a == "logoff":
            run_cmd(["shutdown", "/l"], wait=False)
        if a in ("sleep", "hibernate"):
            QTimer.singleShot(20000, self.restore_if_awake)
        rid = self.run_id
        QTimer.singleShot(1500, lambda: self.finish_ui() if rid == self.run_id and self.fired else None)

    def quit_app(self):
        monitor_on()
        self.set_screen_button_state(False)
        self.stop_all_alarms()
        if self.running:
            run_cmd(["shutdown", "/a"])
        for button in tuple(self._mouse_button_times):
            self.mouse_button(button, False)
        self.end_fade(True)
        QApplication.quit()

    # ---- pencere
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(BORDER, 1))
        p.setBrush(PANEL)
        p.drawRoundedRect(r, 14, 14)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _):
        if self._drag is not None:
            self.s.setValue("pos", self.pos())
        self._drag = None

    def closeEvent(self, e):
        e.ignore()
        self.hide()


# ---------------------------------------------------------------- güncelleme denetimi
def check_updates(bridge):
    """latest.json: {"version": "1.2", "url": "https://..."}. Hiçbir kullanıcı verisi gönderilmez."""
    def run():
        try:
            if not UPDATE_URL.startswith("https://"):
                return
            with urllib.request.urlopen(UPDATE_URL, timeout=6) as r:
                d = json.loads(r.read(4096).decode("utf-8"))
            ver, url = str(d.get("version", "")), str(d.get("url", ""))

            def tup(v):
                return tuple(int(x) for x in re.findall(r"\d+", v)[:3])
            if ver and url.startswith("https://") and tup(ver) > tup(VERSION):
                bridge.update_found.emit(ver, url)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


# ---------------------------------------------------------------- giriş
def headless_restore():
    """Oturum açılışında RunOnce ile çağrılır: sesi eski seviyesine getirir ve çıkar."""
    try:
        v = float(sys.argv[sys.argv.index("--restore-volume") + 1])
    except Exception:
        return
    vol = Volume()
    for _ in range(15):
        if vol.set(v):
            break
        time.sleep(2)
    try:
        QSettings(APP, APP).remove("pending_volume")
    except Exception:
        pass


def main():
    global TICK, LANG, ICON_PNG, ICON_512_PNG
    if "--restore-volume" in sys.argv:
        headless_restore()
        return
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.aboutToQuit.connect(release_system_awake_request)
    app.aboutToQuit.connect(release_alarm_awake_request)
    hidden = "--hidden" in sys.argv

    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        if not hidden:
            sock.write(b"show")
            sock.waitForBytesWritten(300)
        return
    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    s = QSettings(APP, APP)
    pref = s.value("lang", "auto")
    if pref in STR:
        LANG = pref
    else:
        sysl = QLocale.system().language()
        LANG = ("tr" if sysl == QLocale.Turkish else "nl" if sysl == QLocale.Dutch
                else "fr" if sysl == QLocale.French else "en")

    TICK = Tick()
    ICON_PNG = png_bytes(make_logo_image(192))
    ICON_512_PNG = png_bytes(make_logo_image(512))
    w = Main()
    server.newConnection.connect(lambda: (server.nextPendingConnection(), w.bring_front()))

    bridge = Bridge()
    try:
        srv, token = start_server(bridge, s)
        w.port = srv.server_address[1]
        w.url = f"http://{local_ip()}:{w.port}/{token}/"
        bridge.start_req.connect(w.remote_start)
        bridge.cancel_req.connect(w.cancel)
        bridge.extend_req.connect(w.extend)
        bridge.wake_req.connect(w.wake_screen)
        bridge.screenoff_req.connect(w.screen_off_now)
        bridge.mouse_move.connect(w.mouse_move)
        bridge.mouse_click.connect(w.mouse_click)
        bridge.mouse_button.connect(w.mouse_button)
        bridge.mouse_scroll.connect(w.mouse_scroll)
        bridge.keyboard_text.connect(w.keyboard_text)
        bridge.keyboard_key.connect(w.keyboard_key)
        bridge.alarm_start_req.connect(w.remote_alarm_start)
        bridge.alarm_select_req.connect(w.remote_alarm_select)
        bridge.alarm_toggle_req.connect(w.toggle_alarm)
        bridge.alarm_stop_req.connect(w.stop_alarm)
        bridge.alarm_snooze_req.connect(w.snooze_alarm)
        bridge.update_found.connect(w.on_update)
    except Exception:
        pass
    if UPDATE_URL and s.value("check_updates", True, type=bool):
        check_updates(bridge)
    w.restore_pending()
    if not hidden:
        w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()