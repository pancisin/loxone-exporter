import websockets
from encryption import EncryptionHandler
from loxone_token import LoxoneToken
import struct
import json
from construct import Struct, Int32ul, Bytes, this
import uuid
from struct import iter_unpack
import asyncio


class LoxoneExchange:
    _ws = None
    _callback = None
    _background_tasks = set()

    def __init__(self, host: str, token: LoxoneToken, encryption: EncryptionHandler = None):
        self.host = host
        self.__token = token
        self.__token_hash = token.get_token_hash()
        self.__encryption = encryption

    async def _receive_data(self):
        header = await self._ws.recv()

        fixed, msg_type, flags, reserved, payload_len = struct.unpack('<BBBBI', header)

        # print(f"Message {fixed} | type {msg_type} | length {payload_len}")

        payload = await self._ws.recv()

        if msg_type == 0:
            return json.loads(payload)

        if msg_type == 2:
            events = {str(uuid.UUID(bytes_le=uuid_bytes)): value for uuid_bytes, value in iter_unpack("16s d", payload)}
            return events

        if msg_type == 3:
            ev_data = Struct(
                "uuid" / Bytes(16),
                "uuidIcon" / Bytes(16),
                "textLength" / Int32ul,
                "text" / Bytes(this.textLength)
            )

            decoded = ev_data.parse(payload)
            return decoded.text.decode("utf-8")

        return None

    async def send_command(self, command):
        # enc_cmd = self.__encryption.encrypt(command)
        await self._ws.send(command)

        return await self._receive_data()

    async def start(self):
        self._ws = await websockets.connect(f"ws://{self.host}/ws/rfc6455")
        await self._ws.send(f"jdev/sys/keyexchange/{self.__encryption.get_session_key()}")
        await self._receive_data()

        await self.send_command(f"authwithtoken/{self.__token.get_token_hash()}/{self.__token.username}")

        await self._ws.send("jdev/sps/enablebinstatusupdate")
        await self._receive_data()

        # for task in self._background_tasks:
        #     task.cancel()
        # self._background_tasks.clear()
        #
        # tasks = [

        async def message_listener():
            while True:
                data = await self._receive_data()
                # print(data)
                if self._callback:
                    self._callback(data)
        #
        await asyncio.create_task(message_listener(), name="listener_task")
        # ]
        #
        # for task in tasks:
        #     self._background_tasks.add(task)
        #     task.add_done_callback(self._background_tasks.discard)

    async def stop(self):
        await self._ws.close()

    def handle_message(self, _callback):
        self._callback = _callback
