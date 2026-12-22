# PC Dashboard 0.9.1

Aplicativo nativo para Windows, Python 3.13 e Qt, independente do MEGU.
Interface de referência: TV SAMSUNG, 1366 × 768.

## Download

Abra a [página de versões](https://github.com/onfox261/Dashboard/releases) e baixe o executável da versão mais recente para Windows x64. Não é necessário instalar Python para utilizar o executável de arquivo único.

O repositório contém o código-fonte, recursos e testes. Preferências, dados locais, chaves da extensão, logs, ambientes virtuais e executáveis ficam fora do Git. O tema com imagem usa uma arte de teias original se não houver uma imagem pessoal configurada.

## Abrir
- Feche a versão anterior pelo X no painel.
- Execute `abrir.bat` (tela secundária, sem terminal).
- Execute `janela.bat` para usar como janela.
- Execute `diagnostico.bat` para conferir integrações, RAM e sensores.
- `preparar.bat` é necessário apenas na instalação inicial.

## Recursos
- Horário e data em cartão próprio.
- Tema preto com aurora roxa em movimento no fundo de todo o painel, cartões translúcidos e ícone YouTube Music. A engrenagem abre as configurações de aparência: cor, quantidade, intensidade, tamanho e velocidade das nuvens, opacidade e profundidade 3D dos cartões (relevo na cor do tema, sem contorno branco), prévia em tempo real e restauração do padrão. Preferências são salvas somente em Salvar. A animação pausa quando o painel é ocultado.
- Capa, título, artista, ondas baseadas na intensidade do áudio e controles de música. Clique no progresso para buscar uma posição quando o player permitir.
- Mixer geral, sessões individuais, ícones, mute com restauração do volume, roda do mouse, troca de saída e controle de microfone.
- Perfis de áudio: no ícone de perfis do mixer, salve os volumes atuais; aplique pelo mesmo menu. Só são alteradas as sessões presentes e correspondentes ao perfil.
- Hardware: CPU, RAM, GPU, disco, histórico e uptime; temperatura apenas se um sensor compatível fornecer leitura.
- Rede: download/upload e histórico de tráfego local.
- Bluetooth: dispositivos conectados e pareados; bateria apenas se a API informar. O botão abre as configurações oficiais.
- WhatsApp: integração local pelo navegador e notificações Windows, com opção de mostrar apenas remetentes, ocultar ou mostrar prévias.
- Barra inferior de atalhos personalizáveis. Discord, Steam, Instagram, WhatsApp, YouTube Music, Edge e Explorador vêm selecionados. Ícones de aplicativos instalados são obtidos do Windows; serviços web possuem símbolos locais. Adicione aplicativos do menu Iniciar, arquivos .exe/.lnk/.url ou links HTTP(S), renomeie, reordene, remova ou oculte a barra.
- Configurações: personalização dos cartões, início automático opcional com o Windows, modo janela/tela cheia e bandeja quando disponível.
- Apenas uma instância normal do painel por vez.

## Testar
`diagnostico.bat` faz leituras sem alterar configurações. Os testes automatizados
abaixo usam snapshots simulados e mocks, sem mudar o volume real:

- `.venv\Scripts\python.exe -m tests.test_mixer_ui`
- `.venv\Scripts\python.exe -m tests.options_v2`
- `.venv\Scripts\python.exe -m tests.cover_refresh`
- `.venv\Scripts\python.exe -m tests.v3`
- `.venv\Scripts\python.exe -m tests.appearance`

## Limitações
- A capacidade de buscar posições e receber capas depende das informações publicadas na sessão de mídia do Windows.
- Temperatura de CPU e GPU, bateria Bluetooth e métricas da GPU dependem de drivers e sensores. Nenhuma leitura é simulada no aplicativo.
- O WhatsApp Web deve estar conectado com a extensão local existente; a extensão não acessa credenciais.
- A janela não é ativada automaticamente ao abrir, mas clicar nela pode mudar o foco de um jogo, dependendo da configuração de tela cheia.
- Inicialização automática só é ativada ao marcar a opção e salvar; não foi ligada pela atualização.
- O executável é distribuído sem assinatura digital e pode gerar um aviso do Windows.


## Versão 0.5.1
- O instalador tenta py -3.13 e caminhos portáteis; reutiliza uma venv 3.13 existente.
- PySide6-Essentials em instalações novas; não remove pacotes da venv existente.
- Reconhece sessões GSMTC de navegadores quando a música não identifica explicitamente o YouTube Music.
- Mantém o último comando de volume por sessão/operação enquanto o anterior está em execução.
- Fundo opcional Homem-Aranha (imagem fornecida, 736 × 414), ajustado proporcionalmente à tela; escolha Fundo nas configurações.
- Monitor, resolução de referência, tela cheia e frequência de atualização configuráveis; aplicados ao reiniciar.
- Ícones de atalhos obtidos da Shell do Windows quando disponíveis.

Teste automatizado adicional: ` .venv\Scripts\python.exe -m tests.stability ` (volume enfileirado, mídia, atalhos e fundo).


## Versão 0.5.2 — visualizações
- Player com vinil, capa real no centro, rotação e movimento do braço sincronizados à reprodução. Alternativa de capa quadrada.
- Visualizador de picos de áudio em barras neon ou ondas; pode ser desligado. Não é um espectro de frequências.
- Medidores de desempenho com porcentagens no centro; gráficos de rede em linha luminosa ou barras.
- Aba Visuais para escolher cada estilo e desativar a animação do vinil, com prévia ao vivo.

Teste visual automatizado: `.venv\Scripts\python.exe -m tests.visual_design` (estado do vinil, estilos, medidores e persistencia; gera logs/visual-preview.png com dados exclusivos de teste).

## Versão 0.6.0 — temas e Bluetooth
- Em Configurações > Visuais, escolha Preto ou Homem-Aranha pelas miniaturas. O fundo personalizado continua na aba Fundo.
- Homem-Aranha: paleta vermelho/azul, contraste reforçado dos cartões translúcidos, teias com brilho em movimento nos cantos, teia no vinil e fios reativos aos picos reais no visualizador. Os efeitos exclusivos e a intensidade são configuráveis. O tema preto não exibe esses efeitos.
- A cor de cada tema é guardada quando as preferências são salvas. O fundo e a cor já instalados são mantidos ao abrir pela primeira vez.
- Bluetooth: resumo compacto, contagem real, ícones desenhados por tipo de dispositivo, estado e bateria quando fornecida. O ícone superior continua abrindo os ajustes do Windows.
- Não há novas dependências. As prévias de teste usam dados simulados somente fora do aplicativo real.

## 0.6.1 — estabilidade
O instalador usa as versões de requirements-lock.txt como restrições. Ele preserva os pacotes opcionais já instalados.
O painel aceita a última alteração de volume pendente por sessão e operação. O Windows pode informar apenas o nome do navegador.
As preferências inválidas de ordem, largura e visibilidade recebem valores seguros ao abrir. O modo --smoke cria logs e retorna erro se não conseguir salvar smoke.png.
Para verificar, execute na pasta do painel
    .\.venv\Scripts\python.exe -m tests.runtime061 -v
    .\.venv\Scripts\python.exe -m tests.stability
    .\.venv\Scripts\python.exe main.py --smoke
    .\diagnostico.bat

## 0.7.0 - Teia original

Em Configurações > Visuais, escolha Teia original e clique em Salvar. O efeito usa fios, espiral e orvalho sem exigir imagem de fundo. As animações pausam na bandeja. O cartão Bluetooth mostra a bateria quando disponível. Para testar os temas, execute `.venv\Scripts\python.exe -m tests.themes070`.

## 0.8.0 - Mascote

Selecione Teia original em Visuais com teias e animações extras ativas. A aranha passeia na borda do player, desce pelo fio e dorme no modo Não Perturbe. Ela avisa por quatro segundos quando surge uma nova conversa não lida ou, sem lista, quando aumenta o contador disponível. Mensagens na mesma conversa podem não gerar outro alerta. Teste isolado com `.venv\Scripts\python.exe -m tests.mascot080`.

## 0.8.1

O mascote agora aparece também no tema com o papel de parede original. A opção Mascote interativo em Visuais permite ocultá-lo sem desligar as teias. Permanece desativado no tema preto e quando animações extras estão desligadas.

## 0.8.2 - Novo desenho do mascote

Aranha em vista dorsal, com pernas segmentadas e textura discreta. Apenas o mascote usa um temporizador de 33 ms enquanto visível. O teste `tests.mascot_art` renderiza 160 quadros dos cinco estados.

## Executavel para Windows

- `dist/PC Dashboard/PC Dashboard.exe` e o aplicativo compilado, sem terminal.
- Mantenha o diretorio `_internal` ao lado do executavel.
- `PC Dashboard.lnk` e um atalho local com o novo icone.
- `criar-atalho.bat` coloca o atalho com o icone na Area de Trabalho do usuario.
- A compilacao local utiliza config.json e data/ do projeto original, preservando a conexao do WhatsApp Web.
- Para recompilar, instale `requirements-build.txt` na .venv e execute `compilar.bat`.
- Feche o painel em uso antes de abrir o executavel. O bloqueio de instancia e compartilhado.

## 0.9.0

O cartao Musica reconhece Spotify, YouTube Music e sessoes de navegador pelo GSMTC. Em Configuracoes > Integracoes, escolha Automatico ou uma fonte especifica. O cartao Dispositivos usa Bluetooth e USB presentes, com filtros independentes. Dispositivos pareados desconectados ficam ocultos por padrao. Em Layout e sistema, desmarque os cartoes que deseja ocultar. A deteccao USB depende do nome e da enumeracao que o Windows fornece.

## 0.9.1

Logos de Spotify e YouTube Music mudam com a sessao ativa. Se o Windows so fornecer o navegador, o painel tenta correlacionar o titulo da musica com uma aba do mesmo navegador explicitamente identificada. Sem correspondencia confiavel, mostra um icone neutro. O processo utiliza apenas titulos locais e nao acessa historico ou credenciais.

## Versionamento

O histórico do código fica no Git e os executáveis são publicados separadamente na página Releases. O programa local não baixa automaticamente versões antigas.
