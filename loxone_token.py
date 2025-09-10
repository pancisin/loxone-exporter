import requests
from hashlib import sha1, sha256
from uuid import uuid4
import hmac

class LoxoneToken:
    value: str
    valid_until: None
    username: str

    def __init__(self, host):
        self.host = host

    def __url(self, path: str) -> str:
        return "http://" + self.host + path

    def __get_password_hash(self, username: str, password: str, user_salt: str, key: str) -> str:
        credentials = password + ":" + user_salt
        hashed_password = sha1(bytearray(credentials, "utf-8")).hexdigest().upper()
        raw_hmac_data = username + ":" + hashed_password
        return hmac.new(bytearray.fromhex(key), bytearray(raw_hmac_data, "utf-8"), sha1).hexdigest()

    def acquire(self, username: str, password: str) -> None:
        key_response = requests.get(self.__url("/jdev/sys/getkey2/" + username))
        hash_data = key_response.json()["LL"]["value"]

        hash_key = hash_data["key"]
        password_hash = self.__get_password_hash(username, password, hash_data["salt"], hash_key)

        jwt_response = requests.get(
            self.__url(f"/jdev/sys/getjwt/{password_hash}/{username}/2/{uuid4()}/loxone-exporter"))

        data = jwt_response.json()
        data_value = data["LL"]["value"]

        self.value = data_value["token"]
        self.valid_until = data_value["validUntil"]
        self.username = username

    def get_token_hash(self) -> str:
        key_response = requests.get(self.__url("/jdev/sys/getkey2"))
        hash_data = key_response.json()["LL"]["value"]
        return hmac.new(bytearray.fromhex(hash_data["key"]), self.value.encode("utf-8"),
                               hash_data["hashAlg"]).hexdigest()

    def renew(self):
        pass
