import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
const port = Number(process.env.PORT) || 3000;
const host = '0.0.0.0';
const staticDir = path.join(__dirname, 'docs');

app.disable('x-powered-by');
app.use(express.static(staticDir, { index: 'index.html', dotfiles: 'ignore' }));

app.use((req, res) => {
  if ((req.method === 'GET' || req.method === 'HEAD') && req.accepts('html')) {
    return res.sendFile(path.join(staticDir, 'index.html'));
  }
  return res.status(404).end();
});

app.listen(port, host, () => {
  console.log(`ArtCraft Android Suite running at http://${host}:${port}`);
});
