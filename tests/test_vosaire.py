import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calc import MODELS


class VosaireTests(unittest.TestCase):
    def read(self, name):
        return html.unescape((ROOT / 'site' / name).read_text())

    def setUp(self):
        self.data = json.loads((ROOT / 'data/apps.json').read_text())
        self.app = next(a for a in self.data['apps'] if a['slug'] == 'vosaire')

    def test_shopify_prices_and_estimates(self):
        a = self.app
        url = 'https://apps.shopify.com/vosaire-ai-chatbot'
        self.assertEqual([(p['name'], p['monthly'], p['annual']) for p in a['plans']],
                         [('Free', 0, None), ('Starter', 15, None), ('Growth', 49, None), ('Pro', 199, None)])
        self.assertEqual([s[1] for s in a['sources']], [url])
        self.assertEqual(a['pricing_url'], url)
        self.assertEqual(a['shopify_url'], url)
        self.assertIsNone(a['affiliate_url'])
        self.assertEqual(a['params']['replies_per_chat'], 2)
        calc = lambda c: MODELS['vosaire'](a['params'], c, 1, c // 2)
        self.assertEqual([calc(z['conv'])['total'] for z in self.data['site']['sizes']], [15, 49, 199])
        for c, want in [(0, 0), (50, 0), (51, 15), (500, 15), (501, 49), (2500, 49),
                        (2501, 199), (7500, 199), (7501, None)]:
            self.assertEqual(calc(c)['total'], want, c)
        self.assertEqual(MODELS['vosaire'](a['params'], 1000, 5, 0)['total'], 49)

    def test_pages_badges_and_disclosures(self):
        page = self.read('vosaire-pricing.html')
        for text in ('$15', '$49', '$199', '$150/year', '$490/year', '$1,990/year', 'Not confirmed / not public'):
            self.assertIn(text, page)
        for name in ('vosaire-pricing.html', 'gorgias-vs-vosaire-pricing.html'):
            text = self.read(name)
            self.assertIn("Listing requested by Vosaire's team", text, name)
            self.assertIn('2 AI replies', text, name)
            self.assertNotIn("vosaire.com/pricing", text.lower())
            self.assertNotIn("@vosaire.com", text.lower())
        comp = self.read('gorgias-vs-vosaire-pricing.html')
        self.assertIn('Gorgias is an affiliate app', comp)
        self.assertIn('Gorgias is an affiliate partner', page)
        self.assertIn("Merrows, Aide and Dori are listed at their founders' request", page)
        for name in ('index.html', 'shopify-ai-support-apps.html', 'price-index.html', 'llms.txt', 'free-calculator.html', 'disclosure.html'):
            self.assertIn("Listing requested by Vosaire's team", self.read(name), name)
        self.assertIn("<details class='badge-embed' data-badge-app='vosaire'>", page)
        self.assertIn('For vendors', page)
        self.assertIn('<option value="vosaire"', self.read('verified-badge.html'))
        for name in ('sitemap.xml', 'sitemap.txt', 'llms.txt'):
            for slug in ('vosaire-pricing', 'gorgias-vs-vosaire-pricing'):
                self.assertIn('https://stillprice.com/' + slug, self.read(name))
        self.assertRegex(self.read('shopify-ai-support-apps.html'), r'vosaire-pricing')
        self.assertIn('<b>33</b><span>Apps tracked</span>', self.read('index.html'))

    def test_lowest_price_summaries_at_every_size(self):
        from calc import m
        paid = []
        for a in self.data['apps']:
            bills = [MODELS[a['model']](a['params'], z['conv'], z['seats'], int(z['conv'] * self.data['site']['ai_rate']))['total']
                     for z in self.data['site']['sizes']]
            if a['model'] != 'free':
                paid.append(bills)
        lowest = [min(b[k] for b in paid if b[k] not in (None, 0)) for k in range(3)]
        self.assertEqual(lowest, [15, 39, 132])
        for a in self.data['apps']:
            page = self.read(a['slug'] + '-pricing.html')
            match = re.search(r'Among paid support apps with a published bill,(.*?)</p>', page, re.S)
            self.assertIsNotNone(match, a['slug'])
            summary = re.sub(r'<[^>]+>', '', match.group(1))
            found = re.findall(r'is the lowest at (\$[\d,.]+) a month', summary)
            self.assertEqual(found, [m(v) for v in lowest], a['slug'])
        self.assertIn('Vosaire is the lowest at $15', re.sub(r'<[^>]+>', '', self.read('shopify-ai-support-apps.html')))
        self.assertIn('Large store: $132 (Spur, lowest paid)', self.read('price-index.html'))
        essay = self.read('essays-dori-is-29-for-a-small-store-and.html')
        self.assertIn('Update, 2 Jan 2027:', essay)
        self.assertIn("Listing requested by Vosaire's team", essay)

    def test_helpdesk_details_from_vosaire_team(self):
        details = [
            'According to Vosaire\'s team, Vosaire also works as a helpdesk.',
            'the AI hands the chat to the store\'s team',
            'shared inbox or from a link in their email',
            'up to 20 team members at no extra cost',
            'replies written by the team don\'t use AI replies',
            'Vosaire charges no seat fees',
            'Meta charges its own WhatsApp fees directly to the store',
            'Order updates, back-in-stock messages and cart reminders don\'t use AI replies',
            'Unused AI replies don\'t carry over',
            'The count resets on the 1st of each month',
            'Pro, with 15,000 AI replies, is Vosaire\'s largest Shopify plan today',
        ]
        for name in ('vosaire-pricing.html', 'gorgias-vs-vosaire-pricing.html'):
            page = self.read(name)
            for detail in details:
                self.assertIn(detail, page, name)
        comp = self.read('gorgias-vs-vosaire-pricing.html')
        self.assertIn('Vosaire is also a helpdesk', comp)
        self.assertEqual(len(self.app['unconfirmed']), 1)
        self.assertNotIn('Not stated on the Shopify App Store listing', self.read('vosaire-pricing.html'))
        above = MODELS['vosaire'](self.app['params'], 7501, 1, 0)
        self.assertIsNone(above['total'])
        self.assertIn('largest Shopify plan today', above['math'][0])

    def test_browser_calculator(self):
        script = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const apps=JSON.parse(fs.readFileSync('data/apps.json','utf8')).apps.filter(a=>a.slug==='vosaire');
const window={SP_APPS:apps};
vm.runInNewContext(fs.readFileSync('assets/calc.js','utf8'),{window});
for(const [c,want] of [[0,0],[50,0],[51,15],[200,15],[500,15],[501,49],[1000,49],[2500,49],[2501,199],[4000,199],[7500,199],[7501,null]]){
 const r=window.SPCalc.run(c,1,.5)[0];
 assert.equal(r.total,want);
 assert.ok(r.math[0].includes('2 AI replies per conversation'));
}
"""
        res = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)
        self.assertIn('"slug": "vosaire"', self.read('free-calculator.html'))
