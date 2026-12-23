"""Offline release checks. No deployment, network access or third party libraries."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import unittest,json,re,html
ROOT=Path(__file__).resolve().parents[1]/'docs'
# Blanket "every ad request is non personalised" wording, EN and TR (canli-iddia GIZLILIK_NPA_IZINSIZ; class sweep 2026-11-09 removed it from Tiny Broadcast and Block Zen).
BLANKET_NPA=[re.compile(p) for p in (r'Every ad request is non personali[sz]ed',r'Her reklam isteği kişiselleştirilmemiştir',r'one non personali[sz]ed ad',r'kişiselleştirilmemiş tek bir reklam')]
def blanket_claims(text):return [p.pattern for p in BLANKET_NPA if p.search(text)]
def plain(raw):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',raw)))
class HTML(HTMLParser):
 def __init__(self,path):
  super().__init__();self.path=path;self.tags=[];self.feed(path.read_text(encoding='utf-8'))
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
 def select(self,tag,**attrs):return [a for t,a in self.tags if t==tag and all(a.get(k)==v for k,v in attrs.items())]
# Google Search Console ownership file (2026-11-16): not a page. Left out only when it is exactly its one-line token at the site root.
def is_verification(p):
 return p.parent==ROOT and re.fullmatch(r'google[0-9a-f]+\.html',p.name) is not None and p.read_text(encoding='utf-8').strip()=='google-site-verification: '+p.name
class Release(unittest.TestCase):
 def setUp(self):self.pages=[HTML(p) for p in ROOT.rglob('*.html') if not is_verification(p)]
 # 27 site pages + 23 EN and 23 TR Google Play app pages + 28 EN and 28 TR app policies (2 pairs from tools/yasal-sayfa-paylasilan.py, 3 pairs from tools/yasal-sayfa-tasi.py, 11 pairs from tools/yasal-sayfa-uret.py,
 # 12 pairs from src/app-privacy.json; 2026-10-20 added AquaLog, Block Zen, CarnivorousLog, Clocktopus, Stroop Sprint; 2026-11-01 added KIYI: Night Drive, so 29 pairs become 30 and the total 133).
 def test_all_pages_present(self):self.assertEqual(len(self.pages),133)
 def test_one_heading_each(self):
  for p in self.pages:self.assertEqual(len(p.select('h1')),1,str(p.path))
 def test_ids_are_unique(self):
  for p in self.pages:
   ids=[a['id'] for t,a in p.tags if 'id' in a];self.assertEqual(len(ids),len(set(ids)),str(p.path))
 def test_local_assets_and_cross_page_anchors(self):
  for p in self.pages:
   for tag,a in p.tags:
    for field in ['href','src']:
     raw=a.get(field,'');u=urlsplit(raw)
     if not raw or u.scheme:continue
     target=(ROOT/u.path.lstrip('/')) if u.path.startswith('/') else (p.path.parent/unquote(u.path)) if u.path else p.path
     if target.is_dir():target=target/'index.html'
     self.assertTrue(target.exists(),str(p.path)+' '+raw)
     if u.fragment and target.suffix=='.html':self.assertTrue(any(x.get('id')==unquote(u.fragment) for t,x in HTML(target).tags),raw)
 def test_external_scripts_not_required(self):
  for p in self.pages:
   for a in p.select('script'):
    if a.get('src'):self.assertFalse(urlsplit(a['src']).scheme)
 def test_canonical_and_languages(self):
  for p in self.pages:
   if p.path.name=='404.html':continue
   self.assertTrue(p.select('link',rel='canonical')[0]['href'].startswith('https://oiv.onourimpram.com/'))
   langs={a['hreflang'] for a in p.select('link',rel='alternate')}
   self.assertTrue({'tr','en'}<=langs<={'tr','en','x-default'},str(p.path))   # x-default only on the app pages
 def test_all_five_solutions_at_home(self):
  for p in [HTML(ROOT/'index.html'),HTML(ROOT/'tr/index.html')]:
   self.assertEqual(len([a for t,a in p.tags if a.get('class')=='solution-card']),5)
   self.assertEqual(len([a for t,a in p.tags if a.get('class','').startswith('compass-node')]),5)
 def test_no_disallowed_demo_or_placeholder(self):
  for p in self.pages:
   text=p.path.read_text(encoding='utf-8');self.assertFalse(p.select('canvas'));self.assertNotIn('href="#"',text);self.assertNotIn('Lorem ipsum',text)
 def test_no_font_binaries(self):
  self.assertFalse([p for p in ROOT.rglob('*') if p.suffix.lower() in ['.woff','.woff2','.ttf','.otf']])
 def test_assets_have_alt_and_dimensions(self):
  for p in self.pages:
   for a in p.select('img'):
    self.assertIn('alt',a);self.assertIn('width',a);self.assertIn('height',a)
 def test_security_and_no_fake_form_action(self):
  for p in self.pages:
   if p.path.name=='404.html':continue
   c=p.select('meta',**{'http-equiv':'Content-Security-Policy'})[0]['content']
   for rule in ["connect-src 'none'","form-action 'none'","script-src 'self'"]:self.assertIn(rule,c)
   for a in p.select('form'):self.assertFalse(a.get('action'))
 def test_company_and_email_preserved(self):
  for p in self.pages:
   if p.path.name=='404.html':continue
   text=p.path.read_text(encoding='utf-8');self.assertIn('17429906',text);self.assertIn('ONOUR IMPRAM VENTURES LTD',text)
   for a in p.select('a'):
    if a.get('href','').startswith('mailto:'):self.assertTrue(a['href'].startswith('mailto:onour@onourimpram.com'))
 def test_motion_layers_decorative_and_heading_text_kept(self):
  # The values cycle and the process flow add only aria-hidden layers; the heading still reads as written.
  for path,lang in [(ROOT/'index.html','en'),(ROOT/'tr/index.html','tr')]:
   text=path.read_text(encoding='utf-8')
   title=json.loads((ROOT.parent/'src/content.json').read_text(encoding='utf-8'))[lang]['aboutTitle']
   m=re.search(r'<span class="cycle" data-loop>(.*?)<span class="cycle-track" aria-hidden="true"><span class="cycle-light"></span></span></span>',text)
   self.assertTrue(m,str(path))
   self.assertEqual(re.sub(r'<[^>]+>','',m.group(1)),title.replace('<br>',' '))
   self.assertIn('<ol class="process-list" data-loop>',text)
   self.assertEqual(text.count('<i aria-hidden="true"><b></b></i>'),5)
   # The cycle's meaning reaches screen readers as one sentence inside the values band.
   cycle=json.loads((ROOT.parent/'src/content.json').read_text(encoding='utf-8'))[lang]['aboutCycle']
   self.assertIn('</h2><p class="sr-only">'+cycle+'</p>',text)
 # Legal pages (app privacy policies and terms, both languages) stay public but out of search (2026-10-06, decision a7177e8b):
 # <meta name="robots" content="noindex"> on every one, no sitemap entry, no link added to the home page, robots.txt still open.
 def legal_pages(self):return [p for p in self.pages if p.path.name=='index.html' and p.path.parent.parent.name in ('legal','yasal')]
 def robots(self,p):return [a.get('content') for a in p.select('meta',name='robots')]
 def test_legal_pages_are_noindex(self):
  legal=self.legal_pages()
  self.assertEqual(len(legal),60)   # 30 EN + 30 TR; a glob that finds nothing must not pass
  for p in legal:self.assertEqual(self.robots(p),['noindex'],str(p.path))
 def test_other_pages_stay_indexable(self):
  legal={id(p) for p in self.legal_pages()}
  for p in self.pages:
   if id(p) in legal or p.path.name=='404.html':continue   # the 404 is noindex by design
   self.assertEqual(self.robots(p),[],str(p.path))
 def test_sitemap_is_complete(self):
  # Every page except the 404 and the noindex legal pages is listed (a noindex URL in a sitemap contradicts itself).
  self.assertEqual((ROOT/'sitemap.xml').read_text(encoding='utf-8').count('<url>'),len(self.pages)-1-len(self.legal_pages()))
 def test_sitemap_has_no_legal_entries(self):
  locs=re.findall(r'<loc>([^<]+)</loc>',(ROOT/'sitemap.xml').read_text(encoding='utf-8'))
  for u in ['https://oiv.onourimpram.com/','https://oiv.onourimpram.com/tr/','https://oiv.onourimpram.com/apps/platekind/']:self.assertIn(u,locs)   # positive arm: the rest is still listed
  self.assertEqual([u for u in locs if '/legal/' in u or '/yasal/' in u],[])
 def test_robots_txt_still_lets_crawlers_read_the_noindex(self):
  # A Disallow would hide the noindex from crawlers and leave the URLs indexable by link.
  self.assertNotIn('Disallow',(ROOT/'robots.txt').read_text(encoding='utf-8'))
 def test_home_pages_add_no_link_to_legal(self):
  for rel in ['index.html','tr/index.html']:
   for t,a in HTML(ROOT/rel).tags:self.assertNotRegex(a.get('href',''),r'(^|/)(legal|yasal)/',rel)
 def test_moved_pages_carry_the_sibling_deletion_sentence(self):
  # ADHDFlow, GraceRhythm, Kinlore moved from the personal site (2026-10-26): sibling sentence, company address, no personal address.
  want={'legal':'ask about those records, email us.','tr/yasal':'bize e-posta gönderin.'}
  for slug in ['adhdflow','gracerhythm','kinlore']:
   for d,s in want.items():
    t=(ROOT/d/slug/'index.html').read_text(encoding='utf-8')
    self.assertIn(s,t,f'{d}/{slug}');self.assertIn('mailto:onour@onourimpram.com',t);self.assertNotIn('gmail',t.lower());self.assertNotIn('email-protection',t)
 def test_stopped_sentry_claims_are_gone_from_blockzen_and_stroopsprint(self):
  for d in ['legal','tr/yasal']:
   for slug in ['blockzen','stroopsprint']:
    t=(ROOT/d/slug/'index.html').read_text(encoding='utf-8');self.assertNotRegex(t,r'(?i)sentry')
    if slug=='stroopsprint':self.assertRegex(t,r'Android vitals')
 def test_data_deletion_section_on_three_apps(self):
  # Addendum 90 (2026-10-26): a #data-deletion anchor with the local-delete and the email-for-third-party sentences, EN and TR.
  for d,h,s in [('legal','Data deletion','ask about those records, email us.'),('tr/yasal','Veri silme','bize e-posta gönderin.')]:
   for slug in ['catpulse','dogpulse','doomscroll']:
    t=(ROOT/d/slug/'index.html').read_text(encoding='utf-8');self.assertEqual(t.count('id="data-deletion"'),1,f'{d}/{slug}');self.assertIn(h,t);self.assertIn(s,t)
 def policy(self,d,slug):return plain((ROOT/d/slug/'index.html').read_text(encoding='utf-8'))
 def test_six_app_pages_drop_the_claims_their_code_contradicts(self):
  # 2026-12-22: each pattern is a sentence that was measured false against the app's code; EN and TR.
  email=r'(?i)(consent, email us|onayınızı değiştirmek veya geri çekmek için bize e-posta)'
  optout=r'(?i)diagnostics opt-out'
  scrub=r'(?i)(free text is removed|serbest metin|beforeSend filter|beforeSend</code>)'
  gone={'stroopsprint':[email,r'(?i)(until you give explicit consent|açık onay verene)'],
        'aqualog':[email,optout,scrub,r'(?i)(only diagnostics it sends|tek tanılama verisidir|in the last sixty seconds|son altmış saniyede)'],
        'blockzen':[email],'catstack':[email],
        'carnivorouslog':[email,optout,scrub,r'(?i)(consent prompt|Personalized ads switch|in the Galaxy Store build it asks you to open the store app)'],
        'doomscroll':[email,optout,scrub,r'(?i)(SQLite|portfolio-41|in-app notification|uygulama içi bir bildirim|Designed for Families|Aileler için Tasarlandı|only when you purchase a premium|yalnızca premium yükseltme satın aldığınızda)']}
  for d in ['legal','tr/yasal']:
   for slug,patterns in gone.items():
    t=self.policy(d,slug);self.assertIn('onour@onourimpram.com',(ROOT/d/slug/'index.html').read_text(encoding='utf-8'))
    for p in patterns:self.assertNotRegex(t,p,f'{d}/{slug}')
  # Independent reading (same day): withdraw path on the Turkish CarnivorousLog page, no surplus detail, no Play-only wording on AquaLog.
  # vc11 (8f24619a) has no entry that reopens the form, so the path is conditional (6th reading).
  self.assertIn('gizlilik seçeneklerini gösteriyorsa onayınızı oradan',self.policy('tr/yasal','carnivorouslog'))
  surplus=r'(?i)(does not filter (or limit )?the breadcrumbs|süzmez|%20|sampled at 20%)';play_only=r'(Google Play transaction receipt|Google Play işlem makbuz|under your Google account|Google hesabınız|stay with Google Play|Google Play ve RevenueCat)'
  for d in ['legal','tr/yasal']:
   self.assertNotRegex(self.policy(d,'aqualog'),surplus,d);self.assertNotRegex(self.policy(d,'aqualog'),play_only,d)
   self.assertNotRegex(self.policy(d,'doomscroll'),r'(?i)(read from this database|veritabanından|only on crash|yalnızca çökme|Android vitals)',d)
  for d in ['legal','tr/yasal']:
   for slug in ['catstack','blockzen']:self.assertNotRegex(self.policy(d,slug),r'Android vitals',f'{d}/{slug}')
  self.assertNotRegex(self.policy('tr/yasal','carnivorouslog'),surplus);self.assertNotRegex(self.policy('legal','carnivorouslog'),surplus)
  self.assertNotIn('no camera, photo library',self.policy('legal','carnivorouslog'))
  self.assertNotRegex(self.policy('legal','carnivorouslog'),r'(removes any email address|this filtering does not apply)')
 def test_live_reading_of_dbf1443_sentences_stay_gone(self):
  # 2026-12-23: each pattern was on the live page and is contradicted by the code of the live build; EN and TR.
  gone={'catpulse':r"(?i)(until explicit consent|its own consent screen|Personalized ads. switch|only ad request option|stay non-personalised|açık onay verene|bu işleyiş farklıdır|kişiselleştirilmemiş kalır|ile makale sayfalarında)",
        'dogpulse':r'(?i)(only when you purchase|If you tap a buy button|in-app notification|Diagnostics opt-out|Every Hezarfen app uses|yalnızca premium yükseltme satın|satın alma düğmesine dokunursanız|uygulama içi bir bildirim|Tanılama dışı|Her Hezarfen uygulaması, )'}
  for d in ['legal','tr/yasal']:
   for slug,p in gone.items():self.assertNotRegex(self.policy(d,slug),p,f'{d}/{slug}')
  self.assertNotRegex(self.policy('tr/yasal','carnivorouslog'),r'(?i)fotoğraf')
  # positive arm: the true neighbours of the removed sentences are still there
  self.assertIn('it uses its own AdMob app and ad units, separate from the Google Play build.',self.policy('legal','catpulse'))
  self.assertIn('Zaman çizelgesi ve Rehber ekranlarında Google AdMob banner',self.policy('tr/yasal','catpulse'))
  self.assertIn('DogPulse uses an embedded SQLite database',self.policy('legal','dogpulse'));self.assertIn('RevenueCat handles the receipt validation.',self.policy('legal','dogpulse'))
 def test_no_policy_claims_that_every_ad_request_is_non_personalised(self):
  # 2026-11-09 class sweep: the pages must not promise non personalised ads for every request; the Play build follows Google's consent form.
  legal=self.legal_pages();self.assertEqual(len(legal),60)
  for p in legal:self.assertEqual(blanket_claims(plain(p.path.read_text(encoding='utf-8'))),[],str(p.path))
  # negative control: the detector fires on each old wording, so a page that regains the claim fails the loop above
  for old in ['Every ad request is non personalised: the ad is not chosen','Her reklam isteği kişiselleştirilmemiştir: reklam','The free version can show one non personalised ad from Google AdMob',"Google AdMob'dan kişiselleştirilmemiş tek bir reklam gösterebilir"]:self.assertNotEqual(blanket_claims(old),[],old)
 def test_google_consent_paragraph_where_the_blanket_claim_was_removed(self):
  want={'legal':['requests ads only when Google’s consent status allows it','Outside these regions ads may be personalised.'],'tr/yasal':['Google’ın onay durumu izin verdiğinde ister','Bu bölgelerin dışında reklamlar kişiselleştirilebilir.']}
  for d,sentences in want.items():
   for slug in ['aqualog','blockzen','catpulse','stroopsprint','tinybroadcast']:
    t=self.policy(d,slug)
    # CatPulse EN is written by hand (src/elle-sayfalar/catpulse.en.html, 2026-11-23 text) and words the same two points its own way.
    hand=["The app requests ads only when Google's consent status allows it.",'If you do not agree to personalised ads, Google can still show non-personalised ads']
    for s in (hand if (d,slug)==('legal','catpulse') else sentences):self.assertIn(s,t,f'{d}/{slug}')
 def test_samsung_iap_sentence_beside_the_google_play_sentence(self):
  want={'legal':('Google Play processes the purchase itself under your Google account.','If you installed the app from Samsung Galaxy Store, Samsung In-App Purchase processes the purchase under your Samsung account; we receive the purchase status, not your payment details.'),
        'tr/yasal':('Satın alma işleminin kendisini Google Play, Google hesabınız kapsamında işler.',"Uygulamayı Samsung Galaxy Store'dan yüklediyseniz satın alma işlemini Samsung In-App Purchase, Samsung hesabınız kapsamında işler; biz satın alma durumunu alırız, ödeme bilgilerinizi almayız.")}
  # 2026-12-22: Stroop Sprint is also sold on the App Store, so its first sentence names no single store.
  neutral={'legal':'Your app store processes the purchase itself under your store account.','tr/yasal':'Satın alma işleminin kendisini uygulama mağazanız, mağaza hesabınız kapsamında işler.'}
  for d,(play,samsung) in want.items():
   for slug,first in [('catpulse',neutral[d]),('stroopsprint',neutral[d])]:
    t=self.policy(d,slug);self.assertIn(first,t,f'{d}/{slug}');self.assertIn(samsung,t,f'{d}/{slug}')
 def test_purchase_sentences_name_no_single_store(self):
  # 2026-12-22: the store the app was installed from handles the purchase. CarnivorousLog EN keeps its sentence: it is scoped to the Google Play build.
  named=r"(Google Play processes the purchase|Google Play, Google hesabınız kapsamında|Google Play transaction receipt|receipt from Google Play \(|Google Play işlem makbuz|Google Play.den \(uygulamayı|stay with Google Play and RevenueCat|stay with Google Play, Samsung|Satın alma kayıtları Google Play, Samsung|Google Play ve RevenueCat)"
  for d,slug in [('legal','stroopsprint'),('tr/yasal','stroopsprint'),('legal','catstack'),('tr/yasal','catstack'),('tr/yasal','carnivorouslog'),('legal','doomscroll'),('tr/yasal','doomscroll'),('legal','blockzen'),('tr/yasal','blockzen')]:
   self.assertNotRegex(self.policy(d,slug),named,f'{d}/{slug}')
 def test_data_deletion_section_names_samsung_iap_and_the_company_address(self):
  # The Samsung data-deletion link points at #data-deletion: the section itself (up to its closing paragraph) must say what is kept, by whom, and where to write.
  for d,tail in [('legal',"own policies require"),('tr/yasal','kendi politikalarının gerektirdiği süre boyunca saklanır')]:
   for slug in ['catpulse','stroopsprint']:
    raw=(ROOT/d/slug/'index.html').read_text(encoding='utf-8');i=raw.index('id="data-deletion"');sec=plain(raw[i:raw.index('</p>',i)])
    for s in ['Samsung In-App Purchase','onour@onourimpram.com',tail]:self.assertIn(s,sec,f'{d}/{slug}')
 def test_stroopsprint_scopes_android_vitals_to_the_play_build(self):
  for d,scoped,galaxy in [('legal','On the Google Play build, crash and performance data come from Android vitals in Google Play Console.','A Galaxy Store install has no Android vitals data.'),('tr/yasal',"Google Play sürümünde çökme ve performans verileri Google Play Console'daki Android vitals üzerinden gelir.",'Galaxy Store kurulumunun Android vitals verisi yoktur.')]:
   t=self.policy(d,'stroopsprint');self.assertIn(scoped,t,d);self.assertIn(galaxy,t,d)
 def test_catpulse_revenuecat_bullet_names_the_in_app_data_kinds(self):
  # In-app source: catpulse src/i18n/en.ts and tr.ts, privacy_subscriptions_body_store (read at AAB commit fe70493).
  for d,s in [('legal','It may process product, transaction, receipt, subscription status and installation or store account identifiers, including an anonymous app user identifier,'),('tr/yasal','ürün, işlem, makbuz, abonelik durumu ve anonim bir uygulama kullanıcı kimliği dahil kurulum ya da mağaza hesabı tanımlayıcılarını işleyebilir')]:
   self.assertIn(s,self.policy(d,'catpulse'),d)
 def test_catpulse_and_stroopsprint_name_the_samsung_billing_permission_for_the_galaxy_build(self):
  # The Galaxy APKs of both apps declare com.samsung.android.iap.permission.BILLING beyond the Play AAB; the permission list says so, scoped to the Galaxy Store build.
  for d,s in [('legal','Samsung In-App Purchase billing (com.samsung.android.iap.permission.BILLING), declared in the Galaxy Store build and used when you buy or restore Premium there.'),('tr/yasal',"Samsung In-App Purchase faturalandırması (com.samsung.android.iap.permission.BILLING): Galaxy Store sürümünde bildirilir; Premium'u orada satın alırken veya geri yüklerken kullanılır.")]:
   for slug in ['catpulse','stroopsprint']:self.assertIn(s,self.policy(d,slug),f'{d}/{slug}')
 def test_search_is_offline(self):
  text=(ROOT/'assets/js/site.js').read_text(encoding='utf-8');self.assertNotIn('fetch(',text);self.assertNotIn('localStorage',text);self.assertNotIn('sessionStorage',text)
 def test_purchase_sentences_on_nine_store_bound_pages(self):
  # 2026-12-23: these apps also ship outside Google Play, so no purchase sentence may name it as the only store.
  named=r"(Google Play processes|Google Play, Google hesabınız|restored through Google Play\.|Google Play üzerinden (satın alınabilmesi|yapıldığında)|Purchase records stay with Google Play|Satın alma kayıtları Google Play|Google Play transaction receipt|Google Play işlem makbuz|Google Play purchase records|Google Play satın alma kayıtlarını|Payment itself happens in Google Play|Ödemenin kendisi Google Play)"
  for d in ['legal','tr/yasal']:
   for slug in ['backlogbloom','catpulse','kiyi','managergym','pathwayslab','platekind','recalldock','tinybroadcast','clocktopus']:
    self.assertNotRegex(self.policy(d,slug),named,f'{d}/{slug}')
  self.assertIn('Google Play sürümünde Premium',self.policy('tr/yasal','catpulse'))
 def test_consent_is_not_changed_by_email(self):
  # 2026-12-23: the consent answer lives on the phone (Google's form), so an e-mail cannot change it.
  for d in ['legal','tr/yasal']:
   for slug in ['backlogbloom','clocktopus','managergym','pathwayslab','platekind','aqualog','catstack','catpulse','kiyi','recalldock','tinybroadcast','dogpulse','doomscroll','carnivorouslog','stroopsprint','blockzen']:
    self.assertNotRegex(self.policy(d,slug),r'consent, email us|geri çekmek için bize e-posta',f'{d}/{slug}')
 def test_multi_store_pages_name_no_single_platform(self):
  # 2026-12-23: the same page is linked from the Galaxy Store and App Store builds.
  for d in ['legal','tr/yasal']:
   for slug in ['backlogbloom','clocktopus','managergym','pathwayslab','platekind','aqualog','catstack','blockzen']:
    t=self.policy(d,slug)
    self.assertNotRegex(t,r'Google Play package|Google Play paket kimliği|Google Play and RevenueCat|Google Play ve RevenueCat|turn [^.]*off[^.]*Android settings|in Settings or in Android settings|Android ayarlarından[^.;]*kapatabilirsiniz|(?<!On Android, )[Yy]ou can reset or delete (your advertising ID|it) in Android settings|Android ayarlarından sıfırlayabilir veya silebilirsiniz\.',f'{d}/{slug}')
    self.assertRegex(t,r'iOS Settings|iOS Ayarlar',f'{d}/{slug}')
   self.assertNotRegex(self.policy(d,'kiyi'),r'Android vitals',d)
 def test_no_page_ties_purchases_to_one_store(self):
  # 2026-12-23: purchases are made in whichever store the app came from; a billing permission line is scoped to the Google Play build.
  named=r"(billed through Google Play|restored through Google Play\.|Google Play üzerinden (satın alınabilmesi|faturalandırılan)|(?<!In the Google Play build, )Google Play processes|Google Play satın alma işleminin|Purchase records stay with Google Play|Satın alma kayıtları Google Play|cancel at any time in Google Play|Google Play'den istediğiniz|Google Play's refund|Google Play'in iade|works with Google to confirm|doğrulamak için Google ile|held by RevenueCat, Google Play, Sentry|RevenueCat, Google Play, Sentry|\(BILLING\): (Premium|KIYI)|(?<!in the Google Play build, Google Play billing \(BILLING\), used when you )buy or restore (Premium|KIYI Night Pack \(PRO\))\.)"
  for d in ['legal','tr/yasal']:
   for slug in ['adhdflow','aqualog','carnivorouslog','catstack','clocktopus','dogpulse','kiyi','stroopsprint','jarwise','mossloop','orbitpal','pebblepath','sproutsprint','backlogbloom','catpulse','managergym','pathwayslab','platekind','recalldock','tinybroadcast','doomscroll','blockzen']:
    self.assertNotRegex(self.policy(d,slug),named,f'{d}/{slug}')
 def test_withdraw_path_sentences_fit_the_published_builds(self):
  # 2026-12-23: the Play builds of AquaLog (vc27) and CarnivorousLog (vc11) have no entry that reopens the form; DogPulse also sends performance traces.
  for d in ['legal','tr/yasal']:
   for slug in ['aqualog','carnivorouslog']:
    self.assertNotRegex(self.policy(d,slug),r'from the privacy options in the app|uygulamadaki gizlilik seçeneklerinden|Settings shows Ad privacy choices',f'{d}/{slug}')
    self.assertRegex(self.policy(d,slug),r'Where the app shows privacy options in Settings|gizlilik seçeneklerini gösteriyorsa',f'{d}/{slug}')
   self.assertNotRegex(self.policy(d,'dogpulse'),r'only on crash|yalnızca çökme durumunda|free-text|serbest metin|Android vitals',d)
   for slug in ['backlogbloom','clocktopus','managergym','pathwayslab','platekind','catstack','blockzen']:
    self.assertNotRegex(self.policy(d,slug),r'you can allow or stop tracking in iOS Settings|izlemeye iOS Ayarlar',f'{d}/{slug}')
 def test_shared_copy_pages_have_no_time_window_and_spell_sentry_correctly(self):
  # 2026-12-23: the SDK bounds breadcrumbs by count, not by time; the Turkish dative is Sentry'ye.
  for d in ['legal','tr/yasal']:
   for slug in ['dogpulse','doomscroll']:
    self.assertNotRegex(self.policy(d,slug),r"sixty seconds|altmış saniye|Sentry'e ",f'{d}/{slug}')
if __name__=='__main__':unittest.main(verbosity=2)
