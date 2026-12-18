"""Generate a signed localhost feed without using a production key."""
import json
import os
from pathlib import Path
import sys
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import update_version_manifest as upstream

work, expected_public_key, version = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
feed = Path("arch-upgrade-lab/feed")
assert upstream.DOWNLOAD_BASE == "https://localhost:8443/"
signer = serialization.load_pem_private_key(
    (work / "fixture.pem").read_bytes(), password=None, backend=default_backend()
)
if not isinstance(signer, Ed25519PrivateKey):
    raise SystemExit("Expected a disposable Ed25519 key")
public = signer.public_key()
if public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex() != expected_public_key:
    raise SystemExit("Lab signing key does not match the bundled public key")


def sign_lab(payload, _private, _public):
    message = payload.encode("utf-8")
    signature = signer.sign(message)
    public.verify(signature, message)
    return {"payload": payload, "signature": signature.hex()}


# Focal's OpenSSL CLI lacks pkeyutl -rawin. Keep the upstream schema,
# exact payload bytes and validation inputs, using its system crypto library.
upstream.sign_update = sign_lab
os.environ["CROSSDESK_UPDATE_PRIVATE_KEY"] = "ephemeral-test-key"
os.environ["CROSSDESK_UPDATE_PUBLIC_KEY"] = expected_public_key
downloads = upstream.artifact_downloads(feed)
if len(downloads) != 2 or not all(
    k.endswith("-arch") and item["url"].startswith(upstream.DOWNLOAD_BASE)
    and item.get("update", {}).get("signature")
    for k, item in downloads.items()
):
    raise SystemExit("Unexpected lab manifest contents")
result = upstream.merge_release({"downloads": {}}, version, "Arch upgrade lab",
                               "Disposable Arch update lab", downloads)
(feed / "version.json").write_text(json.dumps(result) + "\n", encoding="utf-8")
