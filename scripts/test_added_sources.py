"""Offline test med gemte offentlige svar og målrettede varianter af svarene."""
import copy
import contextlib
import io
import json
import pathlib
import tempfile
import threading
from types import SimpleNamespace
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from common import ROOT, UA
import refresh
from source_reader import SourceReader
from sources import camperrally, hjemferd, norwaycampers

FIXTURES = ROOT / 'scripts' / 'fixtures'
WINDOW = json.loads((ROOT / 'data.json').read_text())['window']
HJEM = (FIXTURES / 'hjemferd.html').read_text()
NORWAY = (FIXTURES / 'norwaycampers.html').read_text()
MCP = (FIXTURES / 'camperrally.sse').read_text()


def rpc(payload, request_id=1, structured=True):
    result = {'structuredContent': payload} if structured else {
        'content': [{'type': 'text', 'text': json.dumps(payload)}]}
    return json.dumps({'jsonrpc': '2.0', 'id': request_id, 'result': result})


def search_rows(rows):
    return {'total': len(rows), 'returned': len(rows), 'deals': rows, 'map_url': 'https://camper.artems.net/'}


class HjemferdTests(unittest.TestCase):
    def read(self, page=HJEM):
        with patch.object(SourceReader, 'read', return_value=page):
            return hjemferd.fetch_deals(WINDOW, 'test')

    def test_saved_response_and_both_ends(self):
        rows = hjemferd.parse(HJEM)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0]['pf'], '2026-11-27')
        self.assertEqual(rows[0]['pt'], '2026-12-04')
        self.assertEqual(rows[0]['seats'], 2)
        self.assertEqual(rows[1]['license'], 'BE')
        self.assertEqual(rows[1]['min_age'], 23)
        self.assertEqual(rows[1]['no_show'], 500)
        self.assertIsNone(rows[0]['min_age'])
        self.assertEqual(rows[0]['included'], ['Bompenger', 'Drivstoff/strøm'])
        deals = self.read()
        self.assertEqual(len(deals), 6)
        self.assertEqual(hjemferd.LAST_TOTAL, 8)
        self.assertEqual(hjemferd.LAST_ZONE, 6)
        self.assertEqual(hjemferd.LAST_OTHER, 2)
        self.assertTrue(any(x['pickupCity'] == 'Kragerø' and x['dropoffCity'] == 'Oslo' for x in deals))
        self.assertTrue(all(x['fit'] == 'nej' for x in deals))

    def test_current_b_license_is_unknown_and_price_is_not_guessed(self):
        page = HJEM.replace('27.11.2026', '27.12.2026').replace('04.12.2026', '04.01.2027')
        deals = self.read(page)
        deal = next(x for x in deals if x['id'] == 'hjemferd-3756')
        self.assertEqual(deal['fit'], 'ukendt')
        self.assertIsNone(deal['pricePerDay'])
        self.assertIsNone(deal['days'])
        self.assertIsNone(deal['minAge'])
        self.assertIn('dansk kørekort', deal['fitReason'])
        self.assertIn('Vejafgifter inkluderet', deal['notes'])
        self.assertNotIn('Færger inkluderet', deal['notes'])
        self.assertIn('Brændstof og strøm inkluderet', deal['fuel'])
        self.assertNotIn('aflever senest', deal['yourPlan'])

    def test_be_is_preserved_and_never_approved_with_b(self):
        page = HJEM.replace('27.11.2026', '27.12.2026').replace('04.12.2026', '04.01.2027')
        page = page.replace('23 år', '21 år')
        deal = next(x for x in self.read(page) if x['licenseClass'] == 'BE')
        self.assertEqual(deal['fit'], 'ukendt')
        self.assertIn('Kræver kørekort BE', deal['fitReason'])
        self.assertIn('Kræver kørekort BE', deal['notes'])
        self.assertIsNone(deal['pricePerDay'])  # Ekstra dage til 450 kr. er ikke grundprisen.
        self.assertNotIn('450', deal['price'])

    def test_age_and_seats_can_reject_without_disclosing_age_in_text(self):
        page = HJEM.replace('27.11.2026', '27.12.2026').replace('04.12.2026', '04.01.2027')
        deal = next(x for x in self.read(page) if x['licenseClass'] == 'BE')
        self.assertEqual(deal['fit'], 'nej')
        self.assertIn('Alderskravet', deal['fitReason'])
        self.assertNotIn('23', deal['fitReason'])
        row = hjemferd.parse(page)[0]
        row['seats'] = 1
        with patch.object(hjemferd, 'parse', return_value=[row]):
            single, = self.read(page)
        self.assertEqual(single['fit'], 'nej')
        self.assertIn('for få sæder', single['fitReason'])

    def test_comments_promo_changed_layout_and_empty(self):
        self.assertEqual(len(hjemferd.parse(HJEM + '<article class="hf-car-card hf-car-notify-promo"></article>')), 8)
        with self.assertRaises(ValueError):
            hjemferd.parse('<!--' + HJEM + '-->')
        with self.assertRaises(ValueError):
            hjemferd.parse(HJEM.replace('data-car-detail=', 'data-old-detail='))
        self.assertEqual(hjemferd.parse('<h1>Finn ledige biler</h1><p>0 biler</p>'), [])


class NorwayCampersTests(unittest.TestCase):
    def read(self, page=NORWAY):
        with patch.object(SourceReader, 'read', return_value=page):
            return norwaycampers.fetch_deals(WINDOW, 'test')

    def test_discount_is_not_price_or_confirmation(self):
        deal, = self.read()
        self.assertEqual(norwaycampers.LAST_TOTAL, 1)
        self.assertEqual(norwaycampers.LAST_ZONE, 1)
        self.assertEqual(deal['route'], 'Oslo → Tromsø')
        self.assertEqual(deal['availability']['from'], '2026-11-20')
        self.assertIsNone(deal['availability']['to'])
        self.assertIn('2027-02-28', deal['availability']['detail'])
        self.assertEqual(deal['discount'], '13000 kr.')
        self.assertEqual(deal['fit'], 'ukendt')
        self.assertIn('Slutpris og konkret afhentningsdag', deal['fitReason'])
        for key in ('pricePerDay', 'pricePerDayDKK', 'currency', 'days', 'minAge'):
            self.assertIsNone(deal[key])
        self.assertTrue(deal['url'].endswith('quote/?offer_id=182'))
        self.assertNotIn('aflever', deal['yourPlan'])

    def test_both_ends_and_dedup(self):
        reverse = NORWAY.replace('> Oslo<', '> PLACE<').replace('> Tromsø<', '> Oslo<').replace('> PLACE<', '> Tromsø<')
        deal, = self.read(reverse)
        self.assertEqual(deal['pickupCity'], 'Tromsø')
        self.assertEqual(deal['dropoffCity'], 'Oslo')
        outside = NORWAY.replace('> Oslo<', '> Bergen<')
        self.assertEqual(self.read(outside), [])
        self.assertEqual(norwaycampers.LAST_OTHER, 1)
        doubled = NORWAY.replace('</tbody>', NORWAY.split('<tbody>')[1].split('</tbody>')[0] + '</tbody>')
        self.assertEqual(len(self.read(doubled)), 1)

    def test_layout_empty_comments_and_ambiguous_dates(self):
        with self.assertRaises(ValueError):
            norwaycampers.parse('<html>Changed layout</html>')
        with self.assertRaises(ValueError):
            norwaycampers.parse('<!--' + NORWAY + '-->')
        with self.assertRaises((ValueError, KeyError)):
            norwaycampers.parse(NORWAY.replace('20 Nov 2026', '20 Nov'))
        empty = '<p>0 open relocations</p><table class="nc-oneway-table"><tbody></tbody></table>'
        self.assertEqual(norwaycampers.parse(empty), [])


class CamperRallyTests(unittest.TestCase):
    def read(self, body=MCP, existing=()):
        with patch.object(SourceReader, 'post_json', return_value=body) as post:
            deals = camperrally.fetch_deals(WINDOW, 'test', existing_deals=existing)
        return deals, post

    def test_saved_sse_and_overlap_is_never_a_pickup_window(self):
        payload = camperrally.parse_response(MCP, 1)
        self.assertEqual(payload['total'], 41)
        deals, post = self.read()
        self.assertEqual(len(deals), 7)
        self.assertEqual(camperrally.LAST_TOTAL, 41)
        self.assertEqual(camperrally.LAST_ZONE, 7)
        self.assertEqual(camperrally.LAST_OTHER, 34)
        self.assertTrue(any(x['pickupCity'] == 'Stockholm' and x['dropoffCity'] == 'Hamburg' for x in deals))
        args = post.call_args.args
        self.assertEqual(args[0], camperrally.ENDPOINT)
        self.assertEqual(args[1]['params']['arguments'], {'start_date': '2026-12-26', 'end_date': '2027-01-04', 'limit': 100})
        for deal in deals:
            self.assertEqual(deal['fit'], 'ukendt')
            self.assertIsNone(deal['availability']['from'])
            self.assertIsNone(deal['availability']['to'])
            self.assertIsNone(deal['pricePerDay'])
            self.assertIsNone(deal['minAge'])
            self.assertIn('førerk', deal['fitReason'])
            self.assertTrue(deal['mapUrl'].startswith('https://camper.artems.net/'))
        first = next(x for x in deals if x['pickupCity'] == 'Bremen')
        self.assertEqual(first['travelWindow']['from'], '2026-12-21')

    def test_route_and_date_dedup_from_all_three_originals_with_city_aliases(self):
        original = {'pickupCity': 'Antwerpen', 'dropoffCity': 'Hamburg', 'pickupCountry': 'BE',
                    'dropoffCountry': 'DE', 'availability': {'from': '2027-01-04', 'to': '2027-01-04'}}
        for source in sorted(camperrally.ORIGINALS):
            existing = [dict(original, source=source)]
            deals, _ = self.read(existing=existing)
            self.assertEqual(len(deals), 6)
            self.assertEqual(camperrally.LAST_DUPLICATES, 1)
        for variation in ({'availability': {'from': '2027-01-05'}},
                          {'pickupCity': 'Hamburg', 'dropoffCity': 'Antwerpen'},
                          {'source': 'unrelated-auto'}):
            item = dict(original, source='roadsurfer-auto')
            item.update(variation)
            deals, _ = self.read(existing=[item])
            self.assertEqual(len(deals), 7)
        self.assertNotEqual(camperrally.city_key('Vienna'), camperrally.city_key('Vienna South'))
        self.assertEqual(camperrally.city_key('Wien-Süd', 'AT'), camperrally.city_key('Vienna South'))

    def test_json_and_text_only_protocol_results(self):
        payload = camperrally.parse_response(MCP, 1)
        for structured in (True, False):
            self.assertEqual(camperrally.parse_response(rpc(payload, structured=structured), 1), payload)
        # SSE-notifikationer og keepalive må forekomme før svaret.
        self.assertEqual(camperrally.parse_response(': ping\n\ndata: {"jsonrpc":"2.0","method":"notice"}\n\n' + MCP, 1), payload)

    def test_errors_missing_fields_and_invalid_dates_fail_closed(self):
        for body in ('<html>Challenge</html>', rpc(search_rows([]), request_id=99),
                     '{"jsonrpc":"2.0","id":1,"error":{"code":-1}}',
                     '{"jsonrpc":"2.0","id":1,"result":{"isError":true}}'):
            with self.assertRaises(ValueError):
                self.read(body)
        payload = camperrally.parse_response(MCP, 1)
        for field in ('from_city', 'start_date', 'booking_url'):
            bad = copy.deepcopy(payload)
            del bad['deals'][0][field]
            with self.assertRaises(ValueError):
                self.read(rpc(bad))
        bad = copy.deepcopy(payload)
        bad['deals'][0]['booking_url'] = 'javascript:alert(1)'
        with self.assertRaises(ValueError):
            self.read(rpc(bad))
        bad = copy.deepcopy(payload)
        bad['deals'][0]['end_date'] = '2026-01-01'
        with self.assertRaises(ValueError):
            self.read(rpc(bad))

    def test_truncation_and_empty_results(self):
        payload = search_rows([])
        self.assertEqual(self.read(rpc(payload))[0], [])
        payload = camperrally.parse_response(MCP, 1)
        payload['total'] = 141
        self.read(rpc(payload))
        self.assertTrue(camperrally.PARTIAL)
        self.assertEqual(camperrally.LAST_TOTAL, 141)


class PostReaderTests(unittest.TestCase):
    def test_post_robots_cached_within_run_but_checked_again_on_new_run(self):
        reader = SourceReader(pause=0)
        with patch.object(reader, '_raw', side_effect=['User-agent: *\nAllow: /', 'one', 'two']) as raw:
            self.assertEqual(reader.post_json('https://example.org/mcp', {'id': 1}), 'one')
            self.assertEqual(reader.post_json('https://example.org/mcp', {'id': 2}), 'two')
            self.assertEqual(raw.call_count, 3)
            self.assertTrue(raw.call_args_list[0].args[0].endswith('/robots.txt'))
            self.assertEqual(json.loads(raw.call_args_list[1].kwargs['data']), {'id': 1})
        with patch.object(SourceReader, '_raw', side_effect=['User-agent: *\nDisallow: /mcp']) as raw:
            with self.assertRaises(PermissionError):
                SourceReader(pause=0).post_json('https://example.org/mcp', {})
            self.assertEqual(raw.call_count, 1)

    def test_post_access_and_connection_errors_are_not_retried(self):
        for error in (urllib.error.HTTPError('https://example.org/mcp', 403, '', {}, None),
                      urllib.error.HTTPError('https://example.org/mcp', 429, '', {}, None),
                      urllib.error.URLError('connection reset')):
            reader = SourceReader(pause=0)
            with patch.object(reader, '_raw', side_effect=['User-agent: *\nAllow: /', error]) as raw:
                with self.assertRaises(type(error)):
                    reader.post_json('https://example.org/mcp', {})
                self.assertEqual(raw.call_count, 2)
            if isinstance(error, urllib.error.HTTPError):
                error.close()

    def test_real_transport_headers_budget_and_redirect_not_followed(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                requests.append(('GET', self.path, self.headers, None))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'User-agent: *\nAllow: /')
            def do_POST(self):
                data = self.rfile.read(int(self.headers['Content-Length']))
                requests.append(('POST', self.path, self.headers, data))
                if self.path == '/redirect':
                    self.send_response(307)
                    self.send_header('Location', '/must-not-read')
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{}')
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f'http://127.0.0.1:{server.server_port}'
            reader = SourceReader(max_calls=3, pause=0)
            self.assertEqual(reader.post_json(origin + '/mcp', {'id': 5}), '{}')
            self.assertEqual(reader.calls, 2)
            method, path, headers, data = requests[1]
            self.assertEqual((method, path), ('POST', '/mcp'))
            self.assertEqual(headers['User-Agent'], UA)
            self.assertEqual(headers['Content-Type'], 'application/json')
            self.assertEqual(headers['Accept'], 'application/json, text/event-stream')
            self.assertEqual(json.loads(data), {'id': 5})
            with self.assertRaises(urllib.error.HTTPError) as error:
                reader.post_json(origin + '/redirect', {})
            self.assertEqual(error.exception.code, 307)
            error.exception.close()
            self.assertEqual(reader.calls, 3)
            with self.assertRaises(RuntimeError):
                reader.post_json(origin + '/mcp', {})
            self.assertEqual(len(requests), 3)
            self.assertFalse(any(x[1] == '/must-not-read' for x in requests))
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


class RefreshIntegrationTests(unittest.TestCase):
    def run_refresh(self, fail_original=False):
        with patch.object(SourceReader, 'post_json', return_value=MCP):
            candidates = camperrally.fetch_deals(WINDOW, 'test')
        original = copy.deepcopy(next(x for x in candidates if x['pickupCity'] == 'Antwerp'))
        original.update(id='original-road', source='roadsurfer-auto', platform='Roadsurfer Rally',
                        pickupCity='Antwerpen', pickupCountry='BE', dropoffCountry='DE')
        original['availability'].update({'from': '2027-01-04', 'to': '2027-01-04'})
        stale = copy.deepcopy(original)
        stale['availability']['from'] = '2027-01-05'
        # Ved fejl skal den bevarede original være en dublet. Ved succes er det den nye original.
        old = original if fail_original else stale
        def fetch_original(*args):
            if fail_original:
                raise ValueError('testfejl')
            return [original]
        module = SimpleNamespace(SOURCE='roadsurfer-auto', LABEL='Roadsurfer Rally', fetch_deals=fetch_original)
        data = {'window': WINDOW, 'deals': [old], 'log': [],
                'sources': [{'autoKey': 'roadsurfer'}, {'autoKey': 'camperrally'}]}
        from sources import watchpages
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / 'data.json'
            target.write_text(json.dumps(data))
            with (patch.object(refresh, 'ROOT', pathlib.Path(tmp)),
                  patch.object(refresh, 'SOURCES', ['roadsurfer', 'camperrally']),
                  patch.object(refresh, 'past_cutoff', return_value=False),
                  patch.object(refresh.time, 'sleep'),
                  patch.object(refresh.importlib, 'import_module', side_effect=lambda name: module if name.endswith('.roadsurfer') else camperrally),
                  patch.object(SourceReader, 'post_json', return_value=MCP),
                  patch.object(watchpages, 'check', return_value=([], {}, [])),
                  contextlib.redirect_stdout(io.StringIO()),
                  contextlib.redirect_stderr(io.StringIO())):
                self.assertEqual(refresh.main(), 0)
            result = json.loads(target.read_text())
        return result

    def test_fresh_originals_replace_stale_data_before_dedup(self):
        data = self.run_refresh()
        originals = [x for x in data['deals'] if x['source'] == 'roadsurfer-auto']
        self.assertEqual(originals[0]['availability']['from'], '2027-01-04')
        self.assertEqual(len(data['deals']), 7)  # En original og seks unikke MCP-opslag.
        self.assertEqual(data['sources'][1]['lastCheck']['duplicates'], 1)
        self.assertEqual(data['sources'][1]['lastCheck']['inZone'], 7)
        self.assertNotIn('None', data['log'][-1]['summary'])
        self.assertIn('uafklaret tilbud', data['log'][-1]['summary'])

    def test_failed_originals_are_kept_and_used_for_dedup(self):
        data = self.run_refresh(fail_original=True)
        self.assertEqual(len(data['deals']), 7)
        self.assertEqual(sum(x['id'] == 'original-road' for x in data['deals']), 1)
        self.assertFalse(data['sources'][0]['lastCheck']['ok'])
        self.assertTrue(data['sources'][1]['lastCheck']['ok'])
        self.assertEqual(data['sources'][1]['lastCheck']['duplicates'], 1)


if __name__ == '__main__':
    unittest.main()
