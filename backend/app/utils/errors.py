class MehmetOSError(Exception):
    status_code = 400
    code = "mehmets_os_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class PolicyViolation(MehmetOSError):
    status_code = 403
    code = "policy_violation"


class ApprovalError(MehmetOSError):
    status_code = 409
    code = "approval_error"


class NotFoundError(MehmetOSError):
    status_code = 404
    code = "not_found"


class AuthenticationError(MehmetOSError):
    status_code = 401
    code = "authentication_error"

