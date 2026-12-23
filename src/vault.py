"""Use only native secure stores, without a plaintext backend."""
import sys
if sys.platform == 'win32':
    from windows_vault import *
else:
    def store():
        if sys.platform == 'darwin':
            from keyring.backends.macOS import Keyring
        else:
            from keyring.backends.SecretService import Keyring
        return Keyring()

    def read(login):
        try:
            token = store().get_password('Branchport/GitHub', login.lower())
            if token:
                return token
        except Exception:
            pass
        raise RuntimeError('Unlock your system keyring and reconnect GitHub.')

    def save(login, token):
        try:
            store().set_password('Branchport/GitHub', login.lower(), token)
        except Exception:
            raise RuntimeError('Unlock Keychain or Secret Service to save GitHub access.') from None

    def delete(login):
        try:
            backend = store()
            if backend.get_password('Branchport/GitHub', login.lower()):
                backend.delete_password('Branchport/GitHub', login.lower())
        except Exception:
            raise RuntimeError('Unlock your system keyring before disconnecting.') from None
