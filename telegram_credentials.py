"""Local Windows credential storage; never write tokens to project files."""
def backend():
 import sys
 if sys.platform != 'win32': raise RuntimeError('Хранилище доступно только в Windows')
 from keyring.backends.Windows import WinVaultKeyring
 return WinVaultKeyring()
def get_token():
 return backend().get_password('GeoLead.Telegram','bot')
def save_token(token):
 backend().set_password('GeoLead.Telegram','bot',token)
def forget_token():
 from keyring.errors import PasswordDeleteError
 try: backend().delete_password('GeoLead.Telegram','bot')
 except PasswordDeleteError: pass
