"""Select a single public SSH key for this Strix installation."""
import re
import subprocess


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args, data=None):
    return subprocess.run(args, text=True, input=data, check=True, stdout=subprocess.PIPE).stdout.strip()


def key_details(text):
    # No authorized_keys options, extra keys, arbitrary comments or private material.
    fields = text.strip().split()
    require(len(text.strip().splitlines()) == 1 and len(fields) >= 2 and
            fields[0] in ("ssh-ed25519", "ssh-rsa", "ecdsa-sha2-nistp256",
                          "ecdsa-sha2-nistp384", "ecdsa-sha2-nistp521") and
            re.fullmatch(r"[a-zA-Z0-9+/]{32,2048}={0,2}", fields[1]),
            "Supply one plain OpenSSH public key, preferably ssh-ed25519.")
    key = " ".join(fields[:2])
    fingerprint = run("ssh-keygen", "-lf", "-", "-E", "sha256", data=key + "\n")
    require(fields[0] != "ssh-rsa" or int(fingerprint.split()[0]) >= 3072,
            "RSA keys must be at least 3072 bits.")
    return key, fingerprint


def public_key(text):
    key, fingerprint = key_details(text)
    print("Operator key:", fingerprint)
    return key


def github_key(text):
    # Never display remote comments or implicitly grant access to every key.
    lines = [line for line in text.splitlines() if line.strip()]
    require(lines, "GitHub returned no SSH keys.")
    choices = [key_details(line) for line in lines]
    print("Compare the SHA256 fingerprint with your SSH client before selecting.")
    for number, (_, fingerprint) in enumerate(choices, 1):
        print(f"  {number}) {fingerprint}")
    choice = input("Choose one SSH key number (Enter to cancel): ").strip()
    require(choice, "Key selection cancelled.")
    require(choice in {str(i) for i in range(1, len(choices) + 1)}, "Invalid SSH key number.")
    key, fingerprint = choices[int(choice) - 1]
    print("Operator key:", fingerprint)
    return key
