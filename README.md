<div align="center">
  <img src="assets/icons/dashboard.png" width="104" alt="PC Dashboard">

  # PC Dashboard

  **Seu computador sob controle, em uma segunda tela.**

  Painel desktop nativo para Windows · Áudio, música, dispositivos e desempenho em tempo real.

  <p>
    <img src="https://img.shields.io/github/v/release/onfox261/Dashboard?label=Vers%C3%A3o&color=8B5CF6&style=flat-square" alt="Versão">
    <img src="https://img.shields.io/badge/Windows-x64-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Windows x64">
    <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.13">
    <img src="https://img.shields.io/badge/Qt-PySide6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="Qt PySide6">
    <img src="https://img.shields.io/github/downloads/onfox261/Dashboard/total?style=flat-square&label=Downloads&color=8B5CF6" alt="Downloads">
  </p>

  <a href="https://github.com/onfox261/Dashboard/releases/latest">
    <img src="https://img.shields.io/badge/BAIXAR-PC%20DASHBOARD%20%28.EXE%29-7C3AED?style=for-the-badge&logo=github&logoColor=white" alt="Baixar PC Dashboard para Windows">
  </a>

  [Funcionalidades](#-funcionalidades) · [Instalação](#-instalação) · [Personalização](#-personalização) · [Desenvolvimento](#-desenvolvimento) · [Versões](#-versões)
</div>

---

## 📖 Descrição

O **PC Dashboard** reúne os controles do computador em uma interface compacta, personalizável e pensada para permanecer aberta em um monitor secundário enquanto você joga, trabalha ou ouve música.

O aplicativo usa **Python 3.13, PySide6 (Qt) e APIs nativas do Windows**. Funciona gratuitamente, sem depender de outros projetos, incluindo o MEGU. O painel obtém os dados localmente, com widgets independentes e opções de privacidade.

A resolução de referência é **1366 × 768**, em tela cheia e com interação por mouse. Também é possível selecionar outro monitor e utilizar o modo janela.

---

## ✨ Funcionalidades

| Controle | O que o painel oferece |
| :--- | :--- |
| 🎚️ **Mixer de áudio** | Volume geral e por aplicativo, silenciar/restaurar, ícones, saída de áudio, microfone e perfis de volume. |
| 🎵 **YouTube Music e Spotify** | Identificação automática do serviço, capa, título, artista, progresso e controles de mídia. |
| 🎧 **Visualizador de áudio** | Ondas ou barras reativas à intensidade do áudio, com vinil animado opcional. |
| 🖥️ **Desempenho** | CPU, RAM, GPU, disco, uptime e históricos; temperatura quando disponibilizada pelos sensores. |
| 🌐 **Rede** | Download e upload em tempo real, gráficos de tráfego e status da conexão. |
| 🔌 **Dispositivos** | Bluetooth e USB presentes, filtros individuais, tipo, status e bateria quando disponível. |
| 💬 **WhatsApp Web** | Remetentes/conversas não lidas, prévias quando disponíveis, modo Não Perturbe e opções de privacidade. |
| 🕒 **Relógio** | Data, dia da semana e horário em um cartão dedicado. |
| 🚀 **Atalhos** | Acesso rápido a Discord, Steam, Instagram, WhatsApp e outros aplicativos configuráveis. |
| 🎨 **Aparência** | Temas, aurora em movimento, cartões translúcidos, efeitos de profundidade, teias e mascote animado. |

### 🎵 Integração de mídia

<p>
  <img src="https://img.shields.io/badge/Spotify-1DB954?style=flat-square&logo=spotify&logoColor=white" alt="Spotify">
  <img src="https://img.shields.io/badge/YouTube%20Music-FF0033?style=flat-square&logo=youtubemusic&logoColor=white" alt="YouTube Music">
  <img src="https://img.shields.io/badge/Windows-GSMTC-0078D4?style=flat-square" alt="Windows GSMTC">
</p>

- Reproduzir, pausar, avançar e voltar sem abrir a janela do player.
- Capas e progresso obtidos das sessões de mídia do Windows (GSMTC).
- Busca na faixa quando o player permitir.
- Identificação de sessões do navegador quando houver informação suficiente; ícone neutro caso o serviço não possa ser determinado.
- Ondas reativas aos picos de áudio disponíveis, sem simular um espectro de frequências.

### 🎚️ Mixer independente

Ajuste o volume de cada aplicativo sem alterar os demais. Por exemplo, mantenha a música ativa enquanto silencia um jogo. Os perfis permitem salvar e aplicar níveis às sessões correspondentes que estiverem presentes.

---

## 🚀 Instalação

### Executável — recomendado

1. Abra a [página de versões](https://github.com/onfox261/Dashboard/releases/latest).
2. Em **Assets**, baixe o arquivo `PC-Dashboard-*-Windows-x64.exe`.
3. Execute o arquivo. O painel pode ser configurado para abrir na tela secundária.
4. Use a engrenagem para personalizar os widgets, fontes de música e dispositivos.

**Não é necessário instalar Python, Git ou dependências para a versão de arquivo único.**

> O executável não possui assinatura digital e pode gerar um aviso do Windows. As preferências da versão de arquivo único ficam em `%LOCALAPPDATA%\PC Dashboard`.

### Executar pelo código-fonte

Pré-requisitos: Windows, Python 3.13 e Git.

No PowerShell:

```powershell
git clone https://github.com/onfox261/Dashboard.git
cd Dashboard
.\preparar.bat
.\abrir.bat
```

O script de preparação cria um ambiente virtual exclusivo e instala as dependências com as versões de referência. Nenhuma instalação global de Python é modificada.

| Script | Finalidade |
| :--- | :--- |
| `preparar.bat` | Preparar a instalação inicial e testar integrações. |
| `abrir.bat` | Abrir o painel sem terminal. |
| `janela.bat` | Abrir em modo janela. |
| `diagnostico.bat` | Verificar integrações e métricas disponíveis. |
| `testar.bat` | Executar testes de leitura das integrações. |
| `criar-atalho.bat` | Criar atalho com ícone na Área de Trabalho. |

---

## 🎨 Personalização

No menu de configurações, personalize o visual e o comportamento do painel.

| Opção | Configurações |
| :--- | :--- |
| 🌑 **Tema escuro** | Fundo preto, aurora animada, cor, intensidade, velocidade e tamanho. |
| 🕸️ **Teia original** | Fios, espiral, brilho, orvalho, mascote e efeitos opcionais. |
| 🖼️ **Fundo próprio** | Escolha uma imagem local e ajuste sua apresentação. |
| 🧊 **Cartões** | Transparência, profundidade 3D, ordem e visibilidade. |
| 💿 **Player** | Capa quadrada ou vinil animado e estilo do visualizador. |
| 📊 **Gráficos** | Estilos disponíveis para desempenho e rede. |
| ⚙️ **Sistema** | Monitor, resolução de referência, frequência de atualização, tela cheia e início automático. |

As preferências são salvas localmente. É possível ocultar os cartões indesejados e configurar os filtros USB/Bluetooth separadamente.

---

## 🔒 Privacidade e limitações

- O histórico do Git não contém preferências pessoais, dados locais, chaves da extensão, logs, ambientes virtuais ou executáveis.
- O WhatsApp Web precisa estar conectado e, para a integração pelo navegador, utilizar a extensão local do painel. Ela não acessa credenciais.
- A capa e a busca na música dependem das informações expostas pelo player ao Windows.
- GPU, temperaturas e bateria dos dispositivos dependem do suporte de drivers, sensores e APIs. Métricas indisponíveis não são inventadas.
- Clicar no painel pode mudar o foco de jogos em tela cheia. A janela não é ativada automaticamente ao abrir.
- A inicialização automática só é habilitada quando o usuário marca e salva a opção.
- A distribuição não possui assinatura digital.

---

## 🧩 Desenvolvimento

### Arquitetura

```text
Dashboard/
├── main.py               # Inicialização do aplicativo
├── modules/              # Integrações com Windows
│   ├── audio.py          # Mixer de áudio
│   ├── music.py          # Sessões de mídia
│   ├── devices.py        # Dispositivos USB e Bluetooth
│   ├── hardware.py       # CPU, RAM e armazenamento
│   ├── network.py        # Tráfego de rede
│   └── notifications.py  # Notificações
├── ui/                   # Interface, temas e animações
├── assets/               # Ícone e arte original
├── extension/            # Extensão local para WhatsApp Web
├── tests/                # Testes de integração e regressão
├── tools/                # Ferramentas de empacotamento
├── requirements.txt
├── requirements-lock.txt
└── VERSION
```

### 🛠️ Tecnologias

| Biblioteca | Uso |
| :--- | :--- |
| PySide6-Essentials | Interface gráfica e animações Qt |
| Pycaw / Comtypes | Mixer e integração COM do Windows |
| Psutil | Monitoramento do computador e rede |
| WinRT | Sessões de mídia, Bluetooth e notificações |
| PyInstaller | Distribuição em executável |

### 🧪 Testes

O diagnóstico faz leituras sem alterar configurações. Os testes automatizados de interface utilizam snapshots e mocks, sem alterar o volume real.

```powershell
.\diagnostico.bat
.\.venv\Scripts\python.exe -m tests.test_mixer_ui
.\.venv\Scripts\python.exe -m tests.options_v2
.\.venv\Scripts\python.exe -m tests.cover_refresh
.\.venv\Scripts\python.exe -m tests.v3
.\.venv\Scripts\python.exe -m tests.appearance
.\.venv\Scripts\python.exe -m tests.test_spotify09
.\.venv\Scripts\python.exe -m tests.test_devices09
.\.venv\Scripts\python.exe -m tests.test_websource091
```

### 📦 Compilar o executável

Com o ambiente virtual já preparado:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\compilar-unico.bat
```

A compilação de arquivo único gera o executável na pasta `..\outputs\`. Os binários são publicados em Releases, separadamente do código-fonte. A compilação em pasta com `compilar.bat` continua disponível.

---

## 🕓 Versões

| Versão | Destaque |
| :---: | :--- |
| **0.9.1** | Identificação visual automática de Spotify e YouTube Music no navegador. |
| 0.9.0 | Spotify, dispositivos USB/Bluetooth e widgets ocultáveis. |
| 0.8.2 | Novo desenho e animações do mascote. |
| 0.8.0–0.8.1 | Mascote interativo e opção de ocultá-lo. |
| 0.7.0 | Tema Teia original. |
| 0.6.0–0.6.1 | Temas, Bluetooth e estabilidade. |
| 0.5.1–0.5.2 | Melhorias de instalação, mixer, vinil e visualizações. |

[Ver todas as versões e baixar o executável](https://github.com/onfox261/Dashboard/releases)

<details>
<summary>Histórico técnico completo das versões</summary>

### Versão 0.5.1
- O instalador tenta py -3.13 e caminhos portáteis; reutiliza uma venv 3.13 existente.
- PySide6-Essentials em instalações novas; não remove pacotes da venv existente.
- Reconhece sessões GSMTC de navegadores quando a música não identifica explicitamente o YouTube Music.
- Mantém o último comando de volume por sessão/operação enquanto o anterior está em execução.
- Fundo opcional Homem-Aranha (imagem fornecida, 736 × 414), ajustado proporcionalmente à tela; escolha Fundo nas configurações.
- Monitor, resolução de referência, tela cheia e frequência de atualização configuráveis; aplicados ao reiniciar.
- Ícones de atalhos obtidos da Shell do Windows quando disponíveis.

Teste automatizado adicional: ` .venv\Scripts\python.exe -m tests.stability ` (volume enfileirado, mídia, atalhos e fundo).


### Versão 0.5.2 — visualizações
- Player com vinil, capa real no centro, rotação e movimento do braço sincronizados à reprodução. Alternativa de capa quadrada.
- Visualizador de picos de áudio em barras neon ou ondas; pode ser desligado. Não é um espectro de frequências.
- Medidores de desempenho com porcentagens no centro; gráficos de rede em linha luminosa ou barras.
- Aba Visuais para escolher cada estilo e desativar a animação do vinil, com prévia ao vivo.

Teste visual automatizado: `.venv\Scripts\python.exe -m tests.visual_design` (estado do vinil, estilos, medidores e persistencia; gera logs/visual-preview.png com dados exclusivos de teste).

### Versão 0.6.0 — temas e Bluetooth
- Em Configurações > Visuais, escolha Preto ou Homem-Aranha pelas miniaturas. O fundo personalizado continua na aba Fundo.
- Homem-Aranha: paleta vermelho/azul, contraste reforçado dos cartões translúcidos, teias com brilho em movimento nos cantos, teia no vinil e fios reativos aos picos reais no visualizador. Os efeitos exclusivos e a intensidade são configuráveis. O tema preto não exibe esses efeitos.
- A cor de cada tema é guardada quando as preferências são salvas. O fundo e a cor já instalados são mantidos ao abrir pela primeira vez.
- Bluetooth: resumo compacto, contagem real, ícones desenhados por tipo de dispositivo, estado e bateria quando fornecida. O ícone superior continua abrindo os ajustes do Windows.
- Não há novas dependências. As prévias de teste usam dados simulados somente fora do aplicativo real.

### 0.6.1 — estabilidade
O instalador usa as versões de requirements-lock.txt como restrições. Ele preserva os pacotes opcionais já instalados.
O painel aceita a última alteração de volume pendente por sessão e operação. O Windows pode informar apenas o nome do navegador.
As preferências inválidas de ordem, largura e visibilidade recebem valores seguros ao abrir. O modo --smoke cria logs e retorna erro se não conseguir salvar smoke.png.
Para verificar, execute na pasta do painel
    .\.venv\Scripts\python.exe -m tests.runtime061 -v
    .\.venv\Scripts\python.exe -m tests.stability
    .\.venv\Scripts\python.exe main.py --smoke
    .\diagnostico.bat

### 0.7.0 - Teia original

Em Configurações > Visuais, escolha Teia original e clique em Salvar. O efeito usa fios, espiral e orvalho sem exigir imagem de fundo. As animações pausam na bandeja. O cartão Bluetooth mostra a bateria quando disponível. Para testar os temas, execute `.venv\Scripts\python.exe -m tests.themes070`.

### 0.8.0 - Mascote

Selecione Teia original em Visuais com teias e animações extras ativas. A aranha passeia na borda do player, desce pelo fio e dorme no modo Não Perturbe. Ela avisa por quatro segundos quando surge uma nova conversa não lida ou, sem lista, quando aumenta o contador disponível. Mensagens na mesma conversa podem não gerar outro alerta. Teste isolado com `.venv\Scripts\python.exe -m tests.mascot080`.

### 0.8.1

O mascote agora aparece também no tema com o papel de parede original. A opção Mascote interativo em Visuais permite ocultá-lo sem desligar as teias. Permanece desativado no tema preto e quando animações extras estão desligadas.

### 0.8.2 - Novo desenho do mascote

Aranha em vista dorsal, com pernas segmentadas e textura discreta. Apenas o mascote usa um temporizador de 33 ms enquanto visível. O teste `tests.mascot_art` renderiza 160 quadros dos cinco estados.

### Executavel para Windows

- `dist/PC Dashboard/PC Dashboard.exe` e o aplicativo compilado, sem terminal.
- Mantenha o diretorio `_internal` ao lado do executavel.
- `PC Dashboard.lnk` e um atalho local com o novo icone.
- `criar-atalho.bat` coloca o atalho com o icone na Area de Trabalho do usuario.
- A compilacao local utiliza config.json e data/ do projeto original, preservando a conexao do WhatsApp Web.
- Para recompilar, instale `requirements-build.txt` na .venv e execute `compilar.bat`.
- Feche o painel em uso antes de abrir o executavel. O bloqueio de instancia e compartilhado.

### 0.9.0

O cartao Musica reconhece Spotify, YouTube Music e sessoes de navegador pelo GSMTC. Em Configuracoes > Integracoes, escolha Automatico ou uma fonte especifica. O cartao Dispositivos usa Bluetooth e USB presentes, com filtros independentes. Dispositivos pareados desconectados ficam ocultos por padrao. Em Layout e sistema, desmarque os cartoes que deseja ocultar. A deteccao USB depende do nome e da enumeracao que o Windows fornece.

### 0.9.1

Logos de Spotify e YouTube Music mudam com a sessao ativa. Se o Windows so fornecer o navegador, o painel tenta correlacionar o titulo da musica com uma aba do mesmo navegador explicitamente identificada. Sem correspondencia confiavel, mostra um icone neutro. O processo utiliza apenas titulos locais e nao acessa historico ou credenciais.

</details>

---

## 👨‍💻 Autor e contribuições

Desenvolvido por [onfox261](https://github.com/onfox261).

Encontrou um problema ou tem uma ideia para o painel? Abra uma [Issue](https://github.com/onfox261/Dashboard/issues/new). Informe a versão do aplicativo, a versão do Windows e os passos para reproduzir, sem incluir dados pessoais ou credenciais.

<div align="center">
  <a href="https://github.com/onfox261/Dashboard"><img src="https://img.shields.io/github/stars/onfox261/Dashboard?style=social" alt="Stars"></a>
  <a href="https://github.com/onfox261/Dashboard"><img src="https://img.shields.io/github/forks/onfox261/Dashboard?style=social" alt="Forks"></a>

  **PC Dashboard — controle seu PC sem sair do que está fazendo.**
</div>
