import logging

from functools import wraps
from time import perf_counter
from typing import Callable, ParamSpec, TypeVar


P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger(__name__)


def measure_time(func: Callable[P, R]) -> Callable[P, R]:
    """함수의 실행 시간을 측정하는 데코레이터."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = perf_counter()

        try:
            return func(*args, **kwargs)
        finally:
            elapsed = perf_counter() - start
            print(f"[실행 시간] {func.__name__}: {elapsed:.4f}초")

    return wrapper


def log_errors(func: Callable[P, R]) -> Callable[P, R]:
    """함수 실행 중 발생한 오류를 기록하고 다시 전달하는 데코레이터."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except Exception as error:
            logger.error(
                "함수 %s 실행 중 오류 발생: %s",
                func.__name__,
                error,
            )
            raise

    return wrapper