import './env.js';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { eleitorSchema } from './tse.js';
import { CertidaoBrowserClient } from './browser.js';

const client = new CertidaoBrowserClient();
const server = new McpServer({ name: 'tse-certidao', version: '0.2.0' });
const sessaoSchema = z.object({ sessao: z.string().uuid() });

function result(value) {
  return { content: [{ type: 'text', text: JSON.stringify(value) }], structuredContent: value, ...(value.status === 'erro' ? { isError: true } : {}) };
}

function handler(action) {
  return async input => {
    try {
      return result(await action(input));
    } catch {
      return { isError: true, content: [{ type: 'text', text: 'Não foi possível executar a operação. Verifique os argumentos e se já existe uma emissão ativa.' }] };
    }
  };
}

server.registerTool('emitir_certidao_quitacao_eleitoral', {
  title: 'Emitir certidão de quitação eleitoral',
  description: 'Recebe somente os dados do eleitor e abre o formulário oficial no navegador local configurado; o padrão usa Chrome via SeleniumBase/CDP. Com OPENROUTER_API_KEY configurada, o solver visual tenta resolver desafios por pontos ou grade 3x3; sem chave ou em caso de falha, aguarda a pessoa na janela aberta. Após autenticação, salva o PDF emitido pela página ou via HTTP na mesma sessão, conforme TSE_EMISSION_MODE. Retorna sessão: consulte consultar_emissao até concluir. Use somente com autorização do titular. O solver envia apenas imagens do desafio ao OpenRouter; a seleção do modelo não garante aceitação pelo TSE.',
  inputSchema: eleitorSchema,
  annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true }
}, handler(input => client.iniciar(input)));

server.registerTool('consultar_emissao', {
  description: 'Consulta uma emissão em andamento sem reenviar os dados ou repetir a autenticação. Se houver CAPTCHA, peça à pessoa para resolvê-lo no navegador. Aguarde ao menos dois segundos entre consultas. O resultado contém o caminho do PDF no servidor.',
  inputSchema: sessaoSchema,
  annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
}, handler(({ sessao }) => client.consultar(sessao)));

server.registerTool('cancelar_emissao', {
  description: 'Cancela a espera e fecha a janela da emissão informada. Não apaga PDFs já salvos.',
  inputSchema: sessaoSchema,
  annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: false }
}, handler(({ sessao }) => client.cancelar(sessao)));

server.server.onclose = () => { void client.close(); };
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.once(signal, async () => { await client.close(); await server.close(); process.exit(0); });
}
await server.connect(new StdioServerTransport());
