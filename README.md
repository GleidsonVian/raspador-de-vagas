# 🤖 Raspador de Vagas RPA & Tech

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Playwright](https://img.shields.io/badge/Playwright-Automation-2EAD33.svg?logo=playwright&logoColor=white)](https://playwright.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-Local_Storage-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Status](https://img.shields.io/badge/Status-Ativo-success.svg)](#)
[![Testes](https://github.com/GleidsonVian/raspador-de-vagas/actions/workflows/tests.yml/badge.svg)](https://github.com/GleidsonVian/raspador-de-vagas/actions/workflows/tests.yml)

Sistema autônomo de busca, filtragem e curadoria de vagas **100% remotas** em múltiplas plataformas de emprego (**Glassdoor, Gupy, Programathor e Trampos**; o LinkedIn está desativado por bloqueio e pode vir por alerta de e-mail). 

O raspador calcula a **aderência exata (% de Match)** de cada oportunidade ao seu perfil técnico (pesos por tecnologias, penalidades por lacunas e leitura contextual por seções), identifica salários e tipo de contratação (PJ/CLT), detecta vagas duplicadas e expiradas, e centraliza tudo em um **painel web local interativo e em tempo real**.

---

## 📸 Demonstração Visual das Telas

> As capturas abaixo foram geradas a partir de uma **cópia** do banco real. Os status (*Interessado*, *Candidatado*, *Descartado*) são de **demonstração** e não refletem candidaturas reais; as frases do checklist são genéricas.

### 1. Painel de Vagas & Abas de Candidatura
Cada fonte tem sua cor, cada vaga mostra o **% de match**, salário, tipo de contrato e o selo de candidatura rápida. Mude o status (*Nova*, *Interessado*, *Candidatado*, *Descartado*) e a vaga vai para a aba correspondente, mantendo o foco no que importa.

![Painel de Vagas](docs/painel_vagas.png)

### 2. "Por que X%?": leitura inteligente da descrição
Abra a descrição com 1 clique e veja:
- 🟩 **Suas habilidades** encontradas no texto.
- 🟥 **Lacunas** (o que você não tem) com sublinhado ondulado.
- 🟨 **Seções-chave** (*Requisitos, Diferenciais, Atividades*) destacadas.
- 🎯 **Card explicativo** com o cálculo exato da pontuação.

![Destaque na Descrição](docs/painel_descricao.png)

### 3. Checklist da vaga
Botão **Checklist**: o que você tem e o que falta (obrigatório × diferencial), o nível pedido versus o seu e um **resumo copiável** para usar na candidatura. As frases vêm de um `perfil_local.json` que fica só na sua máquina (fora do git).

![Checklist](docs/painel_checklist.png)

### 4. Estatísticas & "lacunas do mercado"
Visão estratégica das vagas relevantes já coletadas: o que o mercado pede e você ainda não tem (e quanto o match já desconta disso) e seus pontos fortes mais pedidos. A aba também traz salários médios, senioridade, top empresas e desempenho por plataforma.

![Estatísticas](docs/painel_estatisticas.png)

### 5. Simulador "e se eu aprendesse X?"
Marque tecnologias e veja como o ranking mudaria se você as dominasse: quantas vagas subiriam, passariam do corte e quais mais se beneficiam. Nada é gravado: é só uma simulação.

![Simulador](docs/painel_simulador.png)

### 6. Sugestões de ajuste pelos seus descartes
O painel compara o que você **descarta** com o que você marca como **interessado/candidatado** e sugere penalizar tecnologias que aparecem demais nas vagas descartadas, ou revisar descontos que o seu próprio comportamento contradiz. Você aceita ou ignora cada sugestão. *(Exemplo ilustrativo.)*

![Sugestões](docs/painel_sugestoes.png)

### 7. Execuções e saúde das fontes
Histórico de cada busca (termos, vagas lidas, novas, relevantes, duração), avisos de buscas vazias e **pausa automática** de uma fonte que bloqueie o acesso (429), com botão para retomar.

![Execuções](docs/painel_execucoes.png)

### 8. Progresso em paralelo
Fontes por API/HTML (Gupy, Programathor) rodam **em paralelo**; as que usam navegador (Glassdoor, LinkedIn) rodam em sequência no mesmo Edge. O log mostra cada fonte com seu prefixo.

![Progresso](docs/painel_progresso.png)

### 9. Configurações & backups
Termos por plataforma, pontuação mínima, habilidades, lacunas, fontes ligadas/desligadas e a lista de **backups diários** do banco, tudo sem editar arquivos.

![Configurações](docs/painel_config.png)

---

## ⚡ Principais Recursos

- 🌐 **Múltiplas Fontes Integradas**:
  - **Glassdoor**: Coleta via CDP conectando-se ao Microsoft Edge já instalado.
  - **LinkedIn**: busca pública pelo **navegador real (Edge)**, sem login e **sem usar a sua conta**. O LinkedIn fica atrás do Cloudflare, que serve um desafio anti-robô a clientes HTTP simples (o `requests` leva 429 com JavaScript ofuscado, mesmo sem volume); num navegador de verdade a página abre normalmente. Se aparecer uma verificação, você a resolve na janela e o raspador espera; se o LinkedIn pedir login, a fonte é abandonada (o modal "Entre para ver mais vagas" é ignorado, nunca clicado). O modo antigo continua disponível em `fontes.linkedin.modo: "http"`.
  - **Gupy Portal**: Integração direta com a API REST pública (`portal.gupy.io`), ultra veloz.
  - **Trampos**: API JSON pública do trampos.co. O site é focado em marketing e mídia (só ~10 de ~150 vagas são de tecnologia), então a fonte é pequena de propósito: lê a listagem, fica com as categorias `ti`, `dados` e `projetos`, descarta as híbridas e abre o detalhe de cada uma para confirmar que é **remota** e pegar descrição, regime e salário. Sem retry em 429.
  - **Programathor**: vagas remotas por **tecnologia** (`/jobs-python`, `/jobs-selenium`...). O site não tem busca por texto, então os termos desta fonte são nomes de tecnologia. Lê o contrato (PJ/CLT) do texto visível do card; o site não informa a data da vaga.
- 🛡️ **Resiliência Anti-Bloqueio (HTTP 429)**:
  - Pausas longas e aleatórias entre as requisições, limite de descrições por execução e **parada no HTTP 429**, sem imitar cabeçalhos de navegador. Só o **Programathor**, cujo 429 se mostrou passageiro, espera 10 min (ou o `Retry-After`) e tenta **uma única vez** por execução (`espera_429_seg`; `0` desliga). Nas demais fontes não há retry: insistir logo depois de um 429 só prolonga o bloqueio.
  - **LinkedIn em rodízio:** o site bloqueia por volume (a 1ª busca passa, a 2ª leva 429), então só `termos_por_execucao` termos rodam por vez, avançando a cada dia, e `max_termos` limita a lista.
  - Pausa inteligente com **backoff exponencial** (3h, 6h, 12h, 24h; por fonte, `pausa_base_horas`) e botão **"Retomar agora"** no painel quando a restrição expirar.
- 💰 **Extração Automática de Metadados**:
  - Identificação precisa de modelo de contratação: **PJ**, **CLT**, **CLT / PJ** ou **Cooperado**.
  - Detecção e extração de faixas salariais em reais (`💰 R$ 5.000 a R$ 8.000`).
- 🔍 **Deduplicação Cross-Site**:
  - Detecta quando a mesma empresa publica a mesma vaga em portais diferentes (ex: Gupy vs LinkedIn vs Glassdoor).
  - Oculta duplicatas por padrão na interface, com opção de habilitar o checkbox **"ver duplicadas"**.
- 👻 **Detector de Vagas Expiradas (Ghost Job Detector)**:
  - Botão **"🔍 Checar vagas ativas"**: verifica poucas vagas por vez (as checadas há mais tempo primeiro) e marca como `Encerrada` as que retornarem 404/410 ou trouxerem "vaga encerrada" no **título** da página.
  - Só consulta fontes estáveis e públicas (Gupy e Programathor, configurável em `verificador.fontes`), espera entre as requisições, pula fontes em pausa e para no primeiro 429. Glassdoor e LinkedIn ficam de fora de propósito.
- 🎯 **Algoritmo de Match Contextual (NLP Leve)**:
  - Divide a descrição em seções: *Requisitos* pesam 100%, *Diferenciais* pesam 30%, e *Benefícios/Sobre a Empresa* não contam.
  - Calcula cobertura de habilidades, penaliza lacunas e ajusta pontuação conforme a senioridade no título.
  - **Sinônimos contam uma vez só** ("REST" e "APIs REST", postgres/postgresql...), e o painel mostra a **aderência técnica** separada do ajuste de nível (uma vaga Júnior pode ter ótima aderência técnica e nota geral menor).
  - **Penalidade própria por ferramenta:** `fator_fracas` reduz o desconto de uma ferramenta específica (ex.: `{"power automate": 0.25}` cobra só 1/4 da penalidade padrão) sem mudar UiPath, Automation Anywhere ou Blue Prism.
  - **Pouca evidência não vira 100%**: a cobertura é suavizada (`cobertura_prior` no `config.json`) e um título que só diz "automação" só conta como foco se a descrição mostrar sinal de RPA/automação técnica (rpa, uipath, n8n, selenium...). Sem isso, vira um título comum.
- 📋 **Checklist por vaga** (botão *Checklist* em cada vaga), sem IA:
  - Cruza a vaga com o seu perfil e mostra o que você **tem e ela exige**, o que **falta** (separando *obrigatório* de *diferencial*; o que está em benefícios não conta), quantos requisitos técnicos você cobre e se o **nível** do título é compatível com o seu (`meu_nivel` no `config.json`).
  - Reúne o que conferir antes de candidatar (contrato, salário, candidatura rápida, idade, link) e tem o botão **"Copiar resumo"**.
  - **Destaques do currículo:** para cada habilidade que a vaga pede, mostra uma frase sua (projeto, resultado). Elas ficam em `perfil_local.json`, **local e ignorado pelo git**; use `perfil_local.example.json` como modelo.
- 📊 **Lacunas do Mercado** (aba *Estatísticas*):
  - Mostra as tecnologias que as vagas relevantes pedem e que **você ainda não tem** (um guia do que estudar), com a contagem de vagas em que são *obrigatórias* e em que são só *diferencial*, e quais já descontam do seu match.
  - Mostra também os seus pontos fortes mais pedidos. Grafias equivalentes (GCP / Google Cloud, .NET / C#) contam como uma tecnologia só.
- 🔮 **Simulador "e se eu aprendesse...?"** (aba *Estatísticas*):
  - Você marca uma ou mais tecnologias que ainda não tem (UiPath, Power Platform, GCP...) e o painel recalcula o match das vagas relevantes **em memória**: quantas melhoram, o ganho médio, quantas passam de 40%, 50% e 60% e quem mais sobe no ranking. Nada é gravado.
  - É uma estimativa com o cálculo atual: a tecnologia passa a contar como habilidade sua (`simulador.peso_habilidade`, padrão 3) e perde o desconto que tinha.
- 💡 **Sugestões de lacunas pelo que você descarta**:
  - Cruza as vagas que você marcou como *Descartado* com as que marcou como *Interessado*/*Candidatado*: uma tecnologia que aparece muito nas descartadas e pouco nas que você curte vira sugestão, e **um clique** a adiciona às lacunas (desconto editável) e recalcula os matches. "Ignorar" guarda a recusa em `lacunas_ignoradas`. Os critérios ficam em `sugestoes` no `config.json`.
  - Mostra também o contrário, só como informação: **descontos que o seu próprio comportamento contradiz**, isto é, ferramentas que descontam no match mas aparecem em boa parte das vagas que você curtiu.
- ⚡ **Fontes em paralelo**:
  - As fontes que usam o Edge (Glassdoor e LinkedIn) rodam **uma depois da outra**, porque dividem a mesma janela e o mesmo perfil. As fontes HTTP (Gupy e Programathor) rodam **em paralelo** com elas e entre si, cada uma com a sua conexão com o banco. Medido: Gupy + Programathor levaram 85 s juntas, contra 137 s em sequência.
  - O painel mostra todas as fontes ativas ao mesmo tempo. `"paralelo": false` no `config.json` volta tudo para a sequência (depuração).
- 💾 **Backup Automático do Banco**:
  - Uma cópia por dia em `backups/` (ao abrir o painel e antes de cada busca ou "Reavaliar"), guardando as 7 mais recentes (`backup.manter` no `config.json`).
  - Usa a API de backup do SQLite (consistente mesmo com uma busca gravando) e confere a cópia (integridade e contagem de vagas) antes de guardá-la. Botão **"Fazer backup agora"** em *Configurações*. Para restaurar, feche o painel e copie o arquivo por cima de `vagas.db`.
- 🩺 **Robustez Operacional**:
  - **Execuções interrompidas** (PC desligado, janela fechada) deixavam a busca "em andamento" para sempre: ao abrir o painel ou iniciar a próxima busca elas são encerradas e marcadas como *interrompida*.
  - **Aviso de busca atrasada:** se nenhuma busca começou nas últimas 30 h (`aviso_atraso_horas`), o painel mostra um banner com o botão **Rodar agora**.
  - **Logs em arquivo** (`logs/raspador.log`, UTF-8, rotação a cada 1 MB, 5 anteriores), com a aba **Logs** no painel. Fora do git; os testes nunca escrevem nele.
- 🤖 **Análise por IA (opcional, só quando você clica)**: o botão **🤖 IA** em cada vaga faz UMA chamada a uma IA e mostra decisão (aplicar/revisar/descartar), resumo, alertas (presencial escondido, nível, contrato), pontos fortes, lacunas e o que destacar. O resultado fica salvo no banco: reabrir não gasta de novo.
  - **A busca diária nunca chama a IA** (há teste para isso). Sem chave configurada o botão só explica como configurar.
  - **Provedor (`ia.provedor` no `config.json`):** `gemini` (padrão, tem plano **gratuito** no [Google AI Studio](https://aistudio.google.com)) ou `anthropic` (Claude, pago). O modelo é `ia.modelo` (padrão `gemini-2.5-flash`; mude se o provedor trocar o nome).
  - **Chave:** crie `chave_ia.txt` na pasta do projeto com a chave numa linha só (ou use a variável `GEMINI_API_KEY` / `ANTHROPIC_API_KEY`). O arquivo é ignorado pelo git. A chave vai num cabeçalho HTTP, nunca na URL.
  - **Privacidade:** vão só título, empresa, local, contrato e descrição da vaga, mais a lista de tecnologias do `meu_perfil`. Currículo, nome, cidade e e-mail **não** são enviados. Nos planos gratuitos o provedor pode usar o conteúdo enviado para melhorar os produtos dele. O texto da vaga é tratado como dado (nunca como instrução) e a resposta é validada e exibida só com `textContent`.
  - Se o provedor responder "sobrecarregado" (503), o app tenta uma vez de novo sozinho.
- 🔒 **Segurança Local & Trava Entre Processos**:
  - Painel isolado estritamente em `127.0.0.1` com proteção contra DNS Rebinding e CSRF.
  - Trava entre processos (arquivo `raspador.lock` + checagem de processo vivo no Windows) impedindo que o painel, o terminal ou o agendador colidam entre si.

---

## 🛠️ Instalação

### Pré-requisitos
- **Windows** (utiliza o Microsoft Edge nativo e APIs de sincronização do Windows).
- **Python 3.10+**.

```bash
# Clone o repositório
git clone https://github.com/GleidsonVian/raspador-de-vagas.git
cd raspador-de-vagas

# Crie e ative um ambiente virtual (opcional, mas recomendado)
python -m venv .venv
.venv\Scripts\activate

# Instale as dependências
pip install -r requirements.txt
```

---

## 🚀 Como Usar

### 1. Painel Web (Recomendado)
Para iniciar a interface web:
```bash
python -m raspador
```
ou simplesmente dê um duplo clique no executável `iniciar_painel.bat`.

O painel será aberto automaticamente no seu navegador em:
👉 **`http://127.0.0.1:8765`**

No painel, clique em **"Rodar agora"** para iniciar a captura de todas as fontes ou selecione fontes específicas no menu dropdown.

### 2. Linha de Comando (CLI)
Você também pode rodar buscas pontuais via terminal:
```bash
python cacador.py                          # Todas as fontes ativas e termos
python cacador.py --fonte gupy             # Apenas uma fonte específica
python cacador.py --termo rpa --termo n8n  # Apenas termos selecionados
python cacador.py --dias 7                 # Apenas vagas dos últimos 7 dias
python cacador.py --reavaliar              # Recalcula o match de todas as vagas no banco
```

### 3. Automação Diária Silenciosa (Windows Task Scheduler)
Para receber um relatório diário de vagas novas no seu navegador sem precisar abrir o painel:

Execute no terminal (ajuste o caminho do seu projeto):
```bash
schtasks /Create /TN "RaspadorDeVagas" /SC DAILY /ST 09:00 /TR "\"C:\caminho\raspador-de-vagas\executar_busca.bat\" auto"
```
Todo dia às 09:00 o script rodará em background e, se houver vagas novas relevantes, abrirá um relatório formatado em HTML.

---

## 🧠 Como o Match de Relevância é Calculado

A pontuação de match de cada vaga é calculada por:

$$\text{Match} = 0.55 \times \text{Cobertura de Habilidades} + 0.45 \times \text{Pontuação do Título} + \text{Ajustes}$$

- **Cobertura**: Porcentagem das tecnologias exigidas pela vaga que constam no seu dicionário `meu_perfil` em `config.json`.
- **Título**: Pontua alto para cargos diretos de RPA (*UiPath, n8n, Selenium, Automação*), moderado para Python/Scraping, e baixo para termos genéricos.
- **Sinônimos**: tecnologias equivalentes na mesma vaga (REST / APIs REST) valem uma vez só, pelo maior peso.
- **Penalidades & Lacunas**: Desconta pontos configuráveis se a vaga exigir ferramentas listadas nas suas `lacunas` (ex: plataformas proprietárias indesejadas, certificações específicas).
- **Nível**: o ajuste de senioridade (ex.: −8 para "Júnior" em quem é Pleno) fica separado: o painel mostra também a **aderência técnica**, que é a mesma conta sem esse ajuste.
- **Filtros de Bloqueio**: Vagas de QA/Testes ou que indiquem modelo presencial/híbrido são descartadas automaticamente.

---

## 📂 Estrutura do Projeto

```
raspador-de-vagas/
├── cacador.py               # CLI para automação e execuções agendadas
├── config.json              # Regras de pontuação, habilidades e termos
├── chave_ia.txt             # (você cria; NÃO vai ao git) chave da API (Gemini/Claude) para o botão 🤖 IA
├── requirements.txt         # Dependências Python
├── iniciar_painel.bat       # Atalho para inicialização rápida do painel
├── executar_busca.bat       # Script para agendamento diário
├── perfil_local.example.json # Modelo dos destaques do checklist (copie para perfil_local.json, que fica fora do git)
├── .github/workflows/       # CI: roda os testes a cada push (tests.yml)
├── tests/                   # Testes de regressão offline (unittest)
├── backups/                 # (gerada) cópias diárias do vagas.db; fora do git
├── logs/                    # (gerada) raspador.log com rotação; fora do git
├── docs/                    # Capturas de tela usadas neste README (painel_*.png)
└── raspador/
    ├── __main__.py          # Ponto de entrada (python -m raspador)
    ├── servidor.py          # Backend FastAPI e rotas REST
    ├── runner.py            # Orquestrador de execuções e progresso
    ├── pontuacao.py         # Algoritmo de NLP, match e extração de salário/contrato
    ├── dedup.py             # Detector de vagas duplicadas entre plataformas
    ├── verificador.py       # Ghost Job Detector (checagem de status HTTP)
    ├── analytics.py         # Agregação de estatísticas de mercado e tendências
    ├── banco.py             # Conexão e migrações do SQLite (vagas.db)
    ├── backup.py            # Backup diário com conferência e rodízio
    ├── checklist.py         # Checklist por vaga (o que tem, o que falta, o que destacar)
    ├── tecnologias.py       # Nomes e agrupamento de sinônimos (GCP / Google Cloud...)
    ├── navegador.py         # Edge real via CDP (perfil próprio), compartilhado por Glassdoor e LinkedIn
    ├── simulador.py         # "E se eu aprendesse X?": recalcula o match com o perfil alterado
    ├── sugestoes.py         # Sugestões de lacunas pelos descartes e descontos contradizidos
    ├── logs.py              # Log em arquivo UTF-8 com rotação (aba Logs do painel)
    ├── trava.py             # Trava entre processos (arquivo raspador.lock + checagem de processo vivo no Windows)
    ├── fontes/              # Módulos independentes de scraping
    │   ├── glassdoor.py
    │   ├── linkedin.py
    │   ├── gupy.py
    │   ├── programathor.py
    │   └── trampos.py
    └── web/
        └── index.html       # Interface Single Page Application (HTML/CSS/JS)
```

---

## ✅ Testes

Testes de regressão offline (sem acessar nenhum site; usam banco temporário):

```bash
python -m unittest discover -s tests -v
```

Cobrem o verificador de vagas (frase no rodapé não conta, respeita pausa e 429), a deduplicação, a extração de contrato, o `reavaliar`, o cálculo de match com pouca evidência, as estatísticas e as lacunas do mercado, o backup (cópia válida, rodízio, nunca na pasta de outro banco), o LinkedIn/Programathor (429: LinkedIn para na hora; Programathor espera e tenta só uma vez), o LinkedIn em modo navegador (com uma página falsa: login exigido, verificação resolvida ou não, descrição) o simulador e as sugestões de lacunas, as faixas em paralelo (com uma **prova por barreira**: as fontes esperam umas pelas outras, e a contraprova com o paralelismo desligado tem que quebrar) a ausência de `onclick` inline com dados de terceiros na tela, o rodízio de termos, os sinônimos e a nota técnica, as execuções interrompidas, o aviso de busca atrasada, o log com rotação e a análise por IA (API falsa; chave nunca vaza; a busca nunca a chama) e a **sintaxe do JavaScript do painel** (`node --check`, pulado se o Node não estiver instalado). **Os testes nunca abrem o navegador real** (uma trava derruba qualquer teste que tente) e **nunca escrevem no seu `config.json`** (o módulo de testes confere que o arquivo ficou idêntico).

**Integração contínua:** o workflow `.github/workflows/tests.yml` roda a mesma suíte a cada push na `main` e em pull requests, em Windows, com Python 3.10 e 3.13. Os testes não acessam sites nem dependem do seu `vagas.db`.

---

## 📄 Licença

Este projeto é desenvolvido para fins de produtividade pessoal e pesquisa. Sinta-se livre para customizar de acordo com seu perfil de trabalho.
