"""Token-based identity checks for the local demo."""
import hashlib
import hmac
import secrets


class IdentityVerifier:
    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).digest()

    def issue(self):
        # Return the token once; store only its digest.
        token = secrets.token_urlsafe(32)
        return token, self.digest(token)

    def verify(self, expected, supplied):
        return expected is not None and hmac.compare_digest(
            expected, self.digest(supplied)
        )
