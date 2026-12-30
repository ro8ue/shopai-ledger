import html
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calc import MODELS


class SpurTests(unittest.TestCase):
    def read(self, name):
        return html.unescape((ROOT / 'site' / name).read_text())

    def setUp(self):
        self.data = json.loads((ROOT / 'data/apps.json').read_text())
        self.spur = next(a for a in self.data['apps'] if a['slug'] == 'spur')

    def test_prices_and_estimates(self):
        a = self.spur
        self.assertEqual([(p['name'], p['monthly'], p['annual']) for p in a['plans']],
                         [('AI Start', 39, 31.2), ('AI Accelerate', 159, 127.2), ('AI Max', 499, 399.2)])
        self.assertEqual([s[1] for s in a['sources']], ['https://www.spurnow.com/en/pricing'])
        self.assertIsNone(a['affiliate_url'])
        calc = lambda c, s: MODELS['spur'](a['params'], c, s, c // 2)
        self.assertEqual([calc(z['conv'], z['seats'])['total'] for z in self.data['site']['sizes']], [39, 51, 132])
        self.assertEqual(calc(700, 2)['total'], 39)
        self.assertEqual(calc(701, 2)['total'], 51)
        self.assertEqual(calc(5700, 1)['total'], 97.8)
        self.assertEqual(calc(10700, 1)['total'], 153)
        self.assertIsNone(calc(35001, 1)['total'])

    def test_pages_badges_and_disclosures(self):
        page = self.read('spur-pricing.html')
        for text in ('$39', '$159', '$499', '$31.20', '$127.20', '$399.20', '$374.40', '$1,526.40', '$4,790.40',
                     '$12 per 1,000 credits', '$51', '$132', 'Not confirmed / not public'):
            self.assertIn(text, page)
        self.assertNotIn('apps.shopify.com/spur', page)
        for name in ('spur-pricing.html', 'gorgias-vs-spur-pricing.html'):
            text = self.read(name)
            self.assertIn("Listing requested by Spur's team", text, name)
            self.assertNotRegex(text.lower(), r'majila|support@spurnow\.com')
        self.assertRegex(self.read('gorgias-vs-spur-pricing.html'), r'affiliate')
        for name in ('index.html', 'shopify-ai-support-apps.html', 'price-index.html', 'llms.txt', 'free-calculator.html'):
            text = self.read(name)
            self.assertIn("Spur's team", text, name)
        self.assertIn("<details class='badge-embed' data-badge-app='spur'>", page)
        self.assertIn("For vendors", page)
        self.assertIn('<option value="spur"', self.read('verified-badge.html'))
        for name in ('sitemap.xml', 'sitemap.txt', 'llms.txt'):
            for slug in ('spur-pricing', 'gorgias-vs-spur-pricing'):
                self.assertIn('https://stillprice.com/' + slug, self.read(name))
        self.assertRegex(self.read('shopify-ai-support-apps.html'), r'spur-pricing')
        self.assertIn('<b>32</b><span>Apps tracked</span>', self.read('index.html'))

    def test_browser_calculator(self):
        script = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const apps=JSON.parse(fs.readFileSync('data/apps.json','utf8')).apps.filter(a=>a.slug==='spur');
const window={SP_APPS:apps};
vm.runInNewContext(fs.readFileSync('assets/calc.js','utf8'),{window});
for(const [c,s,want] of [[200,1,39],[1000,2,51],[4000,5,132],[5700,1,97.8],[10700,1,153],[35001,1,null]]){
 assert.equal(window.SPCalc.run(c,s,.5)[0].total,want);
}
'''
        res = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr or res.stdout)
        self.assertIn('"slug": "spur"', self.read('free-calculator.html'))
