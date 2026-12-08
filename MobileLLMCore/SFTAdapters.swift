import Foundation
import MLX
import MLXLMCommon
import MLXNN

/// LoRA de SFT agêntico (`davidoneil/agent-sft-*-lora`): PEFT, r=16, α=32, q/k/v/o/gate/up/down, 1 época.
/// Estudo à parte da aceleração em runtime: muda os pesos, não a inferência.
///
/// No iPhone o adaptador é aplicado em runtime sobre a base MLX 4 bits (`QLoRALinear`), sem fundir.
/// O treino foi em bf16 (PEFT LoRA, não QLoRA), então a base quantizada é uma aproximação.
/// Tokenizer: sempre o da base. Template de chat: o do treino (repo do adaptador) ou o da base, por adaptador.
struct SFTAdapter: Sendable, Equatable {
    struct Rename: Sendable, Equatable {
        let from: String
        let to: String
    }

    enum Template: Sendable, Equatable {
        /// `chat_template.jinja` do repo do adaptador (o usado no SFT).
        case training
        /// Template da base; o adaptador roda fora do formato de treino.
        case base
    }

    var adapterID: String
    /// Commit do Hub verificado em 2026-11-06; nunca `main`.
    var adapterRevision: String
    let baseID: String
    let baseRevision: String
    /// Caminho PEFT (sem `base_model.model.`) → caminho do módulo no mlx-swift-lm.
    let renames: [Rename]
    let template: Template
    /// `.json` só consome `<tool_call>{…}</tool_call>`; o XML do MiniCPM5 e a lista do xLAM ficam no texto
    /// e são lidos por `MLXPhoneBackend.recoverToolCalls`.
    let toolCallFormat: ToolCallFormat
    /// `false`: só o template do repo do adaptador, sobre a base sem LoRA (linha de base da destilação, para que
    /// base e destilado rodem com o mesmo template).
    var weights = true
    var extraEOS = ["<|im_end|>"]

    /// Treinado sobre `Qwen/Qwen3.5-2B` com template Hermes `<tool_call>{json}</tool_call>`, não o XML nativo.
    /// O mlx-swift-lm carrega o Qwen3.5 dentro de `language_model.model.layers`; o PEFT salva `model.language_model.layers`.
    /// Smoke no Mac (6 prompts, greedy): template do treino 4/6 (`"name": <function-get_weather>`, JSON inválido);
    /// template da base com `.xmlFunction` 6/6 (2026-11-07). bf16 com o template do treino também 6/6: o erro do
    /// template do treino vem da base 4 bits. Padrão: template da base.
    static let qwen35 = SFTAdapter(
        adapterID: "davidoneil/agent-sft-qwen35-2b-lora",
        adapterRevision: "d8ede2e382442c3435c7129bdae0a5bf395dd556",
        baseID: "mlx-community/Qwen3.5-2B-4bit",
        baseRevision: "674aaa7240b91e8012fcad5d791b7dfe5ba90207",
        renames: [.init(from: "model.language_model.", to: "language_model.model.")],
        template: .base, toolCallFormat: .xmlFunction)

    /// Treinado sobre `openbmb/MiniCPM5-2B`; mesmo formato nativo `<function name=…><param …>` da base.
    static let minicpm5 = SFTAdapter(
        adapterID: "davidoneil/agent-sft-minicpm5-2b-lora",
        adapterRevision: "906129558faa95977bde1a528c1ba16d51d320ff",
        baseID: "openbmb/MiniCPM5-2B-MLX",
        baseRevision: "8a9ad7539ac86281d0ac2b017ba04a5de53fe9a3",
        renames: [], template: .training, toolCallFormat: .json)

    /// Treinado sobre `Salesforce/xLAM-2-3b-fc-r` (bf16); chamadas como lista JSON nua `[{"name":…,"arguments":…}]`.
    /// Não há base MLX 4 bits no Hub: a base é convertida no Mac (`mlx_lm.convert -q --q-bits 4 --q-group-size 64`,
    /// snapshot `be83286f`) e copiada pelo cabo para `Documents/models/` (`SFTAdapter.localBase`). O template do
    /// adaptador é igual ao da base, byte a byte.
    static let xlam2 = SFTAdapter(
        adapterID: "davidoneil/agent-sft-xlam2-3b-lora",
        adapterRevision: "850f12fb833d2b519ffc1596d899b63cf5334651",
        baseID: xlam2Base, baseRevision: "local-be83286f-q4g64",
        renames: [], template: .base, toolCallFormat: .json)

    /// Mesmos dados, r, α, dropout e seed do `xlam2`, treinado como QLoRA (base 4 bits NF4 do bitsandbytes, não a
    /// quantização afim do MLX). Pergunta do Lucas Oliveira (2026-11-13): QLoRA × LoRA no multi-turn.
    static let xlam2QLoRA = SFTAdapter(
        adapterID: "davidoneil/agent-sft-xlam2-3b-qlora",
        adapterRevision: "fe2c275a889acbeb91b792e9296e47a7a2497a9e",
        baseID: xlam2Base, baseRevision: "local-be83286f-q4g64",
        renames: [], template: .base, toolCallFormat: .json)

    // Destilação multi-turno (2026-11-24, reports/distill/): professor Qwen3.8-27B-FP8, tarefas sintéticas nas
    // classes de ambiente do bfcl-eval, filtro pelo multi_turn_checker; PEFT r=16, α=32, atenção + MLP, 2 épocas,
    // template nativo da base bf16 (o `chat_template.jinja` do repo). Repos privados: o download exige que fiquem públicos.

    /// Template do adaptador byte-idêntico ao da base MLX (sha256 273d8e0e…): `.base`, como o `qwen35`.
    static let qwen35Distill = SFTAdapter(
        adapterID: "davidoneil/agent-distill-qwen35-2b-lora",
        adapterRevision: "d4656dfd639673538e9028040a90f91018cd620e",
        baseID: qwen35.baseID, baseRevision: qwen35.baseRevision,
        renames: qwen35.renames, template: .base, toolCallFormat: .xmlFunction)

    /// Template da base bf16 (fix upstream f97400052a do `<tool_sep>`), que difere do da base MLX @8a9ad753.
    static let minicpm5Distill = SFTAdapter(
        adapterID: "davidoneil/agent-distill-minicpm5-2b-lora",
        adapterRevision: "8dbd615be807f9244f9c9b8c7decc55a6c7d29e1",
        baseID: minicpm5.baseID, baseRevision: minicpm5.baseRevision,
        renames: [], template: .training, toolCallFormat: .json)

    /// O `Gemma4Model` do MLXLLM guarda o texto em `language_model.model.layers`; o PEFT salva `model.language_model.layers`.
    /// Camadas 15–34 compartilham KV e não têm `k_proj`/`v_proj` (nem no treino, nem no mlx-swift-lm).
    static let gemma4Distill = SFTAdapter(
        adapterID: "davidoneil/agent-distill-gemma4-e2b-lora",
        adapterRevision: "3d88fb7ec58584490658696fe9c34d1577bd7570",
        baseID: "mlx-community/gemma-4-e2b-it-4bit", baseRevision: "238767527555cb75a05732a84dff5d6ba0dd6809",
        renames: [.init(from: "model.language_model.", to: "language_model.model.")],
        template: .training, toolCallFormat: .gemma4, extraEOS: ["<turn|>"])

    /// O `LFM3Model` tira o prefixo `language_model.` das chaves MLX: o módulo fica em `model.layers`, como no PEFT.
    /// Sem LoRA nas camadas de convolução nem no `self_attn.gate_proj`.
    static let lfm3Distill = SFTAdapter(
        adapterID: "davidoneil/agent-distill-lfm3-1.7b-lora",
        adapterRevision: "7bd2c09eab5459326dcf024bc17f9d96cf6154dd",
        baseID: "LiquidAI/LFM3-1.7B-MLX-4bit", baseRevision: "91f34088d6946482cbcae11b85d4657093618c34",
        renames: [], template: .training, toolCallFormat: .xmlFunction)

    /// Variante B: mesmos dados sem `miss_func_refusal` e com turnos de "perguntar parâmetro" ≤ 5%; mesma receita.
    func variantB(_ revision: String) -> SFTAdapter {
        var copy = self
        copy.adapterID += "-b"
        copy.adapterRevision = revision
        return copy
    }

    static let qwen35DistillB = qwen35Distill.variantB("6b27453ccac9b4232ed412365b7946a5a6cf4b70")
    static let minicpm5DistillB = minicpm5Distill.variantB("339ce99fddbd413fb8b35b7bdf83dc3bb9f47b19")
    static let gemma4DistillB = gemma4Distill.variantB("98d5d8260e0f7555a2fbd9770285471ea9fbf70c")
    static let lfm3DistillB = lfm3Distill.variantB("14c11f0b2110593a444ef44413091e1e6afde953")
    /// Dados da variante B com o raciocínio curto do professor (≤ 300 tokens por passo) e expansão por turno, porque o
    /// template do LFM3 troca o raciocínio dos turnos antigos por `<think></think>`. Roda no modo com raciocínio.
    static let lfm3DistillThink = SFTAdapter(
        adapterID: "davidoneil/agent-distill-lfm3-1.7b-lora-think",
        adapterRevision: "9013c747757b877bd090b07dbe8aceb0411f8e19",
        baseID: lfm3Distill.baseID, baseRevision: lfm3Distill.baseRevision,
        renames: [], template: .training, toolCallFormat: .xmlFunction)

    /// Linha de base da destilação: a mesma base, sem LoRA, com o template do adaptador.
    var templateOnly: SFTAdapter {
        var copy = self
        copy.weights = false
        return copy
    }

    static let all: [SFTAdapter] = [.qwen35, .minicpm5, .xlam2, .xlam2QLoRA,
                                    .qwen35Distill, .minicpm5Distill, .gemma4Distill, .lfm3Distill,
                                    .qwen35DistillB, .minicpm5DistillB, .gemma4DistillB, .lfm3DistillB,
                                    .lfm3DistillThink]

    /// Base que não está no Hub: `local/<pasta>` = `Documents/models/<pasta>` (copiada pelo cabo).
    static let xlam2Base = "local/xLAM-2-3b-fc-r-4bit"

    static func localBase(_ id: String) -> URL? {
        guard id.hasPrefix("local/") else { return nil }
        return URL.documentsDirectory.appending(path: "models/\(id.dropFirst("local/".count))")
    }

    /// Configuração de uma base local (`localBase`), com ou sem adaptador.
    static func localConfiguration(_ id: String, toolCallFormat: ToolCallFormat) -> ModelConfiguration? {
        localBase(id).map {
            ModelConfiguration(directory: $0, extraEOSTokens: ["<|im_end|>"], toolCallFormat: toolCallFormat)
        }
    }

    /// Pesos do adaptador (44–120 MB) e o template do treino.
    func downloadAdapter(
        _ downloader: any Downloader, progress: @Sendable @escaping (Progress) -> Void = { _ in }
    ) async throws -> URL {
        try await downloader.download(
            id: adapterID, revision: adapterRevision,
            matching: ["adapter_config.json", "adapter_model.safetensors", "chat_template.jinja"],
            useLatest: false, progressHandler: progress)
    }

    /// Tokenizer da base com o `chat_template.jinja` do adaptador por cima (o `.jinja` vence o do tokenizer_config).
    /// Não usa o tokenizer_config do adaptador: o do Qwen3.5 declara `Qwen3_5Tokenizer`, que o swift-transformers recusa.
    func tokenizerDirectory(_ downloader: any Downloader) async throws -> URL {
        let base = try await downloader.download(
            id: baseID, revision: baseRevision, matching: ["*.json", "*.jinja"],
            useLatest: false, progressHandler: { _ in })
        let adapter = try await downloadAdapter(downloader)
        let manager = FileManager.default
        let directory = URL.cachesDirectory.appending(path: "sft-tokenizers/\(adapterRevision)-\(baseRevision)")
        try manager.createDirectory(at: directory, withIntermediateDirectories: true)
        // O cache do Hub guarda links simbólicos relativos para `blobs/`: copiar o link deixa um link quebrado
        // (que `fileExists` não vê, e a cópia seguinte falha). Copia o arquivo resolvido e sobrescreve.
        func place(_ source: URL, _ name: String) throws {
            let target = directory.appending(component: name)
            try? manager.removeItem(at: target)
            try manager.copyItem(at: source.resolvingSymlinksInPath(), to: target)
        }
        for name in ["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "config.json"] {
            let source = base.appending(component: name)
            guard manager.fileExists(atPath: source.path) else { continue }
            try place(source, name)
        }
        try place(adapter.appending(component: "chat_template.jinja"), "chat_template.jinja")
        return directory
    }

    /// Configuração de carga da base (o LoRA entra depois, em `apply`).
    func configuration(_ downloader: any Downloader) async throws -> ModelConfiguration {
        if let local = Self.localConfiguration(baseID, toolCallFormat: toolCallFormat) { return local }
        let tokenizer: TokenizerSource? = template == .training ? .directory(try await tokenizerDirectory(downloader)) : nil
        return ModelConfiguration(
            id: baseID, revision: baseRevision, tokenizerSource: tokenizer,
            extraEOSTokens: Set(extraEOS), toolCallFormat: toolCallFormat)
    }

    /// Baixa e aplica o adaptador no modelo já carregado. Devolve o número de tensores LoRA carregados.
    @discardableResult
    func apply(to container: ModelContainer, _ downloader: any Downloader) async throws -> Int {
        let directory = try await downloadAdapter(downloader)
        let renames = renames
        return try await container.perform { context in
            try Self.load(directory: directory, renames: renames, into: context.model)
        }
    }

    /// PEFT → `LoRAContainer` via `LoRAContainer.fromPEFT` (transpõe A/B, escala α/r), renomeia caminhos e
    /// converte para o dtype da base. `load(into:)` verifica `.noUnusedKeys`: caminho errado falha aqui.
    static func load(directory: URL, renames: [Rename], into model: any LanguageModel) throws -> Int {
        let peft = try LoRAContainer.fromPEFT(directory: directory)
        let dtype = computeDType(model)
        var weights = [String: MLXArray]()
        for (key, value) in peft.parameters.flattened() {
            var path = key
            for rename in renames where path.hasPrefix(rename.from) {
                path = rename.to + String(path.dropFirst(rename.from.count))
            }
            weights[path] = value.asType(dtype)
        }
        let lora = LoRAContainer(configuration: peft.configuration, parameters: .unflattened(weights))
        try model.load(adapter: lora)
        return weights.count
    }

    /// dtype das escalas da base quantizada. O PEFT salva f32 e o `QLoRALinear` do pacote soma `scale * z`
    /// sem converter de volta (o mlx-lm Python converte): f32 + bf16 levaria o residual inteiro para f32.
    static func computeDType(_ model: any LanguageModel) -> DType {
        let parameters = model.parameters().flattened()
        if let scales = parameters.first(where: { $0.0.hasSuffix(".scales") }) { return scales.1.dtype }
        if let weight = parameters.first(where: { $0.0.hasSuffix(".weight") && $0.1.ndim == 2 }) { return weight.1.dtype }
        return .float16
    }
}
