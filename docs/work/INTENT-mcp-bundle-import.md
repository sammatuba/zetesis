# Import a saved investigation through the MCP connector

Date: 2026-12-23. Not released.

## Why

A project can be exported as a bundle file and imported again only in the browser. An assistant that works on the same computer as the file could not do it. A tool that takes the text as an argument is not acceptable: the model would copy a whole manuscript, and a copied text can change without notice.

## In scope

1. One MCP tool, `prepare_investigation_import(project_id, sha256)`. It saves nothing. It returns a command with a sealed ticket, valid for 15 minutes.
2. One route, `PUT /api/mcp/investigation-import`. It takes the raw file and the ticket, checks the hash, and saves with the existing `save`.
3. The import takes only a project whose investigation is empty. It never replaces saved text. A canvas layout alone does not count as work: the tool warns about it, and the import replaces it.
4. The browser preview and the new route share one function. The notes of sources that are already unbound are now kept in both; the browser import dropped them before.
5. An invalid bundle is refused with the path and the type of the first bad field.

## Out of scope

- A replace, merge or force option, and an undo.
- A mark "imported" on claims, findings, case text or titles. The schema has no field for it.
- The same import from ChatGPT.
- A migration, a new secret, and any change to the client, the proxies or the deployment.
- A release.

## Checks

1. Every text of the bundle is stored unchanged, except what the import changes on purpose.
2. Without a valid ticket the upload answers 401, reads no byte of the body and opens no database session.
3. A changed byte, a larger file and an invalid bundle are refused, and nothing is saved.
4. A project with saved work is refused by the tool. A save between the ticket and the upload gives 409 and stays.
5. A repeated or concurrent upload writes once.
6. A viewer, a non-member, and an account that lost its role or was blocked after the ticket are refused.
7. The complete isolated test runner passes.
