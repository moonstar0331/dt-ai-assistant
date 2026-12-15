"""Compatibility entry point for the local map assistant."""

if not __package__:
    import _bootstrap

from app.agent.workflow import create_plan
from app.api.routes import INFERENCE_TIMEOUT, ApiError, NoRedirect, create_server, session_verifier
from app.main import SERVER_ROOT, main, parse_server_args, read_server_env


def __getattr__(name):
    # Frozen offline evaluators use these imports. Serving does not load the legacy modules.
    if name == "parse_answer":
        from tools.train_generative_map_assistant import parse_answer

        return parse_answer
    if name == "has_target_boundary":
        from tools.analyze_map_assistant import has_target_boundary

        return has_target_boundary
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


if __name__ == "__main__":
    main()
