import hashlib
import hmac
import time
from urllib.parse import urlencode

TOKEN = "123456:test-token"


def sign(token: str, fields: dict) -> str:
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    return hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()


def build_init_data(token: str, user_id: int = 1, username: str = "alice") -> str:
    fields = {
        "auth_date": str(int(time.time())),
        "query_id": "AAEmock",
        "user": f'{{"id":{user_id},"first_name":"Alice","username":"{username}"}}',
    }
    fields["hash"] = sign(token, fields)
    return urlencode(fields)
