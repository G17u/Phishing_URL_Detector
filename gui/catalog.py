from gui.workers import run_async


class ModelCatalog:
    """Remembers what the API told us about models and versions.

    Many selectors can share one catalog, so the model list is requested
    only once and every model's versions are requested only once too.
    """

    def __init__(self, api):
        self.api = api
        self._models = None  # None = not loaded yet
        self._versions = {}  # model name -> list of versions

    def clear(self):
        """Forget everything: the next request goes to the API again."""
        self._models = None
        self._versions = {}

    def cached_versions(self, model: str):
        """Versions already known (no network), or None."""
        return self._versions.get(model)

    def get_models(self, on_success, on_error, owner=None):
        if self._models is not None:
            on_success(self._models)  # already known: answer immediately
            return
        run_async(self.api.list_models,
                  on_success=lambda models: self._store_models(models, on_success),
                  on_error=on_error, owner=owner)

    def get_versions(self, model: str, on_success, on_error, owner=None):
        if model in self._versions:
            on_success(self._versions[model])
            return
        run_async(self.api.list_versions, model,
                  on_success=lambda versions: self._store_versions(model, versions, on_success),
                  on_error=on_error, owner=owner)

    def _store_models(self, models, on_success):
        self._models = models
        on_success(models)

    def _store_versions(self, model, versions, on_success):
        self._versions[model] = versions
        on_success(versions)

