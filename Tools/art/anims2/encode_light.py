"""The text encoder of Kimodo (Llama 3 8B + the two LLM2Vec adapters) layer by layer: only one of the 32 layers is in memory at a time, so it needs about 4 GB RAM and 3 GB on the GPU instead of 16 GB RAM.
Same mathematics as kimodo.model.LLM2VecEncoder (weights + both adapters, no causal mask, mean over the prompt's tokens after the last norm), in float32. Reads the cached model files only."""
import json, os, time
import torch
from safetensors import safe_open
BASE, A1, A2 = "meta-llama/Meta-Llama-3-8B-Instruct", "McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp", "McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp-supervised"


class Weights:
    def __init__(s, repo): r = os.environ["HF_HUB_CACHE"] + "/models--" + repo.replace("/", "--"); d = f"{r}/snapshots/{open(r + '/refs/main').read().strip()}"; s.d = d; i = d + "/model.safetensors.index.json"; s.map = json.load(open(i))["weight_map"] if os.path.exists(i) else None
    def get(s, name, dev):
        f = s.d + "/" + (s.map[name] if s.map else "adapter_model.safetensors")
        with safe_open(f, "pt", device="cpu") as h: return h.get_tensor(name).to(dev, torch.float32)


@torch.inference_mode()
def encode(texts, dev="cuda", log=print):
    from transformers import AutoTokenizer, LlamaConfig
    from transformers.models.llama.modeling_llama import LlamaRMSNorm, LlamaRotaryEmbedding
    from kimodo.model.llm2vec.llm2vec import LLM2Vec
    from kimodo.model.llm2vec.models.bidirectional_llama import ModifiedLlamaDecoderLayer
    t0 = time.time(); W, L = Weights(BASE), [Weights(A1), Weights(A2)]; cfg = LlamaConfig.from_pretrained(W.d); cfg._attn_implementation = "sdpa"; tok = AutoTokenizer.from_pretrained(L[0].d); tok.pad_token = tok.eos_token; tok.padding_side = "left"

    class Stub(torch.nn.Module):
        def __init__(s): super().__init__(); s.config = LlamaConfig.from_pretrained(W.d); s.config._name_or_path = BASE
    lv = LLM2Vec(model=Stub(), tokenizer=tok, pooling_mode="mean", max_length=512, doc_max_length=400, skip_instruction=True)
    F = [lv.tokenize([lv.prepare_for_tokenization(lv._convert_to_str("", t))]) for t in texts]; log("first prompt:", repr(tok.decode(F[0]["input_ids"][0])), "tokens that count:", int(F[0]["embed_mask"].sum()))
    E = W.get("model.embed_tokens.weight", "cpu"); H = [E[f["input_ids"][0]][None].to(dev) for f in F]; del E; rot = LlamaRotaryEmbedding(config=cfg).to(dev); pos = [torch.arange(h.shape[1], device=dev)[None] for h in H]; PE = [rot(h, p) for h, p in zip(H, pos)]
    with torch.device("meta"): layer = ModifiedLlamaDecoderLayer(cfg, 0)
    layer = layer.to_empty(device=dev).float().eval(); P = dict(layer.named_parameters())
    for i in range(cfg.num_hidden_layers):
        for n, p in P.items():
            w = W.get(f"model.layers.{i}.{n}", dev)
            if "_proj." in n:
                for a in L: k = f"base_model.model.layers.{i}.{n[:-7]}"; w += 2.0 * a.get(k + ".lora_B.weight", dev) @ a.get(k + ".lora_A.weight", dev)         # lora_alpha / r = 32 / 16
            p.data.copy_(w); del w
        for j in range(len(H)): o = layer(H[j], attention_mask=None, position_ids=pos[j], position_embeddings=PE[j]); H[j] = o[0] if isinstance(o, tuple) else o
        if i % 8 == 0: log(f"  layer {i} {time.time() - t0:.0f} s, GPU {torch.cuda.memory_allocated() / 2**30:.1f} GB", flush=True)
    norm = LlamaRMSNorm(cfg.hidden_size, eps=cfg.rms_norm_eps).to(dev); norm.weight.data = W.get("model.norm.weight", dev); out = []
    for f, h in zip(F, H): out.append(lv.get_pooling({k: v.to(dev) for k, v in f.items()}, norm(h)).float().cpu())
    del layer, P, H; torch.cuda.empty_cache(); return torch.stack(out)                         # [prompts, 1, 4096]
