import os
import unittest
from unittest.mock import patch
from cryptography.fernet import Fernet
from app.crypto import encrypt_bytes, decrypt_bytes, protect_text, unprotect_text, require_encryption_key

class CryptoTests(unittest.TestCase):
    def test_binary_and_text_round_trip(self):
        key=Fernet.generate_key().decode()
        with patch.dict(os.environ,{"HUMANFORGE_ENCRYPTION_KEY":key}):
            encrypted=encrypt_bytes(b"humanforge private evidence")
            self.assertNotEqual(encrypted,b"humanforge private evidence")
            self.assertEqual(decrypt_bytes(encrypted),b"humanforge private evidence")
            protected=protect_text('{"height_cm":170}')
            self.assertTrue(protected.startswith("enc:v1:"))
            self.assertEqual(unprotect_text(protected),'{"height_cm":170}')

    def test_production_requires_encryption_key(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(RuntimeError):
                require_encryption_key("production")

    def test_wrong_key_fails_closed(self):
        first=Fernet.generate_key().decode()
        second=Fernet.generate_key().decode()
        with patch.dict(os.environ,{"HUMANFORGE_ENCRYPTION_KEY":first}):
            encrypted=encrypt_bytes(b"private")
        with patch.dict(os.environ,{"HUMANFORGE_ENCRYPTION_KEY":second}):
            with self.assertRaises(RuntimeError):
                decrypt_bytes(encrypted)

if __name__ == "__main__":
    unittest.main()
