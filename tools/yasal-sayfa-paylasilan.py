# -*- coding: utf-8 -*-
"""Move the shared portfolio policy to the company site as a per-app page (2026-10-26, Addendum 90).

Apps: DogPulse, DoomScroll (same shared policy, same source files). Source: the shared policy that the Play listing links to, https://onourimpram.github.io/portfolio-41/privacy-policy
(EN) and privacy-policy.tr (TR), file docs/privacy-policy.md and docs/privacy-policy.tr.md of OnourImpram/portfolio-41 at commit
74b41b527b733b0d5989c7ffbb6ac75e1b36cb53. Copies: src/paylasilan-politika.en.md and .tr.md. The text is copied verbatim; the only
substitutions are the heading (page title names the app), the address (the files carry {{EMAIL}}, filled from src/content.json)
and markdown -> html. One section is added: "Data deletion" / "Veri silme" with id="data-deletion", made only of sentences already
on the sibling pages (CatPulse "controls").
Languages: EN and TR only. Visibility: the template carries noindex; /legal/ and /yasal/ stay out of the sitemap.
Run:  python tools/yasal-sayfa-paylasilan.py          (writes the two pages)
      python tools/yasal-sayfa-paylasilan.py --check  (rc=1 if stale or missing)
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUGS = {"dogpulse": "DogPulse", "doomscroll": "DoomScroll"}
TEMPLATE = {"en": ROOT / "docs" / "legal" / "managergym" / "index.html", "tr": ROOT / "docs" / "tr" / "yasal" / "managergym" / "index.html"}
SRC = {"en": ROOT / "src" / "paylasilan-politika.en.md", "tr": ROOT / "src" / "paylasilan-politika.tr.md"}
EMAIL = json.loads((ROOT / "src" / "content.json").read_text(encoding="utf-8"))["site"]["email"]
DEL_HEAD = {"en": "Data deletion", "tr": "Veri silme"}
# Verbatim from the CatPulse entry of src/app-privacy.json ("controls"), the same family of apps (backup, restore, reset in Settings).
DEL_TEXT = {
    "en": "You can export, restore or permanently delete your local records from Settings. Deleting local records does not remove records held by RevenueCat, Google Play, Sentry or Google AdMob; to ask about those records, email us.",
    "tr": "Yerel kayıtlarınızı Ayarlar'dan dışa aktarabilir, geri yükleyebilir veya kalıcı olarak silebilirsiniz. Yerel kayıtları silmek RevenueCat, Google Play, Sentry veya Google AdMob'da tutulan kayıtları silmez; bu kayıtlarla ilgili talepleriniz için bize e-posta gönderin.",
}
# DoomScroll (live vc8, read statically from the Play-generated universal APK, 2026-10-26): Settings has "Reset All Data" (confirm text "This will
# permanently delete all data"); the Export/Import rows are gone (settings.tsx comment HUKUM M2). So no export/restore claim. The first sentence
# in each language is NEW (reader list); the second is verbatim from the sibling pages (tinybroadcast, managergym).
DEL_OVERRIDE = {
    # DogPulse also has store records outside Google Play (2026-12-23).
    "dogpulse": {
        "en": "You can export, restore or permanently delete your local records from Settings. Deleting local records does not remove records held by RevenueCat, your app store, Sentry or Google AdMob; to ask about those records, email us.",
        "tr": "Yerel kayıtlarınızı Ayarlar'dan dışa aktarabilir, geri yükleyebilir veya kalıcı olarak silebilirsiniz. Yerel kayıtları silmek RevenueCat'te, uygulama mağazanızda, Sentry'de veya Google AdMob'da tutulan kayıtları silmez; bu kayıtlarla ilgili talepleriniz için bize e-posta gönderin.",
    },
    "doomscroll": {
        "en": "You can permanently delete your local records and settings from Settings. Purchase records stay with your app store and RevenueCat; to ask about those records, email us.",
        "tr": "Yerel kayıtlarınızı ve ayarlarınızı Ayarlar'dan kalıcı olarak silebilirsiniz. Satın alma kayıtları uygulama mağazanızda ve RevenueCat'te kalır; bu kayıtlarla ilgili talepleriniz için bize e-posta gönderin.",
    }
}
# Effective date of the page, per app (Addendum 134 item 3 for DogPulse, Addendum 140 item 1 for DoomScroll, 2026-10-27): both apps' new releases
# take effect on 27 October 2026, so their pages say so; the shared source copy keeps 2026-10-26. One exact substitution per language, asserted.
EFFECTIVE = {
    "dogpulse": {
        "en": ("Effective 2026-10-26.", "Effective 23 December 2026."),
        "tr": ("Yürürlük tarihi 2026-10-26.", "Yürürlük tarihi 23 Aralık 2026."),
    },
    "doomscroll": {
        "en": ("Effective 2026-10-26.", "Effective 23 December 2026."),
        "tr": ("Yürürlük tarihi 2026-10-26.", "Yürürlük tarihi 23 Aralık 2026."),
    },
}
# Which kind of ads the app requests, per app (Addendum 137 item 2, 2026-10-27). The shared source copy lists six apps as "non-personalised only";
# that is no longer true for DogPulse and CatPulse, and DoomScroll's live and upgrade builds differ, so each page now states only its own app.
# The three npa sentences of the source (the two bullets under "Sent to Google AdMob" and the "Right to withdraw consent" sentence) are
# replaced per page; every other line of the copy is kept. Exact line prefixes are asserted once per language.
#  - DogPulse: the same consent paragraph src/build.py ads_section renders for the other AdMob apps (verbatim; true for the live build and
#    the candidate: ads may be personalised, in the EEA, UK and Switzerland the consent form asks first).
#  - DoomScroll: true for both builds. Live vc8 (rewarded request with requestNonPersonalizedAdsOnly: true, ads.ts:191 at e854b4f where
#    versionCode became 8, ads.ts:226 at e2f7efb, the last commit with the key) and the upgrade tip 2dd8ef3e (request without options,
#    ads.ts:277, comment :274-276) differ, so the page says what holds for both: personalised ads only when Google's consent status allows
#    it; the consent form is shown first (ads.ts:96-97 at e854b4f, :142-143 at the tip); one optional rewarded ad on the game-over screen
#    (SessionSummaryScreen.tsx:62,128), no banner (AdBanner.tsx:15).
#    2026-12-23: the next build (12040ea) adds a banner on the main menu and in Settings, none during a run (app/(tabs)/index.tsx,
#    app/(tabs)/settings.tsx), so the page names both formats in words that hold for the live build too.
BUILD_CONSENT = {
    "en": ("If you are in the European Economic Area, the United Kingdom or Switzerland, the app first shows Google’s consent form (User Messaging Platform) and requests ads only when Google’s consent status allows it. "
           "If you do not agree to personalised ads, Google can still show non personalised ads, which use the same technical data for delivery, frequency limits, reporting and fraud prevention but are not based on your past activity. "
           "Outside these regions ads may be personalised. You can reset or delete your advertising ID in Android settings."),
    "tr": ("Avrupa Ekonomik Alanı, Birleşik Krallık veya İsviçre’deyseniz uygulama önce Google’ın User Messaging Platform onay formunu gösterir ve reklamı yalnızca Google’ın onay durumu izin verdiğinde ister. "
           "Kişiselleştirilmiş reklamları kabul etmezseniz Google yine kişiselleştirilmemiş reklamlar gösterebilir; bunlar aynı teknik verileri gösterim, sıklık sınırı, raporlama ve sahtecilik önleme için kullanır ama geçmiş etkinliğinize dayanmaz. "
           "Bu bölgelerin dışında reklamlar kişiselleştirilebilir. Reklam kimliğinizi Android ayarlarından sıfırlayabilir veya silebilirsiniz."),
}
# DogPulse names both ad formats it shows (Addendum 181 item 2, 2026-11-01). Measured at marmara/main 7985b55: <AdBanner /> on the Home, Timeline and Learn
# screens and on article pages (app/(tabs)/index.tsx, timeline.tsx, learn.tsx, app/library/[id].tsx); one rewarded ad, started only by the button on the Care insights
# screen (app/insights.tsx, odulluReklamGoster; src/monetization/rewarded.ts: "if the user does not press, nothing is loaded and nothing is played"); the reward is the
# monthly view for that visit (insights_rewarded_cta, insights_rewarded_note); no interstitial. The live build vc34 carries the same rewarded strings (static scan of
# com.hezarfen.dogpulse-vc34.apk: insights_rewarded_cta and odulluReklamGoster in the bundle). The sentences are the CatPulse ones (src/app-privacy.json adsWhere), same screen, same flow.
DOGPULSE_FORMATS = {
    "en": ("The free version shows banner ads. On the Care insights screen you can also choose to watch one rewarded ad to preview the monthly view for that visit; "
           "nothing is loaded unless you tap that button."),
    "tr": ("Ücretsiz sürüm banner reklamlar gösterir. Bakım içgörüleri ekranında, o ziyaret için aylık görünümü önizlemek üzere ödüllü bir reklam izlemeyi de seçebilirsiniz; "
           "o düğmeye dokunmadıkça hiçbir şey yüklenmez."),
}
ADS_BULLET = {
    "dogpulse": {"en": "* **DogPulse: consent decides.** " + DOGPULSE_FORMATS["en"] + " " + BUILD_CONSENT["en"],
                 "tr": "* **DogPulse: onay belirler.** " + DOGPULSE_FORMATS["tr"] + " " + BUILD_CONSENT["tr"]},
    "doomscroll": {
        "en": ("* **DoomScroll.** DoomScroll offers an optional rewarded ad that you start yourself on the game-over screen to earn a hint. Depending on the app version, the free version can also show a banner ad on the main menu and in Settings. No banner is shown during a run. "
               "Personalised ads are requested only when Google’s consent status allows it. If you are in the European Economic Area, the United Kingdom or Switzerland, "
               "the app first shows Google’s consent form (User Messaging Platform)."),
        "tr": ("* **DoomScroll.** DoomScroll, oyun bitiş ekranında ipucu kazanmak için kendiniz başlattığınız, isteğe bağlı bir ödüllü reklam sunar. Uygulama sürümüne bağlı olarak ücretsiz sürüm ana menüde ve Ayarlar’da banner reklam da gösterebilir. Oyun sırasında banner gösterilmez. "
               "Kişiselleştirilmiş reklamlar yalnızca Google’ın onay durumu izin verdiğinde istenir. Avrupa Ekonomik Alanı, Birleşik Krallık veya İsviçre’deyseniz "
               "uygulama önce Google’ın User Messaging Platform onay formunu gösterir."),
    },
}
WITHDRAW = {
    "dogpulse": {"en": "You can review or change your choice later from the privacy options in the app.",
                 "tr": "Seçiminizi daha sonra uygulamadaki gizlilik seçeneklerinden gözden geçirebilir veya değiştirebilirsiniz."},
    "doomscroll": {"en": "In DoomScroll, personalised ads are requested only when Google’s consent status allows it.",
                   "tr": "DoomScroll’da kişiselleştirilmiş reklamlar yalnızca Google’ın onay durumu izin verdiğinde istenir."},
}
# DoomScroll only (2026-12-22): sentences of the shared copy that the DoomScroll code contradicts (e0a3316: AsyncStorage, no crash SDK,
# RevenueCat configured at start, privacy options in Settings). Exact text, each asserted once, so a changed source fails loudly.
FIXES = {"dogpulse": {
    "en": [('which buttons you tapped, in the last sixty seconds).', 'which buttons you tapped).', 1), ('### Sent to Sentry (only on crash)', '### Sent to Sentry', 1), ('We intentionally do **not** send your name, email, location, or anything you typed into the app. The breadcrumbs are scrubbed by a `beforeSend` filter that removes any free-text payloads.', 'The app does **not** add your name, email or location to a report.', 1), ('BlockZen and StroopSprint do not send crash reports to Sentry; their crash and performance data come from Android vitals in Google Play Console.', 'BlockZen and StroopSprint do not send crash reports to Sentry.', 2), ('Last updated 2026-10-26.', 'Last updated 2026-12-23.', 1),
        # 2026-12-23: DogPulse contacts RevenueCat at start and on every return to the foreground (e920f11 EntitlementContext.tsx:65,75), has no
        # "Diagnostics opt-out" setting and no in-app notice when the policy changes; "every Hezarfen app" uses SQLite is untrue for DoomScroll.
        # 2026-12-23: the app is also sold outside Google Play and the App Store, so receipt and refund name the store the reader used.
        ('* Your Google Play or App Store transaction receipt (', '* Your transaction receipt from the store you got the app from (', 1),
        ('the transaction id from your Google Play or App Store account so', 'the transaction id from your account in the store you got the app from so', 1),
        ('Every Hezarfen app uses an embedded SQLite database via', 'DogPulse uses an embedded SQLite database via', 1),
        ('### Sent to RevenueCat (only when you purchase a premium upgrade)', '### Sent to RevenueCat', 1),
        ('If you tap a buy button to upgrade to premium, RevenueCat handles', 'RevenueCat handles', 1),
        (' You can stop sending crash reports by enabling "Diagnostics opt-out" in Settings, where available.', '', 1),
        (' Material changes (any change that broadens what data we collect or who receives it) trigger an in-app notification on first launch after the change.', '', 1)],
    "tr": [('Çökmeye giden anonim kırıntılar (son altmış saniyede hangi ekranları', 'Çökmeye giden anonim kırıntılar (hangi ekranları', 1), ("veri bölgesindeki Sentry'e raporlar", "veri bölgesindeki Sentry'ye raporlar", 1), ("### Sentry'e gönderilir (yalnızca çökme durumunda)", "### Sentry'ye gönderilir", 1), ('Adınızı, e-postanızı, konumunuzu veya uygulamaya yazdığınız hiçbir şeyi bilinçli olarak **göndermeyiz**. Kırıntılar, serbest metin yüklerini kaldıran bir `beforeSend` filtresi tarafından temizlenir.', 'Uygulama rapora adınızı, e-postanızı veya konumunuzu **eklemez**.', 1), ("BlockZen ve StroopSprint, Sentry'ye çökme raporu göndermez; bu uygulamaların çökme ve performans verileri Google Play Console'daki Android vitals üzerinden gelir.", "BlockZen ve StroopSprint, Sentry'ye çökme raporu göndermez.", 2), ('Son güncelleme 2026-10-26.', 'Son güncelleme 2026-12-23.', 1),
        ('* Google Play veya App Store işlem makbuzunuz (', '* Uygulamayı aldığınız mağazadaki işlem makbuzunuz (', 1),
        ('Google Play veya App Store hesabınızdan işlem kimliğini', 'uygulamayı aldığınız mağazadaki hesabınızdan işlem kimliğini', 1),
        ('Her Hezarfen uygulaması, `expo-sqlite`', 'DogPulse, `expo-sqlite`', 1),
        ("### RevenueCat'e gönderilir (yalnızca premium yükseltme satın aldığınızda)", "### RevenueCat'e gönderilir", 1),
        ('Premium yükseltme için bir satın alma düğmesine dokunursanız RevenueCat fatura', 'RevenueCat fatura', 1),
        (' Mevcut olduğunda Ayarlar\'daki "Tanılama dışı bırakma" seçeneğini etkinleştirerek çökme raporlarını göndermeyi durdurabilirsiniz.', '', 1),
        (' Önemli değişiklikler (topladığımız veriyi veya alanları genişleten herhangi bir değişiklik), değişiklikten sonraki ilk açılışta uygulama içi bir bildirim tetikler.', '', 1)],
}, "doomscroll": {
    "en": [
        # 2026-12-23: the app is also sold outside Google Play and the App Store, so receipt and refund name the store the reader used.
        ('* Your Google Play or App Store transaction receipt (', '* Your transaction receipt from the store you got the app from (', 1),
        ('the transaction id from your Google Play or App Store account so', 'the transaction id from your account in the store you got the app from so', 1),
        ('Last updated 2026-10-26.',
         'Last updated 2026-12-23.', 1),
        ('live in a local SQLite database on your phone.',
         "live in the app's local storage on your phone.", 1),
        ('When the app crashes, Sentry receives the crash report.',
         'In apps that use Sentry, Sentry receives the crash report when the app crashes.', 1),
        ('BlockZen and StroopSprint do not send crash reports to Sentry; their crash and performance data come from Android vitals in Google Play Console.',
         'BlockZen, Cat Stack, DoomScroll and StroopSprint do not send crash reports to Sentry.', 2),
        ('We never read from this database.',
         'We never read this data.', 1),
        ('### Sent to Sentry (only on crash)',
         '### Sent to Sentry', 1),
        ('Every Hezarfen app uses an embedded SQLite database via the `expo-sqlite` library. Everything you create inside the app lives in that database, on your device, until you delete it.',
         "Everything you create inside a Hezarfen app lives in the app's local storage, on your device, until you delete it.", 1),
        ('live in the local SQLite database vary by app',
         'live in local storage vary by app', 1),
        ('### Sent to RevenueCat (only when you purchase a premium upgrade)',
         '### Sent to RevenueCat', 1),
        ('If you tap a buy button to upgrade to premium, RevenueCat handles the receipt validation. RevenueCat receives:',
         'The app contacts RevenueCat when it starts, to check whether premium is active, and when you buy or restore a premium upgrade, to validate the receipt. RevenueCat receives:', 1),
        ('Anonymous breadcrumbs leading up to the crash (which screens you opened, which buttons you tapped, in the last sixty seconds).',
         "Breadcrumbs recorded before the crash (a record of recent app events, such as the app's log messages).", 1),
        ('We intentionally do **not** send your name, email, location, or anything you typed into the app. The breadcrumbs are scrubbed by a `beforeSend` filter that removes any free-text payloads.',
         'The apps do **not** add your name, email or location to a report.', 1),
        ('which then stay in local SQLite.',
         'which then stay on your device.', 1),
        ("Local SQLite databases are protected by the operating system's app sandbox. They are not encrypted at the application layer by default, so a determined attacker with physical access to an unlocked device could read them.",
         "The app's local storage is protected by the operating system's app sandbox. It is not encrypted at the application layer by default, so a determined attacker with physical access to an unlocked device could read it.", 1),
        (' You can stop sending crash reports by enabling "Diagnostics opt-out" in Settings, where available.',
         ' Where the app shows privacy options in Settings, you can change or withdraw your consent there.', 1),
        ("The apps comply with Google Play's Designed for Families program guidelines and Apple's Kids Category guidelines where applicable, but they are not enrolled in those programs unless the listing on the store explicitly says so.\n",
         '', 1),
        (' Material changes (any change that broadens what data we collect or who receives it) trigger an in-app notification on first launch after the change.',
         '', 1),
        (' The canonical, machine-readable copy is at https://onourimpram.github.io/portfolio-41/privacy-policy. Any other copy is a derivative and may be out of date.',
         '', 1),
    ],
    "tr": [("veri bölgesindeki Sentry'e raporlar", "veri bölgesindeki Sentry'ye raporlar", 1), 
        ('* Google Play veya App Store işlem makbuzunuz (', '* Uygulamayı aldığınız mağazadaki işlem makbuzunuz (', 1),
        ('Google Play veya App Store hesabınızdan işlem kimliğini', 'uygulamayı aldığınız mağazadaki hesabınızdan işlem kimliğini', 1),
        ('Son güncelleme 2026-10-26.',
         'Son güncelleme 2026-12-23.', 1),
        ('telefonunuzda yerel bir SQLite veritabanında yaşar.',
         'telefonunuzdaki yerel uygulama depolamasında yaşar.', 1),
        ('Uygulama çöktüğünde Sentry, çökme raporunu alır.',
         'Sentry kullanan uygulamalarda, uygulama çöktüğünde çökme raporunu Sentry alır.', 1),
        ("BlockZen ve StroopSprint, Sentry'ye çökme raporu göndermez; bu uygulamaların çökme ve performans verileri Google Play Console'daki Android vitals üzerinden gelir.",
         "BlockZen, Cat Stack, DoomScroll ve StroopSprint, Sentry'ye çökme raporu göndermez.", 2),
        ('Bu veritabanından asla okumayız.',
         'Bu verileri asla okumayız.', 1),
        ("### Sentry'e gönderilir (yalnızca çökme durumunda)",
         "### Sentry'ye gönderilir", 1),
        ('Her Hezarfen uygulaması, `expo-sqlite` kütüphanesi aracılığıyla gömülü bir SQLite veritabanı kullanır. Uygulama içinde oluşturduğunuz her şey, siz silene kadar cihazınızdaki bu veritabanında yaşar.',
         'Bir Hezarfen uygulamasında oluşturduğunuz her şey, siz silene kadar cihazınızdaki yerel uygulama depolamasında yaşar.', 1),
        ('Yerel SQLite veritabanında yaşayan veri türleri',
         'Yerel depolamada yaşayan veri türleri', 1),
        ("### RevenueCat'e gönderilir (yalnızca premium yükseltme satın aldığınızda)",
         "### RevenueCat'e gönderilir", 1),
        ('Premium yükseltme için bir satın alma düğmesine dokunursanız RevenueCat fatura doğrulamasını yönetir. RevenueCat şunları alır.',
         "Uygulama, premium'un etkin olup olmadığını denetlemek için açılırken ve bir premium yükseltme satın aldığınızda ya da geri yüklediğinizde makbuzu doğrulamak için RevenueCat'e bağlanır. RevenueCat şunları alır.", 1),
        ('Çökmeye giden anonim kırıntılar (son altmış saniyede hangi ekranları açtığınız, hangi düğmelere dokunduğunuz).',
         'Çökmeden önce kaydedilen olay izleri (uygulamanın günlük iletileri gibi son uygulama olaylarının kaydı).', 1),
        ('Adınızı, e-postanızı, konumunuzu veya uygulamaya yazdığınız hiçbir şeyi bilinçli olarak **göndermeyiz**. Kırıntılar, serbest metin yüklerini kaldıran bir `beforeSend` filtresi tarafından temizlenir.',
         'Uygulamalar rapora adınızı, e-postanızı veya konumunuzu **eklemez**.', 1),
        ("bu fotoğraflar da yerel SQLite'ta kalır.",
         'bu fotoğraflar da cihazınızda kalır.', 1),
        ('Yerel SQLite veritabanları işletim sisteminin uygulama korumalı alanı tarafından korunur. Uygulama katmanında varsayılan olarak şifrelenmezler, dolayısıyla kilidi açılmış bir cihaza fiziksel erişimi olan kararlı bir saldırgan onları okuyabilir.',
         'Uygulamanın yerel depolaması işletim sisteminin uygulama korumalı alanı tarafından korunur. Uygulama katmanında varsayılan olarak şifrelenmez, dolayısıyla kilidi açılmış bir cihaza fiziksel erişimi olan kararlı bir saldırgan onu okuyabilir.', 1),
        ("Uygulamalar, uygulanabilir olduğunda Google Play'in Aileler için Tasarlandı programı yönergelerine ve Apple'ın Çocuklar Kategorisi yönergelerine uyar, ancak mağaza ilanı bunu açıkça söylemediği sürece bu programlara kayıtlı değildir.\n",
         '', 1),
        (' Önemli değişiklikler (topladığımız veriyi veya alanları genişleten herhangi bir değişiklik), değişiklikten sonraki ilk açılışta uygulama içi bir bildirim tetikler.',
         '', 1),
        (' Kanonik, makine tarafından okunabilir kopya https://onourimpram.github.io/portfolio-41/privacy-policy adresindedir. Diğer her kopya türevdir ve güncel olmayabilir.',
         '', 1),
        (' Mevcut olduğunda Ayarlar\'daki "Tanılama dışı bırakma" seçeneğini etkinleştirerek çökme raporlarını göndermeyi durdurabilirsiniz.',
         " Uygulama Ayarlar'da gizlilik seçeneklerini gösteriyorsa onayınızı oradan değiştirebilir veya geri çekebilirsiniz.", 1),
    ],
}}
ADS_PREFIX = {"en": ("* **Only non-personalised ads (", "* **Consent decides (", "In the apps that ask for personalisation consent ("),
              "tr": ("* **Yalnızca kişiselleştirilmemiş reklamlar (", "* **Onay belirler (", "Kişiselleştirme onayı isteyen uygulamalarda (")}
WITHDRAW_TAIL = {"en": " You can stop sending crash reports", "tr": " Mevcut olduğunda Ayarlar"}


def per_app_ads(md, slug, lang):
    if slug not in ADS_BULLET:
        return md
    npa_p, consent_p, withdraw_p = ADS_PREFIX[lang]
    lines = md.split("\n")
    i = [k for k, l in enumerate(lines) if l.startswith(npa_p)]
    j = [k for k, l in enumerate(lines) if l.startswith(consent_p)]
    w = [k for k, l in enumerate(lines) if l.startswith(withdraw_p)]
    assert len(i) == len(j) == len(w) == 1 and j[0] == i[0] + 1, (slug, lang, i, j, w)
    tail = lines[w[0]][lines[w[0]].index(WITHDRAW_TAIL[lang]):]          # raises if the tail sentence is not there
    lines[w[0]] = WITHDRAW[slug][lang].replace("{EMAIL}", EMAIL) + tail   # later line first, so the earlier indices stay valid
    lines[i[0]:j[0] + 1] = [ADS_BULLET[slug][lang]]
    return "\n".join(lines)


CRUMB = {"en": '<a href="../../index.html">Home</a><span aria-hidden="true">/</span><span>Privacy</span>',
         "tr": '<a href="../../../tr/index.html">Ana sayfa</a><span aria-hidden="true">/</span><span>Gizlilik</span>'}
TITLE = {"en": "{n} privacy policy", "tr": "{n} gizlilik politikası"}
SLUG_RE = re.compile(r"[^\w\- ]", re.U)


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


FOLD = str.maketrans("ıçğöşüâî", "icgosuai")


def anchor(t):
    # ASCII-folded, because the shared policy links to #uygulama-kapsami while the heading reads "kapsamı"
    return SLUG_RE.sub("", t.lower().translate(FOLD)).strip().replace(" ", "-")


def md_to_html(md, lang, slug):
    lines = md.replace("\r\n", "\n").split("\n")
    assert lines[0].startswith("# ")
    out, i, para, lst = [], 1, [], None
    used = set()

    def flush():
        nonlocal para, lst
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if lst:
            tag = lst[0]
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in lst[1]) + f"</{tag}>")
            lst = None

    # lead = the bold brand line + operator line (the first paragraph after the H1)
    j = 1
    while not lines[j].strip():
        j += 1
    lead = []
    while lines[j].strip():
        lead.append(lines[j].strip()); j += 1
    lead_html = inline(" ".join(lead))
    deleted = False
    for l in lines[j:]:
        m = re.match(r"^(#{2,3}) (.+)$", l)
        if m:
            flush()
            lvl = len(m.group(1))
            if lvl == 2 and m.group(2).startswith(("Changes to this policy", "Bu politikadaki değişiklikler", "Politika değişiklikleri")) and not deleted:
                out.append(f'<h2 id="data-deletion">{DEL_HEAD[lang]}</h2><p>{html.escape(DEL_OVERRIDE.get(slug, DEL_TEXT)[lang], quote=False)}</p>')
                deleted = True
            a = anchor(m.group(2)); base = a; n = 2
            while a in used or a == "data-deletion":
                a = f"{base}-{n}"; n += 1
            used.add(a)
            out.append(f'<h{lvl} id="{a}">{inline(m.group(2))}</h{lvl}>')
        elif re.match(r"^[*-] ", l):
            if not lst or lst[0] != "ul":
                flush(); lst = ("ul", [])
            lst[1].append(l[2:])
        elif re.match(r"^\d+\. ", l):
            if not lst or lst[0] != "ol":
                flush(); lst = ("ol", [])
            lst[1].append(re.sub(r"^\d+\. ", "", l))
        elif l.strip() == "---":
            flush(); out.append("<hr>")
        elif not l.strip():
            flush()
        else:
            if lst:
                lst[1][-1] += " " + l.strip()
            else:
                para.append(l.strip())
    flush()
    if not deleted:
        raise SystemExit("anchor heading for the data-deletion section not found in " + lang)
    return lead_html, "".join(out)


def page(tpl, slug, lang):
    name = SLUGS[slug]
    md = SRC[lang].read_text(encoding="utf-8").replace("{{EMAIL}}", EMAIL)
    if slug in EFFECTIVE:
        old, new = EFFECTIVE[slug][lang]
        assert md.count(old) == 1, (slug, lang, old)
        md = md.replace(old, new)
    md = per_app_ads(md, slug, lang)
    for old, new, n in FIXES.get(slug, {}).get(lang, []):
        assert md.count(old) == n, (slug, lang, old)
        md = md.replace(old, new)
    lead, body = md_to_html(md, lang, slug)
    title = TITLE[lang].format(n=name)
    main = (f'<main id="main" tabindex="-1"><section class="inner-hero dark section" data-od-id="intro"><div class="container">'
            f'<div class="breadcrumb">{CRUMB[lang]}</div><h1>{html.escape(title)}</h1><p class="inner-lead">{lead}</p></div></section>'
            f'<section class="section" data-od-id="policy"><div class="container prose">{body}</div></section></main>')
    t = re.sub(r"<main id=\"main\".*?</main>", lambda _: main, tpl, flags=re.S)
    full = html.escape(title + " | OIV")
    first = re.search(r"<p>(.*?)</p>", body).group(1)
    desc = html.escape(re.sub(r"<[^>]+>", "", html.unescape(first)))
    t = re.sub(r"<title>.*?</title>", lambda _: f"<title>{full}</title>", t)
    t = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*"', lambda m: m.group(1) + desc + '"', t)
    t = re.sub(r'(<meta property="og:title" content=")[^"]*"', lambda m: m.group(1) + full + '"', t)
    t = t.replace("/legal/managergym/", f"/legal/{slug}/").replace("/tr/yasal/managergym/", f"/tr/yasal/{slug}/")
    t = t.replace('data-page="app-managergym"', f'data-page="app-{slug}"')
    assert "managergym" not in t.lower()
    return t


def main(argv):
    if [a for a in argv if a != "--check"]:
        print("unknown flag")
        return 2
    tpl = {l: p.read_text(encoding="utf-8") for l, p in TEMPLATE.items()}
    stale = []
    for slug in SLUGS:
        for lang, rel in (("en", Path("docs/legal") / slug), ("tr", Path("docs/tr/yasal") / slug)):
            out = ROOT / rel / "index.html"
            want = page(tpl[lang], slug, lang)
            if "--check" in argv:
                if not out.exists() or out.read_text(encoding="utf-8") != want:
                    stale.append(str(rel / "index.html"))
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(want, encoding="utf-8", newline="\n")
            print("wrote", rel / "index.html")
    if "--check" in argv:
        print("STALE/MISSING:", stale or "none")
        return 1 if stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
