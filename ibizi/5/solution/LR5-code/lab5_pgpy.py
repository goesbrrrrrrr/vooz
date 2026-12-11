"""Выполняет опыт OpenPGP между двумя локальными участниками через PGPy."""

import argparse
from datetime import timedelta
import hashlib
from importlib.metadata import version
from pathlib import Path
import secrets
import warnings

from pgpy import PGPKey, PGPMessage, PGPSignature, PGPUID
from pgpy.constants import (
    CompressionAlgorithm, HashAlgorithm, KeyFlags, PubKeyAlgorithm,
    SignatureType, SymmetricKeyAlgorithm,
)


def create_key(label):
    key = PGPKey.new(PubKeyAlgorithm.RSAEncryptOrSign, 3072)
    identity = PGPUID.new(
        f"IBIZI Participant {label}", email=f"student-{label.lower()}@example.test",
    )
    key.add_uid(
        identity, usage={KeyFlags.Certify, KeyFlags.Sign},
        hashes=[HashAlgorithm.SHA256], ciphers=[SymmetricKeyAlgorithm.AES256],
        compression=[CompressionAlgorithm.ZLIB], key_expiration=timedelta(days=365),
    )
    encryption_key = PGPKey.new(PubKeyAlgorithm.RSAEncryptOrSign, 3072)
    key.add_subkey(encryption_key, usage={KeyFlags.EncryptCommunications, KeyFlags.EncryptStorage})
    passphrase = secrets.token_urlsafe(24)
    key.protect(passphrase, SymmetricKeyAlgorithm.AES256, HashAlgorithm.SHA256)
    return key, passphrase


def export_public(key, path):
    path.write_text(str(key.pubkey), encoding="ascii")


def import_and_certify(owner, password, path, expected_fingerprint):
    key, _ = PGPKey.from_file(str(path))
    if not key.is_public or key.fingerprint != expected_fingerprint:
        raise RuntimeError("Импортированный открытый ключ не совпадает с переданным")
    identity = next(iter(key.userids))
    with owner.unlock(password):
        certification = owner.certify(
            identity, SignatureType.Generic_Cert, exportable=False, hash=HashAlgorithm.SHA256,
        )
    # Локальная сертификация хранится в импортированном ключе только для этого участника.
    identity |= certification
    if certification.exportable or not owner.pubkey.verify(identity, certification):
        raise RuntimeError("Не подтверждена локальная сертификация")
    return key


def round_trip(sender, sender_password, sender_public, recipient, recipient_password, recipient_public, output):
    document = output / "document.txt"
    source = "Конфиденциальная информация\n".encode("utf-8")
    document.write_bytes(source)

    for label in ("unsigned", "signed"):
        message = PGPMessage.new(str(document), file=True, format="b", compression=CompressionAlgorithm.ZLIB)
        if label == "signed":
            with sender.unlock(sender_password):
                message |= sender.sign(message, hash=HashAlgorithm.SHA256)

        encrypted = recipient_public.encrypt(message, cipher=SymmetricKeyAlgorithm.AES256)
        envelope = output / f"document-{label}.gpg"
        envelope.write_bytes(bytes(encrypted))
        with recipient.unlock(recipient_password):
            restored = recipient.decrypt(PGPMessage.from_file(str(envelope)))
        actual = bytes(restored.message)
        (output / f"decrypted-{label}.txt").write_bytes(actual)
        if actual != source:
            raise RuntimeError(f"Содержимое после расшифрования {envelope.name} изменилось")
        if label == "signed":
            if not sender_public.verify(restored):
                raise RuntimeError("Встроенная подпись A не прошла проверку")
        elif restored.is_signed:
            raise RuntimeError("В документе без подписи обнаружена подпись")
        signed_result = "valid signature by A" if label == "signed" else "no signature"
        print(f"{envelope.name}: decrypted, byte-for-byte match, {signed_result}")
    print(f"SHA-256 of original and both decrypted files:\n  {hashlib.sha256(source).hexdigest()}")

    signature_file = output / "document.txt.sig"
    with sender.unlock(sender_password):
        signature_file.write_bytes(bytes(sender.sign(source, hash=HashAlgorithm.SHA256)))
    signature = PGPSignature.from_file(str(signature_file))
    if not sender_public.verify(document.read_bytes(), signature):
        raise RuntimeError("Отделённая подпись оригинала не прошла проверку")
    print("document.txt + document.txt.sig: signature valid")

    modified = output / "document-modified.txt"
    modified.write_bytes(source.removesuffix(b"\n") + b",\n")
    if sender_public.verify(modified.read_bytes(), signature):
        raise RuntimeError("Изменённый документ прошёл проверку со старой подписью")
    print("document-modified.txt + document.txt.sig: signature INVALID")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("result"), help="новый каталог результатов")
    output = parser.parse_args().out.resolve()
    output.mkdir(parents=True)
    # Идентичность в учебном опыте проверяется полным отпечатком и локальной сертификацией.
    warnings.filterwarnings("ignore", category=UserWarning, message=r"TODO:.*(self-sigs|revocation|disabled).*")
    print(f"PGPy {version('PGPy')}", flush=True)
    sender, sender_password = create_key("A")
    recipient, recipient_password = create_key("B")
    a_key, b_key = output / "A-public.asc", output / "B-public.asc"
    export_public(sender, a_key)
    export_public(recipient, b_key)
    sender_public = import_and_certify(recipient, recipient_password, a_key, sender.fingerprint)
    recipient_public = import_and_certify(sender, sender_password, b_key, recipient.fingerprint)
    print(f"A  RSA 3072 / RSA 3072   {sender.fingerprint}")
    print(f"B  RSA 3072 / RSA 3072   {recipient.fingerprint}")
    print("IMPORT A <-> B: fingerprints match; both local certifications valid")
    round_trip(sender, sender_password, sender_public, recipient, recipient_password, recipient_public, output)


if __name__ == "__main__":
    main()
