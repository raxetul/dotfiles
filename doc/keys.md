# Key generation scripts

**Rule: P-384 is the standard key. ML-DSA is for special keys** (file signing, own certificates, PQ tests).

Two scripts make keys. Choose by purpose. When in doubt, use `ssh-gen`. Both live in `scripts/` (on `PATH` through the `~/.scripts` symlink).

| Purpose                        | Script         | Algorithm                     | Directory   |
| ------------------------------ | -------------- | ----------------------------- | ----------- |
| SSH, GitHub, web, servers      | `ssh-gen`      | ECDSA P-384 (**standard**)    | `~/.ssh/`   |
| File signing, own certificates | `mldsa-gen`    | ML-DSA (FIPS 204) (special)   | `~/.keys/`  |
| Commit signing (GPG)           | `gpg-setup.sh` | Ed25519 / Cv25519 (unchanged) | `~/.gnupg/` |

```mermaid
flowchart TD
    Q{What is the key for?}
    Q -->|SSH login, GitHub, web| S["ssh-gen &lt;name&gt; (STANDARD)"]
    Q -->|Sign files, own certificates| M["mldsa-gen &lt;name&gt; (special)"]
    S --> SF["~/.ssh/&lt;name&gt;_p384 (+ .pub)"]
    M --> MF["~/.keys/&lt;name&gt;_ml-dsa-65.pem (+ .pub.pem)"]
```

## Output file names

| Script      | Private key                         | Public key                              |
| ----------- | ----------------------------------- | --------------------------------------- |
| `ssh-gen`   | `~/.ssh/<name>_p384`                | `~/.ssh/<name>_p384.pub`                |
| `mldsa-gen` | `~/.keys/<name>_ml-dsa-<level>.pem` | `~/.keys/<name>_ml-dsa-<level>.pub.pem` |

`<level>` is `44`, `65` (default) or `87`. The private key has mode 600. The key directory has mode 700.
No script asks for a passphrase. Keys have no passphrase. Only the file mode protects them.
Both scripts refuse to overwrite an existing key. They print a message and exit 0.
The scripts never rename or delete existing keys.

`ssh-gen` prints the short key type (now `p384`) as the only line on stdout. This also happens when the key
already exists. All other messages and all `ssh-keygen` output go to stderr (`ssh-keygen -q` shows no fingerprint
or randomart). Callers capture the type: `type="$(ssh-gen <alias>)"`. They build the file name from it.
`ssh-gen --type` prints the type without a key. Only `ssh-gen` defines the type.

## Usage

```sh
ssh-gen <name>                       # ECDSA P-384, no passphrase; prints the short key type (p384)
ssh-gen --type                       # prints the short key type only, makes no key
mldsa-gen <name>                     # ML-DSA-65, no passphrase
mldsa-gen -a 87 <name>               # ML-DSA-87
ssh-get-pub-key <name>               # prints ~/.ssh/<name>.pub, else ~/.ssh/<name>_<type>.pub
add-ssh-key-for-host <host> [user] [alias]
```

`add-ssh-key-for-host` first gets the key type with `ssh-gen --type`. It writes the `Host` alias as
`<alias>-<type>` (for example `example.org-p384`) and uses the key `~/.ssh/<alias>_<type>`.
It runs `ssh-gen <alias>`, which skips key creation if the file exists, so an existing typed key is reused.
The alias check uses the suffixed name. An old `Host <alias>` block or `~/.ssh/<alias>` key does not block the
script, and the script never changes or deletes them.
The block also gets `IdentitiesOnly yes`, so ssh offers only that key to the host.
At the end the script prints `ssh <alias>-<type>` and the public key, so you can upload it.

`mldsa-gen` needs OpenSSL 3.5 or newer. It checks for ML-DSA support and stops with an error if it is missing.

## Why P-384 is the default

A signature or identity key must resist forgery only at the time it is used. An attacker cannot forge a
login later with a recorded session. The "record now, decrypt later" risk applies to secrecy, so it sits in
the transport, not in the identity key.

| Part                | Job                      | "Record now, decrypt later" risk | Status                                  |
| ------------------- | ------------------------ | -------------------------------- | --------------------------------------- |
| Identity key        | Prove who you are        | None (checked at login time)     | ECDSA P-384 (`ssh-gen`) is acceptable   |
| Key exchange        | Agree on the session key | Yes                              | `mlkem768x25519-sha256` in OpenSSH 10   |
| Symmetric cipher    | Encrypt the data         | Low with a 256-bit key           | Use a modern AEAD cipher                |

VERIFY THIS: check the OpenSSH 10 default key exchange against the OpenSSH release notes.

Use `mldsa-gen` only for special keys: file signing, own certificates and PQ tests.

## Why SSH keys cannot be ML-DSA

- OpenSSH has no ML-DSA key type, so `ssh-keygen` cannot make one.
- GnuPG has no ML-DSA, so `gpg-setup.sh` stays on Ed25519 / Cv25519.
- SSH key exchange is a separate setting. These scripts do not change it.
