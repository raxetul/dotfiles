# Key generation scripts

Two scripts make keys. Choose by purpose. Both live in `scripts/` (on `PATH` through the `~/.scripts` symlink).

| Purpose                        | Script         | Algorithm                     | Directory   |
| ------------------------------ | -------------- | ----------------------------- | ----------- |
| SSH, GitHub, web, servers      | `ssh-gen`      | ECDSA P-384                   | `~/.ssh/`   |
| File signing, own certificates | `mldsa-gen`    | ML-DSA (FIPS 204)             | `~/.keys/`  |
| Commit signing (GPG)           | `gpg-setup.sh` | Ed25519 / Cv25519 (unchanged) | `~/.gnupg/` |

```mermaid
flowchart TD
    Q{What is the key for?}
    Q -->|SSH login, GitHub, web| S["ssh-gen &lt;name&gt;"]
    Q -->|Sign files, own certificates| M["mldsa-gen &lt;name&gt;"]
    S --> SF["~/.ssh/&lt;name&gt;_p384 (+ .pub)"]
    M --> MF["~/.keys/&lt;name&gt;_ml-dsa-65.pem (+ .pub.pem)"]
```

## Output file names

| Script      | Private key                         | Public key                              |
| ----------- | ----------------------------------- | --------------------------------------- |
| `ssh-gen`   | `~/.ssh/<name>_p384`                | `~/.ssh/<name>_p384.pub`                |
| `mldsa-gen` | `~/.keys/<name>_ml-dsa-<level>.pem` | `~/.keys/<name>_ml-dsa-<level>.pub.pem` |

`<level>` is `44`, `65` (default) or `87`. The private key has mode 600. The key directory has mode 700.
Both scripts refuse to overwrite an existing key. They print a message and exit 0.
The scripts never rename or delete existing keys.

## Usage

```sh
ssh-gen <name>                       # ECDSA P-384, prompts for a passphrase
mldsa-gen <name>                     # ML-DSA-65, no passphrase
mldsa-gen -a 87 <name>               # ML-DSA-87
mldsa-gen --encrypt <name>           # passphrase-protected private key (AES-256)
ssh-get-pub-key <name>               # prints ~/.ssh/<name>.pub, else ~/.ssh/<name>_p384.pub
add-ssh-key-for-host <host> [user] [alias]
```

`add-ssh-key-for-host` uses an existing `~/.ssh/<alias>` key if one is there. Otherwise it runs `ssh-gen <alias>`
and writes `IdentityFile ~/.ssh/<alias>_p384`.

`mldsa-gen` needs OpenSSL 3.5 or newer. It checks for ML-DSA support and stops with an error if it is missing.

## Why SSH keys cannot be ML-DSA

- OpenSSH has no ML-DSA key type, so `ssh-keygen` cannot make one.
- GnuPG has no ML-DSA, so `gpg-setup.sh` stays on Ed25519 / Cv25519.
- SSH key exchange is a separate setting. These scripts do not change it.
