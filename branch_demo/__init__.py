__all__ = ['router']


def __getattr__(name: str):
    """Keep the engine importable without eagerly requiring the HTTP stack."""
    if name == 'router':
        from .router import router

        return router
    raise AttributeError(name)
