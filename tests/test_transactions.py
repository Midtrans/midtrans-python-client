import importlib.util
import pathlib
import unittest
from types import SimpleNamespace


def _load_transactions_cls():
    path = pathlib.Path(__file__).resolve().parent.parent / "midtransclient" / "transactions.py"
    spec = importlib.util.spec_from_file_location("midtransclient_transactions", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Transactions


Transactions = _load_transactions_cls()


class TestTransactions(unittest.TestCase):
    def test_notification_forwards_custom_headers_and_proxies(self):
        calls = []

        class StubHttpClient:
            def request(
                self,
                method,
                server_key,
                request_url,
                parameters=None,
                custom_headers=None,
                proxies=None,
            ):
                calls.append(
                    (
                        method,
                        server_key,
                        request_url,
                        parameters,
                        custom_headers,
                        proxies,
                    )
                )
                return {"transaction_id": "tx-1", "status_code": "200"}, None

        custom_headers = {"X-Override-Notification": "https://example.test/hook"}
        proxies = {"https": "http://proxy.example.test:8080"}
        api_config = SimpleNamespace(
            server_key="server-key-test",
            custom_headers=custom_headers,
            proxies=proxies,
            get_core_api_base_url=lambda: "https://api.sandbox.midtrans.com",
        )
        tx = Transactions(
            SimpleNamespace(api_config=api_config, http_client=StubHttpClient())
        )

        result = tx.notification({"transaction_id": "tx-1"})

        self.assertEqual(result["transaction_id"], "tx-1")
        self.assertEqual(len(calls), 1)
        method, server_key, url, parameters, got_headers, got_proxies = calls[0]
        self.assertEqual(method, "get")
        self.assertEqual(server_key, "server-key-test")
        self.assertEqual(url, "https://api.sandbox.midtrans.com/v2/tx-1/status")
        self.assertEqual(parameters, {})
        self.assertEqual(got_headers, custom_headers)
        self.assertEqual(got_proxies, proxies)


if __name__ == "__main__":
    unittest.main()
