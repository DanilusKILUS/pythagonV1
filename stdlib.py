# stdlib.py
# Описываем простые "модули" для use <name>
# Каждый модуль представлен словарём: имена -> callables/значения
import math

# Попытка импортировать pygame и tensorflow, но не фатально, если их нет
try:
    import pygame
except Exception:
    pygame = None

try:
    import tensorflow as tf
except Exception:
    tf = None

def _make_pygame_module():
    if not pygame:
        return {}
    return {
        "init": pygame.init,
        "quit": pygame.quit,
        # можно расширить: display, draw, Surface, etc.
    }

def _make_tf_module():
    if not tf:
        return {}
    return {
        "version": lambda: tf.__version__,
        "const": tf.constant,
        # легко расширяется
    }

PYTHAGON_STDLIB = {
    "math": {
        "pi": math.pi,
        "e": math.e,
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "pow": math.pow,
        "abs": abs,
        "round": round,
        "max": max,
        "min": min,
    },
    "pygame": _make_pygame_module(),
    "tensorflow": _make_tf_module(),
    # можно добавить 'string', 'array' и т.д.
}
