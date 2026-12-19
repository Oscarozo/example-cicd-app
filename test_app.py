"""Run with: python -m unittest"""
import unittest
from unittest.mock import patch

import app as shop


class ShopTest(unittest.TestCase):
    def setUp(self):
        self.client = shop.app.test_client()

    def login(self):
        return self.client.post("/login", json={"username": "demo", "password": "demo"})

    def add(self, **body):
        return self.client.post("/cart", json=body)

    def test_health(self):
        self.assertEqual(self.client.get("/healthz").text, "OK")

    def test_version_is_plain_text_for_scripts(self):
        for headers in ({}, {"Accept": "*/*"}):
            response = self.client.get("/version", headers=headers)
            self.assertEqual(response.mimetype, "text/plain")
            self.assertEqual(response.text, shop.VERSION_FILE.read_text())

    def test_version_is_a_page_for_browsers(self):
        response = self.client.get("/version", headers={"Accept": "text/html,application/xml;q=0.9,*/*;q=0.8"})
        self.assertEqual(response.mimetype, "text/html")
        self.assertIn(shop.VERSION_FILE.read_text().strip(), response.text)

    def test_login(self):
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.client.post("/login", json={"username": "demo", "password": "x"}).status_code, 401)
        for body in ({}, [], {"username": ["demo"], "password": "demo"}):
            self.assertEqual(self.client.post("/login", json=body).status_code, 400)
        self.assertEqual(self.client.post("/login", data="not json").status_code, 400)

    def test_products(self):
        self.assertEqual(len(self.client.get("/products").json["products"]), 4)
        self.assertEqual(self.client.get("/products/1").json["name"], "Coffee mug")
        self.assertEqual(self.client.get("/products/99").status_code, 404)

    def test_cart(self):
        self.add(product_id=1, quantity=2)
        self.assertEqual(self.add(product_id=2).status_code, 201)
        self.assertEqual(self.client.get("/cart").json["total_cents"], 2 * 1200 + 2500)
        self.assertEqual(self.add(product_id=99).status_code, 404)
        self.assertEqual(self.add(product_id=1, quantity=9).status_code, 409)
        for quantity in (0, -1, "2", True):
            self.assertEqual(self.add(product_id=1, quantity=quantity).status_code, 400)

    def test_checkout(self):
        self.add(product_id=3)
        self.assertEqual(self.client.post("/checkout").status_code, 401)
        self.login()
        order = self.client.post("/checkout")
        self.assertEqual((order.status_code, order.json["total_cents"]), (201, 6900))
        self.assertEqual(self.client.post("/checkout").status_code, 400)

    def test_failed_checkout_returns_500_and_keeps_the_cart(self):
        self.login()
        self.add(product_id=3)
        with patch.object(shop, "CHECKOUT_ERROR_RATE", 1):
            self.assertEqual(self.client.post("/checkout").status_code, 500)
        self.assertEqual(self.client.post("/checkout").status_code, 201)


if __name__ == "__main__":
    unittest.main()
