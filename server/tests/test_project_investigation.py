import asyncio
import copy
import hashlib
import json
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from fastapi import HTTPException
from pydantic import ValidationError
from app.schemas.investigation import InvestigationDocument


def synthetic_bundle():
    """An exported bundle with every kind of text a save must carry over. Invented content only."""
    first, second = str(uuid4()), str(uuid4())
    noted, silent, anchored, redacted = [str(uuid4()) for _ in range(4)]
    paper, section = str(uuid4()), str(uuid4())
    anchor = {'kind': 'anchored', 'paper_id': paper, 'start_line': 2, 'end_line': 2, 'quote': 'Quoted line α.',
              'source_sha256': 'a' * 64, 'quote_sha256': 'b' * 64, 'title': 'Synthetic paper'}
    document = {
        'case': {'question': 'Does “naïve” voting help? 文献', 'why_it_matters': 'Line one.\n\nLine two.\r\n\tIndented.',
                 'landscape': '- **bold** item\n- `code`', 'coverage_limits': '  leading and trailing spaces  ',
                 'provisional_answer': r'Only if $p > \frac{1}{2}$.', 'unresolved_tension': 'Tension \U0001F600',
                 'reconciliation': 'é and e\u0301 stay different.', 'discriminating_experiment': 'Hold p fixed.',
                 'update_criteria': '| a | b |\n|---|---|\n| 1 | 2 |', 'search_date': '2026-12-01'},
        'claims': [{'id': first, 'statement': 'Voting helps independent judges.', 'reasoning': 'Because **errors** cancel.', 'caveats': 'Not if they conform.'},
                   {'id': second, 'statement': 'Copying hurts.', 'archived': True}],
        'findings': [
            {'id': noted, 'label': 'Own run', 'observed_result': '3 of 10', 'author_interpretation': 'None.', 'our_interpretation': 'Weak.',
             'setup': {'model': 'Model M', 'task': 'Task T'}, 'limitations': 'Small.',
             'source': {'kind': 'unbound', 'origin_locator': 'runs/one.json', 'notes': 'The owner’s own note.\nSecond line.'}},
            {'id': silent, 'label': 'No note', 'source': {'kind': 'unbound'}},
            {'id': anchored, 'label': 'From a paper', 'source': anchor},
            {'id': redacted, 'label': 'Withdrawn paper', 'source': {'kind': 'redacted', 'paper_id': paper}}],
        'relations': [{'id': str(uuid4()), 'claim_id': first, 'finding_id': noted, 'relation': 'supports', 'rationale': 'Direct — but small.'},
                      {'id': str(uuid4()), 'claim_id': second, 'finding_id': anchored, 'relation': 'challenges'}],
        'manuscript': {'title': 'A synthetic manuscript', 'sections': [
            {'id': section, 'title': '1. Méthode', 'blocks': [
                {'id': str(uuid4()), 'kind': 'paragraph', 'text': '# Heading\n\nText with $\\alpha$ and a trailing space. ',
                 'claim_ids': [second, first], 'finding_ids': [anchored], 'dependency_pins': {'claim:' + first: 'c' * 64},
                 'provenance': {'kind': 'imported', 'origin_label': 'Another origin', 'reviewed': True}},
                {'id': str(uuid4()), 'kind': 'source_quote', 'text': 'Quoted line α.', 'finding_ids': [anchored], 'quote_snapshot': anchor}]},
            {'id': str(uuid4()), 'title': '2. Gaps', 'blocks': [{'id': str(uuid4()), 'kind': 'gap', 'text': 'No baseline yet.'},
                                                               {'id': str(uuid4()), 'kind': 'paragraph', 'text': ''}]}],
            'peer_reviews': [{'id': str(uuid4()), 'reviewer': 'Reviewer 1', 'feedback': 'Two\nrequests.', 'items': [
                {'id': str(uuid4()), 'request': 'Add a baseline.', 'status': 'addressed', 'response': 'Added.', 'location': 'Table 2'}]}]},
        'positions': {'question:question': {'x': 1, 'y': 2}, 'claim:' + first: {'x': 3, 'y': 4}, 'paper:' + paper: {'x': 5, 'y': 6},
                      'finding:' + noted: {'x': 7, 'y': 8}, 'section:' + section: {'x': 9, 'y': 10}},
    }
    return {'format': 'openpaper/investigation-bundle', 'version': 1, 'project_id': str(uuid4()), 'document': document}


def authored(document):
    """Every text and flag a person wrote, without the ids, sources and marks an import replaces on purpose."""
    document = InvestigationDocument.model_validate(document).model_dump(mode='json')
    def plain(record, *dropped):
        return {key: value for key, value in record.items() if key not in ('id', *dropped)}
    manuscript = document['manuscript']
    return {
        'case': document['case'], 'claims': [plain(claim) for claim in document['claims']],
        'findings': [plain(finding, 'source') for finding in document['findings']],
        'relations': [plain(relation, 'claim_id', 'finding_id') for relation in document['relations']],
        'title': manuscript['title'],
        'sections': [(section['title'], [(block['kind'], '' if block['kind'] == 'source_quote' else block['text'])
                                         for block in section['blocks']]) for section in manuscript['sections']],
        'peer_reviews': [{**plain(review), 'items': [plain(item) for item in review['items']]} for review in manuscript['peer_reviews']],
    }


def entity_ids(document):
    manuscript = document['manuscript']
    return [entity['id'] for entity in [
        *document['claims'], *document['findings'], *document['relations'], *manuscript['sections'],
        *[block for section in manuscript['sections'] for block in section['blocks']],
        *manuscript['peer_reviews'], *[item for review in manuscript['peer_reviews'] for item in review['items']]]]


class InvestigationSchemaTests(unittest.TestCase):
    def test_empty_virtual_document(self):
        doc=InvestigationDocument()
        self.assertEqual(doc.case.question,'')
        self.assertEqual(doc.findings,[])

    def test_strict_version_and_unknown_fields(self):
        for change in ({'version':True},{'version':1.0},{'version':2},{'unexpected':'x'}):
            with self.assertRaises(ValidationError): InvestigationDocument.model_validate(change)

    def test_graph_duplicate_ids_and_dangling_relations(self):
        claim={'id':str(uuid4()),'statement':'Qualified result'}
        document={'claims':[claim]}
        InvestigationDocument.model_validate(document)
        for changes in ({'claims':[claim,claim]},{'relations':[{'id':str(uuid4()),'claim_id':claim['id'],'finding_id':str(uuid4()),'relation':'supports'}]}):
            with self.assertRaises(ValidationError): InvestigationDocument.model_validate(document|changes)

    def test_source_and_quote_references(self):
        finding={'id':str(uuid4()),'label':'Unbound','source':{'kind':'unbound'}}
        block={'id':str(uuid4()),'kind':'source_quote','finding_ids':[finding['id']]}
        document={'findings':[finding],'manuscript':{'sections':[{'id':str(uuid4()),'title':'Evidence','blocks':[block]}]}}
        InvestigationDocument.model_validate(document)
        for changes in ({'finding_ids':[]},{'finding_ids':[finding['id'],finding['id']]},{'claim_ids':[str(uuid4())]}):
            d=copy.deepcopy(document);d['manuscript']['sections'][0]['blocks'][0].update(changes)
            with self.assertRaises(ValidationError): InvestigationDocument.model_validate(d)

    def test_utf8_bound_and_field_bound(self):
        with self.assertRaises(ValidationError): InvestigationDocument.model_validate({'case':{'question':'x'*20001}})
        claims=[{'id':str(uuid4()),'statement':'s','reasoning':'文'*20000} for _ in range(34)]
        with self.assertRaises(ValidationError): InvestigationDocument.model_validate({'claims':claims})

    def test_portable_export_escapes_hostile_prose(self):
        from app.services.investigation_export import export_document
        document=InvestigationDocument().model_dump(mode='json')
        document['manuscript']['title']='<script>alert(1)</script>'
        document['manuscript']['sections']=[{'id':str(uuid4()),'title':'Draft','blocks':[{'id':str(uuid4()),'kind':'paragraph','text':'[click](javascript:alert(1)) <iframe src=x>','finding_ids':[],'provenance':{'kind':'human'}}]}]
        body={'document':document,'revision':1,'validation':{'findings':{},'blocks':{}}}
        output,media,extension=export_document(body,uuid4(),'markdown')
        self.assertNotIn('<script>',output)
        self.assertNotIn('<iframe',output)
        self.assertIn('[Uncited]',output)
        self.assertEqual(extension,'md')
        self.assertEqual(media,'text/markdown')

    def test_single_additive_migration_head(self):
        from pathlib import Path
        from alembic.config import Config
        from alembic.script import ScriptDirectory
        config=Config();config.set_main_option('script_location',str(Path(__file__).resolve().parents[1]/'migrations'))
        script=ScriptDirectory.from_config(config)
        self.assertEqual(script.get_heads(),['project_reading_02'])
        self.assertEqual(script.get_revision('project_reading_01').down_revision,'research_core_01')
        self.assertEqual(script.get_revision('research_core_01').down_revision,'project_investigation_01')
        self.assertEqual(script.get_revision('project_investigation_01').down_revision,'project_research_brief_01')

    def test_all_dependency_edits_change_pins(self):
        from app.services.investigation import ManuscriptDependencies
        def pins(document, block):
            return ManuscriptDependencies(document).for_block(block)[0]
        cid,fid=str(uuid4()),str(uuid4())
        document=InvestigationDocument.model_validate({'claims':[{'id':cid,'statement':'Conditional'}],'findings':[{'id':fid,'label':'A','source':{'kind':'unbound'}}],'relations':[{'id':str(uuid4()),'claim_id':cid,'finding_id':fid,'relation':'supports'}]}).model_dump(mode='json')
        block={'claim_ids':[cid],'finding_ids':[fid]};before=pins(document,block)
        for collection,key,value in [('claims','caveats','New limitation'),('claims','archived',True),('findings','our_interpretation','Different inference'),('findings','archived',True),('relations','relation','qualifies'),('relations','rationale','Setup differs')]:
            changed=copy.deepcopy(document);changed[collection][0][key]=value
            self.assertNotEqual(pins(changed,block),before)
        changed=copy.deepcopy(document);changed['findings'][0]['setup']['task']='Different task'
        self.assertNotEqual(pins(changed,block),before)

    def test_claim_dependencies_cover_active_evidence_without_expanding_citations(self):
        from app.services.investigation import ManuscriptDependencies, digest

        claim, other, fid, relation_id = [str(uuid4()) for _ in range(4)]
        document = InvestigationDocument.model_validate({
            'claims': [{'id': claim, 'statement': 'First'}, {'id': other, 'statement': 'Other'}],
            'findings': [{'id': fid, 'label': 'Result', 'source': {'kind': 'unbound'}}],
            'relations': [{'id': relation_id, 'claim_id': claim, 'finding_id': fid, 'relation': 'challenges'}],
        }).model_dump(mode='json')
        block = {'claim_ids': [claim], 'finding_ids': []}
        unrelated = {'claim_ids': [other], 'finding_ids': []}
        index = ManuscriptDependencies(document)
        previous, ids = index.for_block(block)
        self.assertEqual(ids, {fid})
        self.assertEqual(block['finding_ids'], [])
        relation_key = 'relation:' + relation_id
        self.assertEqual(set(previous), {'claim:' + claim, relation_key})
        legacy = digest(document['relations'][0])
        self.assertNotEqual(previous[relation_key], legacy)
        direct, _ = index.for_block({'claim_ids': [claim], 'finding_ids': [fid]})
        self.assertEqual(direct[relation_key], legacy)
        other_baseline = index.for_block(unrelated)
        document['findings'][0]['archived'] = True
        archived = ManuscriptDependencies(document)
        archived_pins, ids = archived.for_block(block)
        self.assertEqual(ids, set())
        self.assertNotEqual(archived_pins, previous)
        self.assertEqual(archived.for_block(unrelated), other_baseline)
        document['findings'][0]['observed_result'] = 'Historical edit'
        self.assertEqual(ManuscriptDependencies(document).for_block(block)[0], archived_pins)
        document['relations'].clear()
        self.assertNotEqual(ManuscriptDependencies(document).for_block(block)[0], archived_pins)


class BundleImportTests(unittest.TestCase):
    """The import without a database: `save` is replaced, and a refusal must never reach it."""

    def test_portable_document_keeps_every_text(self):
        from app.services.investigation_import import portable_document
        bundle = synthetic_bundle()
        before = copy.deepcopy(bundle)
        source = bundle['document']
        result = portable_document(bundle, include_peer_reviews=True)
        self.assertEqual(bundle, before)
        self.assertEqual(authored(result), authored(source))
        self.assertEqual(result['findings'][0]['source'], source['findings'][0]['source'])

        old, new = entity_ids(source), entity_ids(result)
        self.assertEqual((len(new), len(set(new))), (len(old), len(old)))
        self.assertFalse(set(old) & set(new))
        renamed = dict(zip(old, new))
        self.assertEqual([(r['claim_id'], r['finding_id']) for r in result['relations']],
                         [(renamed[r['claim_id']], renamed[r['finding_id']]) for r in source['relations']])
        block, original = result['manuscript']['sections'][0]['blocks'][0], source['manuscript']['sections'][0]['blocks'][0]
        self.assertEqual(block['claim_ids'], [renamed[i] for i in original['claim_ids']])
        self.assertEqual(block['finding_ids'], [renamed[i] for i in original['finding_ids']])
        self.assertEqual(result['positions'], {'question:question': {'x': 1, 'y': 2},
                                               'claim:' + result['claims'][0]['id']: {'x': 3, 'y': 4},
                                               'finding:' + result['findings'][0]['id']: {'x': 7, 'y': 8},
                                               'section:' + result['manuscript']['sections'][0]['id']: {'x': 9, 'y': 10}})

    def test_portable_document_marks_imports(self):
        from app.services.investigation_import import file_label, portable_document
        source = synthetic_bundle()
        paper = source['document']['findings'][2]['source']['paper_id']
        result = portable_document(source, include_peer_reviews=True)
        old = [block for section in source['document']['manuscript']['sections'] for block in section['blocks']]
        blocks = [block for section in result['manuscript']['sections'] for block in section['blocks']]
        for original, block in zip(old, blocks, strict=True):
            # No `reviewed`: an earlier review in the file does not count here.
            self.assertEqual(block['provenance'], {'kind': 'imported', 'origin_label': 'Investigation bundle', 'original_ids': [original['id']]})
            self.assertEqual((block['dependency_pins'], block['quote_snapshot']), ({}, None))
        self.assertEqual((blocks[1]['kind'], blocks[1]['text']), ('source_quote', ''))
        sentence = 'Imported locator; explicitly bind current project source lines before citing.'
        self.assertEqual([finding['source'] for finding in result['findings'][1:]], [
            {'kind': 'unbound', 'origin_locator': '', 'notes': sentence},
            {'kind': 'unbound', 'origin_locator': paper, 'notes': sentence},
            {'kind': 'unbound', 'origin_locator': paper, 'notes': sentence}])
        labelled = portable_document(source, include_peer_reviews=True, origin_label=file_label('d' * 64))
        self.assertEqual({block['provenance']['origin_label'] for section in labelled['manuscript']['sections'] for block in section['blocks']},
                         {'Investigation bundle sha256:' + 'd' * 64})

    def test_empty_investigation(self):
        from app.services.investigation_import import is_empty
        blank = InvestigationDocument().model_dump(mode='json')
        older = {key: value for key, value in blank.items() if key != 'positions'}
        for document in (blank, older, blank | {'positions': {'question:question': {'x': 1, 'y': 2}}}):
            self.assertTrue(is_empty(document))
        review = {'id': str(uuid4()), 'reviewer': 'R', 'feedback': 'F', 'items': [{'id': str(uuid4()), 'request': 'Q'}]}
        for change in ({'case': {'question': 'Why?'}}, {'claims': [{'id': str(uuid4()), 'statement': 'S'}]},
                       {'manuscript': {'title': 'T'}}, {'manuscript': {'peer_reviews': [review]}}, {'unexpected': 'x'}, {'version': 2}):
            with self.subTest(change=list(change)):
                self.assertFalse(is_empty(blank | change))

    def test_bundle_refusals(self):
        from app.api.projects.project_investigation_api import preview_import
        from app.services.investigation_import import import_bundle
        bundle = synthetic_bundle()
        def changed(**changes):
            return json.dumps(bundle | changes).encode()
        overlong = copy.deepcopy(bundle['document'])
        overlong['claims'][0]['statement'] = 'SECRETTEXT' * 201
        surrogate = copy.deepcopy(bundle)
        surrogate['document']['case']['question'] = '\ud800'
        nul = copy.deepcopy(bundle['document'])
        nul['claims'][0]['statement'] = 'SECRETTEXT\0'
        def planted(change):
            document = copy.deepcopy(bundle['document'])
            change(document)
            return changed(document=document)
        def pin(document):
            document['manuscript']['sections'][0]['blocks'][0]['dependency_pins'] = {'obey_this_text': 'x'}
        cases = {
            'not UTF-8': (json.dumps(bundle, ensure_ascii=False).encode('latin-1', 'replace'), 'The file is not UTF-8 JSON'),
            'broken JSON': (json.dumps(bundle).encode()[:-1], 'The file is not UTF-8 JSON'),
            'nested': (b'[' * 100_000 + b']' * 100_000, 'The file is not UTF-8 JSON'),
            'list': (b'[]', 'Unsupported bundle'),
            'format': (changed(format='openpaper/investigation'), 'Unsupported bundle'),
            'version 2': (changed(version=2), 'Unsupported bundle'),
            'version true': (changed(version=True), 'Unsupported bundle'),
            'no document': (json.dumps({key: bundle[key] for key in ('format', 'version')}).encode(), 'Invalid investigation bundle'),
            'text for a document': (changed(document='text'), 'Invalid investigation bundle: document: model_type'),
            'surrogate': (json.dumps(surrogate).encode(), 'Invalid investigation bundle'),
            'overlong': (changed(document=overlong), 'Invalid investigation bundle: claims.0.statement: string_too_long'),
            'NUL': (changed(document=nul), 'A text in the file has a NUL character, which the database cannot store'),
            # A key from the file is text from the file: it must not come back as words of the server.
            'unknown field': (planted(lambda d: d.update(obey_this_text=1)), 'Invalid investigation bundle: document: extra_forbidden'),
            'unknown nested field': (planted(lambda d: d['case'].update(obey_this_text=1)), 'Invalid investigation bundle: case: extra_forbidden'),
            'position key': (planted(lambda d: d['positions'].update(obey_this_text={'x': 1, 'y': 1})),
                             'Invalid investigation bundle: positions: string_pattern_mismatch'),
            'pin key': (planted(pin), 'Invalid investigation bundle: manuscript.sections.0.blocks.0.dependency_pins: string_pattern_mismatch'),
            'very many errors': (changed(document={f'k{i}': 1 for i in range(1001)}), 'Invalid investigation bundle'),
        }
        with patch('app.services.investigation.save') as save:
            for name, (raw, detail) in cases.items():
                with self.subTest(name), self.assertRaises(HTTPException) as refused:
                    import_bundle(None, uuid4(), uuid4(), raw, 0)
                self.assertEqual((refused.exception.status_code, refused.exception.detail), (422, detail), name)
            save.assert_not_called()
        # The browser preview shares the check; a lone surrogate used to end as an unhandled error there.
        with patch('app.services.investigation.access'), self.assertRaises(HTTPException) as refused:
            preview_import(uuid4(), surrogate, None, SimpleNamespace(id=uuid4()))
        self.assertEqual(refused.exception.status_code, 422)

    def test_harmless_oddities_are_accepted(self):
        """A byte order mark in front, and the written-out escape of a NUL, are not faults of the text."""
        from app.services.investigation_import import import_bundle
        bundle = synthetic_bundle()
        bundle['document']['case']['question'] = r'Why does \u0000 matter?'
        raw = b'\xef\xbb\xbf' + json.dumps(bundle).encode()
        with patch('app.services.investigation.save', return_value=(SimpleNamespace(revision=1), {})) as save:
            self.assertEqual(import_bundle(None, uuid4(), uuid4(), raw, 0)[0], 'imported')
        document = save.call_args.args[3].document.model_dump(mode='json')
        self.assertEqual(document['case']['question'], r'Why does \u0000 matter?')
        self.assertEqual(document['manuscript']['sections'][0]['blocks'][0]['provenance']['origin_label'],
                         'Investigation bundle sha256:' + hashlib.sha256(raw).hexdigest())

    def test_import_that_grows_over_the_limit(self):
        from app.services.investigation_import import import_bundle, portable_document
        blocks = [{'id': str(uuid4()), 'kind': 'paragraph', 'text': 'x' * 1550} for _ in range(1000)]
        bundle = {'format': 'openpaper/investigation-bundle', 'version': 1,
                  'document': {'manuscript': {'sections': [{'id': str(uuid4()), 'title': 'Long', 'blocks': blocks}]}}}
        portable_document(bundle)
        with patch('app.services.investigation.save') as save, self.assertRaises(HTTPException) as refused:
            import_bundle(None, uuid4(), uuid4(), json.dumps(bundle).encode(), 0)
        self.assertEqual((refused.exception.status_code, refused.exception.detail), (413, 'The imported investigation exceeds 2,000,000 bytes'))
        save.assert_not_called()

    def test_only_a_stale_revision_is_read_again(self):
        from app.services.investigation_import import import_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        for status in (403, 404, 409, 413):
            with patch('app.services.investigation.save', side_effect=HTTPException(status, 'As raised')), \
                    patch('app.services.investigation.read_document') as read, self.assertRaises(HTTPException) as refused:
                import_bundle(None, uuid4(), uuid4(), raw, 0)
            self.assertEqual((refused.exception.status_code, refused.exception.detail), (status, 'As raised'))
            read.assert_not_called()

    def test_ticket(self):
        from cryptography.fernet import Fernet
        from app.mcp.investigation_import import Ticket, open_ticket, ticket_box
        secret = Fernet.generate_key().decode()
        box = ticket_box(secret)
        ticket = Ticket('owner@example.test', uuid4(), 'a' * 64, 3)
        payload = json.dumps(ticket._asdict() | {'project_id': str(ticket.project_id)}).encode()
        now = int(time.time())
        self.assertEqual(open_ticket(box, box.encrypt(payload).decode()), ticket)
        self.assertEqual(open_ticket(box, box.encrypt_at_time(payload, now - 600).decode()), ticket)
        valid = box.encrypt(payload).decode()
        middle = len(valid) // 2
        refusals = {
            'older than 15 minutes': box.encrypt_at_time(payload, now - 901).decode(),
            'changed': valid[:middle] + ('A' if valid[middle] != 'A' else 'B') + valid[middle + 1:],
            'not ASCII': 'é' + valid, 'empty': '', 'missing': None,
            'sealed list': box.encrypt(b'[]').decode(), 'sealed object without fields': box.encrypt(b'{}').decode(),
            'sealed text': box.encrypt(b'not JSON').decode(),
            'project id of another type': box.encrypt(json.dumps(ticket._asdict() | {'project_id': 7}).encode()).decode(),
            # Values the OAuth store seals with the same secret must not open as tickets.
            'sealed with the storage key': Fernet(secret.encode()).encrypt(payload).decode(),
        }
        details = set()
        for name, value in refusals.items():
            with self.subTest(name), self.assertRaises(HTTPException) as refused:
                open_ticket(box, value)
            self.assertEqual(refused.exception.status_code, 401, name)
            details.add(refused.exception.detail)
        self.assertEqual(len(details), 1)

    def test_bundle_bytes(self):
        from app.mcp.investigation_import import read_bundle
        async def chunks(*parts):
            for part in parts:
                yield part
        parts = ('Größe'.encode(), b'', b'\r\n\x00end')
        sha256 = hashlib.sha256(b''.join(parts)).hexdigest()
        self.assertEqual(asyncio.run(read_bundle(chunks(*parts), sha256)), b''.join(parts))
        with self.assertRaises(HTTPException) as refused:
            asyncio.run(read_bundle(chunks(b''.join(parts).replace(b'\r', b'')), sha256))
        self.assertEqual(refused.exception.status_code, 422)
