# Arch upgrade lab · PR #1123

Use only on disposable native x86_64 Arch Linux and aarch64 Arch Linux ARM desktop VMs.
The fork-only build produces one bundle per architecture, with two mutually exclusive
editions and two increasing CrossDesk versions per bundle. The updater in both
versions is compiled against a run-specific public key and loopback HTTPS origins.
The signing key is discarded in CI and never included in the artifacts.

## Run each edition independently

1. Start from a clean VM snapshot with a working desktop session and a polkit authentication agent. Verify the VM is the correct architecture. Do not use an existing CrossDesk installation.
2. Unpack the matching bundle. Generate a disposable TLS certificate for localhost in the VM. Configure the isolated VM to trust that certificate for HTTPS; keep TLS verification enabled and keep the private key outside the feed directory. Start serve_arch_upgrade_lab.py with that certificate and key. Confirm the exact URL https://localhost:8443/version.json returns the expected manifest. If the lab uses a local trust store, curl should verify it without -k. Do not add the certificate to a personal machine.
3. Install the old package of the chosen edition with pacman. As a normal desktop user, open CrossDesk and set a distinctive non-sensitive preference. In-app update should choose the matching architecture and edition. Accept the authorization; confirm the new package version, restart and configuration retention. Record the package version on both sides and the new application's startup confirmation. For the desktop variant repeat with an Xfce virtual session.
4. Roll back the VM and repeat with authorization cancelled: old application and package must stay unchanged, and the UI must not report success. Roll back once more and exercise a busy pacman database: while the test holds an installer lock in that VM, try the update; verify the old package and configuration, restart behavior and failure status. Use the snapshot to clean up.
5. Repeat on both architectures and editions. The build workflow generates the signed update artifacts; it does not perform the GUI or authorization steps.
