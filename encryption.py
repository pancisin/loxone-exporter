from base64 import b64encode, b64decode

from Crypto.Cipher import AES, PKCS1_v1_5
from Crypto.PublicKey import RSA
from Crypto.Random import get_random_bytes
from Crypto.Util import Padding
import urllib.request as req
import time
import binascii
import urllib.parse as urlparse

SALT_MAX_USE_COUNT = 30
SALT_MAX_AGE_SECONDS = 60 * 60

class EncryptionHandler:

    _salt = ""
    _salt_used_count = 0
    _salt_time_stamp = 0

    def __init__(self, public_key: str):
        self.__public_key = public_key

        self.__aes_key = get_random_bytes(32)
        self.__iv = get_random_bytes(16)

    def get_session_key(self):
        pubk = self.__public_key.replace(
            "-----BEGIN CERTIFICATE-----", "-----BEGIN PUBLIC KEY-----\n"
        ).replace(
            "-----END CERTIFICATE-----", "\n-----END PUBLIC KEY-----\n"
        )

        rsa_cipher = PKCS1_v1_5.new(RSA.importKey(pubk))

        key = binascii.hexlify(self.__aes_key).decode()
        iv = binascii.hexlify(self.__iv).decode()

        sess = rsa_cipher.encrypt(bytes(key + ":" + iv, "utf-8"))

        return b64encode(sess).decode("utf-8")

    def __generate_salt(self):
        salt = binascii.hexlify(get_random_bytes(16)).decode("utf-8")
        salt = req.pathname2url(salt)
        self._salt_time_stamp = round(time.time())
        self._salt_used_count = 0
        self._salt = salt
        return salt

    def is_salt_compromised(self):
        self._salt_used_count += 1
        return self._salt_used_count > SALT_MAX_USE_COUNT or round(
            time.time()) - self._salt_time_stamp > SALT_MAX_AGE_SECONDS

    def encrypt(self, data: str):
        def generate_salted_cmd():
            if self._salt == "":
                yield "salt"
                self.__generate_salt()
            elif self.is_salt_compromised():
                yield "nextSalt"
                yield self._salt
                self.__generate_salt()
            else:
                yield "salt"

            yield self._salt
            yield data.lstrip("/") + "\0"

        salted = "/".join(generate_salted_cmd())

        cipher = AES.new(self.__aes_key, AES.MODE_CBC, self.__iv)
        salted = Padding.pad(bytes(salted, "utf-8"), 16)
        encoded = b64encode(cipher.encrypt(salted))
        encoded_url = urlparse.quote_plus(encoded.decode("utf-8"))

        return "/jdev/sys/enc/" + encoded_url

    async def decrypt(self, response):
        # encoded_data = response.split("/jdev/sys/enc/")[-1]
        encrypted_data = b64decode(response)
        cipher = AES.new(self.__aes_key, AES.MODE_CBC, self.__iv)
        decrypted_data = cipher.decrypt(encrypted_data)
        plain_text = Padding.unpad(decrypted_data, 16).decode("utf-8")
        return plain_text
