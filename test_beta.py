import unittest, tempfile, json
from unittest.mock import patch
from pathlib import Path
import inventory as inv, features as ft
from werkzeug.exceptions import Conflict, BadRequest


class Beta(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(inv, "path", Path(tmp.name) / "state"))
        inv.save(dict(rev=1, offset={}, sizes={}, leftovers={}))

    def test_delivery(self):
        with patch.object(ft, "api") as api:
            ft.receive(1, "A", [[3, "Pasta", 2, 1, "2028-02-29"]])
            with self.assertRaises(Conflict):
                ft.receive(2, "A", [])
            api.assert_called_once()

    def test_interrupt(self):
        with patch.object(ft, "api", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                ft.receive(1, "B", [[1, "Rice", 1, 1, "2028-01-01"]])
            with self.assertRaises(Conflict):
                ft.receive(1, "B", [])

    def test_dates(self):
        with patch.object(
            ft,
            "api",
            side_effect=lambda k: {
                "objects/products": [dict(active=1, id=2, name="Rice")],
                "objects/product_barcodes": [dict(barcode="0001", product_id=2)],
                "objects/locations": [dict(id=1)],
            }[k],
        ):
            self.assertEqual(ft.parse("0001,1,1,2028-02-29")[0][1], "Rice")
            with self.assertRaises(ValueError):
                ft.parse("Rice,1,1,2027-02-29")
            with self.assertRaises(BadRequest):
                ft.parse("Rice,-2,1,2028-01-01")
