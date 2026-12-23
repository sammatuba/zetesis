# Zetesis

Zetesis is a workspace for research reading. A project starts from a question. You read each paper with a reading record, capture findings that carry the passage they came from, relate the findings to your claims, and write the manuscript from them.

The name is the Greek word for inquiry.

## A modified version of Open Paper

Zetesis is a fork of [Open Paper](https://github.com/khoj-ai/openpaper) by Khoj Inc. It has been modified since 2 November 2026 and is not affiliated with or endorsed by Khoj Inc. The paper library, the PDF reader, annotations, paper chat, data tables, discovery, the Zotero import and audio overviews come from Open Paper.

Changed or added in this fork:

- Project pages built around a question: Overview, Read, Evidence, Write and a canvas.
- Reading records: six questions answered for each paper, each answer with a passage.
- Findings tied to exact passages, claims, and the relations between them.
- A manuscript view with peer-review tracking.
- A folded reader for project briefs.
- An MCP server, so an outside assistant can read a project, import papers and import a saved investigation bundle.
- Deployment to Cloud Run, with one release line.

Removed in this fork: the original project's landing page, pricing page, blog, legal pages, marketing emails and analytics tags.

The identifier `openpaper` remains in saved file formats, storage keys and cloud resource names. Records under `docs/work` are dated and keep the name that was in use when they were written.

## Running it

- [DEVELOPMENT.md](./DEVELOPMENT.md): the local setup, the environment variables and how to start the three services.
- [server/README.md](./server/README.md): the FastAPI backend.
- [client/README.md](./client/README.md): the Next.js web application.
- [jobs/README.md](./jobs/README.md): the worker for PDF parsing, Zotero sync and audio.
- [deploy/README.md](./deploy/README.md): the Cloud Run deployment.

## Acknowledgements

- [Open Paper](https://github.com/khoj-ai/openpaper) by Khoj Inc. (AGPL-3.0), the work this fork is based on.
- The five folded reading levels and the `textfold/doc` document format used by project briefs originate from [TextFold](https://github.com/chenxiachan/textfold) by Xia Chen (Apache-2.0). Zetesis implements the format with its own reader.

## License

Zetesis is licensed under the [AGPL-3.0](./LICENSE), as Open Paper is. The source of the running version is this repository.

This fork is maintained by [Sam Matuba](https://sammatuba.com).
