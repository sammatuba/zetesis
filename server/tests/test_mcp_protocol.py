"""MCP transport and discovery checks with a fake verified bearer."""
import os
import unittest
from unittest.mock import patch



class MCPProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_discovery_unauthorized_and_initialization(self):
        import httpx
        from fastmcp.server.auth.auth import AccessToken
        from fastmcp.server.auth.providers.google import GoogleProvider
        from app.mcp.server import create_mcp_app
        from app.mcp.routing import MCPRouteMount
        async def verify(_self, token):
            return AccessToken(token=token, client_id="test", scopes=["openid", "https://www.googleapis.com/auth/userinfo.email"],
                               claims={"email":"owner@example.test", "email_verified": True, "aud":"test-client"}) if token == "valid" else None
        settings = {
            "CLIENT_DOMAIN":"https://papers.example.workers.dev",
            "GOOGLE_CLIENT_ID":"test-client", "GOOGLE_CLIENT_SECRET":"test-secret",
            "DATABASE_URL":"postgresql://test:test@localhost/test",
            "MCP_JWT_SIGNING_KEY":"testing-signing-key-with-32-characters",
            "MCP_STORAGE_ENCRYPTION_KEY":"MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        }
        with patch.dict(os.environ, settings), patch.object(GoogleProvider, "verify_token", verify):
            from fastapi import FastAPI
            mcp_app = create_mcp_app()
            app = FastAPI(lifespan=mcp_app.lifespan)
            app.router.routes.append(MCPRouteMount("/", app=mcp_app))
            async with mcp_app.lifespan(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://papers.example.workers.dev") as client:
                    discovery = await client.get("/.well-known/oauth-protected-resource/api/mcp")
                    self.assertEqual(discovery.status_code, 200)
                    self.assertEqual(discovery.json()["resource"], "https://papers.example.workers.dev/api/mcp")
                    payload = {"jsonrpc":"2.0", "id":1, "method":"initialize", "params":{"protocolVersion":"2025-03-26", "capabilities":{}, "clientInfo":{"name":"test", "version":"1"}}}
                    headers = {"accept":"application/json, text/event-stream"}
                    self.assertEqual((await client.post("/api/mcp", json=payload, headers=headers)).status_code, 401)
                    response = await client.post("/api/mcp", json=payload, headers={**headers, "authorization":"Bearer valid"})
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("protocolVersion", response.text)

                    listing=await client.post("/api/mcp",headers={**headers,"authorization":"Bearer valid"},json={"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
                    import json
                    result=listing.json() if listing.headers.get("content-type","").startswith("application/json") else json.loads(next(line[6:] for line in listing.text.splitlines() if line.startswith("data: ")))
                    tools={t['name']:t for t in result['result']['tools']}
                    self.assertEqual(len(tools),23)
                    importer=tools['prepare_investigation_import']
                    self.assertEqual(set(importer['inputSchema']['properties']),{'project_id','sha256'})
                    self.assertEqual(set(importer['inputSchema']['required']),{'project_id','sha256'})
                    self.assertEqual([importer['annotations'][hint] for hint in ('readOnlyHint','destructiveHint','idempotentHint','openWorldHint')],[False,False,True,False])
                    self.assertTrue(tools['get_project_investigation']['annotations']['readOnlyHint'])
                    self.assertEqual(set(tools['import_paper_from_url']['inputSchema']['required']),
                                     {'project_id', 'request_id', 'url'})
                    self.assertIn('get_paper_import_status', tools)
                    tool=tools['upload_paper_file']
                    self.assertEqual(tool['_meta']['openai/fileParams'],['file'])
                    schema=tool['inputSchema'];file=schema['properties']['file']
                    if '$ref' in file: file=schema['$defs'][file['$ref'].split('/')[-1]]
                    self.assertEqual(set(file['properties']),{'download_url','file_id','mime_type','file_name'})
                    self.assertEqual(set(file['required']),{'download_url','file_id'})
                    self.assertFalse(tool['annotations']['readOnlyHint'])
                    self.assertTrue(tools['get_paper_upload_status']['annotations']['readOnlyHint'])

    async def test_investigation_upload_gate(self):
        """The ticket is the only credential of the upload, and it is checked before the body and the database."""
        import hashlib
        import json
        import httpx
        from uuid import uuid4
        from fastapi import FastAPI
        from fastmcp.server.auth.auth import AccessToken
        from fastmcp.server.auth.providers.google import GoogleProvider
        from app.auth.dependencies import SESSION_COOKIE_NAME
        from app.mcp import server
        from app.mcp.investigation_import import TICKET_HEADER, UPLOAD_PATH, ticket_box
        from app.mcp.routing import MCPRouteMount
        async def verify(_self, token):
            return AccessToken(token=token, client_id="test", scopes=["openid", "https://www.googleapis.com/auth/userinfo.email"],
                               claims={"email":"owner@example.test", "email_verified": True, "aud":"test-client"}) if token == "valid" else None
        settings = {
            "CLIENT_DOMAIN":"https://papers.example.workers.dev",
            "GOOGLE_CLIENT_ID":"test-client", "GOOGLE_CLIENT_SECRET":"test-secret",
            "DATABASE_URL":"postgresql://test:test@localhost/test",
            "MCP_JWT_SIGNING_KEY":"testing-signing-key-with-32-characters",
            "MCP_STORAGE_ENCRYPTION_KEY":"MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        }
        def ticket(raw):
            return ticket_box(settings["MCP_STORAGE_ENCRYPTION_KEY"]).encrypt(json.dumps({
                "email":"owner@example.test", "project_id":str(uuid4()), "sha256":hashlib.sha256(raw).hexdigest(), "revision":0}).encode()).decode()
        raw = b'{"a": "one\r\ntwo"}'
        with patch.dict(os.environ, settings), patch.object(GoogleProvider, "verify_token", verify), patch.object(server, "SessionLocal") as database:
            mcp_app = server.create_mcp_app()
            app = FastAPI(lifespan=mcp_app.lifespan)
            app.router.routes.append(MCPRouteMount("/", app=mcp_app))
            async with mcp_app.lifespan(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=settings["CLIENT_DOMAIN"]) as client:
                    async def put(chunks, headers):
                        read = []
                        async def stream():
                            for chunk in chunks:
                                read.append(len(chunk))
                                yield chunk
                        answer = await client.put(UPLOAD_PATH, content=stream(), headers=headers)
                        self.assertEqual(answer.headers["cache-control"], "no-store")
                        self.assertEqual({key: answer.json()[key] for key in ("status", "saved")}, {"status":"refused", "saved":False})
                        return answer, len(read)

                    good = ticket(raw)
                    for name, headers in {
                        "no ticket": {}, "garbage": {TICKET_HEADER:"garbage"},
                        "not ASCII": {TICKET_HEADER:b"\xe9" + good.encode()},
                        "ticket as bearer": {"authorization":"Bearer " + good},
                        "OAuth bearer alone": {"authorization":"Bearer valid"},
                        "session cookie alone": {"cookie":SESSION_COOKIE_NAME + "=valid"},
                    }.items():
                        with self.subTest(name):
                            answer, read = await put([raw], headers)
                            self.assertEqual((answer.status_code, read), (401, 0), answer.text)

                    # The same stream is read once a ticket opens, so the zeros above mean something.
                    for changed in (raw.replace(b"one", b"One"), raw.replace(b"\r\n", b"")):
                        answer, read = await put([changed], {TICKET_HEADER:good})
                        self.assertEqual((answer.status_code, read), (422, 1), answer.text)
                        self.assertIn("SHA-256", answer.json()["detail"])

                    exact = b"x" * 2_000_000
                    answer, _ = await put([exact + b"x"], {TICKET_HEADER:ticket(exact + b"x")})
                    self.assertEqual(answer.status_code, 413)
                    answer, _ = await put([exact], {TICKET_HEADER:ticket(b"another file")})
                    self.assertEqual(answer.status_code, 422)
                    answer, read = await put([b"x" * 500_000] * 10, {TICKET_HEADER:good})
                    self.assertEqual((answer.status_code, read), (413, 5))

                    self.assertEqual((await client.get(UPLOAD_PATH)).status_code, 405)
                    self.assertEqual((await client.post("/api/mcp", json={}, headers={TICKET_HEADER:good})).status_code, 401)
            database.assert_not_called()
