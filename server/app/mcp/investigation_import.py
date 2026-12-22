"""Import of a saved investigation file: OAuth issues a sealed ticket, and a shell sends the bytes with it.

The file never passes through a tool argument, so an assistant cannot alter the text.
"""
import base64
import hashlib
import hmac
import json
import re
from typing import NamedTuple
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from app.database.models import ResearchProject
from app.mcp import project_tools
from app.services import investigation
from app.services.investigation_import import MAX_BUNDLE_BYTES, has_import, is_empty

UPLOAD_PATH = "/api/mcp/investigation-import"
TICKET_HEADER = "X-Import-Ticket"
TICKET_SECONDS = 900
NOTES = [
    "Only paragraphs carry the mark imported and not reviewed; claims, findings, case text and titles carry no mark.",
    "Every source is unbound; an anchored source lost its quotation, and a source that was already unbound keeps its note.",
    "All ids and paragraph origin labels were replaced; each paragraph keeps its old id.",
    "Marks for AI-written or already reviewed paragraphs were replaced by the imported mark; the text of source quotations is empty.",
    "Canvas positions of papers in the file were dropped, and any canvas layout saved in the project was replaced.",
]


class Ticket(NamedTuple):
    """One file, one project, one revision, for one verified identity."""
    email: str
    project_id: UUID
    sha256: str
    revision: int


def ticket_box(secret: str) -> Fernet:
    """A key of its own, derived with a label, so no other sealed value of this server opens as a ticket."""
    key = hmac.new(secret.encode(), b"zetesis:investigation-import:v1", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def open_ticket(box: Fernet, value: str | None) -> Ticket:
    try:
        sealed = json.loads(box.decrypt(value or "", ttl=TICKET_SECONDS))
        return Ticket(sealed["email"], UUID(str(sealed["project_id"])), sealed["sha256"], sealed["revision"])
    except (InvalidToken, ValueError, KeyError, TypeError) as error:  # ValueError: also a non-ASCII header value
        raise HTTPException(401, "The import ticket is missing, not valid or older than 15 minutes. "
                                 "Call prepare_investigation_import again.") from error


async def read_bundle(chunks, sha256: str) -> bytes:
    """The body, only if it is the announced file. Stops reading above the limit."""
    raw = bytearray()
    async for chunk in chunks:
        if len(raw) + len(chunk) > MAX_BUNDLE_BYTES:
            raise HTTPException(413, "The file is larger than 2,000,000 bytes")
        raw += chunk
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise HTTPException(422, "The received bytes do not match the announced SHA-256. Send the file unchanged with --data-binary.")
    return bytes(raw)


def _counts(document: dict) -> dict:
    manuscript = document.get("manuscript", {})
    sections = manuscript.get("sections", [])
    return {"claims": len(document.get("claims", [])), "findings": len(document.get("findings", [])),
            "relations": len(document.get("relations", [])), "sections": len(sections),
            "paragraphs": sum(len(section["blocks"]) for section in sections),
            "peer_reviews": len(manuscript.get("peer_reviews", []))}


def prepare(db, user, box: Fernet, origin: str, project_id: str, sha256: str) -> dict:
    """Seal a ticket for an empty project; saves nothing."""
    pid = project_tools._uuid(project_id, "project_id")
    sha256 = sha256.lower()  # PowerShell prints upper case
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("sha256 must be 64 hexadecimal characters")
    project = investigation.access(db, pid, user.id, write=True)
    if db.query(ResearchProject.storage_generation).filter(ResearchProject.project_id == pid).scalar() == "v2":
        raise ValueError("This project uses converted research storage. An investigation bundle cannot be imported into it.")
    row, document = investigation.read_document(db, pid)
    revision = row.revision if row else 0
    target = {"id": str(pid), "title": project.title, "url": f"{origin}/projects/{pid}"}
    if has_import(document, sha256):
        return {"status": "already_imported", "project": target, "revision": revision,
                "next_action": "Call get_project_investigation."}
    if not is_empty(document):
        counts = _counts(document)
        raise ValueError(f"This project already has saved work (revision {revision}: {counts['claims']} claims, "
                         f"{counts['findings']} findings, {counts['paragraphs']} paragraphs). Nothing was changed. "
                         "Use an empty project, or import in the browser, where you confirm the replacement.")
    ticket = box.encrypt(json.dumps(Ticket(user.email, str(pid), sha256, revision)._asdict()).encode()).decode()
    # --data-binary sends the bytes unchanged. No -L: the ticket must not follow a redirect.
    command = ("BUNDLE='REPLACE_WITH_FILE_PATH'; curl -sS --fail-with-body --max-time 120 -X PUT "
               f"-H 'Content-Type: application/json' -H '{TICKET_HEADER}: {ticket}' "
               f"--data-binary @\"$BUNDLE\" '{origin}{UPLOAD_PATH}'")
    answer = {"status": "ready", "project": target, "base_revision": revision, "expires_in_seconds": TICKET_SECONDS,
              "command": command,
              "next_action": "Replace REPLACE_WITH_FILE_PATH with the full path of the file. If the path has a single quote, do not run "
                             "the command: ask the user to rename the file. Run the whole command as one shell call. "
                             "Then call get_project_investigation."}
    if document.get("positions"):
        answer["warning"] = "This project has a saved canvas layout. The import replaces it. Tell the user before you run the command."
    return answer


def receipt(status: str, origin: str, ticket: Ticket, revision: int, document: dict) -> dict:
    blocks = [block for section in document["manuscript"]["sections"] for block in section["blocks"]]
    return {
        "status": status, "saved": True, "project_id": str(ticket.project_id),
        "project_url": f"{origin}/projects/{ticket.project_id}", "revision": revision, "sha256": ticket.sha256,
        "counts": _counts(document),
        "paragraphs_to_review": sum(block["provenance"]["kind"] == "imported" and not block["provenance"].get("reviewed") for block in blocks),
        "sources_to_bind": sum(finding["source"]["kind"] == "unbound" for finding in document["findings"]),
        "notes": NOTES,
        "next_action": "Reload the project page if it is open. Call get_project_investigation and compare the counts; "
                       "it leaves out archived claims and findings.",
    }
