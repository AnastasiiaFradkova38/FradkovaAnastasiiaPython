from typing import Protocol, runtime_checkable


class HasId(Protocol):
    @property
    def id(self) -> int: ...


class Notifier(Protocol):
    def send(self, recipient: str, message: str) -> None: ...


@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict[str, object]: ...