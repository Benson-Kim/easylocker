from datetime import timedelta

from app.shared.limits import Limit

SIGN_INS_PER_ADDRESS = Limit("sign_in.address", 60, timedelta(minutes=5))
PASSWORDS_PER_ACCOUNT = Limit("password.account", 10, timedelta(minutes=15))
CODES_TRIED_PER_ACCOUNT = Limit("code.account", 10, timedelta(minutes=15))
CODE_REQUESTS_PER_ADDRESS = Limit("code_request.address", 30, timedelta(minutes=10))
CODE_REQUESTS_CLOSE_TOGETHER = Limit("code_request.pause", 1, timedelta(seconds=30))
CODE_REQUESTS_PER_ACCOUNT = Limit("code_request.account", 5, timedelta(hours=1))
