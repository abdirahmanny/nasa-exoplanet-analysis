# Atlas frontend

Node.js 22+.

```bash
npm ci
npm run dev
npm run build
```

The static export is in `out/`. Set `NEXT_PUBLIC_ATLAS_API_URL` to use the optional FastAPI backend; otherwise the bundled catalog is used. See the [development guide](../docs/DEVELOPMENT.md) for tests and deployment.
