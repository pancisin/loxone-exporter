from typing import Dict

class LoxoneEntity:
    def __init__(self, uuid: str, name: str):
        # self.uuid = str(UUID(uuid[:23] + '-' + uuid[23:]))
        self.uuid = uuid
        self.name = name

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.__str__()


class Room(LoxoneEntity):
    pass


class Category(LoxoneEntity):
    type: str

    def __init__(self, uuid: str, name: str, type: str):
        super().__init__(uuid, name)

        self.type = type


class Control(LoxoneEntity):
    def __init__(self, uuid: str, name: str, type: str, room: Room, cat: Category, states: Dict[str, str]):
        super().__init__(uuid, name)

        self.type = type
        self.room = room
        self.cat = cat

        self.states = []
        for name, uuid in states.items():
            self.states.append(ControlState(uuid, name, self))


class ControlState(LoxoneEntity):
    def __init__(self, uuid: str, name: str, control: Control):
        super().__init__(uuid, name)

        self.control = control

    def __str__(self):
        return f"{self.control.name}({self.name})"
