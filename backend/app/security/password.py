"""
Şifre Güvenliği
---------------
- bcrypt hash/verify
- Şifre güç kontrolü (uzunluk, büyük/küçük harf, rakam, özel karakter)
"""

import re
import bcrypt

# Şifre gereksinimleri (auth-security.md'den)
PASSWORD_MIN_LENGTH = 8
FORBIDDEN_PATTERNS = ["password", "123456", "qwerty", "finva"]


def hash_password(password: str) -> str:
    """Şifreyi bcrypt ile hash'ler."""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Düz metin şifreyi hash ile karşılaştırır."""
    try:
        plain_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(plain_bytes, hashed_bytes)
    except Exception:
        return False


def validate_password_strength(password: str) -> list[str]:
    """
    Şifre güç kurallarını kontrol eder.
    Hata varsa hata mesajları listesi döner, yoksa boş liste.
    """
    errors = []

    if len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"Şifre en az {PASSWORD_MIN_LENGTH} karakter olmalıdır.")

    if not re.search(r"[A-Z]", password):
        errors.append("Şifre en az bir büyük harf içermelidir.")

    if not re.search(r"[a-z]", password):
        errors.append("Şifre en az bir küçük harf içermelidir.")

    if not re.search(r"\d", password):
        errors.append("Şifre en az bir rakam içermelidir.")

    if not re.search(r"[!@#$%^&*()_+\-=\[\]{}|;':\",./<>?]", password):
        errors.append("Şifre en az bir özel karakter içermelidir (!@#$%^&* vb.).")

    password_lower = password.lower()
    for pattern in FORBIDDEN_PATTERNS:
        if pattern in password_lower:
            errors.append(f"Şifre '{pattern}' içeremez.")

    return errors
