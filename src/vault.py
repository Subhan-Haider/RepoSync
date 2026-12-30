"""Use only native secure stores, without a plaintext backend."""
import sys, secrets, threading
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
            token = store().get_password('RepoSync/GitHub', login.lower())
            if token:
                return token
        except Exception:
            pass
        raise RuntimeError('Unlock your system keyring and reconnect GitHub.')

    def save(login, token):
        try:
            store().set_password('RepoSync/GitHub', login.lower(), token)
        except Exception:
            raise RuntimeError('Unlock Keychain or Secret Service to save GitHub access.') from None

    def delete(login):
        try:
            backend = store()
            if backend.get_password('RepoSync/GitHub', login.lower()):
                backend.delete_password('RepoSync/GitHub', login.lower())
        except Exception:
            raise RuntimeError('Unlock your system keyring before disconnecting.') from None

_key_lock = threading.Lock()

def recovery_key(create=False):
    service = 'RepoSync/Recovery/v1'
    with _key_lock:
        if sys.platform == 'win32':
            value = read('inventory',target=service)
        else:
            backend = store()
            value = backend.get_password(service,'inventory')
        if value is None and create:
            value = secrets.token_hex(32)
            if sys.platform == 'win32':
                save('inventory',value,target=service)
            else:
                backend.set_password(service,'inventory',value)
        if not value:
            raise RuntimeError('Recovery key unavailable. Use the original computer and OS account.')
        return bytes.fromhex(value)
