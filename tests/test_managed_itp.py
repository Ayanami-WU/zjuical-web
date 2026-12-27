"""Regression tests for the exact-match LAN exception and periodic refresh."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.fernet import Fernet
from icalendar import Calendar

from server.app import create_app
from server.ics_sources import ManagedITPSource, SourceError, download_ics, validate_source_url
from server.settings import Settings
from server.worker import run_source_once
from tests.test_service import FORM, ORIGIN, calendar_text

TOKEN = "a" * 43
NETWORK = "192.168.50.0/24"
BASE = "https://192.168.50.42:18443"
URL = f"{BASE}/feeds/itp/{TOKEN}.ics"


class ManagedITPTests(unittest.TestCase):
    def setUp(self):
        self.source = ManagedITPSource(NETWORK, URL, "/test/ca.pem")

    def test_only_registered_private_ipv4_feed_in_closed_configuration(self):
        for network, url in (
            ("192.168.0.0/16", URL),
            ("192.168.51.0/24", URL),
            ("127.0.0.0/24", URL.replace("192.168.50.42", "127.0.0.1")),
            (NETWORK, URL.replace("192.168.50.42", "koala-dev.example.test")),
            (NETWORK, URL.replace("192.168.50.42", "192.168.50.255")),
            (NETWORK, URL.replace("https", "http")),
            (NETWORK, URL.replace("/feeds/itp/", "/feeds/another/")),
            (NETWORK, URL + "?extra=1"),
            (NETWORK, URL + "#"),
        ):
            with self.subTest(network=network):
                with self.assertRaises(ValueError):
                    ManagedITPSource(network, url, "/test/ca.pem")

    def test_public_flow_and_exact_private_registration(self):
        self.assertEqual(validate_source_url(URL, self.source), URL)
        self.assertEqual(validate_source_url("https://example.test/a.ics", self.source),
                         "https://example.test/a.ics")
        with self.assertRaises(SourceError):
            validate_source_url(URL, None)
        with patch("server.ics_sources.socket.getaddrinfo") as resolve:
            for rejected in (URL.replace(TOKEN, "b" * 43), URL.replace(".42", ".43"),
                             URL.replace(":18443", ":18444"), URL + "?extra=1"):
                with self.assertRaises(SourceError):
                    download_ics(rejected, self.source)
            resolve.assert_not_called()

    def test_managed_fetch_pins_host_tls_and_disallows_redirects(self):
        with (patch("server.ics_sources.ssl.create_default_context") as context,
              patch("server.ics_sources.PinnedHTTPSConnection") as connect,
              patch("server.ics_sources.socket.getaddrinfo") as resolve):
            connection = connect.return_value
            response = connection.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://elsewhere.test/other.ics"
            with self.assertRaisesRegex(SourceError, "source_unavailable"):
                download_ics(URL, self.source)
            context.assert_called_once_with(cafile="/test/ca.pem")
            connect.assert_called_once_with("192.168.50.42", "192.168.50.42", port=18443,
                                            context=context.return_value)
            self.assertEqual(connection.request.call_args.args[:2], ("GET", f"/feeds/itp/{TOKEN}.ics"))
            connection.close.assert_called_once()
            resolve.assert_not_called()

    def test_worker_refreshes_original_subscription_at_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(Path(directory), ORIGIN, Fernet.generate_key(), managed_itp=self.source)
            app = create_app(settings)
            store = app.extensions["store"]
            client = app.test_client()
            csrf = client.get("/api/session", base_url=ORIGIN).json["csrf"]
            created = client.post("/api/subscriptions", base_url=ORIGIN, json=FORM,
                                  headers={"Origin": ORIGIN, "X-CSRF-Token": csrf}).json
            original_url = created["subscription"]["url"]
            store.finish(store.claim(), calendar=calendar_text("Original course"))
            attached = client.post("/api/sources", base_url=ORIGIN,
                                   headers={"Origin": ORIGIN, "X-CSRF-Token": created["csrf"]},
                                   json={"kind": "url", "name": "ITP", "url": URL})
            self.assertEqual(attached.status_code, 200)
            self.assertEqual(attached.json["subscription"]["url"], original_url)
            self.assertNotIn(TOKEN, attached.get_data(as_text=True))

            def download(command, *, input, **kwargs):
                self.assertEqual(command[1:], ["-m", "server.ics_sources"])
                body = json.loads(input)
                result = download_ics(body["url"], self.source)
                return SimpleNamespace(stdout=json.dumps({"calendar": result}))

            def feed():
                return Calendar.from_ical(client.get(original_url, base_url=ORIGIN).data).walk("VEVENT")

            first_time = time.time() + 5
            with (patch("server.ics_sources.ssl.create_default_context"),
                  patch("server.ics_sources.PinnedHTTPSConnection") as connect,
                  patch("server.worker.subprocess.run", side_effect=download)):
                reply = Mock(status=200)
                reply.getheader.return_value = "identity"
                reply.read.return_value = calendar_text("ITP first").replace("UID:course", "UID:itp").encode()
                connect.return_value.getresponse.return_value = reply
                with patch("server.store.time.time", return_value=first_time):
                    self.assertTrue(run_source_once(store))
                    self.assertFalse(run_source_once(store))
                first_uid = next(str(event["UID"]) for event in feed() if str(event["SUMMARY"]) == "ITP first")
                reply.read.return_value = calendar_text("ITP changed").replace("UID:course", "UID:itp").encode()
                with patch("server.store.time.time", return_value=first_time + settings.interval + 1):
                    self.assertTrue(run_source_once(store))
                refreshed = {str(event["SUMMARY"]): str(event["UID"]) for event in feed()}
                self.assertEqual(refreshed["ITP changed"], first_uid)
                self.assertIn("Original course", refreshed)
