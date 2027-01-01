"""Regression checks for the static editorial design. Run: python3 -m unittest discover -s tests."""
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calc import MODELS, m


class ComparisonParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.comparison = False
        self.costs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'table':
            self.comparison = attrs.get('class') == 'cmp'
        if self.comparison and tag == 'td' and 'data-size' in attrs:
            self.costs.append(attrs['data-size'])

    def handle_endtag(self, tag):
        if tag == 'table':
            self.comparison = False


class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, 'build.py'], cwd=ROOT, check=True)

    def read(self, name):
        return (ROOT / 'site' / name).read_text()

    def test_cover_and_navigation(self):
        home = self.read('index.html')
        self.assertNotIn('class=cmp', home)
        nav = re.search(r'<nav class="main"[^>]*>(.*?)</nav>', home).group(1)
        self.assertEqual(re.findall(r'href="([^"]+)"', nav), [
            '/shopify-ai-support-apps', '/shopify-ai-search-apps', '/shopify-ai-email-sms-apps', '/essays', '/stack-audit'])
        self.assertIn('>Subscribe</a>', home)
        self.assertNotIn("href='#support'", home)
        self.assertIn('shopify-ai-support-apps', self.read('sitemap.xml'))
        self.assertIn('shopify-ai-support-apps', self.read('sitemap.txt'))

    def test_ledger_uses_computed_medium_totals(self):
        data = json.loads((ROOT / 'data/apps.json').read_text())
        size = data['site']['sizes'][1]
        rate = data['site']['ai_rate']
        estimates = []
        for app in data['apps']:
            total = MODELS[app['model']](app['params'], size['conv'], size['seats'], int(size['conv'] * rate))['total']
            if total is not None:
                estimates.append((total, app['name'].split(' (')[0]))
        estimates.sort(key=lambda row: (row[0], row[1]))
        cheapest = estimates[:7]
        home = self.read('index.html')
        ledger = re.search(r'<aside class=ledger.*?<ol>(.*?)</ol>', home).group(1)
        rows = re.findall(r'<li>.*?</li>', ledger)
        self.assertEqual(len(rows), 7)
        self.assertIn('Cheapest seven support apps by medium-store cost', home)
        for row, (total, name) in zip(rows, cheapest):
            self.assertIn(html.escape(name), row)
            self.assertIn(f'<b>{m(total)}</b>', row)

    def test_comparisons_preserve_every_size(self):
        for filename in ('shopify-ai-support-apps.html', 'shopify-ai-search-apps.html',
                         'gorgias-alternatives.html', 'klevu-alternatives.html', 'boost-ai-search-alternatives.html'):
            text = self.read(filename)
            self.assertIn("data-selected-size='medium'", text)
            self.assertIn("role='group' aria-label='Store size'", text)
            parser = ComparisonParser()
            parser.feed(text)
            self.assertTrue(parser.costs)
            self.assertEqual(parser.costs, ['small', 'medium', 'large'] * (len(parser.costs) // 3))
            self.assertNotIn('Swipe sideways', text)
        # Every support app, including unpublished prices, remains in the full category.
        data = json.loads((ROOT / 'data/apps.json').read_text())
        support = self.read('shopify-ai-support-apps.html')
        for app in data['apps']:
            self.assertIn(f"href='/{app['slug']}-pricing'", support)

    def test_shared_assets_and_metadata(self):
        for path in (ROOT / 'site').glob('*.html'):
            text = path.read_text()
            if '<meta property="og:type"' not in text:  # Static 404 has no page() metadata.
                continue
            self.assertIn('Plus+Jakarta+Sans', text)
            self.assertIn('Space+Mono', text)
            self.assertIn('Playfair+Display', text)
            og = re.search(r'<meta property="og:image" content="([^"]+)"', text)
            self.assertIsNotNone(og, path.name)
            self.assertTrue(
                og.group(1) == 'https://stillprice.com/og-default.jpg'
                or og.group(1).startswith('https://stillprice.com/essays-'),
                path.name)
            if og.group(1) == 'https://stillprice.com/og-default.jpg':
                self.assertIn('https://stillprice.com/og-default.jpg', text)
            else:
                self.assertIn(og.group(1), text)
            self.assertIn('summary_large_image', text)
            self.assertIn('src="table-sizes.js"', text)
        for asset in ('og-default.jpg', 'table-sizes.js'):
            self.assertEqual((ROOT / 'assets' / asset).read_bytes(), (ROOT / 'site' / asset).read_bytes())
        css = self.read('style.css')
        for old in ('Cormorant', 'Geist', 'Inter,', 'scale(1.03)', 'border-radius:999px'):
            self.assertNotIn(old, css)

    def test_audit_offer_and_form_preserved(self):
        text = self.read('stack-audit.html')
        self.assertIn('$149', text)
        self.assertIn('Fee waived for these first requests.', text)
        source = (ROOT / 'templates/stack-audit.html').read_text()
        form = re.search(r'<form.*?</form>', source, re.S).group(0)
        self.assertIn(form, text)
        self.assertIn('border-radius:var(--r)', self.read('stack-audit.css'))

    def test_stack_audit_cta_on_comparison_pages(self):
        site = ROOT / 'site'
        targets = []
        skipped = []
        for path in sorted(site.glob('*.html')):
            name = path.name
            wanted = (
                name.endswith('-pricing.html')
                or name.endswith('-alternatives.html')
                or name in (
                    'shopify-ai-support-apps.html',
                    'shopify-ai-search-apps.html',
                    'shopify-ai-email-sms-apps.html',
                )
            )
            if name == 'stack-audit.html':
                wanted = False
            if name in ('index.html', 'free-calculator.html', 'essays.html'):
                wanted = True
            if wanted:
                targets.append(name)
            else:
                skipped.append(name)
        self.assertTrue(targets)
        cta_mark = "class='box audit-cta'"
        for name in targets:
            text = self.read(name)
            self.assertIn(cta_mark, text, name)
            self.assertEqual(text.count(cta_mark), 1, name)
            self.assertIn("href='/stack-audit'", text, name)
            self.assertIn('$149', text[text.find(cta_mark):text.find(cta_mark) + 800], name)
            self.assertIn('It is usually $149 one time.', text, name)
            self.assertIn('48 hours', text, name)
            self.assertIn('For the first requests the fee is waived', text, name)
            self.assertIn('you do not need a call, a store login or a card', text, name)
            table_at = text.find('</table>')
            cta_at = text.find(cta_mark)
            if table_at != -1:
                self.assertGreater(cta_at, table_at, name)
            self.assertNotIn('—', text[cta_at:cta_at + 800], name)
            self.assertNotIn('github.io', text[cta_at:cta_at + 800], name)
        for name in ('changelog.html', 'stack-audit.html', 'principles.html',
                     'methodology.html', 'disclosure.html', 'advertise.html', '404.html'):
            self.assertNotIn(cta_mark, self.read(name), name)
        home = self.read('index.html')
        self.assertGreater(home.find(cta_mark), home.find("class='grid cats'"), 'index.html')
        calc = self.read('free-calculator.html')
        self.assertIn(cta_mark, calc)
        self.assertGreater(calc.find(cta_mark), calc.find('calc.js'), 'free-calculator.html')

    def test_clean_links_jsonld_and_placeholders(self):
        for path in (ROOT / 'site').glob('*.html'):
            text = path.read_text()
            self.assertIsNone(re.search(r"""href=['"](?!https?:)[^'"]*\.html""", text), path.name)
            self.assertNotIn('github.io', text)
            self.assertIsNone(re.search(r'<td[^>]*>\u2014</td>', text), path.name)
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
                json.loads(block)
        for name in ('shopify-ai-support-apps.html', 'shopify-ai-search-apps.html'):
            self.assertIn('"@type": "ItemList"', self.read(name))
        for name in ('gorgias-vs-tidio-pricing.html', 'doofinder-vs-algolia-pricing.html', 'gorgias-alternatives.html', 'klevu-alternatives.html'):
            self.assertIn('"@type": "BreadcrumbList"', self.read(name))
            self.assertIn('"dateModified"', self.read(name))
        self.assertNotIn('.html', self.read('sitemap.xml'))

    def test_homepage_subscribe_line(self):
        home = self.read('index.html')
        self.assertIn('hero-sub', home)
        self.assertIn('https://stillprice.substack.com/subscribe', home)
        self.assertIn('The Ledger, Mondays and Thursdays. Subscribe on Substack', home)

    def test_alternatives_affiliate_ctas(self):
        gorgias = self.read('gorgias-alternatives.html')
        self.assertIn("rel='sponsored noopener'", gorgias)
        self.assertIn('Try Gorgias (affiliate link)', gorgias)
        self.assertIn('affiliate status never changes a verdict', gorgias)
        searchanise = self.read('searchanise-alternatives.html')
        self.assertIn("rel='sponsored noopener'", searchanise)
        self.assertIn('Try Searchanise (affiliate link)', searchanise)
        self.assertIn('affiliate status never changes a verdict', searchanise)
        klevu = self.read('klevu-alternatives.html')
        self.assertNotIn('Try Klevu (affiliate link)', klevu)

    def test_methodology_includes_email_sms(self):
        text = self.read('methodology.html')
        self.assertIn('id=emailsms', text)
        self.assertIn('Postscript', text)
        self.assertIn('2,500 contacts', text)
        self.assertTrue((ROOT / 'held' / 'methodology-email-sms-section.html').exists())

    def test_search_essay_uses_brent_header(self):
        text = self.read('essays-free-search-first-then-pay-by-product.html')
        self.assertIn("src='essays-free-search-first-then-pay-by-product-1456x816.png'", text)
        self.assertIn('https://stillprice.com/essays-free-search-first-then-pay-by-product-og-1200x630.png', text)
        self.assertIn('essay-hero-media', text)
        self.assertTrue((ROOT / 'site' / 'essays-free-search-first-then-pay-by-product-1456x816.png').exists())
        under = self.read('essays-ai-support-under-50-a-month.html')
        self.assertIn("src='essays-ai-support-under-50-a-month-1456x816.png'", under)
        self.assertIn('https://stillprice.com/essays-ai-support-under-50-a-month-og-1200x630.png', under)
        self.assertIn('essay-hero-media', under)
        self.assertTrue((ROOT / 'site' / 'essays-ai-support-under-50-a-month-1456x816.png').exists())
        self.assertIn('a paid AI agent can sit under $50', under)
        self.assertIn('Aide Starter is $39', under)
        self.assertIn('Correction, 29 Nov 2026', under)
        self.assertNotIn('Chatty</a>: $59.99', under)
        self.assertIn('$0.075', under)
        self.assertIn('a paid AI agent can come in under $50', under)
        self.assertNotIn('DRAFT ONLY', under)
        self.assertNotIn('nothing paid with a real AI agent comes in under $50', under)
        self.assertIn('Prices checked 23 Nov 2026', under)

    def test_black_friday_essay_is_featured_with_header(self):
        page = self.read('essays-black-friday-ai-app-bill.html')
        self.assertIn('<title>Black Friday Bill: Which Shopify AI Apps Cost More</title>', page)
        self.assertIn('The cheapest app in October may not be the cheapest in November', page)
        self.assertIn("src='essays-black-friday-ai-app-bill-1456x816.png'", page)
        self.assertIn('https://stillprice.com/essays-black-friday-ai-app-bill-og-1200x630.png', page)
        self.assertIn('essay-hero-media', page)
        self.assertTrue((ROOT / 'site' / 'essays-black-friday-ai-app-bill-1456x816.png').exists())
        self.assertTrue((ROOT / 'site' / 'essays-black-friday-ai-app-bill-chart.png').exists())
        self.assertIn('essays-black-friday-ai-app-bill-chart.png', page)
        self.assertIn('$0.075', page)
        self.assertIn('$1,765', page)
        self.assertIn("The comparison table lists $0.90 on Pro, but we use the card's rate.", page)
        self.assertIn('Two grow faster than the traffic', page)
        self.assertIn('Searchanise and Gorgias are affiliate apps for us', page)
        self.assertIn('Affiliate status never changes a verdict', page)
        self.assertNotIn('ro8ue.github.io', page)
        self.assertNotIn('$599', page)
        self.assertNotIn('$0.40', page)
        home = self.read('index.html')
        self.assertIn("href='/essays-zipchat-vs-chatty-pricing-for-shopify'", home)
        self.assertIn('Zipchat vs Chatty pricing for Shopify: costs at 200, 1,000 and 4,000 conversations', home)
        essays = self.read('essays.html')
        self.assertIn("href='/essays-black-friday-ai-app-bill'", essays)
        self.assertIn('The cheapest app in October may not be the cheapest in November', essays)
        sitemap = self.read('sitemap.xml')
        self.assertIn('https://stillprice.com/essays-black-friday-ai-app-bill', sitemap)


    def test_best_value_block_on_comparison_pages(self):
        site = ROOT / 'site'
        wanted = []
        for path in sorted(site.glob('*.html')):
            name = path.name
            if (
                name.endswith('-pricing.html')
                or name.endswith('-alternatives.html')
                or name in (
                    'shopify-ai-support-apps.html',
                    'shopify-ai-search-apps.html',
                    'shopify-ai-email-sms-apps.html',
                )
            ):
                wanted.append(name)
        self.assertTrue(wanted)
        mark = "class='box best-value'"
        allowed = {
            'https://partner.gorgias.com/7bk6ikez45x3',
            'https://searchanise.io/affiliate-program/get/?fpr=ali-922346',
            'https://your.omnisend.com/qWJ1Gy',
        }
        for name in wanted:
            text = self.read(name)
            self.assertIn(mark, text, name)
            self.assertEqual(text.count(mark), 1, name)
            self.assertIn('Lowest published bill for your volume', text, name)
            start = text.find(mark)
            end = text.find("class='box audit-cta'", start)
            box = text[start:end if end != -1 else start + 4000]
            self.assertNotIn('—', box, name)
            self.assertNotIn('github.io', box, name)
            for href in re.findall(r"rel='sponsored noopener'[^>]*href='([^']+)'|href='([^']+)'[^>]*rel='sponsored noopener'", box):
                url = href[0] or href[1]
                self.assertIn(url, allowed, f'{name} unexpected affiliate {url}')
            if '(affiliate link)' in box:
                self.assertIn('affiliate disclosure', box, name)
                self.assertIn('Affiliate status never changes a verdict', box, name)
            table_at = text.find('</table>')
            self.assertNotEqual(table_at, -1, name)
            self.assertGreater(start, table_at, name)
            if end != -1:
                self.assertGreater(end, start, name)
        for name in ('index.html', 'free-calculator.html', 'essays.html', 'changelog.html'):
            self.assertNotIn(mark, self.read(name), name)

    def test_best_value_uses_published_bills(self):
        support = self.read('shopify-ai-support-apps.html')
        start = support.find("class='box best-value'")
        box = support[start:support.find("class='box audit-cta'", start)]
        self.assertIn('Shopify Inbox is free at every size we track.', box)
        self.assertIn('Aide is the lowest', box)
        self.assertIn('$39', box)
        self.assertIn('Spur is the lowest at $132 a month for a large store', box)
        self.assertNotIn('Try Gorgias (affiliate link)', box)
        self.assertNotIn('partner.gorgias.com', box)

        search = self.read('shopify-ai-search-apps.html')
        start = search.find("class='box best-value'")
        box = search[start:search.find("class='box audit-cta'", start)]
        self.assertIn('Shopify Search &amp; Discovery is free at every size we track.', box)
        self.assertIn('Algolia is the lowest for a small store, at $8.75 a month', box)
        self.assertIn('Searchanise is the lowest for a medium store, at $39 a month', box)
        self.assertIn('Searchanise is the lowest for a large store, at $139 a month', box)
        self.assertIn('Wiser is the lowest for a small store, at $19 a month', box)
        self.assertIn('Rebuy is the lowest for a medium store, at $69 a month', box)
        self.assertIn('Rebuy is the lowest for a large store, at $264 a month', box)
        self.assertIn('Try Searchanise (affiliate link)', box)
        self.assertIn('https://searchanise.io/affiliate-program/get/?fpr=ali-922346', box)
        self.assertIn('affiliate disclosure', box)
        self.assertNotIn('Try Rebuy (affiliate link)', box)
        self.assertNotIn('Try Algolia (affiliate link)', box)

        vs = self.read('gorgias-vs-tidio-pricing.html')
        start = vs.find("class='box best-value'")
        box = vs[start:vs.find("class='box audit-cta'", start)]
        self.assertIn('Tidio is lower for a small store ($140 vs $195)', box)
        self.assertIn('Tidio is lower for a medium store ($700 vs $1,015)', box)
        self.assertIn('Gorgias is the only published bill for a large store, at $3,635 a month', box)
        self.assertNotIn('Try Gorgias (affiliate link)', box)
        self.assertNotIn('partner.gorgias.com', box)

        free_vs = self.read('searchanise-vs-shopify-search-discovery-pricing.html')
        start = free_vs.find("class='box best-value'")
        box = free_vs[start:free_vs.find("class='box audit-cta'", start)]
        self.assertIn('Shopify Search &amp; Discovery is lower', box)
        self.assertNotIn('Try Searchanise (affiliate link)', box)

        email = self.read('shopify-ai-email-sms-apps.html')
        start = email.find("class='box best-value'")
        box = email[start:email.find("class='box audit-cta'", start)]
        self.assertIn('Omnisend is lower than Klaviyo at every size we track', box)
        self.assertIn('$86 vs $105', box)
        self.assertIn('$501 vs $570', box)
        self.assertIn('$1,809 vs $2,080', box)
        # Omnisend is the honest lowest pick here and an affiliate since 22 Dec 2026, so its labelled link may appear
        self.assertIn('Try Omnisend (affiliate link)', box)
        self.assertIn('affiliate disclosure', box)
        self.assertNotIn('Try Klaviyo (affiliate link)', box)

        ps = self.read('klaviyo-vs-postscript-pricing.html')
        start = ps.find("class='box best-value'")
        box = ps[start:ps.find("class='box audit-cta'", start)]
        self.assertIn("Postscript's published bill is lower at each size we track", box)
        self.assertIn('$49 vs $105', box)
        self.assertIn('$240.30 vs $570', box)
        self.assertIn('$1,201.50 vs $2,080', box)
        self.assertIn('These totals are not like-for-like, because Klaviyo includes email plus US SMS', box)
        self.assertNotIn('Postscript is lower for a small store', box)

        alg = self.read('doofinder-vs-algolia-pricing.html')
        start = alg.find("class='box best-value'")
        box = alg[start:alg.find("class='box audit-cta'", start)]
        self.assertIn('Algolia is lower for a small store ($8.75 vs $186)', box)
        self.assertIn('Algolia is lower for a medium store ($87.50 vs $186)', box)
        self.assertIn('For a large store, Algolia is lower on published prices ($376.25 vs $436), before the costs listed in the caveat.', box)
        self.assertNotIn('Algolia is lower for a large store', box)

    def test_calculator_has_newsletter_band(self):
        text = self.read('free-calculator.html')
        self.assertIn('id="newsletter"', text)
        self.assertIn('https://stillprice.substack.com/subscribe', text)
        self.assertIn("class='box audit-cta'", text)




    def test_seo_monetization_and_new_pages(self):
        # Homepage title & meta description include Email & SMS
        home = self.read('index.html')
        self.assertIn('<title>Stillprice: Real Monthly Cost of Shopify AI Apps (2026)</title>', home)
        self.assertIn('Klaviyo, Omnisend, Postscript', home)

        # llms.txt generated with key hubs and disclosures
        llms = (ROOT / 'site' / 'llms.txt').read_text()
        self.assertIn('# Stillprice', llms)
        self.assertIn('https://stillprice.com/klaviyo-cost-calculator', llms)
        self.assertIn('https://stillprice.com/tidio-alternatives', llms)
        self.assertIn('https://stillprice.com/rebuy-alternatives', llms)
        self.assertIn('https://stillprice.com/klaviyo-alternatives', llms)
        self.assertIn('Gorgias', llms)
        self.assertIn('Searchanise', llms)
        self.assertIn('Merrows, Aide and Dori', llms)

        # JSON-LD on price-moves and free-calculator and klaviyo-cost-calculator
        self.assertIn('"@type": "BreadcrumbList"', self.read('price-moves.html'))
        self.assertIn('"@type": "WebApplication"', self.read('free-calculator.html'))
        self.assertIn('"@type": "WebApplication"', self.read('klaviyo-cost-calculator.html'))

        # Advertise page has the $199/mo Founding Verified Sponsor slot and editorial independence
        adv = self.read('advertise.html')
        self.assertIn('Founding Verified Sponsor', adv)
        self.assertIn('$199', adv)
        self.assertIn('Strict editorial independence', adv)
        for price in ('$350', '$750', '$500', '$1,100'):
            self.assertNotIn(price, adv)

        # New alternatives and calculator pages exist and are in sitemap
        sitemap = self.read('sitemap.xml')
        for slug in ('tidio-alternatives', 'rebuy-alternatives', 'klaviyo-alternatives', 'klaviyo-cost-calculator'):
            self.assertTrue((ROOT / 'site' / f'{slug}.html').exists(), slug)
            self.assertIn(f'https://stillprice.com/{slug}', sitemap)

        # All essays and 10 Ledger issues synced (20 essays + 10 Ledger issues)
        essays_data = json.loads((ROOT / 'data/essays.json').read_text())
        self.assertEqual(len(essays_data['essays']), 20)
        for slug, substack_url in (
            ('essays-dori-is-29-for-a-small-store-and', 'https://stillprice.substack.com/p/dori-is-29-for-a-small-store-and'),
            ('essays-gemini-4-will-charge-125x-to-cache', 'https://stillprice.substack.com/p/gemini-4-will-charge-125x-to-cache'),
            ('essays-gorgias-pro-is-550-on-the-page-1015', 'https://stillprice.substack.com/p/gorgias-pro-is-550-on-the-page-1015'),
            ('essays-tidio-charges-the-ai-price-for-chats', 'https://stillprice.substack.com/p/tidio-charges-the-ai-price-for-chats'),
        ):
            page_html = self.read(f'{slug}.html')
            self.assertIn(f'<link rel="canonical" href="https://stillprice.com/{slug}">', page_html)
            self.assertIn(f'https://stillprice.com/{slug}-og-1200x630.png', page_html)
            self.assertTrue((ROOT / 'site' / f'{slug}-og-1200x630.png').exists())
            self.assertIn(substack_url, page_html)
            self.assertIn(f'https://stillprice.com/{slug}', self.read('sitemap.xml'))
            self.assertIn(f'https://stillprice.com/{slug}', self.read('llms.txt'))
        self.assertEqual(len(essays_data['issues']), 11)
        # 28 Dec Ledger has its own page on the site, linked from the issues list, sitemap and llms.txt
        ledger28 = 'essays-the-ledger-all-29-apps-held-their'
        ledger28_page = self.read(f'{ledger28}.html')
        self.assertIn(f'<link rel="canonical" href="https://stillprice.com/{ledger28}">', ledger28_page)
        self.assertIn(f'https://stillprice.com/{ledger28}-og-1200x630.png', ledger28_page)
        self.assertTrue((ROOT / 'site' / f'{ledger28}-og-1200x630.png').exists())
        self.assertIn('https://stillprice.substack.com/p/the-ledger-all-29-apps-held-their', ledger28_page)
        for amount in ('$80', '$11.20', '$41.30', '$19', '$89', '$39'):
            self.assertIn(amount, ledger28_page)
        self.assertIn('Merrows and Aide', ledger28_page)
        self.assertIn(f"href='/{ledger28}'", self.read('essays.html'))
        self.assertIn(f'https://stillprice.com/{ledger28}', self.read('sitemap.xml'))
        self.assertIn(f'https://stillprice.com/{ledger28}', self.read('sitemap.txt'))
        self.assertIn(f'https://stillprice.com/{ledger28}', self.read('llms.txt'))
        # 21 Dec Ledger has its own page on the site, linked from the issues list, sitemap and llms.txt
        ledger = 'essays-the-ledger-richpanels-medium-store-2e7'
        ledger_page = self.read(f'{ledger}.html')
        self.assertIn(f'<link rel="canonical" href="https://stillprice.com/{ledger}">', ledger_page)
        self.assertIn(f'https://stillprice.com/{ledger}-og-1200x630.png', ledger_page)
        self.assertTrue((ROOT / 'site' / f'{ledger}-og-1200x630.png').exists())
        self.assertIn('https://stillprice.substack.com/p/the-ledger-richpanels-medium-store-2e7', ledger_page)
        for amount in ('$289', '$378', '$1,245', '$319', '$438', '$1,395'):
            self.assertIn(amount, ledger_page)
        self.assertIn('Merrows and Aide', ledger_page)
        self.assertIn(f"href='/{ledger}'", self.read('essays.html'))
        self.assertIn(f'https://stillprice.com/{ledger}', self.read('sitemap.xml'))
        self.assertIn(f'https://stillprice.com/{ledger}', self.read('sitemap.txt'))
        self.assertIn(f'https://stillprice.com/{ledger}', self.read('llms.txt'))
        essays_page = self.read('essays.html')
        for ess in essays_data['essays']:
            self.assertIn(f"href='/essays-{ess['slug']}'", essays_page)
            self.assertTrue((ROOT / 'site' / f"essays-{ess['slug']}.html").exists())
        for iss in essays_data['issues']:
            self.assertIn(iss['substack'], essays_page)

    def test_price_alert_capture_boxes(self):
        app_line = re.compile(r"<label for=pa-email>Get emailed the day (.+?) changes pricing\.</label>")
        generic = 'Get emailed when these prices change.'
        seen = {'app': 0, 'generic': 0}
        for path in sorted((ROOT / 'site').glob('*.html')):
            name = path.name
            text = path.read_text()
            is_app = name.endswith('-pricing.html') and '-vs-' not in name
            generic_page = (
                name in ('free-calculator.html', 'klaviyo-cost-calculator.html', 'shopify-ai-support-apps.html',
                         'shopify-ai-search-apps.html', 'shopify-ai-email-sms-apps.html', 'price-moves.html',
                         'shopify-sms-marketing-cost-per-text.html')
                or name.endswith('-alternatives.html')
                or (name.endswith('-pricing.html') and '-vs-' in name))
            forms = re.findall(r"<form class='alert-bar'.*?</form>", text, re.S)
            if is_app:
                self.assertEqual(len(forms), 1, name)
                self.assertRegex(forms[0], app_line.pattern, name)
                self.assertIn(f"name=page value='/{name[:-5]}'", forms[0], name)
                self.assertIn("action='/api/price-alert'", forms[0], name)
                seen['app'] += 1
            elif generic_page:
                self.assertEqual(len(forms), 1, name)
                self.assertIn(generic, forms[0], name)
                seen['generic'] += 1
            else:
                self.assertEqual(forms, [], name)
        self.assertGreaterEqual(seen['app'], 20)
        self.assertGreaterEqual(seen['generic'], 15)
        gorgias = self.read('gorgias-pricing.html')
        self.assertIn('Get emailed the day Gorgias changes pricing.', gorgias)
        self.assertIn('Get emailed the day Searchanise changes pricing.', self.read('searchanise-pricing.html'))
        self.assertIn('Get emailed the day Klaviyo changes pricing.', self.read('klaviyo-pricing.html'))

    def test_tracking_script_and_attributes(self):
        self.assertEqual((ROOT / 'assets/track.js').read_bytes(), (ROOT / 'site/track.js').read_bytes())
        js = self.read('track.js')
        for token in ('partner_click', 'calculator_interact', 'price_alert_signup', 'window.gtag', 'window.plausible', 'window.va', 'window.dataLayer', 'umami'):
            self.assertIn(token, js)
        for name in ('gorgias-pricing.html', 'free-calculator.html', 'klaviyo-cost-calculator.html', 'index.html'):
            self.assertIn('<script defer src="track.js"><' + '/script>', self.read(name), name)
        for name in ('free-calculator.html', 'klaviyo-cost-calculator.html'):
            self.assertIn('data-track-event="calculator_interact"', self.read(name), name)
        # Vercel Web Analytics stays loaded alongside the new script.
        self.assertIn('/_vercel/insights/script.js', self.read('gorgias-pricing.html'))

    def test_affiliate_routing_is_direct_and_separate(self):
        data_apps = json.loads((ROOT / 'data/apps.json').read_text())['apps'] + json.loads((ROOT / 'data/search_apps.json').read_text())['apps']
        affiliates = {a['affiliate_url']: a for a in data_apps if a.get('affiliate_url')}
        self.assertEqual(set(affiliates), {
            'https://partner.gorgias.com/7bk6ikez45x3',
            'https://searchanise.io/affiliate-program/get/?fpr=ali-922346'})
        omnisend = json.loads((ROOT / 'data/emailsms_apps.json').read_text())['omnisend']
        if omnisend.get('affiliate_url'):
            affiliates[omnisend['affiliate_url']] = {'slug': 'omnisend'}
        self.assertEqual(omnisend.get('affiliate_url'), 'https://your.omnisend.com/qWJ1Gy')
        anchor = re.compile(r"<a ([^>]*?)href=(['\"])(https?://[^'\"]+)\2([^>]*)>")
        for path in sorted((ROOT / 'site').glob('*.html')):
            text = path.read_text()
            found = 0
            for pre, _q, url, post in anchor.findall(text):
                attrs = pre + ' ' + post
                if url in affiliates:
                    found += 1
                    self.assertIn("rel='sponsored noopener'", attrs, path.name)
                    self.assertIn("data-track-event='partner_click'", attrs, path.name)
                    self.assertIn("data-track-link='affiliate'", attrs, path.name)
                    self.assertIn(f"data-track-app='{affiliates[url]['slug']}'", attrs, path.name)
                if 'sponsored' in attrs:
                    self.assertIn(url, affiliates, f'{path.name} unexpected sponsored link {url}')
                # A Shopify App Store link must never sit in a button beside an affiliate app's own CTA.
                if url in ('https://apps.shopify.com/helpdesk', 'https://apps.shopify.com/searchanise', 'https://apps.shopify.com/omnisend') and re.search(r'\bbtn\b', attrs):
                    self.fail(f'{path.name} has a Shopify App Store button for an affiliate app')
        for name, app, official in (('gorgias-pricing.html', 'Gorgias', 'https://www.gorgias.com/pricing'),
                                    ('searchanise-pricing.html', 'Searchanise', 'https://searchanise.io/pricing/')):
            text = self.read(name)
            self.assertIn(f'Try {app} (affiliate link)', text)
            self.assertIn(f"href='{official}' rel='nofollow noopener' target='_blank' data-track-event='partner_click' data-track-link='official'", text)
            self.assertIn('Installing straight from the Shopify App Store may not be', text)
            self.assertIn("href='/disclosure'", text)
        for name, app, official in (('omnisend-pricing.html', 'Omnisend', 'https://www.omnisend.com/pricing/'),):
            text = self.read(name)
            self.assertIn(f'Try {app} (affiliate link)', text)
            self.assertIn("href='https://your.omnisend.com/qWJ1Gy' rel='sponsored noopener'", text)
            self.assertIn(f"href='{official}' rel='nofollow noopener' target='_blank' data-track-event='partner_click' data-track-link='official'", text)
            self.assertIn('Installing straight from the Shopify App Store may not be', text)
        # every Omnisend official pricing link stays untracked
        for path in sorted((ROOT / 'site').glob('*.html')):
            for pre, _q, url, post in anchor.findall(path.read_text()):
                if 'omnisend.com' in url and 'your.omnisend.com' not in url:
                    self.assertNotIn('sponsored', pre + post, path.name)
                    self.assertNotIn('your.omnisend.com', url, path.name)
        # pages that used to say there was no Omnisend affiliate deal now disclose it; Klaviyo and Postscript stay non-affiliate
        for path in sorted((ROOT / 'site').glob('*.html')):
            self.assertNotRegex(path.read_text(), r'no affiliate deal with (Klaviyo, Omnisend|Omnisend)', path.name)
        for name in ('omnisend-pricing.html', 'klaviyo-pricing.html', 'postscript-pricing.html', 'klaviyo-vs-omnisend-pricing.html',
                     'omnisend-vs-postscript-pricing.html', 'klaviyo-cost-calculator.html', 'shopify-sms-marketing-cost-per-text.html',
                     'essays-how-much-does-omnisend-cost.html', 'essays-how-much-does-klaviyo-cost.html'):
            self.assertRegex(self.read(name), r'Omnisend[^.]{0,40}affiliate apps?', name)
        self.assertNotRegex(self.read('shopify-sms-marketing-cost-per-text.html'), r'rel=[\'"]?sponsored')
        self.assertIn('Omnisend (since 22 Dec 2026)', self.read('disclosure.html'))
        disclosure = self.read('disclosure.html')
        self.assertIn('Umami', disclosure)
        self.assertIn('price-alert box stores only the email address', disclosure)

    def test_price_alert_endpoint_source(self):
        src = (ROOT / 'site/api/price-alert.js').read_text()
        for token in ('PRICE_ALERT_WEBHOOK_URL', 'RESEND_API_KEY', 'module.exports', 'price_alert_signup', 'status', 'EMAIL_RE'):
            self.assertIn(token, src)
        node = subprocess.run(['node', '--check', str(ROOT / 'site/api/price-alert.js')], capture_output=True, text=True)
        if node.returncode not in (0, 127):
            self.fail(node.stderr)


    def test_pricing_verified_svg_badges(self):
        for fname in ('pricing-verified.svg', 'pricing-verified-light.svg'):
            src = ROOT / 'assets' / 'badges' / fname
            out = ROOT / 'site' / 'badges' / fname
            self.assertTrue(src.exists(), f'missing {src}')
            self.assertTrue(out.exists(), f'missing {out}')
            svg = out.read_text()
            self.assertEqual(svg, src.read_text())
            self.assertIn('<svg', svg)
            self.assertIn('Pricing Verified by Stillprice', svg)
            self.assertIn('PRICING VERIFIED BY', svg)
            self.assertIn('Stillprice', svg)

        app_pages = [p for p in sorted((ROOT / 'site').glob('*-pricing.html')) if '-vs-' not in p.name]
        self.assertEqual(len(app_pages), 32)
        for p in app_pages:
            slug = p.name[:-len('-pricing.html')]
            text = p.read_text()
            self.assertIn(f"class='badge-embed' data-badge-app='{slug}'", text, p.name)
            self.assertIn('For vendors: Embed the Pricing Verified by Stillprice badge', text, p.name)
            self.assertIn('/badges/pricing-verified.svg', text, p.name)
            self.assertIn('/badges/pricing-verified-light.svg', text, p.name)
            self.assertIn(f'https://stillprice.com/{slug}-pricing', text, p.name)
            self.assertIn("data-track-event='badge_copy'", text, p.name)

        track = (ROOT / 'site' / 'track.js').read_text()
        self.assertIn('badge_copy', track)
        self.assertIn('watchBadgeCopy', track)

    def test_advertise_founding_verified_sponsor(self):
        adv = self.read('advertise.html')
        self.assertIn('Founding Verified Sponsor', adv)
        self.assertIn('$199 <span>/ month', adv)
        self.assertIn('clearly labelled "Sponsor"', adv)
        self.assertIn('The Ledger', adv)
        self.assertIn('Strict editorial independence', adv)
        self.assertIn("Sponsorship never changes an app's prices, math, verdicts, or sort order", adv)
        self.assertIn('mailto:ali@stillprice.com?subject=Stillprice%20Founding%20Verified%20Sponsor', adv)
        self.assertIn('id="verified-badge"', adv)
        self.assertIn('/badges/pricing-verified.svg', adv)
        self.assertIn('/badges/pricing-verified-light.svg', adv)

    def test_week2_cluster_depth_and_internal_link_integrity(self):
        new_slugs = [
            'gorgias-vs-chatty-pricing',
            'gorgias-vs-zipchat-pricing',
            'gorgias-vs-aide-pricing',
            'gorgias-vs-merrows-pricing',
            'tidio-vs-chatty-pricing',
            'tidio-vs-reamaze-pricing',
            'zendesk-vs-freshdesk-pricing',
            'zendesk-alternatives',
            'intercom-fin-alternatives',
            'rebuy-vs-wiser-pricing',
            'searchanise-vs-algolia-pricing',
            'searchanise-vs-rebuy-pricing',
            'limespot-vs-wiser-pricing',
            'limespot-alternatives',
            'nosto-alternatives',
            'omnisend-alternatives',
            'postscript-alternatives',
        ]
        sitemap = self.read('sitemap.xml')
        for slug in new_slugs:
            path = ROOT / 'site' / f'{slug}.html'
            self.assertTrue(path.exists(), f'missing {slug}.html')
            self.assertIn(f'<loc>https://stillprice.com/{slug}</loc>', sitemap)
            html_text = path.read_text()
            self.assertIn("class='box best-value'", html_text, slug)
            self.assertIn("class='box audit-cta'", html_text, slug)
            self.assertIn("class='alert-bar'", html_text, slug)

        # Category hubs include verified scaling tables
        self.assertIn('How support costs scale from 200 to 4,000 conversations', self.read('shopify-ai-support-apps.html'))
        self.assertIn('How search &amp; recommendation costs scale across store sizes', self.read('shopify-ai-search-apps.html'))
        self.assertIn('How email &amp; SMS costs scale from 2,500 to 75,000 contacts', self.read('shopify-ai-email-sms-apps.html'))

        # Verify 0 broken internal links and images across all generated HTML pages
        site_dir = ROOT / 'site'
        broken = []
        for page_path in sorted(site_dir.glob('*.html')):
            text = page_path.read_text()
            # Strip <pre><code> blocks so embed snippets are not confused with page links
            cleaned = re.sub(r'<pre\b[^>]*>.*?</pre>', '', text, flags=re.S)
            for attr, url in re.findall(r'\b(href|src)=["\']([^"\']+)["\']', cleaned):
                if url.startswith(('http://', 'https://', 'mailto:', 'tel:', '#', 'data:', 'javascript:', '/_vercel/', '/api/')):
                    continue
                target = url.split('#', 1)[0].split('?', 1)[0]
                if not target or target == '/':
                    if not (site_dir / 'index.html').exists():
                        broken.append((page_path.name, url))
                    continue
                rel = target.lstrip('/')
                if (site_dir / rel).exists() or (site_dir / f'{rel}.html').exists():
                    continue
                broken.append((page_path.name, url))
        self.assertEqual(broken, [], f'Broken internal links/assets: {broken[:10]}')

    def test_geo_robots_quick_answers_and_internal_links(self):
        robots = (ROOT / 'site' / 'robots.txt').read_text()
        for bot in ('GPTBot', 'OAI-SearchBot', 'ClaudeBot', 'PerplexityBot', 'Google-Extended', '*'):
            self.assertIn(f'User-agent: {bot}\nAllow: /', robots)
        self.assertIn('Sitemap: https://stillprice.com/sitemap.xml', robots)

        site = ROOT / 'site'
        htmls = sorted(site.glob('*.html'))
        app_pages = [p for p in htmls if p.name.endswith('-pricing.html') and '-vs-' not in p.name]
        vs_pages = [p for p in htmls if '-vs-' in p.name and p.name.endswith('-pricing.html')]
        alt_pages = [p for p in htmls if p.name.endswith('-alternatives.html')]
        self.assertEqual(len(app_pages), 32)
        self.assertEqual(len(vs_pages), 44)
        self.assertEqual(len(alt_pages), 13)

        for p in app_pages + vs_pages + alt_pages:
            t = p.read_text()
            self.assertIn('box quick-answer', t, p.name)
            self.assertIn('<table', t, p.name)
            self.assertIn('"@type": "BreadcrumbList"', t, p.name)
            m = re.search(r'<main[^>]*>(.*?)</main>', t, re.S)
            self.assertIsNotNone(m, p.name)
            body = m.group(1)
            self.assertIn('box related-links', body, p.name)
            self.assertIn('/price-moves', body, p.name)
            self.assertTrue(
                ('/free-calculator' in body) or ('/klaviyo-cost-calculator' in body),
                p.name,
            )
            self.assertTrue(
                any(h in body for h in ('/shopify-ai-support-apps', '/shopify-ai-search-apps', '/shopify-ai-email-sms-apps')),
                p.name,
            )

    def test_money_cluster_deepening(self):
        support_new = ['gorgias-vs-shopify-inbox', 'gorgias-vs-hubspot-service-hub', 'tidio-vs-intercom-fin',
                       'tidio-vs-zipchat', 'zendesk-vs-hubspot-service-hub', 'zendesk-vs-richpanel']
        search_new = ['searchanise-vs-klevu', 'algolia-vs-boost-ai-search', 'fast-simon-vs-boost-ai-search',
                      'doofinder-vs-fast-simon', 'rebuy-vs-nosto', 'limespot-vs-nosto']
        guide = 'shopify-sms-marketing-cost-per-text'
        slugs = [f'{s}-pricing' for s in support_new + search_new] + [guide]
        site = ROOT / 'site'
        sitemap, sitemap_txt, llms = self.read('sitemap.xml'), self.read('sitemap.txt'), self.read('llms.txt')
        hubs = {'support': self.read('shopify-ai-support-apps.html'), 'search': self.read('shopify-ai-search-apps.html'),
                'email': self.read('shopify-ai-email-sms-apps.html')}
        all_pages = {p.name: p.read_text() for p in site.glob('*.html')}
        for slug in slugs:
            text = all_pages[f'{slug}.html']
            self.assertIn(f'<loc>https://stillprice.com/{slug}</loc>', sitemap, slug)
            self.assertIn(f'https://stillprice.com/{slug}\n', sitemap_txt, slug)
            self.assertIn(f'https://stillprice.com/{slug})', llms, slug)
            self.assertIn('box quick-answer', text, slug)
            self.assertIn('box related-links', text, slug)
            self.assertIn("class='alert-bar'", text, slug)
            # valid JSON-LD with WebPage, BreadcrumbList and FAQPage
            types = set()
            for blob in re.findall(r'<script type="application/ld\+json">(.*?)<\/script>', text, re.S):
                types.add(json.loads(blob)['@type'])
            self.assertTrue({'WebPage', 'BreadcrumbList', 'FAQPage'} <= types, (slug, types))
            # no orphan: linked from its hub and from at least two other generated pages
            hub = hubs['email'] if slug == guide else (hubs['support'] if slug[:-8] in [s for s in support_new] else hubs['search'])
            self.assertIn(f"href='/{slug}'", hub, slug)
            inbound = [n for n, t in all_pages.items() if n != f'{slug}.html' and f"href='/{slug}'" in t]
            self.assertGreaterEqual(len(inbound), 3, (slug, inbound))
        # new comparisons never duplicate an existing slug in either direction
        names = [p.name for p in site.glob('*-vs-*-pricing.html')]
        pairs = [frozenset(n[:-len('-pricing.html')].split('-vs-')) for n in names]
        self.assertEqual(len(pairs), len(set(pairs)))
        # required disclosures travel with every comparison, alternatives and hub page that names these apps
        for name, text in all_pages.items():
            if not (name.endswith('-alternatives.html') or ('-vs-' in name and name.endswith('-pricing.html'))
                    or name in ('shopify-ai-support-apps.html', 'shopify-ai-search-apps.html')):
                continue
            body = re.search(r'<main[^>]*>(.*?)</main>', text, re.S).group(1)
            plain = re.sub(r'<[^>]+>', ' ', body)
            if re.search(r'\b(Gorgias|Searchanise)\b', plain):
                self.assertRegex(plain, r'commission|affiliate (app|partner)', name)
            if re.search(r'\b(Merrows|Aide)\b', plain):
                self.assertIn('founder', plain, name)
        # new Searchanise / Gorgias pages carry the affiliate disclosure, the SMS guide carries no affiliate links
        self.assertIn('rel=\'sponsored', all_pages['searchanise-vs-klevu-pricing.html'].replace('"', "'"))
        self.assertNotRegex(all_pages[f'{guide}.html'], r'rel=[\x27\x22]?sponsored')

    def test_real_bill_receipt_export(self):
        receipt_js = (ROOT / 'site' / 'receipt.js').read_text()
        self.assertIn('createElement("canvas")', receipt_js)
        self.assertIn('receipt_download', receipt_js)
        self.assertIn('receipt_copy', receipt_js)
        self.assertNotIn('https://cdn.', receipt_js)
        self.assertNotIn('unpkg.com', receipt_js)

        fc = self.read('free-calculator.html')
        self.assertIn('<script src="receipt.js" defer></script>', fc)
        self.assertIn('Download Real Bill Receipt (PNG)', fc)
        self.assertIn('Copy Share Text', fc)
        self.assertIn('data-track-event="receipt_download"', fc)
        self.assertIn('id=rc-app', fc)

        kc = self.read('klaviyo-cost-calculator.html')
        self.assertIn('<script src="receipt.js" defer></script>', kc)
        self.assertIn('Download Real Bill Receipt (PNG)', kc)
        self.assertIn('Copy Share Text', kc)
        self.assertIn('data-track-event="receipt_download"', kc)

    def test_price_index_page(self):
        text = self.read('price-index.html')
        # Quick Answer is plain HTML and carries the key December 2026 findings
        qa = re.search(r"<div class='box quick-answer'.*?</div>", text, re.S).group(0)
        for needle in ('28.7x', '25.4x', '$0.20 to $2.00', '7 of the 32', '$19.99 to $79', '$149.99 to $299', '$525 to $899',
                       'Gorgias<sup>**</sup>', 'Merrows, Aide and Dori are listed at their founders'):
            self.assertIn(needle, qa)
        # three category tables: 15 support, 3 email and SMS, 11 search and recommendations
        for tid, rows in (('support-table', 17), ('email-sms-table', 4), ('search-table', 11)):
            body = re.search(r"<table class='cmp pi-table' id='%s'>.*?</table>" % tid, text, re.S).group(0)
            self.assertEqual(len(re.findall(r'<tr><td data-sort=', body)), rows, tid)
            self.assertGreaterEqual(len(re.findall(r"href='/[a-z0-9-]+-pricing'", body)), rows, tid)
        for h in ('ai-meter-rates', 'opaque-large-store-pricing', 'notable-recent-price-moves', 'methodology', 'cite-or-embed'):
            self.assertIn('id=%s' % h, text)
        self.assertIn('/price-moves', text); self.assertIn('/free-calculator', text)
        self.assertIn('/klaviyo-cost-calculator', text); self.assertIn('/api/mcp', text)
        self.assertIn('Gorgias</b> (since 18 Oct 2026), <b>Searchanise</b> (since 24 Oct 2026) and <b>Omnisend</b> (since 22 Dec 2026) are affiliate partners', text)
        self.assertIn("<b>Merrows</b>, <b>Aide</b> and <b>Dori</b> are listed at their founders' request", text)
        self.assertEqual(text.count('Affiliate partner (Gorgias, Searchanise, Omnisend)'), 3)
        # structured data
        blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)<\/script>', text)]
        self.assertEqual({b['@type'] for b in blocks}, {'Article', 'Dataset', 'BreadcrumbList'})
        self.assertIn('<link rel="canonical" href="https://stillprice.com/price-index">', text)
        self.assertIn('property="og:url" content="https://stillprice.com/price-index"', text)
        # headline numbers are computed from the data, not typed in
        data = json.loads((ROOT / 'data/apps.json').read_text())
        sizes = data['site']['sizes']; rate = data['site']['ai_rate']
        bill = lambda slug, k: MODELS[next(a for a in data['apps'] if a['slug'] == slug)['model']](next(a for a in data['apps'] if a['slug'] == slug)['params'], sizes[k]['conv'], sizes[k]['seats'], int(sizes[k]['conv'] * rate))['total']
        self.assertEqual((bill('aide', 1), bill('zendesk', 1), bill('gorgias', 1)), (39, 1118, 1015))
        self.assertEqual(round(bill('zendesk', 1) / bill('aide', 1), 1), 28.7)
        self.assertEqual(round(bill('gorgias', 1) / 40, 1), 25.4)
        # sitemap, sitemap.txt, llms.txt and internal entry points
        self.assertIn('<loc>https://stillprice.com/price-index</loc>', self.read('sitemap.xml'))
        self.assertIn('https://stillprice.com/price-index\n', self.read('sitemap.txt'))
        self.assertIn('https://stillprice.com/price-index', self.read('llms.txt'))
        for fn in ('index.html', 'price-moves.html', 'methodology.html'):
            self.assertIn('href="/price-index"' if fn == 'methodology.html' else "/price-index", self.read(fn))

    def test_mcp_page(self):
        text = self.read('mcp.html')
        endpoint = 'https://stillprice.com/api/mcp'
        # the endpoint, registry id and the three exact tool names
        self.assertIn('<code id=mcp-endpoint>%s</code>' % endpoint, text)
        self.assertIn('Copy Endpoint', text)
        self.assertIn('com.stillprice/shopify-app-pricing', text)
        self.assertIn('Free &middot; Read-only &middot; No auth', text)
        self.assertIn('<h1>Stillprice <em>MCP Server</em></h1>', text)
        for tool in ('compare_shopify_apps', 'estimate_app_cost', 'get_recent_price_moves'):
            self.assertIn('id=\'tool-%s\'' % tool, text)
            self.assertGreaterEqual(text.count(tool), 2, tool)
        # client setup tabs with one-click copy buttons and the exact snippets
        self.assertEqual(len(re.findall(r'role=tab ', text)), 4)
        self.assertGreaterEqual(len(re.findall(r'class=\'btn alt sm mcp-copy\'', text)), 4)
        self.assertIn('claude mcp add --transport http stillprice %s' % endpoint, text)
        self.assertIn('~/.cursor/mcp.json', text); self.assertIn('.cursor/mcp.json', text)
        self.assertIn('&quot;url&quot;: &quot;%s&quot;' % endpoint, text)
        self.assertIn('&quot;name&quot;:&quot;compare_shopify_apps&quot;', text)
        for pid in ('mcp-endpoint', 'mcp-claude-url', 'mcp-cursor-json', 'mcp-claude-code-cmd', 'mcp-curl-cmd'):
            self.assertEqual(len(re.findall(r"id=['\"]?%s['\"]?[ >]" % pid, text)), 1, pid)
        for pid in re.findall(r"data-copy-target='([^']+)'", text):
            self.assertIn("id='%s'" % pid if pid != 'mcp-endpoint' else 'id=mcp-endpoint', text)
        # live tester: three presets, Run tool, a real POST to /api/mcp
        self.assertEqual(len(re.findall(r"data-preset='", text)), 3)
        for label in ('1. Compare Gorgias vs Zipchat', '2. Estimate Gorgias at 1,000 conversations', '3. Recent price moves'):
            self.assertIn(label, text)
        self.assertIn('id=mcp-run', text); self.assertIn("fetch('/api/mcp',{method:'POST'", text)
        # verified numbers, computed from the MCP server itself
        self.assertIn('$195 / $1,015 / $3,635', text); self.assertIn('$80 / $300 / $960', text)
        self.assertIn('$1,015/mo on the Pro plan', text); self.assertIn('$319 to $289', text)
        self.assertIn('32 apps (17 AI support, 11 search &amp; recommendations, 4 email &amp; SMS)', text)
        self.assertIn('<b>16</b><span>Dated price moves', text)
        # trust links
        for href in ('/methodology', '/price-index', '/price-moves', '/free-calculator'):
            self.assertIn('href="%s"' % href, text)
        self.assertIn("href='https://registry.modelcontextprotocol.io/v0.1/servers?search=com.stillprice'", text)
        # structured data, canonical and Open Graph
        blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)<\/script>', text)]
        self.assertEqual({b['@type'] for b in blocks}, {'SoftwareApplication', 'WebAPI', 'BreadcrumbList'})
        self.assertEqual(next(b for b in blocks if b['@type'] == 'WebAPI')['url'], endpoint)
        self.assertIn('<link rel="canonical" href="https://stillprice.com/mcp">', text)
        self.assertIn('property="og:url" content="https://stillprice.com/mcp"', text)
        self.assertIn('property="og:title"', text)
        # discoverable: sitemaps, llms.txt, footer on every page, link from /price-index
        self.assertIn('<loc>https://stillprice.com/mcp</loc>', self.read('sitemap.xml'))
        self.assertIn('https://stillprice.com/mcp\n', self.read('sitemap.txt'))
        self.assertIn('https://stillprice.com/mcp)', self.read('llms.txt'))
        for fn in ('index.html', 'price-index.html', 'mcp.html', 'gorgias-pricing.html'):
            self.assertIn('<a href="/mcp">MCP server</a>', self.read(fn), fn)
        self.assertIn("href=\"/mcp\"", self.read('price-index.html'))
        self.assertIn('/api/mcp', self.read('price-index.html'))
        # the page builds from the live tool schemas: every parameter of every tool is documented
        schemas = json.loads(subprocess.run(['node', '--input-type=module', '-e', 'import {listTools} from "./tools.mjs"; console.log(JSON.stringify(listTools()))'],
                                            cwd=ROOT / 'site/api/_mcp/lib', capture_output=True, text=True, check=True).stdout)
        self.assertEqual([t['name'] for t in schemas], ['compare_shopify_apps', 'estimate_app_cost', 'get_recent_price_moves'])
        for t in schemas:
            for param in t['inputSchema']['properties']:
                self.assertIn('<code>%s</code>' % param, text, t['name'] + '.' + param)

    def test_no_broken_internal_links(self):
        site = ROOT / 'site'
        broken = []
        for f in sorted(site.glob('*.html')):
            for href in re.findall(r"""href=["'](/[^"'#?]*)""", f.read_text()):
                if href == '/' or href.startswith('//'):
                    continue
                p = href.lstrip('/')
                if not any((site / c).exists() for c in (p, p + '.html', p + '.mjs', p + '/index.html')):
                    broken.append((f.name, href))
        self.assertEqual(broken, [])

    def test_marketplace_logo_privacy_and_terms(self):
        site = ROOT / 'site'
        logo = site / 'stillprice-logo-512.png'
        self.assertTrue(logo.exists())
        self.assertEqual(logo.read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
        w, h = struct.unpack('>II', logo.read_bytes()[16:24])
        self.assertEqual((w, h), (512, 512))
        self.assertEqual(logo.read_bytes()[25], 2, 'logo must be RGB with no alpha (solid plate)')
        self.assertEqual(logo.read_bytes(), (ROOT / 'assets' / 'stillprice-logo-512.png').read_bytes())
        for slug, title, needles in (
            ('privacy', 'Privacy Policy | Stillprice', ('Effective 21 Dec 2026', 'price-alert', 'Resend', 'cookieless', 'https://stillprice.com/api/mcp', 'no authentication', 'Gorgias, Searchanise and Omnisend', 'Substack', 'mailto:ali@stillprice.com')),
            ('terms', 'Terms of Service | Stillprice', ('Effective 21 Dec 2026', 'informational purposes only', 'official pricing page', 'No warranty or advice', 'read-only', 'href="/disclosure"', 'mailto:ali@stillprice.com')),
        ):
            text = self.read(f'{slug}.html')
            self.assertIn(f'<title>{title}</title>', text)
            self.assertIn(f'<link rel="canonical" href="https://stillprice.com/{slug}">', text)
            self.assertIn('<footer class="site">', text)
            self.assertNotIn("class='alert-bar'", text)
            for n in needles:
                self.assertIn(n, text, (slug, n))
            self.assertIn(f'<loc>https://stillprice.com/{slug}</loc>', self.read('sitemap.xml'))
            self.assertIn(f'https://stillprice.com/{slug}\n', self.read('sitemap.txt'))
        for f in sorted(site.glob('*.html')):
            if '<footer class="site">' in f.read_text():
                self.assertIn('<a href="/privacy">Privacy</a><a href="/terms">Terms</a>', f.read_text(), f.name)

if __name__ == '__main__':
    unittest.main()


class VerifiedBadgePageTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / 'site' / name).read_text()

    def test_verified_badge_page(self):
        vb = self.read('verified-badge.html')
        self.assertIn('<link rel="canonical" href="https://stillprice.com/verified-badge">', vb)
        self.assertIn('src="/badges/pricing-verified.svg"', vb)
        self.assertIn('src="/badges/pricing-verified-light.svg"', vb)
        self.assertIn('light-surface', vb)
        for phrase in ('official public pricing page', 'weekly', 'same sample-store method', 'Free for any listed app', 'No pay-for-placement'):
            self.assertIn(phrase, vb)
        self.assertIn("<select id=vb-app", vb)
        self.assertEqual(vb.count('<option value='), 32)
        self.assertIn('data-url="https://stillprice.com/zipchat-pricing"', vb)
        self.assertIn("<code class='badge-code'>", vb)
        self.assertIn('https://stillprice.com/zipchat-pricing', vb)
        self.assertIn("data-track-variant='dark'", vb)
        self.assertIn("data-track-variant='light'", vb)
        self.assertIn('mailto:ali@stillprice.com', vb)
        self.assertIn('href="/advertise"', vb)
        track = self.read('track.js')
        self.assertIn('initBadgePicker', track)
        self.assertIn('initBadgePicker();', track)

    def test_verified_badge_svg_assets(self):
        for fname in ('pricing-verified.svg', 'pricing-verified-light.svg'):
            src = (ROOT / 'assets' / 'badges' / fname).read_text()
            out = self.read('badges/' + fname)
            self.assertEqual(src, out)
            self.assertIn('Pricing Verified by Stillprice', out)
            self.assertIn('width="240" height="56"', out)
            self.assertLess(len(out), 4096)

    def test_verified_badge_listed_and_linked(self):
        for name in ('sitemap.xml', 'sitemap.txt', 'llms.txt'):
            self.assertIn('https://stillprice.com/verified-badge', self.read(name), name)
        self.assertIn('href="/verified-badge"', self.read('advertise.html'))
        self.assertIn('href="/verified-badge"', self.read('index.html'))
        self.assertIn('href="/verified-badge"', self.read('zipchat-pricing.html'))

    def test_advertise_founding_sponsor_terms(self):
        adv = self.read('advertise.html')
        self.assertIn('Founding Verified Sponsor: $199/month', adv)
        self.assertIn('limited number of founding slots', adv)
        self.assertIn('keep the $199/month rate', adv)
        self.assertIn('Priority re-checks', adv)
        self.assertIn('direct link to your Stillprice pricing breakdown', adv)
        self.assertIn('clearly labelled "Sponsor"', adv)
        self.assertIn('listed on our <a href="/disclosure">disclosure</a>', adv)
        self.assertIn('cancel anytime', adv)
        self.assertIn('mailto:ali@stillprice.com?subject=Stillprice%20Founding%20Verified%20Sponsor%20(%24199%2Fmo)', adv)
        self.assertNotRegex(adv, r'\d[\d,.]*\s*(monthly visitors|visitors|subscribers|pageviews)')
        self.assertIn('Any sponsor will be named on this page', self.read('disclosure.html'))


class EmailwishTests(unittest.TestCase):
    def read(self, name):
        return html.unescape((ROOT / 'site' / name).read_text())

    def test_emailwish_listing_comparison_and_disclosures(self):
        data = json.loads((ROOT / 'data/emailsms_apps.json').read_text())['emailwish']
        self.assertEqual([(p['name'], p['monthly'], p['emails'], p['overage_per_1000']) for p in data['plans']],
                         [('Free', 0, 1000, None), ('Beginner', 35, 10000, 2), ('Advanced', 100, 50000, 0.87), ('Enterprise', 1000, 480000, 0.85)])
        page = self.read('emailwish-pricing.html')
        for text in ('$35', '$100', '$1,000', '$65', '$187', '$709', '$1,229.50', '$0.87 per 1,000 emails', '$0.85 per 1,000 emails'):
            self.assertIn(text, page)
        self.assertIn("<details class='badge-embed' data-badge-app='emailwish'>", page)
        self.assertIn('https://stillprice.com/emailwish-pricing', page)
        for name in ('emailwish-pricing.html', 'klaviyo-vs-emailwish-pricing.html', 'shopify-ai-email-sms-apps.html',
                     'klaviyo-alternatives.html', 'omnisend-alternatives.html', 'price-index.html', 'llms.txt'):
            text = self.read(name)
            self.assertNotRegex(text.lower(), r'ankit')
            self.assertIn("Emailwish's team", text, name)
        for name in ('shopify-ai-email-sms-apps.html', 'price-index.html', 'klaviyo-pricing.html'):
            self.assertRegex(self.read(name), r'emailwish-pricing')
        for name in ('sitemap.xml', 'sitemap.txt', 'llms.txt'):
            text = self.read(name)
            self.assertIn('https://stillprice.com/emailwish-pricing', text)
            self.assertIn('https://stillprice.com/klaviyo-vs-emailwish-pricing', text)

    def test_emailwish_browser_calculator(self):
        script = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const h=fs.readFileSync('site/klaviyo-cost-calculator.html','utf8');
const m=h.match(/window\.SP_EMAILSMS=(.*?);<\/script>/s);
const D=JSON.parse(m[1]);
const els={};
const doc={addEventListener(){},getElementById(id){return els[id]||(els[id]={value:'',innerHTML:'',addEventListener(){}});}};
doc.getElementById('kc-plan').value='email';doc.getElementById('kc-sender').value='tollfree';doc.getElementById('kc-sms').value='3000';
const window={SP_EMAILSMS:D};
let init;doc.addEventListener=(ev,fn)=>{init=fn;};
vm.runInNewContext(fs.readFileSync('assets/klaviyo-calc.js','utf8'),{window,document:doc});
doc.getElementById('kc-profiles').value='2500';
doc.getElementById('kc-profiles').value='2500';
init();
for(const [p,want] of [[2500,'$65'],[15000,'$187'],[75000,'$709']]){
 doc.getElementById('kc-profiles').value=String(p);init();
 const row=els['kc-rows'].innerHTML.split('<details').find(x=>x.includes('Emailwish (email only)'));
 assert.ok(row);assert.ok(row.includes('<b class=ct>'+want+'</b>'),row);
 assert.ok(row.includes("Listing requested by Emailwish's team"));
}
'''
        res = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)
