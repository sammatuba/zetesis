"""Actual conditional HTTP persistence on the guarded disposable cluster."""
import hashlib
import json
import os
import shlex
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import UUID, uuid4

@unittest.skipUnless(os.environ.get('OPENPAPER_ISOLATED_PG_TEST')=='1','requires isolated PostgreSQL')
class InvestigationPostgresTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_mcp_postgres import MCPPostgresTests
        MCPPostgresTests.setUpClass.__func__(cls)
        from sqlalchemy import event
        @event.listens_for(cls.engine, "connect")
        def utf8(connection, record): connection.set_client_encoding("UTF8")
        import json
        cls.engine.dialect._json_serializer=lambda value:json.dumps(value,ensure_ascii=False)
        cls.engine.dispose()
        from app.database.models import ProjectInvestigation
        with cls.engine.begin() as conn: ProjectInvestigation.__table__.create(conn, checkfirst=True)

    @classmethod
    def tearDownClass(cls):
        from tests.test_mcp_postgres import MCPPostgresTests
        MCPPostgresTests.tearDownClass.__func__(cls)

    def seed(self):
        owner,viewer,outsider,project,paper=[uuid4() for _ in range(5)]
        with self.engine.begin() as conn:
            for uid in (owner,viewer,outsider):
                conn.execute(self.text("INSERT INTO users (id,email,auth_provider,provider_user_id,is_active,is_blocked,is_email_verified) VALUES (:u,:e,'google',:e,true,false,true)"),{'u':uid,'e':str(uid)+'@test.invalid'})
            conn.execute(self.text("INSERT INTO project (id,admin_id,title,description) VALUES (:p,:u,'Synthetic investigation','Keep legacy description')"),{'p':project,'u':owner})
            conn.execute(self.text("INSERT INTO project_role (id,project_id,user_id,role) VALUES (:id,:p,:u,'viewer')"),{'id':uuid4(),'p':project,'u':viewer})
            conn.execute(self.text("INSERT INTO papers (id,user_id,file_url,status,title,raw_content) VALUES (:p,:u,'x','reading','Synthetic A',:text)"),{'p':paper,'u':owner,'text':'Title\nExact result α.\nLimitations.'})
            conn.execute(self.text("INSERT INTO project_paper (id,project_id,paper_id) VALUES (:id,:p,:paper)"),{'id':uuid4(),'p':project,'paper':paper})
        return owner,viewer,outsider,project,paper

    async def test_http_virtual_save_etag_roles_anchor_redaction(self):
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.database.models import ProjectInvestigation
        owner,viewer,outsider,project,paper=self.seed()
        actor=SimpleNamespace(id=owner)
        app=FastAPI();app.include_router(investigation_router,prefix='/api/projects')
        app.dependency_overrides[get_required_user]=lambda:actor
        def sessions():
            with self.Session() as db: yield db
        app.dependency_overrides[get_db]=sessions
        url=f'/api/projects/{project}/investigation'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            first=await client.get(url);self.assertEqual(first.status_code,200,first.text)
            tag=first.headers['etag'];document=first.json()['document']
            with self.Session() as db: self.assertIsNone(db.get(ProjectInvestigation,project))
            self.assertEqual((await client.put(url,json={'document':document})).status_code,428)
            source=(await client.get(url+f'/sources/{paper}?start_line=2&line_count=1')).json()
            fid=str(uuid4())
            document['findings']=[{'id':fid,'label':'Observed result','source':{'kind':'anchored','paper_id':str(paper),'start_line':2,'end_line':2,'quote':source['text'],'source_sha256':source['source_sha256'],'quote_sha256':source['quote_sha256']}}]
            saved=await client.put(url,json={'document':document},headers={'If-Match':tag})
            self.assertEqual(saved.status_code,200,saved.text)
            self.assertEqual((await client.put(url,json={'document':document},headers={'If-Match':tag})).status_code,412)
            tag=saved.headers['etag'];document=saved.json()['document']
            # Persist a manual cited paragraph, then change its source.
            document['manuscript']['sections']=[{'id':str(uuid4()),'title':'Evidence','blocks':[{'id':str(uuid4()),'kind':'paragraph','text':'A qualified authored paragraph.','finding_ids':[fid]}]}]
            paragraph=await client.put(url,json={'document':document},headers={'If-Match':tag})
            self.assertEqual(paragraph.status_code,200,paragraph.text)
            tag=paragraph.headers['etag'];document=paragraph.json()['document'];block=document['manuscript']['sections'][0]['blocks'][0]
            self.assertEqual(paragraph.json()['validation']['blocks'][block['id']],'current')
            old_pins=block['dependency_pins']
            with self.engine.begin() as conn:
                conn.execute(self.text('UPDATE papers SET raw_content=:text WHERE id=:p'),{'p':paper,'text':'Title\nChanged result.\nLimitations.'})
            changed=await client.get(url)
            self.assertEqual(changed.json()['validation']['findings'][fid],'source_changed')
            self.assertEqual(changed.json()['validation']['blocks'][block['id']],'review_needed')
            self.assertEqual(changed.json()['document']['manuscript']['sections'][0]['blocks'][0]['text'],'A qualified authored paragraph.')
            ordinary=await client.put(url,json={'document':document},headers={'If-Match':tag})
            self.assertEqual(ordinary.status_code,200,ordinary.text)
            self.assertEqual(ordinary.json()['document']['manuscript']['sections'][0]['blocks'][0]['dependency_pins'],old_pins)
            tag=ordinary.headers['etag']
            reviewed=await client.put(url,json={'document':document,'reviewed_block_ids':[block['id']]},headers={'If-Match':tag})
            self.assertEqual(reviewed.status_code,409,reviewed.text)
            actor.id=viewer
            self.assertEqual((await client.get(url)).status_code,200)
            self.assertEqual((await client.put(url,json={'document':document},headers={'If-Match':tag})).status_code,403)
            actor.id=outsider;self.assertEqual((await client.get(url)).status_code,404)
            actor.id=owner
            with self.engine.begin() as conn:
                conn.execute(self.text('DELETE FROM project_paper WHERE project_id=:p'),{'p':project})
            read=await client.get(url);self.assertEqual(read.json()['document']['findings'][0]['source']['kind'],'redacted')
            self.assertNotIn('Exact result',read.text)
            again=await client.put(url,json={'document':read.json()['document']},headers={'If-Match':tag})
            self.assertEqual(again.status_code,200,again.text)
            with self.Session() as db:
                self.assertEqual(db.get(ProjectInvestigation,project).document['findings'][0]['source']['quote'],'Exact result α.')

    async def test_connector_resume_matches_the_browser(self):
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.mcp.research import ResearchReader

        owner, viewer, outsider, project, paper = self.seed()
        app = FastAPI()
        app.include_router(investigation_router)
        app.dependency_overrides[get_required_user] = lambda: SimpleNamespace(id=owner)
        def database():
            with self.Session() as db:
                yield db
        app.dependency_overrides[get_db] = database
        url = f'/{project}/investigation?include_peer_reviews=true'

        def connector(user, **page):
            with self.Session() as db:
                reader = ResearchReader(db, SimpleNamespace(id=user), 'https://papers.test')
                return reader.context(str(project))['investigation'], reader.investigation(str(project), **page)

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            summary, detail = connector(owner)
            self.assertEqual((summary['revision'], summary['saved'], summary['question']), (0, False, ''))
            self.assertEqual((detail['claims'], detail['findings'], detail['next_offset']), ([], [], None))

            first = await client.get(url)
            document = first.json()['document']
            source = (await client.get(f'/{project}/investigation/sources/{paper}?start_line=2&line_count=1')).json()
            finding, claim, rival = str(uuid4()), str(uuid4()), str(uuid4())
            document['case']['question'] = 'Does scale help?'
            document['case']['provisional_answer'] = 'Probably.'
            document['findings'] = [{'id': finding, 'label': 'Observed result', 'observed_result': 'Accuracy rose.',
                                     'setup': {'task': 'Held-out arithmetic'},
                                     'source': {'kind': 'anchored', 'paper_id': str(paper), 'start_line': 2, 'end_line': 2,
                                                'quote': source['text'], 'source_sha256': source['source_sha256'],
                                                'quote_sha256': source['quote_sha256']}}]
            document['claims'] = [{'id': claim, 'statement': 'Scale helps.', 'reasoning': 'r' * 1600}]
            document['relations'] = [{'id': str(uuid4()), 'claim_id': claim, 'finding_id': finding, 'relation': 'supports',
                                      'rationale': 'A direct result.'}]
            document['manuscript']['sections'] = [{'id': str(uuid4()), 'title': 'Argument', 'blocks': [
                {'id': str(uuid4()), 'kind': 'paragraph', 'text': 'Scale appears to help.', 'claim_ids': [claim]}]}]
            document['manuscript']['peer_reviews'] = [{'id': str(uuid4()), 'reviewer': 'Reviewer 1', 'feedback': 'Two requests.', 'items': [
                {'id': str(uuid4()), 'request': 'Report the held-out split.'},
                {'id': str(uuid4()), 'request': 'Add a baseline.', 'status': 'addressed', 'response': 'Added.', 'location': 'Table 2'}]}]
            saved = await client.put(url, json={'document': document}, headers={'If-Match': first.headers['etag']})
            self.assertEqual(saved.status_code, 200, saved.text)

            summary, detail = connector(owner)
            self.assertEqual((summary['revision'], summary['saved']), (saved.json()['revision'], True))
            self.assertEqual((summary['question'], summary['provisional_answer']), ('Does scale help?', 'Probably.'))
            self.assertEqual(summary['counts'], {
                'claims': 1, 'findings': 1, 'findings_by_source': {'current': 1}, 'connections': {'supports': 1},
                'paragraphs': 1, 'paragraphs_needing_review': 0, 'reviewer_requests': {'pending': 1, 'addressed': 1}})
            self.assertEqual(detail['revision'], summary['revision'])
            self.assertEqual(detail['case']['question'], 'Does scale help?')
            shown = detail['claims'][0]
            self.assertEqual((shown['statement'], len(shown['reasoning']), shown['truncated_fields']), ('Scale helps.', 1500, ['reasoning']))
            self.assertEqual(shown['evidence'], [{'finding_id': finding, 'finding': 'Observed result', 'relation': 'supports',
                                                  'rationale': 'A direct result.', 'rationale_truncated': False, 'source_status': 'current'}])
            self.assertEqual(detail['findings'][0]['source'], {
                'status': 'current', 'paper_id': str(paper), 'title': 'Synthetic A', 'start_line': 2, 'end_line': 2,
                'quote': 'Exact result α.', 'quote_truncated': False})
            self.assertEqual(detail['findings'][0]['setup'], {'task': 'Held-out arithmetic'})
            manuscript = detail['manuscript']
            self.assertEqual(manuscript['sections'][0]['paragraphs'], 1)
            self.assertEqual([item['status'] for item in manuscript['peer_reviews'][0]['requests']], ['pending', 'addressed'])
            self.assertEqual(manuscript['peer_reviews'][0]['requests'][1]['location'], 'Table 2')

            # The question is revised and a competing claim added in the browser; a viewer's connector reads both.
            document = saved.json()['document']
            document['case']['question'] = 'Does scale help on held-out tasks?'
            document['claims'].append({'id': rival, 'statement': 'The gain is memorisation.'})
            document['relations'].append({'id': str(uuid4()), 'claim_id': rival, 'finding_id': finding, 'relation': 'challenges'})
            revised = await client.put(url, json={'document': document}, headers={'If-Match': saved.headers['etag']})
            self.assertEqual(revised.status_code, 200, revised.text)
            summary, detail = connector(viewer)
            self.assertEqual((summary['revision'], summary['question']), (revised.json()['revision'], 'Does scale help on held-out tasks?'))
            self.assertEqual(summary['counts']['connections'], {'supports': 1, 'challenges': 1})
            self.assertEqual([item['statement'] for item in detail['claims']], ['Scale helps.', 'The gain is memorisation.'])
            self.assertEqual(detail['claims'][1]['evidence'][0]['relation'], 'challenges')
            _, page = connector(viewer, limit=1)
            self.assertEqual((len(page['claims']), page['claims_total'], page['next_offset']), (1, 2, 1))
            _, rest = connector(viewer, offset=1, limit=1)
            self.assertEqual(([item['id'] for item in rest['claims']], rest['findings'], rest['next_offset']), ([rival], [], None))
            self.assertNotIn('case', rest)
            self.assertNotIn('manuscript', rest)

            # An archived claim leaves the counts and the pages together, an unbound finding still names its
            # paper, and what a long review loses is flagged.
            document = revised.json()['document']
            document['claims'][1]['archived'] = True
            document['findings'].append({'id': str(uuid4()), 'label': 'From reading',
                                         'source': {'kind': 'unbound', 'origin_locator': str(paper), 'notes': 'From reading “Synthetic A”.'}})
            document['manuscript']['peer_reviews'].append({'id': str(uuid4()), 'reviewer': 'Reviewer 2', 'feedback': 'Many.', 'items': [
                {'id': str(uuid4()), 'request': f'Request {number}.'} for number in range(61)]})
            trimmed = await client.put(url, json={'document': document}, headers={'If-Match': revised.headers['etag']})
            self.assertEqual(trimmed.status_code, 200, trimmed.text)
            summary, detail = connector(owner)
            self.assertEqual((summary['counts']['claims'], summary['counts']['connections']), (1, {'supports': 1}))
            self.assertEqual(summary['counts']['reviewer_requests'], {'pending': 62, 'addressed': 1})
            self.assertEqual((detail['claims_total'], detail['archived']), (1, {'claims': 1, 'findings': 0}))
            self.assertEqual([item['statement'] for item in detail['claims']], ['Scale helps.'])
            self.assertFalse(detail['claims'][0]['evidence_cut'])
            self.assertEqual(detail['findings'][1]['source'], {
                'status': 'unbound', 'origin': str(paper), 'notes': 'From reading “Synthetic A”.', 'notes_truncated': False})
            first_review, long_review = detail['manuscript']['peer_reviews']
            self.assertEqual((len(long_review['requests']), long_review['requests_total'], long_review['requests_cut']), (58, 61, True))
            self.assertEqual((first_review['requests_cut'], detail['manuscript']['peer_reviews_cut']), (False, False))
            self.assertEqual(detail['manuscript']['reviewer_requests'], {'pending': 62, 'addressed': 1})

            # The paper leaves the project: both entry points lose its text and flag the paragraph resting on it.
            with self.engine.begin() as conn:
                conn.execute(self.text('DELETE FROM project_paper WHERE project_id=:p'), {'p': project})
            browser = (await client.get(url)).json()
            self.assertEqual(browser['document']['findings'][0]['source']['kind'], 'redacted')
            with self.Session() as db:
                reader = ResearchReader(db, SimpleNamespace(id=owner), 'https://papers.test')
                context, detail = reader.context(str(project)), reader.investigation(str(project))
            self.assertNotIn('Exact result', str(context) + str(detail))
            self.assertEqual(detail['findings'][0]['source'], {'status': 'unavailable', 'paper_id': str(paper)})
            self.assertEqual(detail['claims'][0]['evidence'][0]['source_status'], 'unavailable')
            self.assertEqual(context['investigation']['counts']['findings_by_source'], {'unavailable': 1, 'unbound': 1})
            block = browser['document']['manuscript']['sections'][0]['blocks'][0]['id']
            self.assertEqual(browser['validation']['blocks'][block], 'review_needed')
            self.assertEqual(context['investigation']['counts']['paragraphs_needing_review'], 1)
            self.assertEqual(detail['manuscript']['sections'][0]['needing_review'], 1)

            with self.assertRaises(ValueError): connector(outsider)
            for page in ({'limit': 11}, {'limit': 0}, {'offset': -1}):
                with self.assertRaises(ValueError): connector(owner, **page)

    async def test_review_survives_legacy_save(self):
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db

        owner, viewer, _, project, _ = self.seed()
        app = FastAPI()
        app.include_router(investigation_router)
        actor = SimpleNamespace(id=owner)
        app.dependency_overrides[get_required_user] = lambda: actor
        def database():
            with self.Session() as db:
                yield db
        app.dependency_overrides[get_db] = database
        url = f'/{project}/investigation'
        aware = url + '?include_peer_reviews=true'
        review = {'id': str(uuid4()), 'reviewer': 'Reviewer 1', 'feedback': 'Check the version.',
                  'items': [{'id': str(uuid4()), 'request': 'Compare versions.'}]}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            initial = await client.get(aware)
            document = initial.json()['document']
            document['manuscript']['peer_reviews'] = [review]
            added = await client.put(aware, json={'document': document}, headers={'If-Match': initial.headers['etag']})
            self.assertEqual(added.status_code, 200, added.text)
            self.assertEqual(added.json()['document']['manuscript']['peer_reviews'][0]['items'][0]['status'], 'pending')
            legacy = await client.get(url)
            draft = legacy.json()['document']
            self.assertNotIn('peer_reviews', draft['manuscript'])
            draft['manuscript']['title'] = 'Revised title'
            saved = await client.put(url, json={'document': draft}, headers={'If-Match': legacy.headers['etag']})
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertNotIn('peer_reviews', saved.json()['document']['manuscript'])
            actor.id = viewer
            restored = (await client.get(aware)).json()['document']
            self.assertEqual(restored['manuscript']['peer_reviews'][0]['feedback'], review['feedback'])
            self.assertEqual(restored['manuscript']['title'], 'Revised title')
            self.assertEqual((await client.put(aware, json={'document': restored}, headers={'If-Match': saved.headers['etag']})).status_code, 403)
            md = await client.get(url + '/export?format=markdown')
            self.assertNotIn(review['feedback'], md.text)
            bundle = await client.get(url + '/export?format=bundle')
            self.assertEqual(bundle.json()['document']['manuscript']['peer_reviews'], restored['manuscript']['peer_reviews'])

            actor.id = owner
            preview_url = url + '/import/preview'
            archive = bundle.json()
            self.assertEqual((await client.post(preview_url, json=archive)).status_code, 422)
            preview = await client.post(preview_url + '?include_peer_reviews=true', json=archive)
            self.assertEqual(preview.status_code, 200, preview.text)
            imported = preview.json()['document']['manuscript']['peer_reviews'][0]
            original = restored['manuscript']['peer_reviews'][0]
            self.assertNotEqual(imported['id'], original['id'])
            self.assertNotEqual(imported['items'][0]['id'], original['items'][0]['id'])
            imported['id'] = original['id']
            imported['items'][0]['id'] = original['items'][0]['id']
            self.assertEqual(imported, original)

            del archive['document']['manuscript']['peer_reviews']
            legacy_preview = await client.post(preview_url, json=archive)
            self.assertEqual(legacy_preview.status_code, 200, legacy_preview.text)
            draft = legacy_preview.json()['document']
            self.assertNotIn('peer_reviews', draft['manuscript'])
            applied = await client.put(url, json={'document': draft}, headers={'If-Match': saved.headers['etag']})
            self.assertEqual(applied.status_code, 200, applied.text)
            after = (await client.get(aware)).json()['document']
            self.assertEqual(after['manuscript']['peer_reviews'], [original])

    async def test_dated_paper_source_read_save_and_export(self):
        # Papers store publish_date as a timestamp. Every imported paper with a known date has one.
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.database.models import ProjectInvestigation
        owner,viewer,outsider,project,paper=self.seed()
        with self.engine.begin() as conn:
            conn.execute(self.text("UPDATE papers SET publish_date='2026-09-10 00:00:00', authors=ARRAY['A. Author'] WHERE id=:p"),{'p':paper})
        app=FastAPI();app.include_router(investigation_router,prefix='/api/projects')
        app.dependency_overrides[get_required_user]=lambda:SimpleNamespace(id=owner)
        def sessions():
            with self.Session() as db: yield db
        app.dependency_overrides[get_db]=sessions
        url=f'/api/projects/{project}/investigation'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            first=await client.get(url);tag=first.headers['etag'];document=first.json()['document']
            read=await client.get(url+f'/sources/{paper}?start_line=2&line_count=1')
            self.assertEqual(read.status_code,200,read.text)
            source=read.json()
            self.assertEqual(source['publish_date'],'2026-09-10')
            fid=str(uuid4())
            document['findings']=[{'id':fid,'label':'Observed result','source':{'kind':'anchored','paper_id':str(paper),'start_line':2,'end_line':2,'quote':source['text'],'source_sha256':source['source_sha256'],'quote_sha256':source['quote_sha256']}}]
            saved=await client.put(url,json={'document':document},headers={'If-Match':tag})
            self.assertEqual(saved.status_code,200,saved.text)
            self.assertEqual(saved.json()['document']['findings'][0]['source']['publish_date'],'2026-09-10')
            with self.Session() as db:
                self.assertEqual(db.get(ProjectInvestigation,project).document['findings'][0]['source']['publish_date'],'2026-09-10')
            again=await client.get(url)
            self.assertEqual(again.status_code,200,again.text)
            self.assertEqual(again.json()['validation']['findings'][fid],'current')
            bibtex=await client.get(url+'/export?format=bibtex')
            self.assertEqual(bibtex.status_code,200,bibtex.text)
            self.assertIn('year = {2026}',bibtex.text)

    async def test_save_accepts_the_tag_a_compressing_proxy_returns(self):
        # Caddy's `encode` appends "-gzip" or "-zstd" to the ETag of any compressed answer, and a CDN may
        # mark it weak. A browser can only send back what it received.
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.helpers.etag import issued_tag
        self.assertEqual(issued_tag('W/"investigation:x:1-gzip"'),'"investigation:x:1"')
        self.assertEqual(issued_tag('"investigation:x:1-zstd"'),'"investigation:x:1"')
        self.assertEqual(issued_tag(' "investigation:x:1" '),'"investigation:x:1"')
        self.assertEqual(issued_tag('"abc-gzipped"'),'"abc-gzipped"')
        self.assertIsNone(issued_tag(None))
        owner,viewer,outsider,project,paper=self.seed()
        app=FastAPI();app.include_router(investigation_router,prefix='/api/projects')
        app.dependency_overrides[get_required_user]=lambda:SimpleNamespace(id=owner)
        def sessions():
            with self.Session() as db: yield db
        app.dependency_overrides[get_db]=sessions
        url=f'/api/projects/{project}/investigation'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            first=await client.get(url);tag=first.headers['etag'];document=first.json()['document']
            document['case']['question']='First?'
            saved=await client.put(url,json={'document':document},headers={'If-Match':tag[:-1]+'-gzip"'})
            self.assertEqual(saved.status_code,200,saved.text)
            tag=saved.headers['etag'];document=saved.json()['document'];document['case']['question']='Second?'
            again=await client.put(url,json={'document':document},headers={'If-Match':'W/'+tag[:-1]+'-zstd"'})
            self.assertEqual(again.status_code,200,again.text)
            # A stale tag is still refused, with or without a suffix, and nonsense is still malformed.
            stale=await client.put(url,json={'document':document},headers={'If-Match':tag[:-1]+'-gzip"'})
            self.assertEqual(stale.status_code,412,stale.text)
            self.assertEqual((await client.put(url,json={'document':document},headers={'If-Match':'"nonsense-gzip"'})).status_code,400)

    async def test_concurrent_first_save_has_one_winner(self):
        from fastapi import HTTPException
        from app.services.investigation import save,etag
        from app.schemas.investigation import SaveInvestigation,InvestigationDocument
        owner,_,_,project,_=self.seed()
        def write(_):
            with self.Session() as db:
                try: save(db,project,owner,SaveInvestigation(document=InvestigationDocument()),etag(project,0));return 200
                except HTTPException as error:return error.status_code
        with ThreadPoolExecutor(max_workers=2) as pool: outcomes=list(pool.map(write,range(2)))
        self.assertEqual(sorted(outcomes),[200,412])

    async def test_concurrent_update_and_failed_commit_are_atomic(self):
        from unittest.mock import patch
        from fastapi import HTTPException
        from app.services import investigation as service
        from app.schemas.investigation import SaveInvestigation,InvestigationDocument
        owner,_,_,project,_=self.seed()
        request=SaveInvestigation(document=InvestigationDocument())
        with self.Session() as db:service.save(db,project,owner,request,service.etag(project,0))
        def write(index):
            with self.Session() as db:
                update=request.model_copy(deep=True);update.document.case.question=str(index)
                try:service.save(db,project,owner,update,service.etag(project,1));return 200
                except HTTPException as error:return error.status_code
        with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(write,range(2)))
        self.assertEqual(sorted(outcomes),[200,412])
        with self.Session() as db:
            row,before=service.read_document(db,project)
            with patch.object(db,'commit',side_effect=RuntimeError('Synthetic commit failure')):
                with self.assertRaises(RuntimeError):service.save(db,project,owner,request,service.etag(project,2))
            row,after=service.read_document(db,project)
            self.assertEqual(row.revision,2);self.assertEqual(before,after)

    async def test_anchor_forgery_unicode_crlf_and_revoked_http_access(self):
        import copy
        import httpx
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.services.investigation import text_hash
        owner,editor,outsider,project,paper=self.seed();actor=SimpleNamespace(id=owner)
        raw='Unicode 😀\r\nExact café 文.\r\n';quote='Exact café 文.\r'
        with self.engine.begin() as conn:conn.execute(self.text('UPDATE papers SET raw_content=:raw WHERE id=:p'),{'raw':raw,'p':paper})
        app=FastAPI();app.include_router(investigation_router,prefix='/api/projects')
        app.dependency_overrides[get_required_user]=lambda:actor
        def sessions():
            with self.Session() as db:yield db
        app.dependency_overrides[get_db]=sessions
        url=f'/api/projects/{project}/investigation'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            initial=await client.get(url);document=initial.json()['document'];tag=initial.headers['etag']
            read=await client.get(url+f'/sources/{paper}?start_line=2&line_count=1')
            self.assertEqual(read.json()['text'],quote);self.assertEqual(read.json()['source_sha256'],text_hash(raw))
            self.assertEqual((await client.get(url+f'/sources/{uuid4()}')).status_code,404)
            document['findings']=[{'id':str(uuid4()),'label':'Unicode quotation','source':{'kind':'anchored','paper_id':str(paper),'start_line':2,'end_line':2,'quote':quote,'quote_sha256':text_hash(quote),'source_sha256':text_hash(raw)}}]
            for key,value,expected in [('quote','Fabricated',422),('quote_sha256','0'*64,422),('source_sha256','0'*64,409),('paper_id',str(uuid4()),422)]:
                invalid=copy.deepcopy(document);invalid['findings'][0]['source'][key]=value
                response=await client.put(url,json={'document':invalid},headers={'If-Match':tag})
                self.assertEqual(response.status_code,expected,response.text)
                self.assertEqual((await client.get(url)).json()['revision'],0)
            self.assertEqual((await client.put(url,json={'document':document},headers={'If-Match':'bad'})).status_code,400)
            saved=await client.put(url,json={'document':document},headers={'If-Match':tag})
            self.assertEqual(saved.status_code,200,saved.text);tag=saved.headers['etag']
            actor.id=editor
            for role in ('admin','editor'):
                with self.engine.begin() as conn:conn.execute(self.text('UPDATE project_role SET role=:role WHERE project_id=:p AND user_id=:u'),{'role':role,'p':project,'u':editor})
                response=await client.put(url,json={'document':saved.json()['document']},headers={'If-Match':tag})
                self.assertEqual(response.status_code,200,response.text);tag=response.headers['etag']
            with self.engine.begin() as conn:conn.execute(self.text('DELETE FROM project_role WHERE project_id=:p AND user_id=:u'),{'p':project,'u':editor})
            for path in (url,url+'/export',url+f'/sources/{paper}'):
                response=await client.get(path);self.assertEqual(response.status_code,404);self.assertNotIn(quote,response.text)
            self.assertEqual((await client.put(url,json={'document':document},headers={'If-Match':tag})).status_code,404)
            app.dependency_overrides.pop(get_required_user)
            self.assertEqual((await client.get(url)).status_code,401)

    async def test_additive_migration_upgrade_downgrade_upgrade(self):
        import importlib.util
        from pathlib import Path
        from alembic.migration import MigrationContext
        from alembic.operations import Operations
        owner,_,_,project,_=self.seed()
        spec=importlib.util.spec_from_file_location('investigation_migration',Path(__file__).resolve().parents[1]/'migrations/versions/2026_11_11_0100_project_investigation.py')
        migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
        with self.engine.begin() as conn:
            conn.execute(self.text('CREATE TABLE conversations (id uuid PRIMARY KEY)'))
            conn.execute(self.text('CREATE TABLE messages (id uuid PRIMARY KEY)'))
            conn.execute(self.text('DROP TABLE project_investigations'))
            with Operations.context(MigrationContext.configure(conn)):
                migration.upgrade();migration.downgrade();migration.upgrade()
            self.assertEqual(conn.execute(self.text('SELECT description FROM project WHERE id=:p'),{'p':project}).scalar_one(),'Keep legacy description')
            self.assertEqual(conn.execute(self.text("SELECT count(*) FROM information_schema.tables WHERE table_schema=:s AND table_name IN ('project_investigations','project_draft_requests')"),{'s':self.schema}).scalar_one(),2)
            conn.execute(self.text('DROP TABLE project_draft_requests'))
            conn.execute(self.text('DROP TABLE conversations'))
            conn.execute(self.text('DROP TABLE messages'))

    async def test_long_source_quote_remains_roundtrippable(self):
        from app.services import investigation as service
        from app.schemas.investigation import InvestigationDocument,SaveInvestigation
        owner,_,_,project,paper=self.seed();quote='q'*10001
        with self.engine.begin() as conn:conn.execute(self.text('UPDATE papers SET raw_content=:text WHERE id=:p'),{'text':quote,'p':paper})
        fid=str(uuid4())
        document=InvestigationDocument.model_validate({'findings':[{'id':fid,'label':'Long exact quotation','source':{'kind':'anchored','paper_id':str(paper),'start_line':1,'end_line':1,'quote':quote,'quote_sha256':service.text_hash(quote),'source_sha256':service.text_hash(quote)}}],'manuscript':{'sections':[{'id':str(uuid4()),'title':'Quoted source','blocks':[{'id':str(uuid4()),'kind':'source_quote','finding_ids':[fid]}]}]}})
        with self.Session() as db:
            row,document=service.save(db,project,owner,SaveInvestigation(document=document),service.etag(project,0))
            view=service.representation(db,project,row,document)
            self.assertEqual(view['document']['manuscript']['sections'][0]['blocks'][0]['text'],'')
            self.assertEqual(view['document']['findings'][0]['source']['quote'],quote)
            service.save(db,project,owner,SaveInvestigation.model_validate({'document':view['document']}),service.etag(project,1))

    async def test_rebinding_preserves_quotation_snapshot_until_explicit_review(self):
        from app.services import investigation as service
        from app.services.investigation_export import export_document
        from app.schemas.investigation import InvestigationDocument,SaveInvestigation
        owner,_,_,project,paper=self.seed();fid,bid=str(uuid4()),str(uuid4())
        original='Exact result α.';replacement='Replacement source wording.'
        document=InvestigationDocument.model_validate({'findings':[{'id':fid,'label':'Quoted result','source':{'kind':'anchored','paper_id':str(paper),'start_line':2,'end_line':2,'quote':original,'quote_sha256':service.text_hash(original),'source_sha256':service.text_hash('Title\n'+original+'\nLimitations.')}}],'manuscript':{'sections':[{'id':str(uuid4()),'title':'Source quotations','blocks':[{'id':bid,'kind':'source_quote','finding_ids':[fid]}]}]}})
        with self.Session() as db:
            row,document=service.save(db,project,owner,SaveInvestigation(document=document),service.etag(project,0))
            self.assertEqual(document['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['quote'],original)
            raw='Title\n'+replacement+'\nLimitations.'
            with self.engine.begin() as conn:conn.execute(self.text('UPDATE papers SET raw_content=:raw WHERE id=:p'),{'raw':raw,'p':paper})
            document['findings'][0]['source'].update(quote=replacement,quote_sha256=service.text_hash(replacement),source_sha256=service.text_hash(raw))
            # Client snapshot tampering is ignored; canonical insertion capture wins.
            document['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['quote']='Forged replacement'
            row,document=service.save(db,project,owner,SaveInvestigation.model_validate({'document':document}),service.etag(project,1))
            view=service.representation(db,project,row,document)
            self.assertEqual(view['document']['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['quote'],original)
            self.assertEqual(view['validation']['blocks'][bid],'review_needed')
            exported,_,_=export_document(view,project,'markdown')
            self.assertIn(original,exported);self.assertNotIn(replacement,exported)
            row,document=service.save(db,project,owner,SaveInvestigation.model_validate({'document':view['document'],'reviewed_block_ids':[bid]}),service.etag(project,2))
            view=service.representation(db,project,row,document)
            self.assertEqual(view['document']['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['quote'],replacement)
            self.assertEqual(view['validation']['blocks'][bid],'current')
            with self.engine.begin() as conn:conn.execute(self.text('DELETE FROM project_paper WHERE project_id=:p'),{'p':project})
            _,document=service.read_document(db,project);view=service.representation(db,project,row,document)
            self.assertNotIn(replacement,str(view));self.assertNotIn(original,str(view))
            self.assertEqual(view['document']['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['kind'],'redacted')
            row,document=service.save(db,project,owner,SaveInvestigation.model_validate({'document':view['document']}),service.etag(project,3))
            self.assertEqual(document['manuscript']['sections'][0]['blocks'][0]['quote_snapshot']['quote'],replacement)

    async def test_canonical_two_source_fixture_journey_and_exports(self):
        import json
        import httpx
        from pathlib import Path
        from fastapi import FastAPI
        from app.api.projects.project_investigation_api import investigation_router
        from app.auth.dependencies import get_required_user
        from app.database.database import get_db
        from app.services.investigation import text_hash
        fixture=json.loads((Path(__file__).resolve().parents[2]/'docs/work/investigation-workspace-fixture.json').read_text())
        owner=fixture['actors']['owner'];project=fixture['project']['id'];actor=SimpleNamespace(id=UUID(owner))
        with self.engine.begin() as conn:
            for uid in fixture['actors'].values():conn.execute(self.text("INSERT INTO users (id,email,auth_provider,provider_user_id,is_active,is_blocked,is_email_verified) VALUES (:u,:e,'google',:e,true,false,true)"),{'u':uid,'e':uid+'@test.invalid'})
            conn.execute(self.text("INSERT INTO project (id,admin_id,title,description) VALUES (:p,:u,:title,'Preserve fixture legacy brief')"),{'p':project,'u':owner,'title':fixture['project']['title']})
            for source in fixture['sources']:
                conn.execute(self.text("INSERT INTO papers (id,user_id,file_url,status,title,raw_content) VALUES (:p,:u,'x','reading',:title,:text)"),{'p':source['id'],'u':owner,'title':source['title'],'text':source['raw_content']})
                conn.execute(self.text('INSERT INTO project_paper (id,project_id,paper_id) VALUES (:id,:p,:paper)'),{'id':uuid4(),'p':project,'paper':source['id']})
        app=FastAPI();app.include_router(investigation_router,prefix='/api/projects')
        app.dependency_overrides[get_required_user]=lambda:actor
        def sessions():
            with self.Session() as db:yield db
        app.dependency_overrides[get_db]=sessions
        url=f'/api/projects/{project}/investigation'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            initial=await client.get(url);document=initial.json()['document']
            document['case'].update(question='Does signaling affect agreement?',reconciliation=fixture['reconciliation'],discriminating_experiment=fixture['discriminating_experiment'])
            document['claims']=[fixture['claim']]
            document['findings']=[];document['relations']=[]
            for item in fixture['findings']:
                source=next(s for s in fixture['sources'] if s['id']==item['paper_id'])
                read=await client.get(url+f"/sources/{source['id']}?start_line=2&line_count=1")
                self.assertEqual(read.json()['text'],source['quote'])
                document['findings'].append({'id':item['id'],'label':item['label'],'setup':item['setup'],'source':{'kind':'anchored','paper_id':source['id'],'start_line':2,'end_line':2,'quote':source['quote'],'quote_sha256':text_hash(source['quote']),'source_sha256':text_hash(source['raw_content'])}})
                document['relations'].append({'id':str(uuid4()),'claim_id':fixture['claim']['id'],'finding_id':item['id'],'relation':item['relation_to_claim']})
            block_id=str(uuid4())
            document['manuscript']['sections']=[{'id':str(uuid4()),'title':'Evidence and reconciliation','blocks':[{'id':block_id,'kind':'paragraph','text':fixture['expected_paragraph'],'claim_ids':[fixture['claim']['id']],'finding_ids':[f['id'] for f in fixture['findings']]}]}]
            indirect_id, independent_id = str(uuid4()), str(uuid4())
            document['manuscript']['sections'][0]['blocks'].extend([
                {'id': indirect_id, 'kind': 'paragraph', 'text': 'Claim-based conclusion.', 'claim_ids': [fixture['claim']['id']]},
                {'id': independent_id, 'kind': 'paragraph', 'text': 'Independent paragraph.'},
            ])
            saved=await client.put(url,json={'document':document},headers={'If-Match':initial.headers['etag']})
            self.assertEqual(saved.status_code,200,saved.text)
            reloaded=await client.get(url)
            self.assertEqual(reloaded.json()['document']['manuscript']['sections'][0]['blocks'][0]['text'],fixture['expected_paragraph'])
            self.assertEqual(reloaded.json()['validation']['blocks'][block_id],'current')
            self.assertEqual(reloaded.json()['validation']['blocks'][indirect_id], 'current')
            document = reloaded.json()['document']
            # Simulate an existing manuscript whose relation pins predate indirect tracking.
            from copy import deepcopy
            from app.database.models import ProjectInvestigation
            from app.services.investigation import digest
            with self.Session() as db:
                row = db.get(ProjectInvestigation, UUID(project))
                legacy = deepcopy(row.document)
                legacy_block = legacy['manuscript']['sections'][0]['blocks'][1]
                for relation in legacy['relations']:
                    legacy_block['dependency_pins']['relation:' + relation['id']] = digest(relation)
                row.document = legacy
                db.commit()
            old = await client.get(url)
            self.assertEqual(old.json()['validation']['blocks'][indirect_id], 'review_needed')
            self.assertEqual(old.json()['validation']['blocks'][block_id], 'current')
            ordinary = await client.put(url, json={'document': old.json()['document']}, headers={'If-Match': old.headers['etag']})
            self.assertEqual(ordinary.status_code, 200, ordinary.text)
            self.assertEqual(ordinary.json()['validation']['blocks'][indirect_id], 'review_needed')
            restored = await client.put(url, json={'document': ordinary.json()['document'], 'reviewed_block_ids': [indirect_id]},
                                        headers={'If-Match': ordinary.headers['etag']})
            self.assertEqual(restored.status_code, 200, restored.text)
            self.assertEqual(restored.json()['validation']['blocks'][indirect_id], 'current')
            document = restored.json()['document']
            document['findings'][0]['observed_result'] = 'Revised observation'
            edited = await client.put(url, json={'document': document}, headers={'If-Match': restored.headers['etag']})
            self.assertEqual(edited.status_code, 200, edited.text)
            self.assertEqual(edited.json()['validation']['blocks'], {
                block_id: 'review_needed', indirect_id: 'review_needed', independent_id: 'current',
            })
            reviewed = await client.put(url, json={'document': edited.json()['document'],
                'reviewed_block_ids': [block_id, indirect_id]}, headers={'If-Match': edited.headers['etag']})
            self.assertEqual(reviewed.status_code, 200, reviewed.text)
            self.assertEqual(reviewed.json()['validation']['blocks'][indirect_id], 'current')
            source_a,source_b=fixture['sources']
            with self.engine.begin() as conn:
                conn.execute(self.text('UPDATE papers SET raw_content=:text WHERE id=:p'),{'text':source_a['replacement_raw_content'],'p':source_a['id']})
                conn.execute(self.text('DELETE FROM project_paper WHERE project_id=:p AND paper_id=:paper'),{'p':project,'paper':source_b['id']})
            changed=await client.get(url);body=changed.json()
            self.assertEqual(body['validation']['findings'][fixture['findings'][0]['id']],'source_changed')
            self.assertEqual(body['validation']['findings'][fixture['findings'][1]['id']],'unavailable')
            self.assertEqual(body['validation']['blocks'][block_id],'review_needed')
            self.assertEqual(body['document']['manuscript']['sections'][0]['blocks'][0]['text'],fixture['expected_paragraph'])
            self.assertEqual(body['document']['findings'][0]['source']['quote'],source_a['quote'])
            self.assertNotIn(source_b['quote'],changed.text)
            self.assertEqual(body['validation']['blocks'][indirect_id], 'review_needed')
            self.assertEqual(body['validation']['blocks'][independent_id], 'current')
            refused = await client.put(url, json={'document': body['document'], 'reviewed_block_ids': [indirect_id]},
                                       headers={'If-Match': changed.headers['etag']})
            self.assertEqual(refused.status_code, 409, refused.text)
            md = (await client.get(url+'/export?format=markdown')).text
            self.assertIn('Claim-based conclusion. [Uncited]\n\n[Evidence changed or unavailable', md)
            for format in ('bundle','markdown','bibtex'):
                exported=await client.get(url+'/export?format='+format)
                self.assertEqual(exported.status_code,200,exported.text)
                self.assertNotIn(source_b['quote'],exported.text)
                self.assertIn('no-store',exported.headers['cache-control'])
            bundle=(await client.get(url+'/export?format=bundle')).json()
            imported=await client.post(url+'/import/preview',json=bundle)
            self.assertEqual(imported.status_code,200,imported.text)
            preview=imported.json()['document']
            self.assertTrue(all(f['source']['kind']=='unbound' for f in preview['findings']))
            self.assertNotEqual(preview['claims'][0]['id'],fixture['claim']['id'])
            self.assertEqual(preview['manuscript']['sections'][0]['blocks'][0]['provenance']['kind'],'imported')

    @asynccontextmanager
    async def bundle_importer(self):
        """The MCP app over HTTP with a fake Google token: the bearer is the email of a seeded user."""
        import httpx
        from unittest.mock import patch
        from fastmcp.server.auth.auth import AccessToken
        from fastmcp.server.auth.providers.google import GoogleProvider
        from sqlalchemy.orm import sessionmaker
        from app.mcp import server
        async def verify(_self, token):
            return AccessToken(token=token, client_id='test', scopes=['openid', 'https://www.googleapis.com/auth/userinfo.email'],
                               claims={'email': token, 'email_verified': True, 'aud': 'test-client'})
        sessions = sessionmaker(autoflush=False, bind=self.engine)  # as the application configures it
        origin = 'https://papers.example.workers.dev'
        with patch.dict(os.environ, {'CLIENT_DOMAIN': origin, 'GOOGLE_CLIENT_ID': 'test-client', 'ALLOWED_EMAILS': ''}), \
                patch.object(GoogleProvider, 'verify_token', verify), patch.object(server, 'SessionLocal', sessions):
            app = server.create_mcp_app()
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
            async with app.lifespan(app), httpx.AsyncClient(transport=transport, base_url=origin) as client:
                async def call(user, name, **arguments):
                    answer = await client.post('/api/mcp', json={'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                                                                 'params': {'name': name, 'arguments': arguments}},
                                               headers={'accept': 'application/json, text/event-stream', 'mcp-protocol-version': '2025-03-26',
                                                        'authorization': f'Bearer {user}@test.invalid'})
                    self.assertEqual(answer.status_code, 200, answer.text)
                    result = json.loads(next(line[6:] for line in answer.text.splitlines() if line.startswith('data: ')))['result']
                    if result.get('isError'):
                        return result['content'][0]['text']
                    return result['structuredContent']

                async def prepare(user, project, raw):
                    return await call(user, 'prepare_investigation_import', project_id=str(project), sha256=hashlib.sha256(raw).hexdigest())

                async def put(prepared, raw):
                    """Send what the returned command would send."""
                    words = shlex.split(prepared['command'].split('; ', 1)[1])
                    headers = dict(words[i + 1].split(': ', 1) for i, word in enumerate(words) if word == '-H')
                    return await client.request(words[words.index('-X') + 1], words[-1], content=raw, headers=headers)
                yield SimpleNamespace(call=call, prepare=prepare, put=put)

    def stored(self, project):
        """The saved row as (revision, document), or None when nothing was written."""
        from app.database.models import ProjectInvestigation
        with self.Session() as db:
            row = db.get(ProjectInvestigation, project)
            return (row.revision, row.document) if row else None

    def edit(self, project, actor, change):
        """A save from the browser: change the current document in place, then store it."""
        from app.schemas.investigation import SaveInvestigation
        from app.services import investigation as service
        with self.Session() as db:
            row, document = service.read_document(db, project)
            revision = row.revision if row else 0
            change(document)
        with self.Session() as db:
            service.save(db, project, actor, SaveInvestigation(document=document), service.etag(project, revision))

    @staticmethod
    def clear(document):
        from app.schemas.investigation import InvestigationDocument
        document.clear()
        document.update(InvestigationDocument().model_dump(mode='json'))

    async def test_bundle_import_over_mcp(self):
        from app.services import investigation as service
        from tests.test_project_investigation import authored, synthetic_bundle
        owner, _, _, project, _ = self.seed()
        bundle = synthetic_bundle()
        raw = json.dumps(bundle, ensure_ascii=False, indent=2).encode()
        sha256 = hashlib.sha256(raw).hexdigest()
        async with self.bundle_importer() as app:
            ready = await app.call(owner, 'prepare_investigation_import', project_id=str(project), sha256=sha256.upper())
            self.assertEqual({key: ready[key] for key in ('status', 'base_revision', 'expires_in_seconds')},
                             {'status': 'ready', 'base_revision': 0, 'expires_in_seconds': 900})
            self.assertEqual(ready['project'], {'id': str(project), 'title': 'Synthetic investigation',
                                                'url': f'https://papers.example.workers.dev/projects/{project}'})
            assignment, request = ready['command'].split('; ', 1)
            self.assertEqual(assignment, "BUNDLE='REPLACE_WITH_FILE_PATH'")
            words = shlex.split(request)
            self.assertEqual(words[-3:], ['--data-binary', '@$BUNDLE', 'https://papers.example.workers.dev/api/mcp/investigation-import'])
            self.assertTrue(any(word.startswith('X-Import-Ticket: ') for word in words))
            self.assertFalse({'-L', '--location'} & set(words))
            self.assertIn('If the path has a single quote, do not run the command', ready['next_action'])
            path = '/tmp/a $(touch b) `touch c` "d" \\ e.json'
            self.assertEqual(shlex.split(assignment.replace('REPLACE_WITH_FILE_PATH', path)), ['BUNDLE=' + path])
            self.assertNotIn('warning', ready)
            self.assertIsNone(self.stored(project))

            answer = await app.put(ready, raw)
            self.assertEqual(answer.status_code, 200, answer.text)
            self.assertEqual(answer.headers['cache-control'], 'no-store')
            receipt = answer.json()
            counts = {'claims': 2, 'findings': 4, 'relations': 2, 'sections': 2, 'paragraphs': 4, 'peer_reviews': 1}
            self.assertEqual({key: receipt[key] for key in ('status', 'saved', 'project_id', 'revision', 'sha256', 'counts',
                                                            'paragraphs_to_review', 'sources_to_bind')},
                             {'status': 'imported', 'saved': True, 'project_id': str(project), 'revision': 1, 'sha256': sha256,
                              'counts': counts, 'paragraphs_to_review': 4, 'sources_to_bind': 4})

            revision, document = self.stored(project)
            self.assertEqual(revision, 1)
            self.assertEqual(authored(document), authored(bundle['document']))
            self.assertEqual(document['findings'][0]['source'], bundle['document']['findings'][0]['source'])
            self.assertEqual({finding['source']['kind'] for finding in document['findings']}, {'unbound'})
            old = [block['id'] for section in bundle['document']['manuscript']['sections'] for block in section['blocks']]
            blocks = [block for section in document['manuscript']['sections'] for block in section['blocks']]
            for original, block in zip(old, blocks, strict=True):
                self.assertEqual({key: block['provenance'][key] for key in ('kind', 'reviewed', 'origin_label', 'original_ids', 'inserted_by')},
                                 {'kind': 'imported', 'reviewed': False, 'origin_label': 'Investigation bundle sha256:' + sha256,
                                  'original_ids': [original], 'inserted_by': str(owner)})
                self.assertEqual(block['dependency_pins'], {})
            with self.Session() as db:
                view = service.representation(db, project, *service.read_document(db, project))
            self.assertEqual(set(view['validation']['blocks'].values()), {'review_needed'})

            read = await app.call(owner, 'get_project_investigation', project_id=str(project))
            self.assertEqual((read['revision'], read['claims_total'], read['findings_total']), (1, 1, 4))  # the archived claim is left out
            self.assertEqual([(section['paragraphs'], section['needing_review']) for section in read['manuscript']['sections']], [(2, 2), (2, 2)])

    async def test_bundle_import_retry_and_race(self):
        import asyncio
        from threading import Barrier
        from unittest.mock import patch
        from app.services import investigation as service
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        real_save = service.save
        async with self.bundle_importer() as app:
            owner, _, _, project, _ = self.seed()
            ready = await app.prepare(owner, project, raw)
            self.assertEqual((await app.put(ready, raw)).json()['status'], 'imported')
            first = self.stored(project)
            again = await app.put(ready, raw)
            self.assertEqual((again.status_code, again.json()['status'], again.json()['revision']), (200, 'already_imported', 1), again.text)
            self.assertEqual(self.stored(project), first)

            def rewrite(document):
                document['manuscript']['sections'][0]['blocks'][0]['text'] = 'Rewritten by the owner.'
            self.edit(project, owner, rewrite)
            edited = self.stored(project)
            again = await app.put(ready, raw)
            self.assertEqual((again.json()['status'], again.json()['revision']), ('already_imported', 2), again.text)
            repeated = await app.prepare(owner, project, raw)
            self.assertEqual((repeated['status'], repeated['revision']), ('already_imported', 2))
            self.assertNotIn('command', repeated)
            self.assertEqual(self.stored(project), edited)

            # Both uploads reach `save` before either may go on. The saved blank document matters: a row that
            # an upload had read before `save` would hide the other upload's commit.
            for blank in (False, True):
                owner, _, _, project, _ = self.seed()
                if blank:
                    self.edit(project, owner, self.clear)
                ready = await app.prepare(owner, project, raw)
                self.assertEqual(ready['base_revision'], int(blank))
                barrier = Barrier(2, timeout=60)
                def together(*arguments):
                    barrier.wait()
                    return real_save(*arguments)
                with patch.object(service, 'save', side_effect=together):
                    answers = await asyncio.gather(app.put(ready, raw), app.put(ready, raw))
                self.assertEqual(sorted(answer.json()['status'] for answer in answers), ['already_imported', 'imported'])
                self.assertEqual({answer.json()['revision'] for answer in answers} | {self.stored(project)[0]}, {1 + int(blank)})

    async def test_bundle_import_never_replaces_work(self):
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        def ask(document):
            document['case']['question'] = 'The question already saved'
        async with self.bundle_importer() as app:
            owner, _, _, project, _ = self.seed()
            self.edit(project, owner, ask)
            work = self.stored(project)
            refused = await app.prepare(owner, project, raw)
            self.assertIn('This project already has saved work (revision 1: 0 claims, 0 findings, 0 paragraphs). Nothing was changed.', refused)
            self.assertEqual(self.stored(project), work)

            owner, _, _, project, _ = self.seed()
            ready = await app.prepare(owner, project, raw)
            self.edit(project, owner, ask)
            work = self.stored(project)
            late = await app.put(ready, raw)
            self.assertEqual((late.status_code, late.json()['saved']), (409, False), late.text)
            self.assertIn('changed after the ticket was issued', late.json()['detail'])
            self.assertEqual(self.stored(project), work)

            # A canvas layout alone does not count as work, but the user is told that it is replaced.
            owner, _, _, project, _ = self.seed()
            self.edit(project, owner, lambda document: document['positions'].update({f'paper:{uuid4()}': {'x': 1, 'y': 2}}))
            ready = await app.prepare(owner, project, raw)
            self.assertEqual((ready['status'], ready['base_revision']), ('ready', 1))
            self.assertIn('saved canvas layout. The import replaces it', ready['warning'])
            replaced = await app.put(ready, raw)
            self.assertEqual(replaced.json()['status'], 'imported', replaced.text)
            self.assertIn('any canvas layout saved in the project was replaced', ' '.join(replaced.json()['notes']))
            self.assertFalse([key for key in self.stored(project)[1]['positions'] if key.startswith('paper:')])

            # A ticket writes at most once: clearing the project does not make it usable again.
            owner, _, _, project, _ = self.seed()
            ready = await app.prepare(owner, project, raw)
            self.assertEqual((await app.put(ready, raw)).status_code, 200)
            self.edit(project, owner, self.clear)
            cleared = self.stored(project)
            self.assertEqual((await app.put(ready, raw)).status_code, 409)
            self.assertEqual(self.stored(project), cleared)
            renewed = await app.prepare(owner, project, raw)
            self.assertEqual((renewed['status'], renewed['base_revision']), ('ready', 2))
            self.assertEqual((await app.put(renewed, raw)).json()['revision'], 3)

    async def test_bundle_import_roles_and_revocation(self):
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        def execute(statement, **values):
            with self.engine.begin() as conn:
                conn.execute(self.text(statement), values)
        def with_editor():
            owner, editor, outsider, project, _ = self.seed()
            execute("UPDATE project_role SET role='editor' WHERE project_id=:p AND user_id=:u", p=project, u=editor)
            return owner, editor, project
        async with self.bundle_importer() as app:
            _, viewer, outsider, project, _ = self.seed()
            self.assertIn('403: Editing requires an editor role', await app.prepare(viewer, project, raw))
            self.assertIn('404: Project not found', await app.prepare(outsider, project, raw))
            self.assertIn('Invalid project_id', await app.prepare(viewer, 'not-a-uuid', raw))
            self.assertIn('sha256 must be 64 hexadecimal characters',
                          await app.call(viewer, 'prepare_investigation_import', project_id=str(project), sha256='a' * 63))

            _, editor, project = with_editor()
            ready = await app.prepare(editor, project, raw)
            self.assertEqual((await app.put(ready, raw)).json()['status'], 'imported')

            for change, status, detail in (
                ("UPDATE project_role SET role='viewer' WHERE user_id=:u", 403, 'Editing requires an editor role'),
                ('DELETE FROM project_role WHERE user_id=:u', 404, 'Project not found'),
                ('UPDATE users SET is_blocked=true WHERE id=:u', 403, 'User not found'),
                ('UPDATE users SET is_active=false WHERE id=:u', 403, 'User not found'),
            ):
                with self.subTest(change):
                    _, editor, project = with_editor()
                    ready = await app.prepare(editor, project, raw)
                    execute(change, u=editor)
                    refused = await app.put(ready, raw)
                    self.assertEqual((refused.status_code, refused.json()), (status, {'status': 'refused', 'saved': False, 'detail': detail}))
                    self.assertIsNone(self.stored(project))

            owner, _, project = with_editor()
            ready = await app.prepare(owner, project, raw)
            os.environ['ALLOWED_EMAILS'] = 'someone-else@test.invalid'  # restored by bundle_importer
            refused = await app.put(ready, raw)
            self.assertEqual((refused.status_code, refused.json()['detail']), (403, 'Identity is not allowed'))
            self.assertIsNone(self.stored(project))

    async def test_bundle_import_converted_project(self):
        from app.database.models import ResearchProject
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        owner, _, _, project, _ = self.seed()
        async with self.bundle_importer() as app:
            ready = await app.prepare(owner, project, raw)
            with self.Session() as db:
                db.add(ResearchProject(project_id=project, storage_generation='v2'))
                db.commit()
            refused = await app.put(ready, raw)
            self.assertEqual((refused.status_code, refused.json()['detail']),
                             (409, 'Research storage is converted; legacy investigation writes are refused'))
            self.assertIn('This project uses converted research storage.', await app.prepare(owner, project, raw))
            self.assertIsNone(self.stored(project))

    async def test_bundle_import_failed_commit(self):
        import logging
        from unittest.mock import patch
        from sqlalchemy.exc import DataError
        from sqlalchemy.orm import Session
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        owner, _, _, project, _ = self.seed()
        async with self.bundle_importer() as app:
            ready = await app.prepare(owner, project, raw)
            with patch.object(Session, 'commit', side_effect=RuntimeError('Synthetic commit failure')) as commit:
                failed = await app.put(ready, raw)
            commit.assert_called_once()
            self.assertEqual(failed.status_code, 500)
            self.assertIsNone(self.stored(project))

            # A database error repeats a part of the document; neither the log nor the answer may.
            error = DataError('INSERT', {'document': 'PLANTED text'}, Exception('CONTEXT: PLANTED text'))
            with patch.object(Session, 'commit', side_effect=error), self.assertLogs(level='DEBUG') as logs:
                failed = await app.put(ready, raw)
            self.assertEqual((failed.status_code, failed.json()['status'], failed.json()['saved']), (500, 'unknown', None))
            self.assertIn('Run the same command again', failed.json()['detail'])
            self.assertIn('Investigation import failed in the database: DataError', ' '.join(logs.output))
            self.assertNotIn('PLANTED', failed.text + logging.Formatter().format(logs.records[-1]) + ' '.join(logs.output))
            self.assertIsNone(self.stored(project))

            self.assertEqual((await app.put(ready, raw)).json()['status'], 'imported')
            self.assertEqual(self.stored(project)[0], 1)

    async def test_bundle_imports_take_turns(self):
        """A refused ticket can be sent again, so only two files may be checked at once."""
        import asyncio
        import time
        from threading import Lock
        from unittest.mock import patch
        from fastapi import HTTPException
        from app.mcp import server
        from tests.test_project_investigation import synthetic_bundle
        raw = json.dumps(synthetic_bundle()).encode()
        owner, _, _, project, _ = self.seed()
        lock, running, most = Lock(), 0, 0
        def slow(*_):
            nonlocal running, most
            with lock:
                running += 1
                most = max(most, running)
            time.sleep(0.2)
            with lock:
                running -= 1
            raise HTTPException(422, 'Synthetic refusal')
        async with self.bundle_importer() as app:
            ready = await app.prepare(owner, project, raw)
            with patch.object(server, 'import_bundle', side_effect=slow):
                answers = await asyncio.gather(*(app.put(ready, raw) for _ in range(6)))
        self.assertEqual({answer.status_code for answer in answers}, {422})
        self.assertEqual(most, 2)
