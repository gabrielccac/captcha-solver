import './env.js';
import { readFile } from 'node:fs/promises';
import { setTimeout } from 'node:timers/promises';
import { CertidaoBrowserClient } from './browser.js';

const client = new CertidaoBrowserClient();
try {
  const file = process.argv[2];
  if (!file) throw new Error('Informe o caminho de um JSON com os dados do eleitor.');
  const payload = JSON.parse(await readFile(file, 'utf8'));
  let state = await client.iniciar(payload);
  let lastStatus;
  while (true) {
    if (state.status !== lastStatus) {
      console.log(JSON.stringify(state));
      lastStatus = state.status;
    }
    if (['concluido', 'erro', 'cancelado'].includes(state.status)) {
      if (state.status !== 'concluido') process.exitCode = 1;
      break;
    }
    await setTimeout(2000);
    state = await client.consultar(state.sessao);
  }
} catch {
  console.error('Não foi possível executar. Confira o JSON de entrada, o navegador e o README.');
  process.exitCode = 1;
} finally {
  await client.close();
}
