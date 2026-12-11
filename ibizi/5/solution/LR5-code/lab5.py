"""Воспроизводит учебный обмен OpenPGP между двумя локальными профилями."""

import argparse
from contextlib import ExitStack
import hashlib
from pathlib import Path
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory


class Profile:
    def __init__(self, gpg, home, name, email):
        self.gpg = gpg
        self.home = home
        self.name = name
        self.passphrase = secrets.token_urlsafe(24)
        home.mkdir()
        uid = f"{name} <{email}>"
        self.run("--quick-generate-key", uid, "rsa3072", "cert,sign", "1y", unlock=True)
        self.fingerprint = self.get_fingerprint(uid)
        self.run("--quick-add-key", self.fingerprint, "rsa3072", "encr", "1y", unlock=True)

    def run(self, *args, unlock=False, expected=0):
        command = [self.gpg, "--homedir", str(self.home), "--batch", "--yes", "--no-tty"]
        password_input = None
        if unlock:
            command.extend(["--pinentry-mode", "loopback", "--passphrase-fd", "0"])
            password_input = self.passphrase + "\n"
        result = subprocess.run(
            [*command, *map(str, args)], input=password_input, capture_output=True,
            encoding="utf-8", errors="replace", check=False,
        )
        if result.returncode != expected:
            raise RuntimeError(f"{self.name}: {args[0]} ({result.returncode})\n{result.stderr}")
        return result.stdout, result.stderr

    def get_fingerprint(self, selector):
        listing, _ = self.run("--with-colons", "--fingerprint", "--list-keys", selector)
        return next(line.split(":")[9] for line in listing.splitlines() if line.startswith("fpr:"))

    def export_public(self, path):
        self.run("--armor", "--output", path, "--export", self.fingerprint)

    def certify(self, key_file, expected_fingerprint):
        self.run("--import", key_file)
        actual = self.get_fingerprint(expected_fingerprint)
        if actual != expected_fingerprint:
            raise RuntimeError("Отпечаток импортированного ключа отличается")
        # Локальная сертификация остаётся в связке участника при обычном экспорте.
        self.run("--local-user", self.fingerprint, "--quick-lsign-key", actual, unlock=True)
        checked, _ = self.run("--with-colons", "--check-sigs", actual)
        if not any(row.startswith(f"sig:!::1:{self.fingerprint[-16:]}") for row in checked.splitlines()):
            raise RuntimeError("Локальная сертификация не подтверждена")


def require_status(status, *codes):
    observed = {line.split()[1] for line in status.splitlines() if line.startswith("[GNUPG:] ")}
    if not set(codes).issubset(observed):
        raise RuntimeError(f"Ожидались статусы {codes}, получены {sorted(observed)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpg", default="gpg", help="путь к gpg.exe из Gpg4win")
    parser.add_argument("--out", type=Path, default=Path("result"), help="новый каталог результатов")
    parser.add_argument("--scratch", type=Path, help="короткий путь для временных профилей GnuPG")
    args = parser.parse_args()
    output = args.out.resolve()
    gpg_executable = shutil.which(args.gpg)
    if gpg_executable is None:
        parser.error("Не удалось найти программу GnuPG")
    gpg_path = Path(gpg_executable).resolve()
    gpgconf = gpg_path.with_name("gpgconf" + gpg_path.suffix)
    output.mkdir(parents=True)
    version = subprocess.check_output([gpg_path, "--version"], encoding="utf-8").splitlines()[0]
    print(version, flush=True)
    with TemporaryDirectory(prefix="lr5-", dir=args.scratch) as temporary, ExitStack() as cleanup:
        home = Path(temporary)
        # Останавливаем агенты до очистки временных каталогов, в том числе при ошибке создания ключа.
        for role in ("A", "B"):
            cleanup.callback(subprocess.run, [gpgconf, "--homedir", home / role, "--kill", "all"], capture_output=True)
        sender = Profile(gpg_path, home / "A", "IBIZI Participant A", "student-a@example.test")
        recipient = Profile(gpg_path, home / "B", "IBIZI Participant B", "student-b@example.test")
        exchange(sender, recipient, output)


def exchange(sender, recipient, output):
    a_key, b_key = output / "A-public.asc", output / "B-public.asc"
    sender.export_public(a_key)
    recipient.export_public(b_key)
    sender.certify(b_key, recipient.fingerprint)
    recipient.certify(a_key, sender.fingerprint)
    print(f"A  RSA 3072 / RSA 3072   {sender.fingerprint}")
    print(f"B  RSA 3072 / RSA 3072   {recipient.fingerprint}")
    print("IMPORT A <-> B: fingerprints match; both local certifications valid")

    document = output / "document.txt"
    source = "Конфиденциальная информация\n".encode("utf-8")
    document.write_bytes(source)

    # Шифротекст адресован только B. A подписывает его лишь во втором опыте.
    for label, sign_options in (
        ("unsigned", ()), ("signed", ("--local-user", sender.fingerprint, "--sign")),
    ):
        encrypted = output / f"document-{label}.gpg"
        decrypted = output / f"decrypted-{label}.txt"
        sender.run(
            "--output", encrypted, "--recipient", recipient.fingerprint, *sign_options,
            "--encrypt", document, unlock=bool(sign_options),
        )
        status, _ = recipient.run("--status-fd", "1", "--output", decrypted, "--decrypt", encrypted, unlock=True)
        require_status(status, "DECRYPTION_OKAY")
        if decrypted.read_bytes() != source:
            raise RuntimeError("Расшифрованный файл отличается от оригинала")
        if sign_options:
            require_status(status, "GOODSIG", "VALIDSIG")
            if f"[GNUPG:] VALIDSIG {sender.fingerprint} " not in status:
                raise RuntimeError("Подпись сделана другим ключом")
        elif "[GNUPG:] GOODSIG " in status or "[GNUPG:] VALIDSIG " in status:
            raise RuntimeError("В шифротексте без подписи обнаружена подпись")
        print(f"{encrypted.name}: DECRYPTION_OKAY, bytes match")
        print("  GOODSIG + VALIDSIG (A)" if sign_options else "  No signature in the message")
    print(f"SHA-256 of original and both decrypted files:\n  {hashlib.sha256(source).hexdigest()}")

    signature = output / "document.txt.sig"
    sender.run("--local-user", sender.fingerprint, "--output", signature, "--detach-sign", document, unlock=True)
    status, _ = recipient.run("--status-fd", "1", "--verify", signature, document)
    require_status(status, "GOODSIG", "VALIDSIG")
    if f"[GNUPG:] VALIDSIG {sender.fingerprint} " not in status:
        raise RuntimeError("Отделённая подпись сделана другим ключом")
    print("document.txt + document.txt.sig: GOODSIG + VALIDSIG (A), exit 0")

    modified = output / "document-modified.txt"
    modified.write_bytes(source.removesuffix(b"\n") + b",\n")
    status, _ = recipient.run("--status-fd", "1", "--verify", signature, modified, expected=1)
    require_status(status, "BADSIG")
    print("document-modified.txt + document.txt.sig: BADSIG, exit 1")


if __name__ == "__main__":
    main()
