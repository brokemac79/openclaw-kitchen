# Security and recovery

For a single trusted household. Never expose either HTTP port publicly. With sign-in disabled, everyone who can reach Kitchen can read and edit it. Basic authentication does not encrypt traffic. Use loopback or a private SSH tunnel with the original host and port. Serve only server:app, not app:app. Keep Docker host access restricted. Grocy and Kitchen have separate authentication. Anyone with skill credentials can change stock. Never install these skills in an untrusted shared agent.

Keep private/, volumes, backups, credentials and real receipts out of Git. Rotate a compromised Kitchen password by replacing private/password with a new random token of at least 32 bytes and restarting the server; refresh the agent copy. Revoke compromised Grocy keys in Grocy. VeSync uses separate local credentials and cloud access.

If a stock write times out, stop edits, back up both stores and inspect pending in balances.json. Compare each item to the Grocy journal. Restore a consistent pair of backups or reconcile actual stock, offsets and revision before manually clearing pending. No automated rollback across stores.

Report security concerns privately to the maintainer, not in a public issue. Never attach raw logs or keys.
