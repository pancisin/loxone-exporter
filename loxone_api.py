from encryption import EncryptionHandler
from loxone_token import LoxoneToken
import requests
import urllib.parse as urlparse

class LoxoneApi:

    def __init__(self, token: LoxoneToken, encryption: EncryptionHandler = None):
        self.__token = token
        self.__token_hash = token.get_token_hash()

        self.__encryption = encryption

    def __generate_miniserver_url(self, path: str) -> str:
        def cmd_generator():
            yield path
            if self.__token is not None:
                # yield f"?tokenHash=true&autht={self.__token_hash}&user={self.__token.username}"
                yield f"?autht={self.__token.value}&user={self.__token.username}"

        def url_generator():
            yield "http://"
            yield self.__token.host

            cmd = "".join(cmd_generator())

            if self.__encryption is None:
                yield cmd
            else:
                enc_cmd = self.__encryption.encrypt(cmd)
                session_key = self.__encryption.get_session_key()
                enc_sk = urlparse.quote_plus(session_key)

                yield enc_cmd + "?sk=" + enc_sk

        return "".join(url_generator())

    def get_lox_app_version(self):
        url = self.__generate_miniserver_url("/jdev/sps/LoxAPPversion3")
        print("requesting: ", url)
        response = requests.get(url)

        if response.status_code == 200:
            data = response.json()
            return data["LL"]["value"]

        print(response.text)
        return None

    def get_structure_file(self):
        url = self.__generate_miniserver_url("/data/LoxAPP3.json")
        response = requests.get(url)
        return response.text

    def get_control_status(self, uuid: str):
        response = requests.get(self.__generate_miniserver_url(f"/dev/sps/io/{uuid}"))
        print(response.json())

    def get_public_key(self):
        response = requests.get(self.__generate_miniserver_url("/jdev/sys/getPublicKey"))
        public_key = response.json()["LL"]["value"]
        return public_key
