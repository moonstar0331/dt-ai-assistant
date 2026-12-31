"""Model access contract used by the agent layer.

The agent never talks to a model vendor directly. Today the only implementation is the local
``LlamaServer``; any other implementation must stay local as well (no external AI providers).
"""

from typing import Any, Protocol


class ModelGateway(Protocol):
    def count_tokens(self, messages: list[dict[str, Any]]) -> int:
        """Count the local model's input tokens before a bounded authoring request."""
        ...

    def complete(self, messages: list[dict[str, Any]], schema: dict[str, Any], *, max_tokens: int = ...,
                 timeout: float | None = ...) -> Any:
        """Return a completion whose ``reply`` is JSON text that matches ``schema``.

        ``timeout`` shortens the limit of the implementation for this call. Implementations raise ``TimeoutError`` when the model does not answer in time.
        """
