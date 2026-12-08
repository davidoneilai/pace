# Apps iOS: MobileLLMBench e MobileLLMChat

São dois apps, cada um com o próprio projeto Xcode nesta pasta. Os projetos não copiam código: referenciam as pastas de
fontes da raiz do repositório por grupos sincronizados (`../../MobileLLMCore` etc., sem Swift Package), então um arquivo
novo nessas pastas entra no build sozinho.

| Projeto | Biblioteca MLX | Para quê |
|---|---|---|
| [`MobileLLMBench/MobileLLMBench.xcodeproj`](MobileLLMBench/) | `mlx-swift-lm` 3.31.4 | Benchmark: todos os estudos até o TEST da pilha (até 2026-11-10) |
| [`MobileLLMBench-mlxmain/MobileLLMBench.xcodeproj`](MobileLLMBench-mlxmain/) | `mlx-swift-lm` `ec4c966a` (`main`), flag `MLX_LM_MAIN` | Benchmark com o LFM3 e a especulação MTP (`MTPHead.swift`, `MTPPipeline.swift`, `MLXCompat.swift`) |
| [`MobileLLMChat/MobileLLMChat.xcodeproj`](MobileLLMChat/) | `mlx-swift-lm` 3.31.4 | Chat agêntico com as ferramentas reais do iPhone |

As versões exatas dos pacotes estão no `Package.resolved` de cada projeto.

| Pasta de fontes (raiz) | Entra em | Conteúdo |
|---|---|---|
| `MobileLLMCore/` | todos | Backends (MLX e Apple Foundation Models), catálogo de modelos e estratégias, prefixo persistente (`PrefixStore`), guardas de decode (`ThinkBudget`), ferramentas do sistema (`ToolRegistry`, `SystemTools`), adaptadores LoRA (`SFTAdapters`), MTP |
| `MobileLLMBench/` | os dois Bench | Runner, matriz de experimentos, datasets Apple/BFCL, `InferenceServer` (API OpenAI para o Mac), abas Executar, Ao vivo e Resultados |
| `MobileLLMChat/` | Chat | `ChatView`, `ChatStore`, `AgentCoordinator` + `ToolGate`, ferramentas de agenda, Google Calendar/Gmail, harness do iPhone (`DeviceHarness`), cartão de confirmação (`MessageCard`) |
| `MobileLLMBenchTests/`, `MobileLLMChatTests/` | o respectivo projeto | Testes |

**Regra:** nada em `MobileLLMCore/` pode usar tipos de `MobileLLMBench/` ou `MobileLLMChat/`.

## Compilar e instalar

Requisitos: Xcode 27, iOS 26 no aparelho, iPhone com Apple Silicon e 8 GB (os estudos usaram um iPhone 16 Pro). O
simulador não serve para rodar os modelos: o MLX aborta ao iniciar o Metal no simulador.

1. **Assinatura:** em cada projeto, troque o `DEVELOPMENT_TEAM` e o bundle ID (`davidoneil.*`) para os seus. O app
   usa o entitlement *Increased Memory Limit*; o perfil precisa permitir.
2. **Chat:** copie `MobileLLMChat/Google.xcconfig.example` para `MobileLLMChat/Google.xcconfig` (o git ignora) e
   preencha o client ID iOS do Google. Sem ele, só o login Google fica desligado.
3. **Compilar e instalar pela linha de comando** (com o iPhone no cabo e o Developer Mode ativo):

   ```bash
   export DEVELOPER_DIR=/Applications/Xcode_27.app/Contents/Developer
   xcrun devicectl list devices                     # pega o UDID
   xcodebuild -project ios/MobileLLMBench/MobileLLMBench.xcodeproj -scheme MobileLLMBench \
     -destination "id=<UDID>" -allowProvisioningUpdates build
   # build mlxmain: o mesmo comando com ios/MobileLLMBench-mlxmain/… e mais
   #   -skipMacroValidation -skipPackagePluginValidation
   ```

   Ou abra o `.xcodeproj` no Xcode, escolha o aparelho e rode.
4. **Pesos dos modelos:** o app baixa do Hugging Face na primeira execução de cada modelo. Os ids e revisões estão em
   [`../REPRODUZIR.md`](../REPRODUZIR.md#modelos).
5. **Cabeça MTP (só no `mlxmain`):** copie os tensores `mtp.*` do checkpoint oficial `Qwen/Qwen3.5-2B`, com o
   `config.json`, para `Documents/mtp/qwen35/model.safetensors` dentro do app.

**Testes:** os unitários rodam no aparelho (`xcodebuild test-without-building … -destination "id=<UDID>"
-only-testing:MobileLLMChatTests/ToolGateTests`, por exemplo). Evite rodar a suíte inteira sem filtro: ela inclui
testes de ponta a ponta com o modelo que levam horas.

## MobileLLMBench

O que o harness do Mac usa é o **`InferenceServer`**: um servidor HTTP no app, compatível com a API da OpenAI
(`/v1/chat/completions`, `/v1/health`), com as extensões do runtime (cache incremental, prefixo persistente, guardas
de decode, MTP) passadas no corpo da requisição. Como ligar o Mac a ele: [`../REPRODUZIR.md`](../REPRODUZIR.md).

A aba **Ao vivo** mostra a rodada, a tarefa, a condição, a espera térmica e a previsão de término.

### Estudos antigos dentro do app (setembro–outubro)

O app também roda os estudos do protocolo 2 sem o Mac: modos **Demo** (modelo, estratégia e tarefa), **Prompt** (texto
livre com as ferramentas) e **Matriz** (modelos × estratégias × tarefas), com exportação em JSON. Datasets: Apple
(150 tarefas: 40 de uma ferramenta, 40 independentes, 50 sequenciais, 20 ambíguas) e um subconjunto do BFCL (20
tarefas). Nesses estudos as ferramentas rodam em modo simulado, com uma agenda sintética (Ana, Bruno e Carla,
`+15550100` a `+15550102`), e o acerto é dado por regras (`PhoneTask.grade`, avaliador de trajetória), sem outro
modelo.

**Métricas por execução (protocolo 2.0).** Não some os tempos: cada um cobre um intervalo diferente.

| Campo | O que mede |
|---|---|
| `modelLoadMs` | Carga ou download; fica de fora de `totalLatencyMs` |
| `thermalWaitMs` | Espera ociosa pela térmica; fica de fora da latência |
| `prefillLatencyMs` | `promptTime` do primeiro turno de ação no MLX (sem o plano) |
| `repeatedPrefillMs` | `promptTime` dos turnos de ação seguintes |
| `decodeLatencyMs` | Soma de `generateTime` dos turnos de ação |
| `planLatencyMs` | Relógio de parede só do plano |
| `toolExecutionMs` | Soma do corpo das ferramentas |
| `totalLatencyMs` | Relógio de parede da tentativa, sem carga e sem espera térmica |
| `totalMs` | O mesmo intervalo mais a carga |

**Energia:** o iOS não entrega joules ao app. Cada execução abre um intervalo `task` em Points of Interest
(`OSSignposter`, subsystem `MobileLLMBench`); a energia por tarefa sai do template **Power Profiler** do Instruments,
lendo o intervalo à mão. Nenhum script lê o trace.

## MobileLLMChat

Assistente que roda o modelo no iPhone e age com as ferramentas do aparelho. Toda ação com efeito passa pelo
`ToolGate`, que valida os argumentos e mostra um cartão de confirmação antes de executar.

| Ferramenta | Como executa |
|---|---|
| `buscarContato` | Agenda real do iPhone (Contacts), indexada em memória; no modo simulado, a agenda sintética |
| `ligar`, `ligarFaceTime` | `tel:` / `facetime-audio:` |
| `enviarWhatsApp`, `enviarMensagem` | Abre a conversa com o texto preenchido (`whatsapp://`, `sms:`); quem envia é o usuário |
| `enviarEmail` | Gmail API com a conta Google conectada; sem conta, abre o Gmail ou o Mail preenchido |
| `criarEvento`, `criarLembrete`, `consultarCompromissos` | EventKit ou Google Calendar |
| `abrirRota` | Waze, Google Maps ou Apple Mapas (preferência nos ajustes) |
| `abrirApp` | ~50 apps pelo nome (WhatsApp, bancos, redes sociais, apps da Apple): scheme do app e, se não estiver instalado, o link universal; fora do catálogo, tenta `<nome>://` |
| `rodarAtalho` | App Atalhos (`shortcuts://x-callback-url`), só os atalhos cadastrados nos ajustes |
| `abrirSafari` | Página `https` |

**Segurança das ações:**
- telefone só da agenda ou digitado pelo usuário: o `ToolGate` recusa número que o modelo inventou;
- o cartão de mensagem e ligação mostra o contato e o canal e deixa editar o texto ou trocar de contato pelo seletor
  do iOS antes de enviar;
- no máximo uma escrita confirmada por turno, sem repetir ação já feita ou recusada.

Relatórios do chat: [`../reports/chat-agent-mvp/`](../reports/chat-agent-mvp/REPORT.md),
[`../reports/chat-adaptive-pilot/`](../reports/chat-adaptive-pilot/REPORT.md).
