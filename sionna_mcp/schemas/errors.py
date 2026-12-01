from __future__ import annotations

import traceback as tb_mod
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    debug_log: str | None = None
    log_file: str | None = None


def make_error(
    code: str,
    message: str,
    debug_log: str | None = None,
    *,
    exc: BaseException | None = None,
) -> dict:
    from ..config import config  # local import to avoid circular

    log_file: str | None = None

    if config.debug or exc is not None:
        tb_str = debug_log
        if exc is not None and debug_log is None:
            tb_str = "".join(tb_mod.format_exception(type(exc), exc, exc.__traceback__))

        if tb_str and config.artifacts_root:
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            log_path = config.artifacts_root / "logs" / f"err_{ts}.txt"
            try:
                log_path.parent.mkdir(parents=True, exist_ok=True)
                log_path.write_text(f"[{code}] {message}\n\n{tb_str}")
                log_file = str(log_path)
            except Exception:
                pass

        debug_log = tb_str if config.debug else None

    return ErrorResponse(
        error_code=code,
        message=message,
        debug_log=debug_log,
        log_file=log_file,
    ).model_dump()
