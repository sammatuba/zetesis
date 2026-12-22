"""Turn an exported investigation bundle into this project's own document, and save it once.

No transport and no ticket here: the browser preview and the MCP upload share this module.
"""
import hashlib
import json
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas.investigation import InvestigationDocument, SaveInvestigation
from app.services import investigation as service

MAX_BUNDLE_BYTES = 2_000_000
UNBOUND_NOTE = 'Imported locator; explicitly bind current project source lines before citing.'
MAX_LISTED_ERRORS = 1_000


def _refusal(error: ValidationError) -> str:
    """Where and how the first bad field failed, in words of the schema only: the file may come from someone else."""
    if error.error_count() > MAX_LISTED_ERRORS:  # errors() builds the whole list, which can need far more memory than the file
        return 'Invalid investigation bundle'
    first = error.errors(include_input=False, include_url=False, include_context=False)[0]
    # An unknown field and the keys of these two dictionaries are text from the file.
    path = first['loc'][:-1] if first['type'] == 'extra_forbidden' else first['loc']
    for keyed in ('positions', 'dependency_pins'):
        if keyed in path:
            path = path[:path.index(keyed) + 1]
    return f"Invalid investigation bundle: {'.'.join(map(str, path)) or 'document'}: {first['type']}"


def _has_nul(value) -> bool:
    if isinstance(value, str):
        return '\0' in value
    return any(map(_has_nul, value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()))


def portable_document(bundle: dict, *, include_peer_reviews: bool = False, origin_label: str = 'Investigation bundle') -> dict:
    """The bundle's document with new ids, unbound sources and paragraphs marked imported. Saves nothing."""
    try:
        size = len(json.dumps(bundle, ensure_ascii=False).encode())
    except (UnicodeEncodeError, RecursionError) as error:
        raise HTTPException(422, 'Invalid investigation bundle') from error
    if size > MAX_BUNDLE_BYTES:
        raise HTTPException(413, 'Import exceeds byte limit')
    if bundle.get('format') != 'openpaper/investigation-bundle' or type(bundle.get('version')) is not int or bundle['version'] != 1:
        raise HTTPException(422, 'Unsupported bundle')
    try:
        document = InvestigationDocument.model_validate(bundle['document']).model_dump(mode='json')
    except KeyError as error:
        raise HTTPException(422, 'Invalid investigation bundle') from error
    except ValidationError as error:
        raise HTTPException(422, _refusal(error)) from error
    if _has_nul(document):
        raise HTTPException(422, 'A text in the file has a NUL character, which the database cannot store')
    manuscript = document['manuscript']
    entities = [*document['claims'], *document['findings'], *document['relations'], *manuscript['sections'],
                *[block for section in manuscript['sections'] for block in section['blocks']]]
    if include_peer_reviews:
        for review in manuscript['peer_reviews']:
            entities.extend([review, *review['items']])
    elif manuscript.pop('peer_reviews'):
        raise HTTPException(422, 'Refresh Zetesis to import a bundle with peer reviews.')
    mapping = {entity['id']: str(uuid4()) for entity in entities}
    # Paper identities are local to the exporting project. Imported entities receive new IDs.
    positions = {}
    for key, position in document['positions'].items():
        kind, ref = key.split(':', 1)
        if key == 'question:question':
            positions[key] = position
        elif kind != 'paper' and ref in mapping:
            positions[f'{kind}:{mapping[ref]}'] = position
    document['positions'] = positions
    for finding in document['findings']:
        source = finding['source']
        # A source that was already unbound carries the owner's own note; an anchor or a redaction has none.
        notes = source['notes'] if source['kind'] == 'unbound' and source['notes'] else UNBOUND_NOTE
        finding['source'] = {'kind': 'unbound', 'origin_locator': source.get('paper_id', source.get('origin_locator', '')), 'notes': notes}
    for relation in document['relations']:
        relation['claim_id'] = mapping[relation['claim_id']]
        relation['finding_id'] = mapping[relation['finding_id']]
    for section in manuscript['sections']:
        for block in section['blocks']:
            block['claim_ids'] = [mapping[i] for i in block['claim_ids']]
            block['finding_ids'] = [mapping[i] for i in block['finding_ids']]
            block['provenance'] = {'kind': 'imported', 'origin_label': origin_label, 'original_ids': [block['id']]}
            block['dependency_pins'] = {}
            block['quote_snapshot'] = None
            if block['kind'] == 'source_quote':
                block['text'] = ''
    # Last, because a paragraph's provenance above records its old id.
    for entity in entities:
        entity['id'] = mapping[entity['id']]
    return document


def file_label(sha256: str) -> str:
    """The origin label that ties imported paragraphs to the exact file they came from."""
    return f'Investigation bundle sha256:{sha256}'


def is_empty(document: dict) -> bool:
    """Empty by content, whatever the revision. Card positions do not count, and an import replaces them; an unreadable document is not empty."""
    try:
        saved = InvestigationDocument.model_validate(document)
    except ValidationError:
        return False
    return saved.model_dump(exclude={'positions'}) == InvestigationDocument().model_dump(exclude={'positions'})


def has_import(document: dict, sha256: str) -> bool:
    """Whether a paragraph of this file is still in the document. `save` keeps the label through later edits."""
    label = file_label(sha256)
    return any(block['provenance'].get('kind') == 'imported' and block['provenance'].get('origin_label') == label
               for section in document['manuscript']['sections'] for block in section['blocks'])


def import_bundle(db, project_id: UUID, actor_id: UUID, raw: bytes, revision: int) -> tuple[str, int, dict]:
    """Save the file as the investigation if the project is still at `revision`; a repeat reports the first import."""
    sha256 = hashlib.sha256(raw).hexdigest()  # of the bytes received, so the stored label is always true
    try:
        bundle = json.loads(raw.decode('utf-8-sig'))  # some Windows programs add a byte order mark
    except (ValueError, RecursionError) as error:
        raise HTTPException(422, 'The file is not UTF-8 JSON') from error
    if not isinstance(bundle, dict):
        raise HTTPException(422, 'Unsupported bundle')
    document = portable_document(bundle, include_peer_reviews=True, origin_label=file_label(sha256))
    try:
        request = SaveInvestigation(document=document)
    except ValidationError as error:
        # The bundle was valid; only the labels and old ids added to each paragraph can break a bound now.
        raise HTTPException(413, 'The imported investigation exceeds 2,000,000 bytes') from error
    # Do not read the investigation in this session before `save`: it would compare the row already held here.
    try:
        row, saved = service.save(db, project_id, actor_id, request, service.etag(project_id, revision))
        return 'imported', row.revision, saved
    except HTTPException as error:
        if error.status_code != 412:
            raise
    row, current = service.read_document(db, project_id)
    if has_import(current, sha256):
        return 'already_imported', row.revision, current
    raise HTTPException(409, 'The investigation changed after the ticket was issued. Read it with get_project_investigation, then prepare again.')
