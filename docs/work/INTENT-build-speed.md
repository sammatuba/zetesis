# Make a release build fast and local

Owner request, 2026-12-22: "why is the build too long. let's analyze the architecture and optimize", then "for personal projects, always prefer local first so we dont incur unnecessary cost".

## What was slow

Cloud Build `b8aeeadf` (2026-12-21, 851 seconds), from its log and the registry:

- The client image was 1,963 MB. Its runtime stage installed the packages a second time; that layer was 1,784 MB. It cost 73 s to install, 44 s to export and most of a 262 s push.
- The five pushes ran one after another once every build had finished: 438 s.
- The first client install (124 s) had no cache between builds.
- The jobs image held its virtualenv twice, because `chown -R` rewrote it (192 MB, 42 s), and a compiler that no locked package needs (most of 79 MB).

## In scope

- `client/`: Next's standalone output in the production image; `yarn build` and `yarn start` on a developer machine stay as they are.
- `jobs/Dockerfile`: one virtualenv layer, no compiler, the same user and start commands.
- `deploy/deploy.sh build`: Docker on this machine by default; `build cloud` keeps the Cloud Build path.

## Out of scope

- A larger Cloud Build machine (it is outside the free tier).
- Skipping the lint and type check inside the client build.
- A release. The owner decides when to ship.

## Checks

1. The client image runs with the Cloud Run limits (512 MiB, half a CPU), answers on port 3000 from another container, and gives the same status codes as the live site for pages, redirects, static files, the PDF worker and a resized image.
2. The jobs image runs as `appuser`, starts the API with the command in `service.jobs.yaml`, and imports the Celery application.
3. `deploy.sh build` refuses an unknown image and a stopped Docker before it builds anything.
4. Image sizes and a rebuild after a one-line change are measured and recorded.
