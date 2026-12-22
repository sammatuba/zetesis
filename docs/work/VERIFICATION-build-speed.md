# Verification: a fast, local release build

Intent: `INTENT-build-speed.md`. Date: 2026-12-22. No image was uploaded.

## Images

Sizes are compressed, as the registry counts them.

| Image | Before | After |
|---|---|---|
| client | 1,963 MB | 111 MB |
| jobs | 547 MB | 258 MB |

## Times on this machine

Other builds were running, so these are upper figures.

| Build | Time |
|---|---|
| client, first build | 223 s |
| client, after an edit | 61 s and 101 s |
| jobs, first build | 46 s |
| jobs, nothing changed | 3 s |
| server, backup, caddy | 52 s, 37 s, 5 s |

## Checks

1. **Client.** With 512 MiB and half a CPU it answered within about 2 s and used 76 MiB. Status codes matched the live site for pages, redirects, a 404, the icon, the PDF worker and a refused remote image; the resized image had the same size in bytes. Another container reached it.
2. **Jobs.** It runs as `appuser`, starts the API with the command in `service.jobs.yaml`, answers `/health`, loads the native packages, and passes its 21 tests inside the image. The worker and scheduler scripts start. There is no compiler.
3. **`deploy.sh build`.** With stand-ins for Docker and gcloud it refuses an unknown image and a stopped Docker, and stops before any upload when a build fails. Its Docker arguments match `cloudbuild.yaml`; the analytics keys default to empty in the Dockerfile, and no key is in the image.

## Not tested

- A real upload to the registry, so there is no new end-to-end time.
- A release.
