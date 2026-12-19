"""
Only this file knows about the api, all other files know nothing
"""
from urllib.parse import quote

import requests

API_URL = "http://127.0.0.1:8000"


class ApiError(Exception):
    """Error for client"""


class ApiClient:
    def __init__(self, base_url: str = API_URL, timeout: float = 10):
        self.base_url = base_url
        self.timeout = timeout

    # --- internal function, all requests go through here -------------
    def _request(self, method: str, path: str, **kwargs):
        try:
            response = requests.request(
                method, self.base_url + path, timeout=self.timeout, **kwargs
            )
        except requests.Timeout:
            raise ApiError("The API didn't respond in time.")
        except requests.ConnectionError:
            raise ApiError("API non accessible. Did you start uvicorn?")

        if not response.ok:
            # API sends {"detail": "..."} when there is an error
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            if not isinstance(detail, str):
                detail = f"Error in API (code {response.status_code})"
            raise ApiError(detail)

        return response.json()

    # --- a method for each endpoint ------------
    def health(self) -> bool:
        try:
            self._request("GET", "/health")
            return True
        except ApiError:
            return False

    def list_models(self) -> list[str]:
        return self._request("GET", "/models")

    def list_versions(self, model: str) -> list[str]:
        return self._request("GET", f"/models/{quote(model)}/versions")

    def get_version(self, model: str, version: str) -> dict:
        return self._request(
            "GET", f"/models/{quote(model)}/versions/{quote(version)}"
        )

    def predict(self, url: str, model: str, version: str) -> dict:
        body = {"url": url, "model_name": model, "model_version": version}
        return self._request("POST", "/predict", json=body)
