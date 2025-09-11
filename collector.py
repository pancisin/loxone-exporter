from loxwebsocket import LoxWs

from loxone_api import LoxoneApi
from loxone_token import LoxoneToken
from pathlib import Path
import json
from loxone_models import Room, Category, Control, ControlState
from typing import Dict, List
import asyncio


class LoxoneState:
    state: ControlState
    value = None

    def __init__(self, state: ControlState):
        self.state = state

    def update(self, value):
        self.value = value

    def get_room_name(self):
        if self.state.control.room is not None:
            return self.state.control.room.name
        return None

    def get_category_name(self):
        if self.state.control.cat is not None:
            return self.state.control.cat.name
        return None


class LoxoneCollector:
    __state_map: Dict[str, ControlState] = None
    __data: Dict[str, LoxoneState] = {}
    __on_update: None

    def __init__(self, host: str, username: str, password: str):
        self.__host = host
        self.__username = username
        self.__password = password

    def set_on_update(self, callback):
        self.__on_update = callback

    def __get_state_map(self, structure, allowed_states: List[str]):
        room_map = {uuid: Room(uuid, r["name"]) for uuid, r in structure["rooms"].items()}
        category_map = {uuid: Category(uuid, c["name"], type=c["type"]) for uuid, c in structure["cats"].items()}
        controls = [
            Control(uuid, c["name"], type=c.get("type"), room=room_map.get(c.get("room")),
                    cat=category_map.get(c.get("cat")), states=c.get("states")) for
            uuid, c in
            structure["controls"].items()]

        # allowed_states = ["tempActual", "activeMoodsNum", "humidityActual", "position", "value"]

        return {state.uuid: state for control in controls for state in control.states if state.name in allowed_states}

    def __update_state(self, state: ControlState, value):
        if state.uuid not in self.__data:
            self.__data[state.uuid] = LoxoneState(state)

        self.__data[state.uuid].update(value)

        if self.__on_update is not None:
            self.__on_update(self.__data)

    async def __handle_message(self, data, message_type):
        # print("message received", message_type)
        if isinstance(data, dict):
            for uuid, value in data.items():
                state = self.__state_map.get(bytes(uuid).decode("utf-8"))
                if state is not None:
                    data[uuid] = {
                        "value": value,
                        "state": state
                    }

                    self.__update_state(state, value)

        # if isinstance(data, list):
        #     for item in data:
        #         if isinstance(item, dict):
        #             for uuid, value in item.items():
        #                 state = self.__state_map.get(uuid)
        #                 if state is not None:
        #                     print(f"State {state.name} in {state.control.room.name} = ", value)

    def load_structure_file(self, metric_names: List[str]):
        token = LoxoneToken(self.__host)
        token.acquire(self.__username, self.__password)

        api = LoxoneApi(token)

        lox_version = api.get_lox_app_version()
        print(f"Loxone version: {lox_version}")

        structure_file = Path("LoxAPP3.json")
        if not structure_file.is_file():
            json_data = api.get_structure_file()
            structure_file.write_text(json_data, encoding="utf-8")

        structure_data = structure_file.read_text(encoding="utf-8")
        structure = json.loads(structure_data)
        self.__state_map = self.__get_state_map(structure, metric_names)

    async def start(self):
        ws_api = LoxWs()
        ws_api.add_message_callback(self.__handle_message, message_types=[0, 2])

        await ws_api.connect(
            user=self.__username,
            password=self.__password,
            loxone_url="http://" + self.__host,
            receive_updates=True
        )

        while True:
            await asyncio.sleep(10)

    def collect(self):
        return self.__data
