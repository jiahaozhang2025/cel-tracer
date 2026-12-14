"""cel-tracer: trace illustrations into compact SVG, ink lines over flat colors, fitted to a size budget."""
__version__ = '0.1.0'

from .core import DEFAULT_BUDGET, Trace, Tracer, settings, trace  # noqa: E402

__all__ = ['DEFAULT_BUDGET', 'Trace', 'Tracer', 'settings', 'trace', '__version__']
