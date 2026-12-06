# Produção v2 — operação privada

Instale Python, Pillow, FFmpeg e fontes DejaVu no computador Linux. Execute:
`python render_v2.py pedido.json saida/video.mp4`.

Formato de pedido:
```json
{"disclosure":"Publicidade • link de afiliado","scenes":[{"title":"Achadinho","speech":"Texto idêntico ao áudio","audio":"assets/cena.wav","image":"assets/produto.jpg","rights_confirmed":true}]}
```
Use WAV PCM com narração licenciada, imagens autorizadas e texto correspondente. Não marque direitos confirmados sem evidência. A voz neural feminina ainda precisa ser selecionada e validada. Não há fallback silencioso para voz robótica.

## Integração proposta
1. Make lê a fila aprovada na aba Conteúdos e prepara um pedido JSON com identificador único.
2. Um executor local autorizado recebe o pedido e os arquivos, gera o MP4 e valida duração, resolução e áudio com ffprobe.
3. Sincronize a pasta de saída com Google Drive (cliente autorizado ou rclone com OAuth local); nunca grave tokens no GitHub.
4. Make registra o link do arquivo na planilha, sem publicar. Use identificador único para evitar duplicação.
5. Só marque pronto após validar o arquivo. Falhas devem ficar registradas para revisão.

Nenhum executor remoto, credencial, cenário Make ou agendamento foi ativado por este documento. Testar primeiro com mídia própria. Não usar GitHub Actions como serviço de renderização sem confirmar termos aplicáveis.
